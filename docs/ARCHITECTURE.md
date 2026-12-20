# FogRadar architecture

```mermaid
flowchart LR
    A[Android participants] -->|HTTPS session setup| C[Caddy TLS on EC2]
    A -->|WSS telemetry and snapshots| C
    S[Isolated synthetic simulator] -->|HTTPS and WSS| C
    C --> F[FastAPI session and socket service]
    F --> G[Geospatial discovery and hazard rules]
    G --> R[(Private Redis GEO and expiring state)]
```

The deployed hackathon system runs on one Ubuntu 24.04 EC2 instance in Mumbai. Docker Compose runs Caddy, FastAPI and Redis. Caddy terminates trusted HTTPS and WSS at the public IP. The FastAPI and Redis containers are not published on host ports. The mobile release embeds the HTTPS origin. The app uses the same origin for session requests and WebSockets.

## Data path

1. The user chooses a vehicle type and 500 m or 1 km radius. The client requests a temporary session and receives credentials.
2. Expo Location supplies foreground GPS coordinates, speed, heading, timestamp and reported accuracy. The controller validates freshness, rejects duplicate or out-of-order fixes, and sends at most about one telemetry update per second in SI units.
3. The WebSocket handler authenticates the session and validates typed messages. Redis holds expiring session and motion state. Redis GEO selects participating peers within the chosen radius.
4. Geospatial calculations derive distance and bearing. Motion history feeds stationary, braking and potential-collision heuristics. A periodic loop sends snapshots even when the observer is not transmitting.
5. The Android client validates snapshots, matches the observer sequence to the GPS fix used by the backend, and places approximate participant dots with speed labels on the map. Stale or uncertain readings are suppressed. A retained map viewport prevents tile reloads during short GPS gaps.
6. Session end or Android backgrounding closes the socket and GPS watcher and requests server cleanup. Redis TTLs and GEO cleanup bound abandoned state.

No public API response exposes exact peer coordinates. The client projects relative distances and bearings around its matched observer fix. Each hazard is an estimate based on participating telemetry. Poor GPS is shown as uncertainty. The default basic discovery threshold is 50 m of reported GPS uncertainty. Hazard estimates use a stricter 15 m gate. The map may preview a first approximate fix but keeps peer pins hidden until awareness is available.

## Modules

| Responsibility | Implementation |
|---|---|
| Android presentation | `apps/mobile/src/screens`, `components` and `utils/roadMap.ts` |
| Android session lifecycle | `apps/mobile/src/stores/session.ts` and `hooks/useSession.ts` |
| GPS, REST and socket ports | `apps/mobile/src/services` |
| Typed API contracts | `apps/mobile/src/types`, `services/protocol.ts` and `backend/app/models` |
| Backend sessions and communication | `backend/app/services/sessions.py`, `websocket/handler.py`, `websocket/manager.py` |
| Discovery and geospatial calculations | `backend/app/services/vehicles.py`, `services/geospatial.py` |
| Risk estimates | `backend/app/services/risk_engine.py`, `services/alerts.py` |
| Storage and expiry | `backend/app/repositories/redis.py` |
| Synthetic scenarios | `apps/simulator/simulator` |
| Deployment | `infrastructure/aws` and Docker Compose |

Live and simulation sessions use separate Redis namespaces. Simulation is kept out of the live map and is labelled in reports and the demo. The MVP uses one Uvicorn worker because socket ownership is process local. The current setup has no distributed socket fan-out.

## Operations and privacy

The project uses Docker logs and stats plus default EC2 CloudWatch metrics. Its restricted IAM user cannot attach an instance profile, so there is no CloudWatch Agent or Systems Manager integration. Operator SSH access is restricted by IP. AWS access keys are never copied to the instance. Redis stays private. Session and location histories are not committed to the repository.

The exact instance, security group, status, monitoring and teardown commands are in [AWS resources](AWS_RESOURCES.json), [deployment verification](AWS_DEPLOYMENT_VERIFICATION.md) and the [infrastructure guide](../infrastructure/aws/README.md). Test evidence and limits are in [test results](TEST_RESULTS.md).
