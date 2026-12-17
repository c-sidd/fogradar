# FogRadar — See beyond the fog
Winter Hacks 2026 cooperative smartphone road-awareness prototype.

Participating phones share location and movement through an AWS-hosted backend. Nearby participants appear on a driver-centred radar. This repository starts with the backend; the mobile app, simulator and AWS deployment are pending.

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
