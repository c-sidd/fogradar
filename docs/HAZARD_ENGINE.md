# Prototype hazard engine
Pure deterministic heuristics in `backend/app/services/risk_engine.py`; typed results in `models/alert.py`. Every threshold is a `FOGRADAR_` setting. No certified safety claims, road identity or lane positioning.

## Defaults
- Freshness: less than 3 seconds at observation and receipt; future tolerance 0.5 s.
- Accuracy: each device at most 15 m and combined at most 20 m.
- Observation alignment: timestamp difference at most 1.5 s; positions propagated to the current instant only within freshness bounds.
- History: at most 8 observations within 8 seconds. Valid motion intervals: 0.5–2.5 s.
- Stationary: speed <=0.5 m/s, at least 3 consecutive valid observations spanning >=2 s, with <=10 m displacement across the confirmed run.
- Braking: two consecutive acceleration estimates <=-3 m/s²; potential braking signal retained for less than 3 s after confirmation.
- Stationary/braking relevance: observer >=2 m/s, peer ahead within 300 m and within a 12 m half-width geometric corridor. Moving headings must differ by <=35 degrees; a stopped peer does not need a heading.
- Collision: positive closing speed >=1 m/s, future closest approach within 8 s and predicted miss distance <=8 m. Same-path distance/closing-speed TTC is an approximation; closest-approach time is separately reported.
- Opposed moving headings (difference >=120 degrees) suppressed to reduce opposite-carriageway false positives. This intentionally misses true head-on hazards.
- Notifications: at most once per observer/peer/kind per 10 s; current conditions remain in snapshots independently of notification cooldown.

Equal relative velocity, receding trajectories, missing moving headings, stale data, inaccurate GPS and incompatible timing produce no alerts. No alert does not imply safety. Parallel roads, overpasses, unknown road paths and GPS speed noise remain sources of errors. Collision estimates assume unchanged velocities and do not model braking distance, reaction time, road traction or vehicle dimensions. Thresholds are demonstration heuristics, not driving advice.

Storage and alert delivery are integrated. The simulator runs labelled isolated scenarios through the same validated WebSocket path.
