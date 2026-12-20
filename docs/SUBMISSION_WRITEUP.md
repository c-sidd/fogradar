# FogRadar — see beyond the fog

FogRadar is a Winter Hacks MVP exploring smartphone-based cooperative awareness during winter fog. Participating phones share temporary GPS telemetry so users can see approximate nearby positions and speeds when visibility is limited. It cannot detect vehicles without FogRadar or determine that a road is clear.

The Android-first Expo app offers vehicle and discovery-range setup, foreground GPS tracking and a full-screen street map with speed labels. MapLibre and OpenFreeMap provide streets. Typed session, GPS, networking, geospatial and presentation modules keep the implementation modular. The map displays uncertainty rather than snapping a phone to a road or claiming lane accuracy. Leaving the app ends the session.

AWS EC2 in Mumbai hosts the backend on one Ubuntu instance using Docker Compose. Caddy provides trusted HTTPS/WSS, FastAPI manages temporary authenticated sessions and WebSocket updates, and private Redis GEO supports nearby discovery with expiry. Docker logs/stats and default EC2 CloudWatch metrics provide monitoring. No load balancer, NAT Gateway or public Redis is used. Resources and cleanup are documented.

Configurable motion heuristics estimate stationary vehicles, sudden braking and potential collision risk. An isolated simulator exercises seven synthetic scenarios safely. Hazard estimates require stricter GPS quality than basic discovery and are experimental, not certified collision prevention.

Validation includes 16 mobile tests, TypeScript/lint checks, 50 Python tests, isolated synthetic discovery against AWS, and Android signing/package inspection. The owner has reported seeing the map on a phone; the latest APK still needs controlled outdoor GPS and two-phone retesting. Synthetic results must not be described as road validation. Voice alerts and background tracking are outside this MVP.

Repository and APK: [github.com/c-sidd/fogradar](https://github.com/c-sidd/fogradar). Evidence: [test results](TEST_RESULTS.md). External credits: [notices](../THIRD_PARTY_NOTICES.md).

AI disclosure: OpenAI Codex assisted with implementation, tests, documentation, deployment and APK packaging. The user supplied the specification and directed development. See [AI_USAGE.md](../AI_USAGE.md).

Team handoff: add the actual YouTube demo URL and team details in the submission form, verify eligibility and check-in, and submit before the official deadline. This draft is not proof of submission.
