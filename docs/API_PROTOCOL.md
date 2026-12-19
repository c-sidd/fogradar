# Session API
`GET /health` is liveness; `GET /ready` checks Redis (503 when unavailable).
`GET /api/v1/config` returns public thresholds, never credentials.

`POST /api/v1/sessions` accepts vehicle_type (car/motorcycle/truck/bus/other), discovery_radius_m (500/1000), environment (live/simulation). Defaults: car, 500, live. Returns 201 with session_id, secret token, absolute expires_at (Unix seconds), websocket_path. Store the token only in memory. Tokens are random and stored hashed in Redis. Sessions expire after one hour by default. Creation is rate limited per hashed client address. Simulation creation is disabled by default.

`DELETE /api/v1/sessions/{id}` requires `Authorization: Bearer TOKEN`; returns 204, or 401 for unknown/expired credentials. Session ending removes ephemeral telemetry. No registration or permanent vehicle identity.

Redis failure returns 503. Invalid request schemas return 422. Unknown fields are rejected. Public deployments require HTTPS/WSS through a TLS reverse proxy; local HTTP is development only.

## WebSocket contract
Connect `/ws/v1/vehicles`, then within 5 seconds send:
```json
{"type":"session.start","session_id":"32-character session ID","token":"TOKEN"}
```
Server sends `session.ready`. One socket per session; capacity 250 by default. Use one backend worker. Invalid/expired credentials and duplicate connections close with 1008.

Send approximately once per second:
```json
{"type":"telemetry.update","session_id":"32-character session ID","sequence":1,"timestamp":"2026-12-17T10:30:00Z","position":{"latitude":28.6692,"longitude":77.4538,"accuracy_m":5},"motion":{"speed_mps":0,"heading_deg":null}}
```
Replace the example timestamp with the current UTC time. Timestamp requires a timezone. Latitude must fit Redis GEO (±85.05112878). Speed is nonnegative SI units; heading is clockwise degrees from north or null when unavailable. Vehicle type comes from authenticated session metadata, not telemetry. Do not send vehicle_type or discovery_radius_m in telemetry. Nonfinite values, unknown fields, replayed sequence/timestamps, excessive clock skew (>5 s), speed (>70 m/s) and implausible displacement are rejected. Checks flag basic inconsistencies; they cannot eliminate spoofing.

Other client messages:
- `{"type":"config.update","discovery_radius_m":1000}` changes this socket's discovery radius.
- `{"type":"heartbeat.ping"}` yields `heartbeat.pong`; send during GPS pauses to avoid 15-second idle timeout.
- `{"type":"session.end"}` yields `session.ended` and closes normally.

Server sends `vehicles.snapshot` every second, including radius_m, environment, connected_vehicle_count, vehicles, Unix timestamp and awareness_status (`awaiting_location`, `available`, `stale_location`, `poor_gps`). Count means returned nearby participants, not physical traffic or global connections. Relative bearings are null if observer heading is unavailable; bearing_deg remains north-referenced. Snapshot vehicle entries include distance_m, speed_mps, heading_deg, vehicle_type, accuracy_m, age_ms, stale, uncertain and risk_level. Risk is `unassessed`, `unknown`, `caution` or `potential_hazard`. Peer entries now include a `hazards` array of current prototype estimates. No exact coordinates of peers are returned.

Age uses both observation and server receipt timestamps. Peers become stale after 3 s and disappear after 10 s. Poor own GPS (>50 m) or stale own location suppresses discovery and exposes uncertainty. GEO cleanup runs periodically, with atomic removal of expired index entries. Thresholds are configurable via FOGRADAR_ environment variables.

Available snapshots can include `observer_sequence`, the sequence of the recipient's own accepted telemetry used for distance and bearing. Mobile uses it to anchor peer markers to the matching recent fix while the camera follows newer GPS data. Older servers may omit the field. Older clients can ignore it, and the protocol adds no peer coordinates.

Errors use `{"type":"error","code":"..."}` without echoing payloads or credentials. Invalid messages can be corrected; rate limits (5 messages/s) close with 1008. Binary frames close with 1003, oversized text (>4096 UTF-8 bytes) with 1009, Redis outage with 1011. Uvicorn must also enforce a transport-level frame limit.

Sessions are intentionally ended on disconnect. Reconnection must create a new session/token; identity and sequence do not resume. Session expiry is absolute. Config changes are socket-local. Unexpected process termination relies on Redis TTL and subsequent index cleanup. Live/simulation have separate indexes; enable simulation only for controlled demonstrations.

## Hazard extension
Each snapshot peer contains `hazards`: zero or more typed conditions with `kind` (`stationary_vehicle`, `sudden_braking`, `potential_collision`), severity (`caution` / `potential_hazard`), distance_m and nullable closing_speed_mps, estimated_ttc_s, time_to_closest_approach_s, closest_approach_m, deceleration_mps2. Distances used for risk estimates are time-aligned predictions; the marker distance is the geographic distance at the received positions. Unknown or suppressed conditions never imply safety.

The server also emits `hazard.alert` notifications with alert_id, Unix timestamp, environment, vehicle_id and the same hazard fields. A per-socket observer/peer/kind cooldown defaults to 10 s. Notifications are ephemeral; snapshots are authoritative for current display and resolve warnings when conditions disappear or become stale. Reconnect/server restart resets notification cooldown. Mobile renders current snapshot conditions rather than retaining notification events. No voice warnings are implemented.

Only a bounded history (default 8 observations / 8 seconds) is retained in the existing ephemeral vehicle state. No acceleration is trusted from the client. Session deletion removes history; Redis state TTL expires it on inactivity. Simulation/live namespace boundaries apply to warnings as well as discovery. See [thresholds and limitations](HAZARD_ENGINE.md).
