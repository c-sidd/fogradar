# Measured synthetic scenario results

December 17, 2026. Local Docker FastAPI/Python 3.12 + Redis 7.4; CLI used eight real-time one-second observations per scenario. These are controlled synthetic cases, not physical-device, highway or certified-safety results.

| Scenario | Result | Observed observer warnings | Notifications | Run duration (s) |
|---|---|---|---:|---:|
| normal | PASS | none | 0 | 8.661 |
| stationary | PASS | potential_collision, stationary_vehicle | 2 | 8.312 |
| braking | PASS | potential_collision, sudden_braking | 2 | 8.303 |
| collision | PASS | potential_collision | 1 | 8.3 |
| opposite | PASS | none | 0 | 8.296 |
| poor_gps | PASS | none | 0 | 8.286 |
| stale | PASS | none | 0 | 8.302 |

Durations include connection setup, deliberate one-second cadence and final delivery wait. They are not message latency measurements. A pass means expected warnings were present and forbidden warnings absent for these built-in defaults. It does not measure general false-positive/false-negative rates. Stale telemetry was indicated without warnings. The simulator refused to create live sessions.

The full synthetic report is locally available as ignored `docs/simulation-results.local.json`. Session credentials are never included.
