import os
import sys
import uuid
from pathlib import Path

import fakeredis.aioredis
import pytest
from fastapi.testclient import TestClient
from redis.asyncio import Redis

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "simulator"))

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client():
    url = os.getenv("FOGRADAR_TEST_REDIS_URL")
    redis = (
        Redis.from_url(url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)
        if url
        else fakeredis.aioredis.FakeRedis(decode_responses=True)
    )
    app = create_app(
        Settings(
            namespace="test_" + uuid.uuid4().hex, snapshot_interval_s=0.05, allow_simulation=True
        ),
        redis,
    )
    with TestClient(app) as client:
        yield client

        async def cleanup():
            keys = [key async for key in redis.scan_iter(app.state.settings.namespace + ":*")]
            if keys:
                await redis.delete(*keys)
            await redis.aclose()

        client.portal.call(cleanup)
