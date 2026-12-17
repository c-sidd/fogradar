import hashlib
import secrets
import time

from app.models.session import SessionCreate, SessionCreated, SessionRecord
from app.repositories.redis import RedisRepository


class SessionService:
    def __init__(self, repository: RedisRepository):
        self.repository = repository

    async def create(self, request: SessionCreate) -> SessionCreated:
        token = secrets.token_urlsafe(32)
        session = SessionRecord(
            **request.model_dump(),
            id=secrets.token_hex(16),
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            expires_at=time.time() + self.repository.settings.session_ttl_s,
        )
        await self.repository.save_session(session)
        return SessionCreated(session_id=session.id, token=token, expires_at=session.expires_at)

    async def authenticate(self, session_id: str, token: str) -> SessionRecord | None:
        if len(session_id) != 32 or len(token) > 128:
            return None
        session = await self.repository.get_session(session_id)
        if (
            session
            and session.expires_at > time.time()
            and secrets.compare_digest(
                session.token_hash, hashlib.sha256(token.encode()).hexdigest()
            )
        ):
            return session
        return None
