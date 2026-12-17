# Architecture
Android Expo client → HTTPS session API / authenticated WSS → FastAPI → Redis GEO and ephemeral state.

One backend process owns active sockets. Redis partitions all keys by live/simulation environment; simulation is disabled by default. A periodic snapshot loop refreshes nearby information even when the observer does not transmit, and handles stale data independently of incoming messages. Redis GEO requires explicit member cleanup; state TTL alone is insufficient.

Use a single Uvicorn worker for this MVP. Multi-worker socket fan-out and distributed connection ownership are out of scope. EC2, TLS proxy and CloudWatch deployment are pending. No location payloads or tokens should enter access logs.

## Implementation modules
`api/routes.py` owns REST contracts; `models/` validates typed input; `services/sessions.py` manages credentials; `services/vehicles.py` validates motion and prepares discovery snapshots; `services/geospatial.py` owns distance/bearing math; `repositories/redis.py` owns Redis key layout and atomic storage/cleanup; `websocket/handler.py` owns socket lifecycle and event dispatch; `websocket/manager.py` owns per-process socket admission. `main.py` composes dependencies and periodic cleanup through lifespan.

Implementation references: [Redis async client](https://redis.io/docs/latest/develop/clients/redis-py/async/), [GEOSEARCH](https://redis.io/docs/latest/commands/geosearch/), [FastAPI lifespan tests](https://fastapi.tiangolo.com/advanced/testing-lifespan/). The code uses an injected Redis client for emulated and real integration testing.

## Mobile implementation
`apps/mobile/src/app/` is the Expo Router entry. `screens/` owns parked setup and radar presentation; `components/` owns controls and SVG plotting; `hooks/useSession.ts` binds Android app lifecycle to the controller. `stores/session.ts` owns ephemeral session state, cancellation generations, upload sequencing/throttling, heartbeat and freshness. `services/` separates GPS, REST, WebSocket authentication and runtime protocol validation. `utils/radar.ts` projects north-referenced bearings onto the display. Hardware APIs are injected into the controller so tests can exercise the same networking with synthetic GPS without claiming device validation.

Foreground only: backgrounding ends the session, stops watchers and clears peers. Unknown speed is never fabricated. TLS is required outside local development; the Android cleartext opt-in is a config plugin build setting. Native generation and JavaScript export are separate from an APK build and physical-phone verification.

## Hazard and simulation modules
`services/risk_engine.py` owns pure motion confirmation and pairwise CPA/TTC heuristics; `models/alert.py` owns typed hazard results; `services/alerts.py` owns notification cooldown. `VehicleService` appends capped, time-bounded observations into the existing TTL state and evaluates relevant GEO peers. WebSocket snapshots contain current conditions and separate notifications are deduplicated per observer/peer/kind. Mobile validates condition metrics and renders text/shape/color indicators; it does not retain stale notifications.

`apps/simulator/simulator/scenarios.py` defines deterministic SI kinematics, `runner.py` owns simulation-only API/socket lifecycle, `cli.py` runs reports and `console.py` serves loopback controls with a synthetic radar. No simulator modules are loaded by the backend runtime. Console controls do not accept arbitrary backend URLs or a live environment. Scenarios use real UTC timestamps and the actual telemetry validator, Redis storage and hazard delivery path. Testing uses explicit synthetic providers; no smartphone or highway simulation results are conflated.
