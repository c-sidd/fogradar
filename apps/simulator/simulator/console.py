"""Loopback-only demo console. Configuration comes from the operator, not web input."""

import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict
from websockets.exceptions import WebSocketException

from .runner import backend_origin, run_scenario
from .scenarios import NAMES


class StartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Literal[
        "normal", "stationary", "braking", "collision", "opposite", "poor_gps", "stale"
    ]


def create_app(base_url: str | None = None):
    base_url = backend_origin(
        base_url or os.getenv("FOGRADAR_SIM_BACKEND", "http://127.0.0.1:8000")
    )
    task = None
    status = {"running": False, "report": None, "error": None}

    @asynccontextmanager
    async def lifespan(app):
        yield
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="FogRadar isolated simulation console", lifespan=lifespan)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.url.hostname not in ("127.0.0.1", "localhost", "::1"):
            from fastapi.responses import JSONResponse

            return JSONResponse({"detail": "Loopback host required"}, status_code=403)
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            from fastapi.responses import JSONResponse

            return JSONResponse(
                {"detail": "Same-origin controls required"}, status_code=403
            )
        return await call_next(request)

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return Path(__file__).with_name("console.html").read_text(encoding="utf-8")

    @app.get("/api/status")
    async def get_status():
        return {**status, "synthetic": True, "scenarios": NAMES}

    @app.post("/api/start", status_code=202)
    async def start(body: StartRequest):
        nonlocal task
        if task and not task.done():
            raise HTTPException(409, "A simulation is already running")
        status.update(running=True, report=None, error=None)

        def progress(report):
            status["report"] = report

        async def run():
            try:
                status["report"] = await run_scenario(
                    body.scenario, base_url, on_progress=progress
                )
            except asyncio.CancelledError:
                status["error"] = "Simulation stopped; synthetic sessions closed"
                raise
            except (
                RuntimeError,
                ValueError,
                OSError,
                TimeoutError,
                httpx.HTTPError,
                WebSocketException,
            ):
                status["error"] = (
                    "Simulation failed. Check backend reachability and simulation configuration."
                )
            finally:
                status["running"] = False

        task = asyncio.create_task(run())
        return {"started": body.scenario, "environment": "simulation"}

    @app.post("/api/stop")
    async def stop():
        if task and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        return {"stopped": True}

    return app


app = create_app()
