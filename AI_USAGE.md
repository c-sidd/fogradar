# AI usage

Codex assisted with the final narrated demo edit, public location redaction, repository narrative, architecture and submission documentation. The owner provided the two phone recordings and human narration. The public demo labels the fog crash and changed outcome as illustrations and the AWS connectivity result as synthetic.
Codex assisted with the v0.1.5 GPS quality alignment, approximate initial map preview, duplicate/out-of-order fix rejection, redundant state notification suppression, and official hackathon readiness review. Reported uncertainty thresholds do not improve the phone's GPS hardware. Tests, package verification and physical retest status are documented separately.

OpenAI Codex assisted with initial repository structure, documentation, backend implementation and tests on December 17, 2026. User supplied the project specification. Actual verification and limitations are recorded in docs/TEST_RESULTS.md. AI assistance must be disclosed in the final submission.

Implemented in staged commits: monorepo/docs; FastAPI and Redis sessions; authenticated WebSocket telemetry/discovery; Docker/CI and verification tooling. Tests were actually executed with emulated Redis, real Redis, and the Python 3.12 Linux target. No physical-device, highway, AWS or performance benchmark results are claimed.

Codex assisted with the Android-first Expo app: setup UI, modular GPS/REST/WebSocket services, session lifecycle, radar rendering, tests and documentation. The official Expo SDK 58 template and default assets are attributed in THIRD_PARTY_NOTICES.md. Synthetic GPS integration checks must not be represented as phone tests.

Codex assisted with configurable hazard heuristics, bounded motion history, WebSocket notification cooldown, mobile hazard rendering, isolated simulation CLI/console, synthetic scenarios and tests. No real-road, physical-device or certified-safety performance claims were made.

Codex assisted with EC2/SSM CloudFormation, Caddy HTTPS/WSS configuration, aggregate CloudWatch monitoring, deployment tooling and TLS/mobile network checks. Local TLS verification must not be represented as an actual AWS deployment or phone test; AWS credentials/domain were unavailable during this stage.

Codex deployed the committed backend on the user-authorized local AWS profile (no keys requested or copied): Ubuntu 24.04 t3.micro, restricted SSH, public IP TLS, synthetic HTTPS/WSS and mobile-code validation, resource inventory and cleanup guidance. IAM/SSM were unavailable; per user instruction only Docker logs/stats and basic EC2 CloudWatch monitoring were used. No unnecessary paid network/IAM/monitoring services were created.

Codex assisted with standalone Android release configuration, private local signing, reproducible build/package-verification scripts and the two-phone controlled test guide. Actual APK and hardware verification status is recorded in docs/TEST_RESULTS.md; synthetic networking checks are not phone GPS tests.

Codex assembled and inspected the final ARM64 APK on December 18, 2026: signing, manifest/permissions, ZIP alignment, standalone bundle and embedded AWS endpoint checks passed. Typecheck/lint, 12 mobile tests and the synthetic mobile-code AWS connection check passed. The emulator did not yield a usable device; no successful installation, launch or physical two-phone/GPS test is claimed. Only public checksums/certificate fingerprints are documented; private signing material stays ignored.

Codex prepared the initial public hackathon README and GitHub publishing/release handoff on December 20, 2026. The README links the signed APK and explicitly distinguishes synthetic/package verification from pending phone tests.

Codex assisted with the Android permission startup fix, a regression test for foreground transitions, and the one-phone GPS instructions. The test suite and synthetic AWS checks are documented in `docs/TEST_RESULTS.md`.

Codex assisted with the Android street map, approximate peer marker projection, and map and radar testing guidance. Map tiles and attribution are credited in `THIRD_PARTY_NOTICES.md`. Evidence and physical-device test status are recorded in `docs/TEST_RESULTS.md`.

Codex assisted with the full-screen Android layout, persistent map viewport during GPS gaps, speed labels on peer dots, and the associated test and APK update.

Codex assisted with the simplified release setup, precise location checks, and the compatible observer sequence field. The updated FastAPI service was deployed to the existing EC2 instance and checked using synthetic speeds and a live session without GPS telemetry.
