import hashlib

from fastapi import APIRouter, HTTPException, Request, Response
from redis.exceptions import RedisError

from app.models.session import SessionCreate, SessionCreated

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/ready")
async def ready(request: Request):
    try:
        await request.app.state.repository.redis.ping()
    except RedisError:
        raise HTTPException(503, "Redis unavailable") from None
    return {"status": "ready"}


@router.get("/api/v1/config")
async def config(request: Request):
    settings = request.app.state.settings
    return {
        "discovery_radii_m": [500, 1000],
        "telemetry_interval_s": 1,
        "stale_after_s": settings.stale_after_s,
        "remove_after_s": settings.remove_after_s,
        "max_accuracy_m": settings.max_accuracy_m,
        "simulation_enabled": settings.allow_simulation,
        "simulation_only": settings.simulation_only,
    }


@router.post("/api/v1/sessions", status_code=201, response_model=SessionCreated)
async def create_session(body: SessionCreate, request: Request, response: Response):
    settings = request.app.state.settings
    if settings.simulation_only and body.environment != "simulation":
        raise HTTPException(403, "Only synthetic simulation sessions are enabled")
    if body.environment == "simulation" and not settings.allow_simulation:
        raise HTTPException(403, "Simulation disabled")
    address = request.client.host if request.client else "unknown"
    identity = hashlib.sha256(address.encode()).hexdigest()
    if not await request.app.state.repository.rate_limit(
        identity, settings.session_creations_per_minute
    ):
        raise HTTPException(429, "Session creation limit exceeded")
    response.headers["Cache-Control"] = "no-store"
    return await request.app.state.sessions.create(body)


@router.delete("/api/v1/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str, request: Request):
    authorization = request.headers.get("authorization", "")
    token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
    session = await request.app.state.sessions.authenticate(session_id, token)
    if not session:
        raise HTTPException(401, "Invalid or expired session")
    await request.app.state.repository.delete_session(session)
