# Hackathon readiness review

Checked December 20, 2026 against the [official rules](https://www.wemakedevs.org/aws/winter/rules) and [event overview](https://www.wemakedevs.org/aws/winter). Submission closes December 20 at midnight IST. This review does not confirm eligibility or submission acceptance.

| Requirement | Evidence / remaining action |
|---|---|
| Winter theme and meaningful AWS use | Cooperative awareness in fog; EC2 runs FastAPI, Redis and Caddy over HTTPS/WSS. Show AWS in the video. |
| Public repository | [c-sidd/fogradar](https://github.com/c-sidd/fogradar), with APK release downloads. |
| Original work during event | First commit: December 17, 13:46 IST. History preserved; team must confirm originality. |
| AI and external code disclosure | AI_USAGE.md and THIRD_PARTY_NOTICES.md; Codex named in write-up. |
| Short write-up | [Complete short write-up](SUBMISSION_WRITEUP.md); team reviews and submits it. |
| Public/unlisted YouTube demo under three minutes | [Completed 2:27 demo](https://github.com/c-sidd/fogradar/releases/download/v0.1.5/FogRadar-Public-Demo-2m27.mp4) and [guide](DEMO_SCRIPT.md); YouTube upload and signed-out playback check remain. |
| Eligible team, 1–4 members; registration/check-in and student verification | Team confirmation required. Every member must qualify and register. General verification can follow submission; Amazon fast-track has earlier verification conditions. |
| One entry per team before deadline | Team must submit official form; this review has not submitted anything. |

Engineering checks: 16 mobile tests, 50 Python tests, typecheck/lint and synthetic AWS discovery passed. Owner-supplied recordings demonstrate two-device map discovery and speed labels; broader GPS/reliability tests remain pending. Voice/background tracking are outside this MVP; neither is mandated by the cited rules. No additional AWS service is needed for compliance.
