# Architecture
Android Expo client → HTTPS session API / authenticated WSS → FastAPI → Redis GEO and ephemeral state.

One backend process owns active sockets. Redis partitions all keys by live/simulation environment; simulation is disabled by default. A periodic snapshot loop refreshes nearby information even when the observer does not transmit, and handles stale data independently of incoming messages. Redis GEO requires explicit member cleanup; state TTL alone is insufficient.

Use a single Uvicorn worker for this MVP. Multi-worker socket fan-out and distributed connection ownership are out of scope. EC2, TLS proxy and CloudWatch deployment are pending. No location payloads or tokens should enter access logs.
