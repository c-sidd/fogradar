import asyncio
import logging
import time
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.api.routes import router
from app.config import Settings
from app.repositories.redis import RedisRepository
from app.services.sessions import SessionService
from app.services.vehicles import VehicleService
from app.websocket.handler import router as websocket_router
from app.websocket.manager import ConnectionManager


def create_app(settings: Settings | None = None, redis: Redis | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = redis or Redis.from_url(
            settings.redis_url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2
        )
        app.state.settings = settings
        app.state.repository = RedisRepository(client, settings)
        app.state.sessions = SessionService(app.state.repository)
        app.state.vehicles = VehicleService(app.state.repository)
        app.state.connections = ConnectionManager(settings.max_connections)

        async def cleanup():
            while True:
                try:
                    await app.state.repository.cleanup(time.time())
                except RedisError:
                    logging.getLogger(__name__).warning("Redis cleanup unavailable")
                await asyncio.sleep(settings.snapshot_interval_s)

        cleaner = asyncio.create_task(cleanup())
        try:
            yield
        finally:
            cleaner.cancel()
            with suppress(asyncio.CancelledError):
                await cleaner
            if redis is None:
                await client.aclose()

    app = FastAPI(title="FogRadar", version="0.1.0", lifespan=lifespan)
    app.include_router(router)
    app.include_router(websocket_router)

    @app.exception_handler(RedisError)
    async def redis_error(request: Request, exc: RedisError):
        return JSONResponse(status_code=503, content={"detail": "Redis unavailable"})

    return app


app = create_app()
