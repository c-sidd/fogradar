import json

from redis.asyncio import Redis

from app.config import Settings
from app.models.session import SessionRecord


class RedisRepository:
    def __init__(self, redis: Redis, settings: Settings):
        self.redis = redis
        self.settings = settings

    def key(self, *parts: str) -> str:
        return ":".join((self.settings.namespace, *parts))

    async def save_session(self, session: SessionRecord):
        await self.redis.set(
            self.key("session", session.id),
            session.model_dump_json(),
            ex=self.settings.session_ttl_s,
        )

    async def get_session(self, session_id: str) -> SessionRecord | None:
        value = await self.redis.get(self.key("session", session_id))
        return SessionRecord.model_validate_json(value) if value else None

    async def delete_session(self, session: SessionRecord):
        await self.remove_vehicle(session.environment, session.id)
        await self.redis.delete(self.key("session", session.id))

    async def remove_vehicle(self, environment: str, session_id: str):
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.zrem(self.key(environment, "vehicles:geo"), session_id)
            pipe.zrem(self.key(environment, "vehicles:last_seen"), session_id)
            pipe.delete(self.key(environment, "vehicle", session_id))
            await pipe.execute()

    async def rate_limit(self, identity: str, limit: int) -> bool:
        # Atomic counter + expiry; identity is a hash, never a raw address or token.
        count = await self.redis.eval(
            """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], 60) end
return n
""",
            1,
            self.key("rate", identity),
        )
        return count <= limit

    async def save_vehicle(self, session: SessionRecord, data: dict, now: float):
        env, sid = session.environment, session.id
        position = data["position"]
        data = {**data, "received_at": now}
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.set(
                self.key(env, "vehicle", sid), json.dumps(data), ex=self.settings.remove_after_s
            )
            pipe.geoadd(
                self.key(env, "vehicles:geo"), [position["longitude"], position["latitude"], sid]
            )
            pipe.zadd(self.key(env, "vehicles:last_seen"), {sid: now})
            await pipe.execute()

    async def nearby(self, session: SessionRecord, position: dict):
        ids = await self.redis.geosearch(
            self.key(session.environment, "vehicles:geo"),
            longitude=position["longitude"],
            latitude=position["latitude"],
            radius=session.discovery_radius_m,
            unit="m",
            sort="ASC",
        )
        ids = [sid for sid in ids if sid != session.id]
        if not ids:
            return []
        values = await self.redis.mget(
            [self.key(session.environment, "vehicle", sid) for sid in ids]
        )
        return [(sid, json.loads(value)) for sid, value in zip(ids, values) if value]

    async def cleanup(self, now: float):
        # Lua prevents deleting a member refreshed between the range lookup and removal.
        for environment in ("live", "simulation"):
            await self.redis.eval(
                """
local expired = redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
for _, id in ipairs(expired) do
 redis.call('ZREM', KEYS[1], id)
 redis.call('ZREM', KEYS[2], id)
end
return #expired
""",
                2,
                self.key(environment, "vehicles:last_seen"),
                self.key(environment, "vehicles:geo"),
                now - self.settings.remove_after_s,
            )
