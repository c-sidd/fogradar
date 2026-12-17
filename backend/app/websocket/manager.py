class ConnectionManager:
    """Single-process ownership; do not deploy with multiple Uvicorn workers."""

    def __init__(self, capacity: int):
        self.active: set[str] = set()
        self.capacity = capacity

    def claim(self, session_id: str) -> bool:
        # No await between check and insertion on the asyncio event loop.
        if session_id in self.active or len(self.active) >= self.capacity:
            return False
        self.active.add(session_id)
        return True

    def release(self, session_id: str):
        self.active.discard(session_id)
