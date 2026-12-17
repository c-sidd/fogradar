# Architecture
Android Expo client → HTTPS session API / authenticated WSS → FastAPI → Redis GEO and ephemeral state.

One backend process owns active sockets. Redis partitions all keys by live/simulation environment; simulation is disabled by default. A periodic snapshot loop refreshes nearby information even when the observer does not transmit, and handles stale data independently of incoming messages. Redis GEO requires explicit member cleanup; state TTL alone is insufficient.

Use a single Uvicorn worker for this MVP. Multi-worker socket fan-out and distributed connection ownership are out of scope. EC2, TLS proxy and CloudWatch deployment are pending. No location payloads or tokens should enter access logs.

## Implementation modules
`api/routes.py` owns REST contracts; `models/` validates typed input; `services/sessions.py` manages credentials; `services/vehicles.py` validates motion and prepares discovery snapshots; `services/geospatial.py` owns distance/bearing math; `repositories/redis.py` owns Redis key layout and atomic storage/cleanup; `websocket/handler.py` owns socket lifecycle and event dispatch; `websocket/manager.py` owns per-process socket admission. `main.py` composes dependencies and periodic cleanup through lifespan.

Implementation references: [Redis async client](https://redis.io/docs/latest/develop/clients/redis-py/async/), [GEOSEARCH](https://redis.io/docs/latest/commands/geosearch/), [FastAPI lifespan tests](https://fastapi.tiangolo.com/advanced/testing-lifespan/). The code uses an injected Redis client for emulated and real integration testing.
