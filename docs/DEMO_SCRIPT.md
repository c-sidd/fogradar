# FogRadar recording script — target 2 minutes 45 seconds

Record actual screens. Hide personal coordinates, credentials, tokens, account identifiers and private terminal files.

| Time | Show | Suggested narration |
|---|---|---|
| 0:00–0:20 | Title and setup | “Winter fog makes nearby traffic hard to understand. FogRadar explores cooperative awareness using participating phones.” |
| 0:20–0:55 | Two foreground phones outdoors safely; live map and speed labels | “Each session shares GPS position, speed and uncertainty through our backend. These dots represent participating devices only.” Record after successful acquisition. Label any synthetic replacement explicitly. |
| 0:55–1:15 | End B's session; A removes peer | “Ending a session stops sharing. Missing updates become uncertain and expire. Backgrounding also ends sharing.” |
| 1:15–1:45 | Stationary, braking and collision simulator scenarios | Keep “SYNTHETIC SIMULATION” visible. “These isolated scenarios test configurable motion heuristics without dangerous driving.” |
| 1:45–2:10 | Actual EC2 console instance, readiness and architecture | “One Ubuntu EC2 instance runs Docker Compose. Caddy provides trusted HTTPS/WSS, FastAPI handles sessions, and private Redis stores expiring discovery data.” Hide account details. |
| 2:10–2:30 | Tests and uncertainty warning | “Automated checks include synthetic cloud discovery. GPS depends on the phone and surroundings. This is approximate awareness without lane or certified collision-prevention claims.” |
| 2:30–2:45 | Repository, APK and AI disclosure | “The repository includes the signed APK, modular source, evidence and cleanup instructions. OpenAI Codex assisted with development.” |

First run the [two-phone checks](TWO_PHONE_TEST.md). Narrate only observed results. Upload to YouTube as public or unlisted, keep strictly under three minutes, check signed-out playback and include the link in the official submission. This script is not a recorded or submitted demo.
