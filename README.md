# FogRadar â€” See beyond the fog
Winter Hacks 2026 cooperative smartphone road-awareness prototype.

Participating phones share location and movement through an AWS-hosted backend. Nearby participants appear on a driver-centred radar. The backend implements expiring sessions, validated WebSocket telemetry and Redis-backed nearby discovery. The Android-first Expo app implements session setup, foreground GPS and a connected live radar. A configurable hazard engine and isolated seven-scenario simulator are implemented. AWS deployment is pending.

## Layout
- `apps/mobile/`: planned Android-first Expo/TypeScript application.
- `apps/simulator/`: planned isolated synthetic traffic console.
- `backend/`: modular FastAPI, Redis GEO and WebSocket service.
- `infrastructure/`: deployment configuration.
- `docs/`: architecture, contracts, safety and verification records.

## Scope
Core: sessions, validated telemetry, nearby discovery at 500 m / 1 km, then radar, prototype hazard estimation and reproducible simulations. EC2 and CloudWatch are the deployment targets, not deployed achievements.

## Safety
FogRadar is an experimental cooperative road-awareness prototype. It displays information from participating devices only and does not detect every vehicle or obstacle. It is not a certified collision-avoidance system or a substitute for safe driving practices.

See [architecture](docs/ARCHITECTURE.md), [protocol](docs/API_PROTOCOL.md), [test results](docs/TEST_RESULTS.md) and [AI disclosure](AI_USAGE.md).

## Run the backend
See [backend setup and verification](backend/README.md). With Docker Desktop running: `docker compose up --build -d`. API docs: http://localhost:8000/docs .

## Android application
See [mobile setup](apps/mobile/README.md) for development builds, device networking and verification. Native device testing is pending.

## Safe hazard simulation
See [simulator CLI and local console](apps/simulator/README.md) and [hazard rules](docs/HAZARD_ENGINE.md). All scenario traffic is synthetic and isolated from live sessions.

## EC2 deployment
[Deployment configuration and verification](infrastructure/aws/README.md) are prepared and locally TLS-tested. Public AWS deployment is blocked until an authenticated AWS account/profile and a controlled DNS hostname are supplied.
