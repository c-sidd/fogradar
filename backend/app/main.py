from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.api.routes import router
from app.config import Settings
from app.repositories.redis import RedisRepository
from app.services.sessions import SessionService


def create_app(settings: Settings | None = None, redis: Redis | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = redis or Redis.from_url(settings.redis_url, decode_responses=True)
        app.state.settings = settings
        app.state.repository = RedisRepository(client, settings)
        app.state.sessions = SessionService(app.state.repository)
        try:
            yield
        finally:
            if redis is None:
                await client.aclose()

    app = FastAPI(title="FogRadar", version="0.1.0", lifespan=lifespan)
    app.include_router(router)

    @app.exception_handler(RedisError)
    async def redis_error(request: Request, exc: RedisError):
        return JSONResponse(status_code=503, content={"detail": "Redis unavailable"})

    return app


app = create_app()
