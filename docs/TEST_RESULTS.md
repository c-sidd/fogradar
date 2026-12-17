# Verification record
No functionality or performance measurements yet. Targets are not achievements.

Stage 2: 2 session API tests passed on Python 3.14.6 using fakeredis (Lua enabled), December 17, 2026. Covers health/readiness, authenticated deletion, validation, simulation gate and creation rate limit. Real Redis and Python 3.12 have not yet been tested.

Stage 3: 17 tests passed locally on Python 3.14.6 against fakeredis, including GEOSEARCH and Lua cleanup. Tests exercise two-way discovery, per-observer radii, simulation isolation, replay and plausibility checks, stale/poor GPS, authentication, duplicate ownership, token hashing/TTL, absolute expiry, binary/oversized frames, rate limits, handshake/idle timeouts, REST session revocation and Redis API failures. Ruff checks/formatting applied. One upstream Starlette warning advises migrating TestClient from httpx to httpx2; tests pass with current httpx.

No measured network latency, load benchmarks, physical-device tests or AWS deployment. Real Redis and Python 3.12 verification are still pending at this stage.

## Container and real Redis verification
December 17, 2026:
- `docker compose config --quiet`: passed.
- `docker compose up --build -d`: built and started Python 3.12.16 Linux backend and Redis 7.4 containers.
- `FOGRADAR_TEST_REDIS_URL=redis://127.0.0.1:6379/0 pytest backend/tests -q`: 17 passed (1.95 s). Discovery/WebSocket tests used real Redis; session API unit tests used fakeredis.
- `python scripts/smoke_discovery.py`: passed against the actual Docker HTTP/WebSocket endpoint; two isolated simulation clients discovered each other at approximately 111 m.
- Simulation was disabled again after the smoke test. Local API and Redis bind only to loopback.
- `pip check`, Ruff lint and Ruff formatting checks: passed.

Initial unprivileged network attempts timed out due to sandbox access; rerunning with authorized loopback access passed. Docker was initially stopped and was started for these checks. These durations are test execution times, not application latency benchmarks.

Target runtime verification: disposable Docker Python 3.12.16 Linux container, test dependencies installed under the checked-in constraints, connected to real Redis: **17 passed, 1 upstream deprecation warning in 1.93 s**. Production backend and Redis containers both reported healthy; `/ready` returned ready and public config confirmed simulation_enabled=false. GitHub Actions configuration has been added but has not run remotely.

Mobile stage 1: official Expo SDK 58 TypeScript scaffold, Android config and setup UI. TypeScript check passed locally. Native device verification is pending.

Mobile stage 2: 10 TypeScript protocol/lifecycle tests pass. The exact mobile SessionController + REST + WebSocket implementation passed an isolated two-client backend smoke test (~111 m) against Docker FastAPI/Redis. GPS providers were synthetic; no Android hardware results are claimed.
