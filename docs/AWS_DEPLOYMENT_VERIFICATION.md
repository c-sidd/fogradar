# AWS deployment verification — December 17, 2026

Runtime release: `0ebe9b261e1df124e497ab30c69d164400c72a49`, Ubuntu 24.04 LTS / Python 3.12 Docker backend, Redis 7.4 and Caddy 2.11, one t3.micro in ap-south-1.

## Public endpoint and trust

- https://13.232.160.232/ready returned 200 ready using normal certificate validation.
- Certificate issuer: Let's Encrypt YE2; IP SAN: 13.232.160.232; notBefore Dec 17 09:12:01 UTC, notAfter Dec 24 01:12:00 UTC, 2026. Caddy automatic renewal is configured; renewal has not yet occurred.
- Initial no-SNI IP handshakes failed despite successful certificate issuance; `default_sni` fixed the certificate selection and subsequent checks passed. No TLS bypass or custom test CA was used for public checks.
- Python multi-client synthetic discovery over HTTPS/WSS passed. The exact mobile SessionController/REST/WebSocket code with synthetic GPS providers also passed (~111 m), using the public trust store.
- After TLS trust was confirmed, default live-session create/authenticate/end passed over HTTPS/WSS without sending location telemetry. Simulation/live indexes were both empty after cleanup.
- Physical Android device, native permission dialogs and real GPS were not tested. No road trial or load benchmark is claimed.

## Synthetic hazards through AWS

| Scenario | Result | Observed warnings | Notifications | Run duration (s) |
|---|---|---|---:|---:|
| normal | PASS | none | 0 | 9.299 |
| stationary | PASS | potential_collision, stationary_vehicle | 2 | 8.94 |
| braking | PASS | potential_collision, sudden_braking | 2 | 8.965 |
| collision | PASS | potential_collision | 1 | 8.813 |
| opposite | PASS | none | 0 | 8.813 |
| poor_gps | PASS | none | 0 | 9.033 |
| stale | PASS | none | 0 | 9.217 |

Durations include intentional one-second simulation cadence, connection setup and final delivery wait; they are not network-latency measurements. All data was synthetic and isolated from live sessions.

## Monitoring/security

- Basic AWS/EC2 CloudWatch API returned CPUUtilization, NetworkIn, NetworkOut and CPUCreditBalance datapoints for this instance. Initial five-minute CPU sample averaged ~8.32%, including deployment activity; no steady-state/load conclusion is implied. Instance/system/EBS reachability checks passed.
- Final Docker stats snapshot: backend ~48.31 MiB / 384 MiB, Caddy ~12.09 MiB / 128 MiB, Redis ~5.34 MiB / 128 MiB. Host ~477 MiB used, ~431 MiB available; root ~4.0 GB used of 11 GB; swap ~3 MiB used of 1 GiB. These are snapshots, not sustained performance results.
- Standard CPU credits are enabled; low remaining burst credits after package/image builds may constrain heavier work. No unlimited-credit surcharge was enabled, and no capacity claim for 100 vehicles was tested.
- Security group allows public TCP 80/443 and SSH only from operator IPv4 /32. External probes could not reach TCP 6379 or 8000. Docker publishes neither Redis nor backend ports. Root volume encrypted and delete-on-termination; IMDSv2 required; no instance profile or AWS credentials on server.
- Docker logs are size-bounded; Docker stats and basic EC2 metrics are the agreed monitoring. No CloudWatch Agent, custom metric/log shipping, SSM, paid dashboard or alarms were created.
- Dedicated instance, disk, security group, key-pair and public IP are listed in [inventory](AWS_RESOURCES.json); [cleanup instructions](../infrastructure/aws/MINIMAL_DEPLOYMENT.md) include exact IDs. Existing networks and unrelated key pairs/groups were untouched.

## Local checks

50 Python tests passed (47 backend + 3 infrastructure), with one pre-existing Starlette/httpx deprecation warning. Ruff checks and formatting passed. Caddy IP-ACME configuration and Ubuntu bootstrap syntax validated before provisioning. Earlier mobile tests remained passing; the deployed networking check used exact mobile code, not a phone build.

No IAM/Route53/NAT/load-balancer/Elastic-IP/S3 deployment resources were created. No keys were requested from chat or copied from Windows to EC2.
