# FogRadar

**See beyond the fog.** A Winter Hacks 2026 cooperative road-awareness prototype.

FogRadar lets participating Android phones share fresh GPS and movement data through an AWS backend. A north-up street map follows your phone and shows nearby participants, the discovery range, and potential hazards estimated from shared telemetry.

## Download the Android demo

**[Download FogRadar APK v0.1.4](https://github.com/c-sidd/fogradar/releases/download/v0.1.4/FogRadar-0.1.4.apk)**

[Release notes and checksum](https://github.com/c-sidd/fogradar/releases/tag/v0.1.4) · [One-phone and two-phone testing guide](docs/TWO_PHONE_TEST.md) · [APK verification record](docs/ANDROID_APK.md)

- Signed standalone **ARM64** APK. Minimum Android API 24.
- No Expo Go, Metro server or shared Wi-Fi network required. Both phones need internet.
- Connects automatically to the hosted FogRadar service. [Check readiness](https://13.232.160.232/ready) before testing.
- Foreground precise location only. Leaving the app ends the session.

The backend is a temporary hackathon deployment. Its public IP can change after EC2 stop/start, and the service may be taken down after the event. Package checks passed; physical-phone installation, GPS and two-phone behavior still need validation.

## Why we built it

Low visibility makes it harder to understand what is happening ahead. FogRadar explores whether nearby participating phones can provide an additional view of shared movement, with explicit uncertainty when telemetry becomes old or GPS accuracy is poor.

This is a cooperative prototype: it cannot see vehicles that are not participating, identify lanes, detect every obstacle or certify that a road is clear.

## What works in the MVP

- **Session setup:** vehicle type, 500 m / 1 km discovery range and temporary session credentials.
- **Foreground GPS:** position, speed, heading and accuracy, with fresh-fix validation and bounded upload cadence.
- **Live radar:** authenticated WebSocket updates and Redis GEO nearby discovery. The full-screen street view centers on your GPS position and shows speed next to each fresh participant dot.
- **Potential hazard estimates:** stationary vehicles, sudden braking and collision risk from motion history.
- **Uncertainty handling:** stale/poor GPS indicators and expiring participant data.
- **Safe simulation:** seven reproducible synthetic scenarios, isolated from live sessions.
- **Minimal AWS deployment:** one Ubuntu EC2 instance, Docker Compose, trusted HTTPS/WSS, private Redis, Docker logs/stats and default EC2 CloudWatch metrics.

Voice alerts, background tracking, lane positioning and automotive safety validation are outside the current MVP.

## Try it with two phones

1. Install the same APK on both current-generation ARM64 Android phones.
2. Open backend readiness in each phone's browser and confirm there is no certificate warning.
3. In FogRadar, choose **Car** on A and **Truck** on B, then select **500 m** on both.
4. Start both sessions. If prompted, grant precise location while using the app, then tap **Start session** again.
5. Keep both apps visible outdoors, safely 20–50 m apart. Wait for valid GPS/speed and check that each phone discovers the other.
6. End B's session or disconnect its network, then check removal/staleness on A. Restore connectivity and start a fresh session on B.

Test while parked or on foot. Use the simulator for deterministic hazard scenarios. See the [step-by-step guide](docs/TWO_PHONE_TEST.md) for expected results and troubleshooting.

## Architecture

```mermaid
flowchart LR
    A[Android phone A: Expo / GPS] -->|HTTPS sessions + WSS telemetry| C[Caddy: trusted TLS]
    B[Android phone B: Expo / GPS] -->|HTTPS sessions + WSS telemetry| C
    C --> F[FastAPI: sessions, discovery, hazard engine]
    F --> R[(Redis: expiring sessions and GEO)]
    S[Synthetic simulator: isolated namespace] -->|HTTPS / WSS| C
```

| Area | Stack |
|---|---|
| Android | Expo SDK 58, React Native, TypeScript, Expo Location, MapLibre with OpenFreeMap, SVG radar |
| Backend | Python, FastAPI, WebSockets, Redis GEO |
| Hazard engine | Configurable motion-history heuristics; SI units |
| Hosting | AWS EC2, Ubuntu 24.04, Docker Compose, Caddy |
| Monitoring | Docker logs/stats and basic EC2 CloudWatch metrics |

## Run locally

With Docker Desktop running, from the repository root:

```sh
docker compose up --build -d
```

The API documentation is available at http://localhost:8000/docs. Local service ports bind to loopback; a laptop LAN address alone does not expose the backend to phones.

- [Backend setup](backend/README.md)
- [Mobile development and builds](apps/mobile/README.md)
- [Simulator CLI and console](apps/simulator/README.md) — enable backend simulation as documented before running scenarios
- [AWS deployment, monitoring and cleanup](infrastructure/aws/README.md)

## Verification and current limits

- **50 Python tests** passed at the deployed-backend stage.
- **16 mobile tests**, TypeScript checks and lint passed for the GPS update.
- All **seven synthetic scenarios** passed through the AWS deployment.
- The exact mobile session/API/WebSocket code discovered two synthetic participants over trusted AWS HTTPS/WSS.
- The APK passed signature, ZIP-alignment, manifest/permission, embedded-bundle and backend-origin checks.

These are functional and synthetic results. The owner reports seeing the map on a phone. The latest APK's controlled outdoor GPS and two-phone checks, road trials and load targets remain unverified; the emulator did not reach a usable state.

See [test results](docs/TEST_RESULTS.md), [AWS verification](docs/AWS_DEPLOYMENT_VERIFICATION.md), [simulation results](docs/SIMULATION_RESULTS.md) and [hazard rules](docs/HAZARD_ENGINE.md).

## Hackathon submission

[Official-rule readiness review](docs/HACKATHON_RULES.md) · [Write-up draft](docs/SUBMISSION_WRITEUP.md) · [2:45 demo recording script](docs/DEMO_SCRIPT.md)

The team still needs to record/upload the YouTube demo, confirm eligibility/check-in and submit the official form before the deadline. A prepared repository is not a submitted entry.

## Repository map

```text
apps/mobile/       Android app: screens, session store, GPS and networking services
apps/simulator/    Synthetic scenarios and local console
backend/          FastAPI, Redis storage, discovery and hazard engine
infrastructure/   AWS deployment and cleanup tooling
scripts/          Android build and package-verification helpers
docs/             Architecture, protocol, verification and testing guides
```

[Architecture](docs/ARCHITECTURE.md) · [API protocol](docs/API_PROTOCOL.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Safety and AI disclosure

FogRadar displays participating devices only. An empty radar does not mean an empty road. Stale or inaccurate GPS is uncertain. This experimental prototype is not a certified collision-avoidance system or a substitute for safe driving.

OpenAI Codex assisted with implementation, tests, deployment and documentation. The user supplied the project specification. See [AI_USAGE.md](AI_USAGE.md) for disclosure and the verification records for what was actually tested.
