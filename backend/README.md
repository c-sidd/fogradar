# Backend development
Python 3.12 is the deployment target. Run from the repository root.

## Docker
Start Docker Desktop (Linux containers), then:
```powershell
Copy-Item .env.example .env
docker compose up --build -d
```
Readiness: http://localhost:8000/ready ; interactive REST docs: http://localhost:8000/docs . Redis and the API bind to localhost only. Redis persistence is disabled to avoid retaining location histories on disk. `docker compose down` stops the local stack.

## Local Python
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -c backend/requirements.lock "./backend[dev]"
docker compose up -d redis
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --ws-max-size 4096 --ws-max-queue 16 --no-access-log
```
On Linux/macOS use `.venv/bin/python`. `.env` loads from the current working directory. Never use multiple workers; socket ownership is process-local. Public deployment requires a TLS reverse proxy, origin policy for any browser clients, restricted firewall and upstream connection/request limits. Bind localhost or use a private network until those are configured. No production readiness or AWS deployment is claimed.

## Verification
```powershell
.venv\Scripts\python.exe -m pytest backend/tests -q
.venv\Scripts\python.exe -m ruff check backend scripts
.venv\Scripts\python.exe -m ruff format backend scripts --check
$env:FOGRADAR_TEST_REDIS_URL = "redis://localhost:6379/0"
.venv\Scripts\python.exe -m pytest backend/tests -q
Remove-Item Env:FOGRADAR_TEST_REDIS_URL
```
Default tests use fakeredis. Setting the test URL runs discovery/socket tests against a real Redis instance; each test uses a random namespace and removes only its own keys. Session API unit tests remain emulated. CI runs both modes on Python 3.12.

## Isolated two-client smoke test
Set `FOGRADAR_ALLOW_SIMULATION=true` in `.env` and restart the backend (or recreate the Compose backend). Then:
```powershell
.venv\Scripts\python.exe scripts/smoke_discovery.py
```
This sends only explicitly simulated telemetry. Disable simulation when finished. It is a communication smoke test, not a road hazard test or load benchmark.

See [protocol](../docs/API_PROTOCOL.md). A disconnected client creates a fresh session; reconnection/resumption is not implemented. Hazard estimation, the mobile client and an isolated scenario simulator are implemented; metrics, AWS deployment and CloudWatch remain pending. See ../docs/HAZARD_ENGINE.md and ../apps/simulator/README.md. Dependency constraints record the tested Windows environment; CI checks the Python 3.12 Linux installation separately.

Hazard thresholds are FOGRADAR_ environment settings. Docker Compose loads the optional root `.env` (copy `.env.example`); edit that file and recreate the backend to apply thresholds. Explicit Compose environment entries override that file, including the container Redis hostname and simulation switch.
