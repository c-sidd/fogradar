# Session API
`GET /health` is liveness; `GET /ready` checks Redis (503 when unavailable).
`GET /api/v1/config` returns public thresholds, never credentials.

`POST /api/v1/sessions` accepts vehicle_type (car/motorcycle/truck/bus/other), discovery_radius_m (500/1000), environment (live/simulation). Defaults: car, 500, live. Returns 201 with session_id, secret token, absolute expires_at (Unix seconds), websocket_path. Store the token only in memory. Tokens are random and stored hashed in Redis. Sessions expire after one hour by default. Creation is rate limited per hashed client address. Simulation creation is disabled by default.

`DELETE /api/v1/sessions/{id}` requires `Authorization: Bearer TOKEN`; returns 204, or 401 for unknown/expired credentials. Session ending removes ephemeral telemetry. No registration or permanent vehicle identity.

Redis failure returns 503. Invalid request schemas return 422. Unknown fields are rejected. Public deployments require HTTPS/WSS through a TLS reverse proxy; local HTTP is development only.
