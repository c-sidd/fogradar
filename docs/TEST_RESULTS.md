# Verification record
No functionality or performance measurements yet. Targets are not achievements.

Stage 2: 2 session API tests passed on Python 3.14.6 using fakeredis (Lua enabled), December 17, 2026. Covers health/readiness, authenticated deletion, validation, simulation gate and creation rate limit. Real Redis and Python 3.12 have not yet been tested.

Stage 3: 17 tests passed locally on Python 3.14.6 against fakeredis, including GEOSEARCH and Lua cleanup. Tests exercise two-way discovery, per-observer radii, simulation isolation, replay and plausibility checks, stale/poor GPS, authentication, duplicate ownership, token hashing/TTL, absolute expiry, binary/oversized frames, rate limits, handshake/idle timeouts, REST session revocation and Redis API failures. Ruff checks/formatting applied. One upstream Starlette warning advises migrating TestClient from httpx to httpx2; tests pass with current httpx.

No measured network latency, load benchmarks, physical-device tests or AWS deployment. Real Redis and Python 3.12 verification are still pending at this stage.

## Container and real Redis verification
December 17, 2026:
- `docker compose config --quiet`: passed.
- `docker compose up --build -d`: built and started Python 3.12.16 Linux backend and Redis 7.4 containers.
- `FOGRADAR_TEST_REDIS_URL=redis://127.0.0.1:6379/0 pytest backend/tests -q`: 17 passed (1.95 s). Discovery/WebSocket tests used real Redis; session API unit tests used fakeredis.
- `python scripts/smoke_discovery.py`: passed against the actual Docker HTTP/WebSocket endpoint; two isolated simulation clients discovered each other at approximately 111 m.
- Simulation was disabled again after the smoke test. Local API and Redis bind only to loopback.
- `pip check`, Ruff lint and Ruff formatting checks: passed.

Initial unprivileged network attempts timed out due to sandbox access; rerunning with authorized loopback access passed. Docker was initially stopped and was started for these checks. These durations are test execution times, not application latency benchmarks.

Target runtime verification: disposable Docker Python 3.12.16 Linux container, test dependencies installed under the checked-in constraints, connected to real Redis: **17 passed, 1 upstream deprecation warning in 1.93 s**. Production backend and Redis containers both reported healthy; `/ready` returned ready and public config confirmed simulation_enabled=false. GitHub Actions configuration has been added but has not run remotely.

Mobile stage 1: official Expo SDK 58 TypeScript scaffold, Android config and setup UI. TypeScript check passed locally. Native device verification is pending.

Mobile stage 2: 10 TypeScript protocol/lifecycle tests pass. The exact mobile SessionController + REST + WebSocket implementation passed an isolated two-client backend smoke test (~111 m) against Docker FastAPI/Redis. GPS providers were synthetic; no Android hardware results are claimed.

## Mobile radar verification — December 17, 2026
- TypeScript check: passed after resolving Node type declarations and the REST timeout-call signature.
- ESLint: passed locally for app, services and tests.
- 11 Node/TypeScript tests passed, covering telemetry conversion, unknown speed/heading, URL security, incoming schema validation, north-up projection, throttling, stale snapshots, disconnect/restart, permission denial, late session creation cleanup, late GPS watcher cleanup, cross-environment rejection, and REST create/revoke headers.
- Actual mobile SessionController/SessionApi/openSocket smoke test against Docker FastAPI/Redis: passed, two synthetic GPS participants discovered each other at approximately 111 m. Repeated successfully after final REST timeout changes. Simulation disabled afterward.
- Expo SDK dependency version check: passed.
- Android JavaScript/Hermes export: passed (1362 modules before final system UI dependency). Native prebuild generated successfully; main manifest requests foreground location, does not request background location/foreground location service, and disables cleartext by default.
- CI configuration added for installation, types, lint, tests, SDK alignment and Android export; not run remotely.

Not verified: APK compilation/install, UI on an emulator or phone, Android GPS/permission dialogs, measured one-second device cadence, hardware background/Back behavior, two real phones, battery use, voice or hazard detection. Synthetic GPS tests are not physical-device results. Expo default assets remain placeholders, attributed to its MIT scaffold.

Final SDK-aligned Android export repeated successfully after system UI/REST timeout changes: 1362 modules, Hermes bundle exported to ignored local dist. Final native prebuild completed without the prior system UI warning.

Dependency audit: npm reports six moderate findings (no high/critical) in Expo/fingerprint/minimatch and SVG CSS parsing dependency chains. Suggested automatic fixes require incompatible downgrades (Expo 52 / SVG 10); those were not applied to the SDK 58 app. The app renders fixed local SVG primitives, not user-supplied SVG/XML. Findings remain open for an upstream-compatible dependency update.

Hazard stage 1: 28 backend tests passed locally (17 existing plus 11 engine cases/parameterizations). Tests cover confirmation, braking noise and expiry, TTC/CPA, crossing, equal/receding/opposed/parallel trajectories, missing headings, stale/inaccurate/future/misaligned observations, sample gaps, configuration and immutability. Ruff checks and formatting passed. These are synthetic algorithm tests, not automotive validation.

Hazard stage 2: 31 backend tests passed (engine plus history/snapshot integration, actual WebSocket hazard notification and cooldown). Mobile TypeScript/lint checks passed and 12 mobile tests passed with the new typed hazard snapshot case. Hardware UI testing remains pending.

## Hazard simulator final verification — December 17, 2026
- 43 Python tests passed locally with fakeredis; 41 passed in the earlier real-Redis host run before two additional console/isolation tests were added.
- Final suite on Python 3.12 Linux with real Redis in a disposable Docker container: **43 passed, 1 upstream Starlette/httpx deprecation warning, 2.91 s**.
- Seven real-time CLI scenarios passed through the rebuilt Docker backend and Redis. See [measured synthetic results](SIMULATION_RESULTS.md). Expected stationary, braking and collision conditions were seen; normal/opposite/poor-GPS/stale cases produced no warnings. Reports contain no credentials.
- Stationary confirmation also checks <=10 m net position drift across the confirmed run; the added synthetic drift case passes.
- Console API tests cover schema validation, loopback Host, cross-origin rejection, one-run admission, cancellation and cleanup. Disabled backend simulation is tested to make no session-creation request.
- Mobile: 12 TypeScript tests passed; typecheck and lint passed. Android Hermes export passed (1363 modules) with the new hazard notices/markers. Phone UI, voice, hardware GPS and certified safety behavior remain untested/unimplemented as previously documented.
- Ruff and formatting passed. GitHub CI updated to include simulator checks but has not executed remotely.

These are functional synthetic checks, not road trials, performance targets, general false-positive measurements or claims of safety certification. No AWS deployment is claimed. Simulator scenarios use one shared simulation namespace; do not run multiple copies of the same scenario concurrently.

Final cleanup: simulation GEO index count was 0, and backend config confirmed simulation_enabled=false. The mobile runtime schema accepted all seven captured server snapshots. Console JavaScript passed `node --check`. Docker Compose supports the optional root `.env` for hazard settings; configuration validation passed.

Deployment stage 1: 45 backend tests passed locally, including aggregate CloudWatch EMF structure/reset/privacy and browser WebSocket Origin admission. Targeted monitoring tests passed again after naming rejected-message counts accurately. CloudWatch delivery and public HTTPS/WSS have not yet been tested; AWS access and a DNS hostname are not configured.

## EC2 deployment preparation and TLS verification — December 17, 2026
**Not deployed to AWS.** boto3 reported no configured profiles/credentials. `deploy.py status` stopped with `Unable to locate credentials`. No AWS account or controlled DNS hostname was supplied; no EC2, IAM, S3, Route53 or CloudWatch resources were provisioned. AWS Core was offered as an alternative connection path, but no connection was confirmed.

Verified locally:
- 49 Python tests passed: 46 backend tests and 3 deployment guard/subnet tests. WebSocket origin tests cover cross-site rejection, explicit allowlisting and Android same-origin admission.
- CloudFormation passed cfn-lint 1.63.0. Both Compose files validated. Caddy 2.11 configuration validated. Final host scripts passed Bash syntax checks. These checks do not prove successful EC2 bootstrap.
- Isolated Docker stack with production Caddyfile: exact mobile controller/REST/WebSocket code discovered two synthetic participants over `https://localhost:8443` / WSS, with certificate verification enabled and only the generated local CA added to that test process.
- Additional certificate-checked Python smoke test sent the Origin header used by Android and discovered the same two participants. Synthetic sessions were cleaned up. No public/phone certificate trust is inferred from the local CA test.
- Aggregate EMF file contained accepted telemetry and positive readiness, with no coordinate/token/session fields. Delivery to CloudWatch, host agent collection and alarm/dashboard behavior on AWS remain unverified.
- Mobile TypeScript and lint checks passed; 12 mobile tests passed. No emulator/phone, public EC2 endpoint, public ACME certificate, AWS metric ingestion or real mobile-device connection was tested.

The production helper can verify recent CloudWatch readiness/accepted telemetry and application logs after an authenticated release. Deployment docs provide provision, DNS, release, certificate-checked HTTPS/WSS/mobile tests, monitoring checks and teardown commands. Existing performance and certified-safety limitations remain.

## Actual AWS deployment (supersedes earlier access blocker)
December 17, 2026: deployed Ubuntu 24.04 t3.micro in ap-south-1 via the configured fogradar profile. Public trusted HTTPS/WSS, exact mobile networking code and all seven synthetic scenarios passed. Basic EC2 CloudWatch datapoints and security/cleanup permissions verified; Docker logs/stats used as agreed. 50 local Python tests passed. See [AWS verification](AWS_DEPLOYMENT_VERIFICATION.md) for exact evidence, limitations and results. No real GPS, physical-phone, road or load-validation results claimed.

Android APK stage 1: AWS HTTPS default configuration and local release-signing plugin prepared. Mobile TypeScript, lint and 12 tests passed. No physical devices attached via ADB; APK assembly follows in the next stage.

Android APK stage 2: repeat typecheck/lint and all 12 mobile tests passed. The exact mobile API/controller/WebSocket smoke test again discovered two isolated synthetic participants through trusted AWS HTTPS/WSS. PowerShell build/verification scripts passed syntax checks. Native assembly initially failed on Windows Ninja long paths; the local build now selects Expo's documented CMake 3.31.6 override (Windows long paths are already enabled). Package checks and the two-phone procedure are prepared; no APK or phone runtime result is claimed at this stage.

Android APK stage 3: official CMake 3.31.6/Ninja 1.12.1 installed with Google's SDK checksum verified. Worklets/screens C++ library builds progressed through ARM64, ARMv7 and x86_64; Java compilation then stopped because the IDE runtime lacked `jlink`. A complete portable Amazon Corretto 21.0.13 JDK was downloaded from the official source with SHA-256 verified. Build preflight now requires `java`, `javac`, `jlink`, `keytool`, CMake and enabled Windows long paths. Reassembly follows; no finished APK is claimed at this stage. A temporary local emulator was created from the existing API 36.1 image, then stopped to free build memory; no successful runtime test is claimed yet.

Android APK stage 4 (December 18, 2026 IST): full-JDK SVG Java compilation passed. Native tooling later spawned 36 compiler processes and left roughly 622 MiB free, causing severe memory pressure. Only the identified FogRadar Gradle process tree was stopped. The config plugin now adds local-only CMake pools (compile depth 2, link depth 1). Lint passed, Gradle accepted the generated configuration, and actual generated Ninja rules showed those pool depths. Three compiler processes and roughly 1.6 GiB free were observed during the retry. This is a build-resource observation, not a performance benchmark. Assembly remains in progress at this stage.

Android APK stage 5: user described both phones as current-generation ("latest"). The local build now defaults to ARM64, with validated optional ARMv7/x86_64 architecture parameters. `-ReuseNative` uses the SDK 58 CLI's documented `--no-clean` option for retries with unchanged plugins/configuration. PowerShell syntax passed; Gradle selected only ARM64 native configuration and reused completed worklets output. The APK remains pending at this stage; no phone model or exact Android version was supplied, so compatibility must still be confirmed when installing.

Native build follow-up: React's root plugin immediately evaluates `:app`; the compiler hooks must be registered before that plugin. The config plugin now moves its own block ahead of React's root plugin, including on a no-clean retry, and fails clearly for an unsupported template. Lint passed. Gradle reused library outputs, and the actual app configuration `1f2b665x` generated Ninja compile/link pools at depths 2/1. This verifies the app's limits as well as the earlier library limits.

Android release permission stage: the ARM64 release assembled successfully (21m15s for the final full assembly after earlier setup/retries). Its single FogRadar RSA signing certificate and APK v2 signature verified; the APK's 16 KiB ZIP-alignment check passed. Build Tools 37 labels the certificate `V2 Signer`, so the verifier now accepts that actual output format and still requires exactly one signer. The initial package correctly failed the newly added unused-permission guard. Expo's supported `blockedPermissions` configuration now removes legacy storage, overlay, vibration and background-location/service permissions; the regenerated manifest contains the corresponding removal entries. Final typecheck/lint and all 12 mobile tests passed. A cached rebuild and final package inspection follow; this paragraph does not claim final phone testing.

## Final standalone APK verification — December 18, 2026

**Built and verified:** `artifacts/android/FogRadar-0.1.1.apk`, 31,699,219 bytes, ARM64, version 0.1.1/code 2. SHA-256 `ea2554deb06687194984b86d7fe38cfb0a677e71ec7c5bd066bde9c1a586f6d3`. Final assembly succeeded in 5m21s using the native cache. The actual APK passed signing (one FogRadar RSA-2048/v2 signer), 16 KiB ZIP alignment, package identity, non-debuggable flag, disabled cleartext, excluded background/storage/overlay/vibration permissions, embedded standalone bundle and AWS origin checks. Actual backup flag was also confirmed false with aapt2. Minimum API 24, target 36, compile API 37.

Typecheck/lint and 12 mobile tests passed. A final trusted AWS HTTPS/WSS run using the exact mobile API/controller/socket discovered two synthetic participants approximately 111 m apart and cleaned up its sessions. These were simulation sessions, not physical GPS observations. No AWS resources or credentials were added by the APK build.

The temporary emulator boot attempt did not yield a usable device; the final ADB inventory was empty. No successful APK installation/launch, Android permission dialog, real GPS, two-phone or road test is claimed. Remaining hardware checks and troubleshooting are in [the two-phone guide](TWO_PHONE_TEST.md); exact artifact/certificate metadata is in [the APK record](ANDROID_APK.md). Temporary FogRadar emulator process cleanup was checked. Private signing material and generated APKs/caches remain outside Git.

## GitHub publication — December 20, 2026

The project history was pushed to `c-sidd/fogradar` on `main`, preserving the staged commits. A full-history credential-pattern scan passed and found no historical private deployment/signing file paths. The hackathon README's relative documentation links were checked. GitHub release `v0.1.1` contains the APK and checksum as release assets; signing material remains local and ignored. An unauthenticated download of the public APK returned 31,699,219 bytes and SHA-256 `ea2554deb06687194984b86d7fe38cfb0a677e71ec7c5bd066bde9c1a586f6d3`, matching the verified local artifact. The published README contained that download link. AWS readiness returned HTTPS 200 with `{"status":"ready"}`. No physical-device or new application-test results are implied by publication.

## Android permission startup fix

A phone user reported startup ending with the foreground warning. The previous implementation applied that check while requesting location permission. Android can temporarily report the app as backgrounded during a system activity. The new flow finishes first-time permission setup in isolation and requires a foreground Start session tap before creating a server session. The GPS watcher skips Android's optional accuracy settings prompt, and the radar shows separate GPS-fix and server-update times.

Typecheck, lint and all 13 mobile tests passed. The added regression test simulates the permission activity pausing the app, checks that permission grant alone creates no server session, and checks that leaving the app after a foreground start still closes the socket and GPS watcher and revokes the session. AWS readiness returned HTTPS 200, and the updated mobile controller discovered two isolated synthetic peers over HTTPS/WSS. The Android permission UI and physical GPS retest remain pending.

The ARM64 update v0.1.2 (versionCode 3) assembled successfully, passed package verification, and matched the v0.1.1 signing certificate. The public GitHub APK download matched the verified local file size and SHA-256. No device was connected over ADB for an install or GPS retest. See the [APK record](ANDROID_APK.md) and [one-phone GPS check](TWO_PHONE_TEST.md#gps-check-with-one-phone).

## Android street map

Added an Android street basemap behind the live radar using MapLibre and OpenFreeMap. The centered phone marker follows GPS, the dashed outline uses the selected radius, and nearby pins use the snapshot's distance and bearing. The classic radar is available from the screen and covers missing GPS, map errors and simulation. The map requests tiles for the visible area. No backend protocol change is needed.

Typecheck, lint and 14 mobile tests passed, including map projection direction, distance scaling, wraparound, snapshot anchoring and suppression of pins when awareness is unavailable. The map provider returned its style, road layers, attribution and sample road tile for public example coordinates. The mobile networking smoke test passed against AWS with synthetic participants. On-device map rendering and GPS-follow behavior remain pending.

The v0.1.3 ARM64 build assembled in 7m49s. Package verification passed and confirmed the same signing certificate as v0.1.2, versionCode 4, minimum API 24, the ARM64 MapLibre library and the bundled OpenFreeMap style, peer pins and zoom controls. The public release download matched the local APK's 43,732,306 bytes and SHA-256. See the [APK record](ANDROID_APK.md) and [street map test](TWO_PHONE_TEST.md#street-map-check-v013).

## Full-screen Android map and GPS pauses

The user reported that the v0.1.3 map alternated with the circular radar on a phone. Previously, expiring the live fix also unmounted the map. The controller now keeps a session-only viewport center through GPS gaps and clears it when the session ends. The full-screen Android map marks the local position as last known, suppresses peer positions when the observer GPS is unavailable, and resumes following fresh fixes. A peer dot carries a speed label only while its telemetry is fresh and reliable. The map layer handles tile loading separately from GPS. The detailed participant cards are available in Radar only.

Typecheck, lint and 15 mobile tests passed. Coverage includes retaining the map center after fix expiry, rejecting an old fix for the viewport, resuming with a fresh fix, clearing the center on stop, and suppressing speed labels for stale or uncertain peers. The AWS synthetic discovery smoke test passed. Physical phone rendering and a GPS gap retest for this release remain pending.

The same v0.1.4 update also simplifies setup and uses the built-in HTTPS backend. Android requests precise foreground location, and street mode holds the last reliable map position when reported accuracy exceeds 25 m. Each displayed vehicle dot has a current speed in km/h. The final implementation omits stale or uncertain peer dots in street mode and retains diagnostic details in Radar only. The test verifies multiple peer labels and matches the observer sequence even when newer fixes have been sent.

All 50 backend and deployment tests passed. Backend commit `af118a1` was deployed to the existing EC2 instance. HTTPS readiness, live session creation and termination without GPS, and isolated WSS discovery all passed. Two synthetic participants reported 0 and 36 km/h, and each snapshot matched the client's sent GPS fix. The temporary operator /32 SSH rule was removed after deployment. The APK passed signing and package checks and contained the full-screen map and GPS handling. Inspection confirmed that the release bundle excludes the backend address field and simulation switch. The updated screen still needs a phone retest.

The public v0.1.4 release download matched the signed local APK in size and SHA-256. See the [APK record](ANDROID_APK.md) and [full-screen map test](TWO_PHONE_TEST.md#full-screen-street-map-check).

## GPS quality and update handling — v0.1.5

The user reported “Low GPS accuracy” or waiting for GPS. The street map used a 25 m gate while backend discovery accepts reported uncertainty up to 50 m. The mobile gate now matches the backend default. This change does not improve measured GPS precision. Hazard assessment still requires its stricter 15 m gate. A fresh first fix up to 1 km uncertainty can initialize a grey, approximate map preview; it cannot enable participant pins. Poor later fixes retain the map center and show uncertainty and outdoor acquisition guidance.

The controller now rejects duplicate, out-of-order and expired fixes before updating presentation or sending telemetry, including after the current fix expires. It suppresses unchanged state notifications. No latency, battery or throughput improvement is claimed without measurement.

Typecheck, lint and all 16 mobile tests passed. The added regression checks the 30/50 m discovery boundary, invalid uncertainties, approximate first-fix preview, recovery to a better fix, duplicate notification suppression and out-of-order rejection after expiry. Hardware GPS acquisition, rendering and two-phone checks for this update require a phone retest.

The AWS HTTPS/WSS check passed using the updated mobile controller and isolated synthetic telemetry, discovering both peers and their 0/36 km/h speeds with observer sequence matching. All 50 backend/deployment tests passed; pytest reported the existing Starlette/httpx deprecation warning. No backend configuration or AWS resources were changed.

The signed v0.1.5/code 6 ARM64 APK assembled successfully in 15m43s and passed package/signature, foreground-only permissions, disabled cleartext, ZIP alignment, AWS origin and updated bundle checks. The certificate matches previous releases. GitHub release publication succeeded, and an unauthenticated public download matched all 43,735,570 bytes and SHA-256 `d43a72072f929dd6b9f40d4b70a864075dbc8a5d09fb1a26009739de2b11320e`. The public repository was accessible, trusted HTTPS readiness passed, and the deployed configuration confirmed a 50 m discovery accuracy limit with live sessions enabled. See the [APK record](ANDROID_APK.md). These checks do not establish physical GPS accuracy.

Official event/rules pages were reviewed on December 20. The repository includes a readiness checklist, draft write-up and timed recording script. Team eligibility/check-in, the actual YouTube video and official form submission remain unconfirmed. No submission or eligibility verification was performed by this review.

## Final two-phone demo and repository handoff

The owner supplied two Android screen recordings and a human voice recording. Visual inspection of the source clips showed a stationary phone with 0 km/h own speed, and a moving phone with 4 km/h own GPS speed displaying the stationary participant at 0 km/h. Both phone recordings were played at 2× in the completed 2:27 video. This is a recorded two-device discovery/speed-label observation. No location coordinates, trip trace, measured latency, battery figure, lane accuracy or real-road hazard outcome is claimed.

The narrated 1080p video passed a full FFmpeg decode of video and AAC audio. A public copy blurred both phones' street-map regions during the live-footage interval while retaining the speed bars and explanatory labels. The public GitHub release download was checked unauthenticated at 5,947,803 bytes with SHA-256 `5bb8903d4c80acd734f988cf1392bd5a2a62f9a1322e1498b8c3cef3e08fd907`. The local unblurred master and source phone recordings remain outside Git. The public AWS `/ready` check returned HTTPS 200 with `{"status":"ready"}` during this handoff.

These records do not establish YouTube upload, official form submission or team eligibility.
