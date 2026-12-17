import asyncio
import json
import time
from collections import deque
from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from redis.exceptions import RedisError

from app.models.events import ClientEvent, ConfigUpdate, End, Ping, SessionStart, Telemetry
from app.services.alerts import AlertService

router = APIRouter()


async def receive_message(ws: WebSocket, timeout: float, limit: int) -> str:
    frame = await asyncio.wait_for(ws.receive(), timeout)
    if frame["type"] == "websocket.disconnect":
        raise WebSocketDisconnect(frame.get("code", 1000))
    raw = frame.get("text")
    if raw is None:
        await ws.close(code=1003)
        raise WebSocketDisconnect(1003)
    if len(raw.encode("utf-8")) > limit:
        await ws.close(code=1009)
        raise WebSocketDisconnect(1009)
    return raw


@router.websocket("/ws/v1/vehicles")
async def vehicle_socket(ws: WebSocket):
    state = ws.app.state
    settings = state.settings
    origin = ws.headers.get("origin")
    # React Native Android emits the HTTP(S) origin corresponding to its WS URL.
    scheme = "https" if ws.url.scheme == "wss" else "http"
    same_origin = f"{scheme}://{ws.url.netloc}"
    if origin and origin != same_origin and origin not in settings.allowed_ws_origins:
        await ws.close(code=1008)
        return
    await ws.accept()
    session = None
    claimed = False
    sender = None
    send_lock = asyncio.Lock()
    own = None
    alerts = AlertService(settings.alert_cooldown_s)

    async def send(data: dict):
        async with send_lock:
            await asyncio.wait_for(ws.send_json(data), timeout=5)

    async def snapshots():
        while True:
            if (
                not await state.repository.get_session(session.id)
                or session.expires_at <= time.time()
            ):
                await ws.close(code=1008, reason="Session expired or ended")
                return
            snapshot = await state.vehicles.snapshot(session, own)
            await send(snapshot)
            for alert in alerts.events(snapshot, time.time()):
                await send(alert)
                state.monitoring.increment("AlertsSent")
            await asyncio.sleep(settings.snapshot_interval_s)

    try:
        raw = await receive_message(ws, settings.handshake_timeout_s, settings.max_message_bytes)
        try:
            start = SessionStart.model_validate_json(raw)
        except ValidationError:
            await send({"type": "error", "code": "invalid_handshake"})
            await ws.close(code=1008)
            return
        session = await state.sessions.authenticate(start.session_id, start.token)
        if not session:
            await ws.close(code=1008, reason="Invalid or expired session")
            return
        claimed = state.connections.claim(session.id)
        if not claimed:
            await ws.close(code=1008, reason="Session already connected or capacity reached")
            return
        await send(
            {
                "type": "session.ready",
                "session_id": session.id,
                "environment": session.environment,
                "expires_at": session.expires_at,
            }
        )
        sender = asyncio.create_task(snapshots())
        messages = deque()
        while True:
            receiver = asyncio.create_task(
                receive_message(ws, settings.idle_timeout_s, settings.max_message_bytes)
            )
            try:
                done, _ = await asyncio.wait(
                    (receiver, sender), return_when=asyncio.FIRST_COMPLETED
                )
                if sender in done:
                    await sender
                    return
                raw = await receiver
            finally:
                if not receiver.done():
                    receiver.cancel()
                    with suppress(asyncio.CancelledError):
                        await receiver
            now = time.monotonic()
            while messages and messages[0] <= now - 1:
                messages.popleft()
            messages.append(now)
            if len(messages) > settings.max_messages_per_second:
                await send({"type": "error", "code": "rate_limited"})
                await ws.close(code=1008)
                return
            if (
                not await state.repository.get_session(session.id)
                or session.expires_at <= time.time()
            ):
                await ws.close(code=1008)
                return
            try:
                event = ClientEvent.validate_json(raw)
                if isinstance(event, Telemetry):
                    started = time.perf_counter()
                    own = await state.vehicles.update(session, event, own)
                    state.monitoring.telemetry(time.perf_counter() - started)
                elif isinstance(event, ConfigUpdate):
                    session.discovery_radius_m = event.discovery_radius_m
                elif isinstance(event, Ping):
                    await send({"type": "heartbeat.pong", "timestamp": time.time()})
                elif isinstance(event, End):
                    await send({"type": "session.ended"})
                    await ws.close(code=1000)
                    return
            except (ValidationError, ValueError, json.JSONDecodeError) as exc:
                state.monitoring.increment("ClientMessagesRejected")
                code = "invalid_message" if isinstance(exc, ValidationError) else str(exc)
                await send({"type": "error", "code": code})
    except (WebSocketDisconnect, RuntimeError):
        pass
    except TimeoutError:
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.close(code=1008, reason="Connection timed out")
    except RedisError:
        state.monitoring.increment("RedisFailures")
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.close(code=1011, reason="Live data unavailable")
    finally:
        if sender:
            sender.cancel()
            with suppress(
                asyncio.CancelledError, WebSocketDisconnect, RuntimeError, RedisError, TimeoutError
            ):
                await sender
        if claimed:
            state.monitoring.increment("Disconnects")
            try:
                await state.repository.delete_session(session)
            except RedisError:
                pass  # Redis TTL + last-seen cleanup bound retention after an outage.
            finally:
                state.connections.release(session.id)
