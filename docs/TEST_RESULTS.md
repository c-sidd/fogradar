# Verification record
No functionality or performance measurements yet. Targets are not achievements.

Stage 2: 2 session API tests passed on Python 3.14.6 using fakeredis (Lua enabled), December 17, 2026. Covers health/readiness, authenticated deletion, validation, simulation gate and creation rate limit. Real Redis and Python 3.12 have not yet been tested.

Stage 3: 17 tests passed locally on Python 3.14.6 against fakeredis, including GEOSEARCH and Lua cleanup. Tests exercise two-way discovery, per-observer radii, simulation isolation, replay and plausibility checks, stale/poor GPS, authentication, duplicate ownership, token hashing/TTL, absolute expiry, binary/oversized frames, rate limits, handshake/idle timeouts, REST session revocation and Redis API failures. Ruff checks/formatting applied. One upstream Starlette warning advises migrating TestClient from httpx to httpx2; tests pass with current httpx.

No measured network latency, load benchmarks, physical-device tests or AWS deployment. Real Redis and Python 3.12 verification are still pending at this stage.
