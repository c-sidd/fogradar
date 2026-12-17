# Deployment status
**Running on AWS EC2:** https://13.232.160.232 . WebSocket endpoint: wss://13.232.160.232/ws/v1/vehicles .

One t3.micro, Ubuntu 24.04 LTS, encrypted 12 GB gp3, automatic public IPv4, Docker Compose. Publicly trusted Let's Encrypt IP certificate and no-SNI handling verified. Both Python and exact mobile networking code passed public HTTPS/WSS discovery using synthetic GPS. All seven hazard scenarios passed. Normal live-session authentication was enabled only after public TLS trust, with no real telemetry used in tests.

Monitoring: Docker logs/stats and verified basic EC2 CloudWatch CPU/network/credit datapoints. No CloudWatch Agent, SSM, IAM role/profile or broader permissions. No Route53, NAT, load balancer, Elastic IP, custom metrics/alarms/dashboard or source bucket.

See [resource inventory](AWS_RESOURCES.json), [actual verification](AWS_DEPLOYMENT_VERIFICATION.md), [cost estimate](AWS_PREFLIGHT.md) and [cleanup/operations](../infrastructure/aws/MINIMAL_DEPLOYMENT.md). The instance remains running for the hackathon; termination/cleanup has not been performed. Public IP may change if stopped/restarted. Phone hardware and production/load/certified-safety validation remain pending.
