> Unused alternative. These resources were not provisioned. Active deployment uses [minimal Ubuntu/IP instructions](MINIMAL_DEPLOYMENT.md).

# FogRadar EC2 deployment
**Status: prepared and locally validated; not deployed to AWS.** This workspace has no AWS credentials/profile and no supplied DNS hostname. Provisioning and public endpoint/CloudWatch verification remain blocked on those inputs.

## Small hackathon architecture
One Amazon Linux 2023 x86 EC2 instance (`t3.small`, standard CPU credits), 16 GB encrypted gp3 root volume, Elastic IP, Caddy + FastAPI + ephemeral Redis via Docker Compose. No ALB, managed Redis, database or container registry. Only TCP 80/443 are public; 80 permits ACME issuance and HTTPS redirects. No inbound SSH, Redis or backend port. Administration/release upload uses SSM and a private encrypted temporary S3 source bucket. IAM instance credentials are used, never embedded keys. IMDSv2 is required and container credential access is limited by hop count.

Caddy terminates HTTPS and proxies WebSocket upgrades; certificates renew automatically and persist in a local Docker volume. The hostname must be under your control and resolve directly to the stack Elastic IP. CloudWatch agent collects host memory/disk; EC2 detailed monitoring provides CPU. App EMF metrics are aggregate counts/gauges and backend processing times, not end-to-end network latency. No coordinates/tokens/request payloads are logged by the metrics collector. Container operational logs may include connection metadata; all CloudWatch groups have seven-day retention. Metrics files rotate on host; release objects expire after one day. Dashboard alarms have no email/SNS notification configured.

AWS resources incur charges (EC2/EBS/public IPv4, logs/custom metrics and source storage). Delete the dedicated stack after the hackathon using the teardown command below.

## Authenticate locally
Use your existing AWS SSO/profile setup or connect AWS Core. Do not paste access keys into chat or the repository. The Python helper uses the standard boto3 credential chain and supports `--profile`. Your operator identity needs CloudFormation, EC2, scoped IAM role/profile creation and PassRole, S3, SSM command, CloudWatch and Logs permissions; Route53 changes only if you pass a hosted zone. The instance role itself has SSM plus scoped release-read/monitoring permissions.

From the repository root:
```powershell
.venv\Scripts\python.exe -m pip install -r infrastructure/aws/requirements.txt
.venv\Scripts\cfn-lint.exe -t infrastructure/aws/stack.json
.venv\Scripts\python.exe -m pytest infrastructure/aws/test_deploy.py -q
```
Use `cfn-lint` and `.venv/bin/python` on Linux/macOS. Infrastructure dependencies are separate from the runtime backend constraints.

## Provision, DNS and release
Replace the example hostname and profile with real values:
```powershell
.venv\Scripts\python.exe infrastructure/aws/deploy.py provision --profile YOUR_PROFILE --region ap-south-1 --domain radar.YOUR_DOMAIN
```
The helper selects an existing default VPC public subnet and verifies an active Internet Gateway default route; it creates no VPC/NAT Gateway. If there is no default VPC, pass `--vpc-id ... --subnet-id ...` for an existing public subnet. Optional `--hosted-zone-id ...` creates the A record in your Route53 zone. Otherwise set an A record manually to the returned PublicIp and remove conflicting AAAA records. The helper refuses to overwrite an existing stack; infrastructure updates require explicit review.

Commit all source first (the release helper rejects a dirty tree), then:
```powershell
.venv\Scripts\python.exe infrastructure/aws/deploy.py release --profile YOUR_PROFILE --simulation
```
This uploads only committed `backend/` and `infrastructure/` files using `git archive`, never `.env`, local credentials, node_modules or private GPS data. The temporary source bucket is private. SSM waits for the host bootstrap, downloads the archive using its role and runs `configure.sh`. No SSH key is needed. The `--simulation` switch temporarily enables **only the isolated simulation namespace** for the verification below; default release disables it. Normal live sessions still exist independently.

## Verify public HTTPS/WSS and mobile code
Use system certificate trust, not the local test CA:
```powershell
.venv\Scripts\python.exe scripts/smoke_discovery.py --base-url https://radar.YOUR_DOMAIN --require-https
$env:FOGRADAR_SMOKE_URL = 'https://radar.YOUR_DOMAIN'
npm --prefix apps/mobile run test:backend
Remove-Item Env:FOGRADAR_SMOKE_URL
```
Both tests create synthetic simulation sessions and remove them. The second runs the exact mobile SessionController, REST and WebSocket code with synthetic GPS. Public HTTPS is not permitted to fall back to unencrypted transport. No TLS validation bypass is used. A separate Python check supplies the Origin header used by Android; the backend accepts its own origin and explicit allowed origins, rejects cross-site browser origins, and still requires the short-lived session token.

For actual phone testing, set the HTTPS URL in mobile session setup or `EXPO_PUBLIC_API_URL`, rebuild if necessary, and test stationary devices in a controlled environment. Public trust requires no custom phone CA. Foreground permissions, real GPS and two-phone testing have not been verified in this workspace.

After the smoke tests, allow CloudWatch ingestion (usually a few minutes), then:
```powershell
.venv\Scripts\python.exe infrastructure/aws/deploy.py verify --profile YOUR_PROFILE
.venv\Scripts\python.exe infrastructure/aws/deploy.py status --profile YOUR_PROFILE
.venv\Scripts\python.exe infrastructure/aws/deploy.py release --profile YOUR_PROFILE
```
`verify` requires recent positive BackendReady and TelemetryAccepted datapoints and recent application logs. `status` prints dashboard/log-group names and metric inventory; inventory alone is not proof of fresh data. Final release disables simulation. Inspect AWS/EC2 CPU, CWAgent memory/disk, FogRadar counts and processing metrics in the generated dashboard. Log group and dashboard names are stack outputs. This verification has not run on AWS yet.

## Local TLS verification (already exercised)
```powershell
New-Item -ItemType Directory -Force .deployment | Out-Null
docker compose -f infrastructure/aws/compose.test.yml up --build -d
docker compose -f infrastructure/aws/compose.test.yml cp caddy:/data/caddy/pki/authorities/local/root.crt .deployment/local-caddy-root.crt
.venv\Scripts\python.exe scripts/smoke_discovery.py --base-url https://localhost:8443 --ca .deployment/local-caddy-root.crt --require-https
$env:FOGRADAR_SMOKE_URL = 'https://localhost:8443'
$env:NODE_EXTRA_CA_CERTS = (Resolve-Path .deployment/local-caddy-root.crt).Path
npm --prefix apps/mobile run test:backend
Remove-Item Env:FOGRADAR_SMOKE_URL,Env:NODE_EXTRA_CA_CERTS
docker compose -f infrastructure/aws/compose.test.yml down
```
Create `.deployment/` first if absent. This uses the production Caddyfile with Caddy's automatic local issuer for localhost; it proves certificate-checked proxy wiring only, not public ACME issuance or EC2 availability. The CA is ignored by Git and is never required on a production phone.

## Operate, update and remove
Source updates: commit, then run `release` (without `--simulation` for normal operation). Existing sockets disconnect and clients must restart while parked. The fixed Docker project name reuses Redis/TLS volumes; live Redis data is ephemeral and must not be treated as durable history. Old host release directories remain available for manual rollback through SSM. No blue/green rollout or zero-downtime claims. Do not use multiple Uvicorn workers.

SSM Run Command or Session Manager can inspect `docker compose --env-file /opt/fogradar/.env -f /opt/fogradar/current/infrastructure/aws/compose.yml ps`, `/var/log/cloud-init-output.log` and CloudWatch agent status. The system clock must be synchronized for telemetry freshness. If TLS fails, check DNS, public 80/443, Caddy log group and certificate rate limits. No admin API is exposed by Caddy.

```powershell
.venv\Scripts\python.exe infrastructure/aws/deploy.py destroy --profile YOUR_PROFILE
```
Destroy operates only on a stack tagged Project=FogRadar and empties only its source bucket's `releases/` prefix before CloudFormation deletion. It removes EC2, EIP, instance role/profile, dashboard/alarms, log groups and source bucket; remove any manually-created DNS record afterward. It does not delete an existing VPC/subnet/hosted zone. Do not run destroy against a running demo you intend to keep.

References: [AL2023 AWS CLI](https://docs.aws.amazon.com/linux/al2023/ug/awscli2.html), [CloudWatch agent](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/manual-installation.html), [EMF specification](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format_Specification.html), [Caddy HTTPS](https://caddyserver.com/docs/automatic-https), [WebSocket proxying](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).
