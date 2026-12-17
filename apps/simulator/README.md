# FogRadar Simulation Console
Synthetic traffic only. The simulator creates two temporary `simulation` sessions and sends validated one-second telemetry through the same REST/WebSocket pipeline as phones. It never creates live sessions and refuses a backend that has simulation disabled.

## Setup
Use the root project virtual environment (`pip install -c backend/requirements.lock "./backend[dev]"`). The simulator uses the already-installed FastAPI, HTTPX, Uvicorn and websockets packages; no extra runtime stack.

Temporarily enable simulation in the Docker backend:
```powershell
$env:FOGRADAR_ALLOW_SIMULATION = 'true'
docker compose up --build -d backend
Remove-Item Env:FOGRADAR_ALLOW_SIMULATION
```
Run from the repository root:
```powershell
.venv\Scripts\python.exe apps/simulator/run.py --scenario stationary
.venv\Scripts\python.exe apps/simulator/run.py --scenario all --output docs/simulation-results.local.json
```
Output is a synthetic test report, not a latency benchmark or physical-device result. Each scenario uses eight one-second observations plus a final delivery wait; `--steps` allows 6–15 observations. Changes to backend heuristic defaults can intentionally make scenario expectations fail.

## Local web console
```powershell
.venv\Scripts\python.exe -m uvicorn simulator.console:app --app-dir apps/simulator --host 127.0.0.1 --port 8765 --no-access-log
```
Open http://127.0.0.1:8765 . Select a scenario, Run or Stop, and view synthetic north-up radar, warnings and pass/fail status. A completed run displays its final captured snapshot. The console runs one scenario at a time and rejects non-loopback Host and cross-origin control requests. Do not expose it publicly. `FOGRADAR_SIM_BACKEND` sets the backend origin when starting the console; CLI uses `--base-url`. Remote endpoints require HTTPS.

| Scenario | Expected observer behavior |
|---|---|
| normal | Two moving participants, no prototype warnings |
| stationary | Confirmed stationary warning; collision estimate as observer approaches |
| braking | Two consecutive strong decelerations produce potential braking warning |
| collision | Slower participant ahead produces potential collision estimate |
| opposite | Opposed headings suppress same-path/collision warnings |
| poor_gps | Inaccurate target shown as uncertain, no hazard warnings |
| stale | Target stops telemetry but keeps heartbeat; position becomes stale, warnings suppressed, then expires |

Observer and target positions and speeds are deterministic, expressed in SI units; timestamps are actual current UTC, not replayed/faked to accelerate confirmation. Built-in scenarios have different synthetic origins separated by >1 km. Run only one instance of a given scenario at a time: simulation sessions share the backend simulation namespace. Phones at unrelated physical positions will not see these synthetic vehicles; use the console observer to view the scenario. No override of real phone GPS is implemented.

Sessions and receive tasks are cleaned up on completion, failure or cancellation; if the network prevents deletion, normal session/state expiry applies. Notification cooldown does not suppress current warning state in snapshots. Reports contain synthetic peer IDs/metrics, never session tokens.

Disable simulation when finished:
```powershell
$env:FOGRADAR_ALLOW_SIMULATION = 'false'
docker compose up -d backend
Remove-Item Env:FOGRADAR_ALLOW_SIMULATION
```
Do not reproduce these scenarios on public roads. FogRadar is experimental, knows only participants and cannot distinguish lanes, overpasses or every conflicting road. See [engine limitations](../../docs/HAZARD_ENGINE.md).
