# FogRadar

**See beyond the fog.** An Android and AWS prototype for cooperative awareness between participating vehicles, built for Winter Hacks 2026.

[Download the signed Android APK](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-0.1.5.apk) · [Watch the 2:27 narrated demo](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-Public-Demo-2m27.mp4) · [Try the AWS readiness endpoint](https://13.232.160.232/ready)

![Two participating phones with private map details hidden](docs/media/two-phones-redacted.jpg)

The demo's opening crash and changed outcome are illustrated. Its two-phone section uses recordings supplied by the project owner, played at 2×. The public video hides the street-map area to protect exact location details. The original unblurred recording is kept local. The AWS segment includes a separate synthetic connectivity check. The video also needs to be uploaded to YouTube for the official submission.

## The problem

A driver following another vehicle in winter fog may not see a slower car until the gap becomes small. A standard phone cannot sense traffic through fog. FogRadar asks whether **phones in participating vehicles** can share enough fresh movement data to give an earlier, approximate cue about one another.

The app shows only active participants. It cannot identify every car, determine lanes or declare a road clear. Reported GPS accuracy and staleness affect whether data can be shown. [Full problem statement and scope](docs/PROBLEM_STATEMENT.md).

## What FogRadar does

1. The user chooses a vehicle type and a discovery radius of 500 m or 1 km, then opens a temporary foreground session.
2. The Android app reads GPS position, speed, heading and accuracy. Fresh telemetry travels to AWS over authenticated WSS.
3. Redis GEO helps find other participating sessions within the selected radius. FastAPI produces periodic nearby snapshots with distance, bearing, speed, freshness and uncertainty.
4. The full-screen north-up map shows approximate participant dots with their reported speeds. The circular radar offers another view. The client matches each snapshot to the GPS fix used by the backend.
5. When GPS quality or update freshness falls, the app marks awareness uncertain and suppresses unreliable pins. Ending the session or leaving the app stops foreground sharing.
6. Separate motion-history rules estimate stationary vehicles, sudden braking and potential collision risk. Seven isolated synthetic scenarios exercise those rules safely.

The video includes a two-phone test. At the inspected frame, one phone was stationary at **0 km/h**. The other reported **4 km/h** and displayed a dot labelled **0 km/h** for the stationary participant. This is evidence of live discovery and speed labels in that recording. The project has no measured crash-prevention, lane-accuracy, highway or battery-performance result. [Two-phone test guide](docs/TWO_PHONE_TEST.md) · [Safety limitations](docs/SAFETY_LIMITATIONS.md).

## Architecture and AWS contribution

```mermaid
flowchart LR
    A[Android phone A] -->|HTTPS session and WSS telemetry| C[Caddy HTTPS/WSS on EC2]
    B[Android phone B] -->|HTTPS session and WSS telemetry| C
    S[Isolated synthetic simulator] -->|HTTPS/WSS| C
    C --> F[FastAPI sessions, nearby discovery, hazards]
    F --> R[(Private Redis GEO and expiring state)]
```

AWS EC2 in `ap-south-1` runs one Ubuntu 24.04 `t3.micro` with Docker Compose. Caddy provides a trusted certificate for the public IP. The FastAPI and Redis ports remain private. Monitoring uses Docker logs and stats plus default EC2 CloudWatch metrics. No load balancer, NAT Gateway or public Redis was provisioned. [Architecture and data flow](docs/ARCHITECTURE.md) · [Deployment and cleanup](infrastructure/aws/README.md) · [Created resources](docs/AWS_RESOURCES.json).

| Layer | Stack |
|---|---|
| Android | Expo SDK 58, React Native, TypeScript, Expo Location, MapLibre and OpenFreeMap |
| API and real-time communication | Python, FastAPI, authenticated WebSockets and typed validation |
| Nearby discovery and storage | Redis GEO, expiring session and motion data |
| Deployment | EC2, Ubuntu, Docker Compose and Caddy |
| Monitoring | Docker logs/stats and basic EC2 CloudWatch metrics |

Typed contracts use SI units. Communication, sessions, storage, geospatial calculations and presentation live in separate modules. Live and simulation sessions use isolated namespaces. [API protocol](docs/API_PROTOCOL.md) · [Hazard rules](docs/HAZARD_ENGINE.md).

## Run and test

Install the [ARM64 APK v0.1.5](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-0.1.5.apk) on two Android phones. Grant precise foreground location, start sessions while safely parked or on foot, and keep both apps open. The phone guide covers discovery, speed labels, GPS uncertainty, disconnect and session end. The temporary EC2 IP can change after an instance restart, so check the readiness link before testing. [APK metadata and checksum](docs/ANDROID_APK.md) · [Phone guide](docs/TWO_PHONE_TEST.md).

For local development with Docker Desktop, run `docker compose up --build -d` from the repository root. The API docs then appear at `http://localhost:8000/docs`. See the [backend](backend/README.md), [mobile](apps/mobile/README.md) and [simulator](apps/simulator/README.md) guides.

Verification recorded for this build includes 50 Python tests, 16 mobile tests, TypeScript checks and lint, seven synthetic hazard scenarios, synthetic AWS HTTPS/WSS discovery using the mobile networking code, and APK signing, manifest and bundle checks. The owner-supplied phone recordings show a working two-device map and speed labels. Broader physical-device and performance testing remains future work. [Actual test record](docs/TEST_RESULTS.md) · [AWS verification](docs/AWS_DEPLOYMENT_VERIFICATION.md) · [Simulation results](docs/SIMULATION_RESULTS.md).

## Hackathon handoff

The [short submission write-up](docs/SUBMISSION_WRITEUP.md) explains the problem, implementation and AWS contribution. The [demo guide](docs/DEMO_SCRIPT.md) labels illustration, real phone footage and synthetic testing. The [rules checklist](docs/HACKATHON_RULES.md) lists the remaining team actions. The official rules require a public repository, a YouTube video under three minutes and a short write-up. The team must confirm eligibility/check-in and submit the form before the deadline. Repository and GitHub release publication do not constitute form submission.

OpenAI Codex assisted with the code, tests, deployment, documentation, video editing and publication. The owner supplied the concept, direction, phone recordings and narration. [AI disclosure](AI_USAGE.md) · [Third-party credits](THIRD_PARTY_NOTICES.md).
