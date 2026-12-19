# Active minimal deployment
This is the selected hackathon path. The older CloudFormation/AL2023/SSM files are unused alternatives and were **not** provisioned.

Profile: `fogradar`. Region: `ap-south-1`. Instance: `t3.micro`, Ubuntu 24.04 LTS. The current public IPv4 is recorded in [resource inventory](../../docs/AWS_RESOURCES.json). No custom domain or paid DNS. No IAM role/profile, SSM, Route53, NAT Gateway, load balancer, Elastic IP, S3 release bucket, paid dashboard, custom metric or alarm was created.

Security: encrypted 12 GB gp3 root with delete-on-termination; standard CPU credits; basic EC2 monitoring; IMDSv2; dedicated SSH key; host key verified against authenticated EC2 console; SSH restricted to the operator IPv4 /32. Only 80 and 443 are public. Backend and Redis have no host-published ports. Caddy uses the Let's Encrypt `shortlived` profile to request a public IP SAN certificate using HTTP-01. Certificate trust must be verified before using real GPS. Synthetic-only mode is enabled during initial verification. Public IP certificates have short lifetimes and are renewed by Caddy while the same IP/server remains running.

## Connect and inspect
Run from the repository root on this Windows workstation:
```powershell
.venv\Scripts\python.exe infrastructure/aws/minimal.py status
.venv\Scripts\python.exe infrastructure/aws/minimal.py hostkey
ssh -i .deployment/fogradar-hackathon.pem -o UserKnownHostsFile=.deployment/known_hosts -o StrictHostKeyChecking=yes ubuntu@PUBLIC_IP
```
Inside EC2:
```bash
sudo docker compose --env-file /opt/fogradar/.env -f /opt/fogradar/current/infrastructure/aws/minimal-compose.yml ps
sudo docker compose --env-file /opt/fogradar/.env -f /opt/fogradar/current/infrastructure/aws/minimal-compose.yml logs --tail 100
sudo docker stats --no-stream
free -m
df -h /
```
Docker logs are bounded (two 5 MB files per container). Aggregate app metrics are local `/opt/fogradar/var/metrics.jsonl`, rotated by logrotate. No payload or location history is logged there. Redis persistence is disabled. The 1 GiB swap file is on the encrypted root disk to protect a small-memory package/image build; it is not additional AWS storage.

Default EC2 CloudWatch metrics (AWS/EC2: CPUUtilization, NetworkIn/Out, status checks, CPU credits) are available at basic five-minute cadence. The IAM user lacks SSM/IAM rights; no instance profile is known. Therefore CloudWatch Agent, host memory/disk metrics and automatic app-log/custom-metric shipping are not enabled. Docker logs/stats provide app/host observations as agreed. AWS credentials remain on Windows and are never copied to EC2.

## Deploy a new committed release
Commit first. Package only tracked backend/infrastructure source:
```powershell
git archive --format=tar.gz --output=.deployment/fogradar-release.tar.gz HEAD backend infrastructure
scp -i .deployment/fogradar-hackathon.pem -o UserKnownHostsFile=.deployment/known_hosts -o StrictHostKeyChecking=yes .deployment/fogradar-release.tar.gz ubuntu@PUBLIC_IP:/tmp/fogradar-release.tar.gz
```
On EC2, choose the exact commit hash as RELEASE:
```bash
sudo mkdir -p /opt/fogradar/releases/RELEASE
sudo tar -xzf /tmp/fogradar-release.tar.gz -C /opt/fogradar/releases/RELEASE
sudo bash /opt/fogradar/releases/RELEASE/infrastructure/aws/minimal-configure.sh PUBLIC_IP
```
The configure script initially sets `FOGRADAR_SIMULATION_ONLY=true`. It never copies AWS keys. Stop/restart of the EC2 instance may change its automatic public IPv4; update `.env`, regenerate the IP certificate via Caddy and re-verify trust before use. Termination is the cleanup path; no Elastic IP is retained.

## Verification
After public TLS is trusted, run the existing synthetic tests using `https://PUBLIC_IP`:
```powershell
.venv\Scripts\python.exe scripts/smoke_discovery.py --base-url https://PUBLIC_IP --require-https
$env:FOGRADAR_SMOKE_URL='https://PUBLIC_IP'
npm --prefix apps/mobile run test:backend
Remove-Item Env:FOGRADAR_SMOKE_URL
.venv\Scripts\python.exe apps/simulator/run.py --base-url https://PUBLIC_IP --scenario all
```
These use only synthetic simulation telemetry. Do not use `--ca` for the public endpoint, `curl -k`, or disable certificate verification. Actual Android phone GPS/permissions remain a separate controlled-device check. No public-road tests.

## Cleanup after the hackathon
The resource manifest `.deployment/ec2.local.json` records only this deployment; the public inventory has resource IDs. The dedicated instance is checked for Project=FogRadar before termination:
```powershell
.venv\Scripts\python.exe infrastructure/aws/minimal.py cleanup
```
It terminates the exact instance, waits for termination, deletes its dedicated security group and AWS key-pair record. Root EBS is delete-on-termination and automatic public IPv4 is released. Local private key/known-hosts are deliberately left on the operator workstation, outside Git, for explicit local removal afterward. It does not delete existing VPC/subnets, Internet Gateway, or unrelated key pairs/security groups. No Route53/NAT/load-balancer cleanup is needed because none were created.

Alternatively use AWS CLI with IDs from the inventory:
```powershell
aws ec2 terminate-instances --profile fogradar --region ap-south-1 --instance-ids INSTANCE_ID
aws ec2 wait instance-terminated --profile fogradar --region ap-south-1 --instance-ids INSTANCE_ID
aws ec2 delete-security-group --profile fogradar --region ap-south-1 --group-id SECURITY_GROUP_ID
aws ec2 delete-key-pair --profile fogradar --region ap-south-1 --key-pair-id KEY_PAIR_ID
```
Verify the listed root volume is gone. Do not delete an unrelated volume. Stopping the instance alone retains EBS charges. See [preflight/costs](../../docs/AWS_PREFLIGHT.md).

## Current verified state
Public endpoint https://13.232.160.232 is trusted with normal system CA stores. Certificate issuer Let's Encrypt YE2, IP SAN 13.232.160.232, expiry December 24, 2026 01:12 UTC; Caddy renewal is configured but a future renewal has not yet been observed. The `default_sni` setting is required for numeric-IP clients that do not send SNI.

All deployment telemetry tests were synthetic. After HTTPS/WSS trust was verified, `FOGRADAR_SIMULATION_ONLY=false` was applied to `/opt/fogradar/.env` and the backend recreated. Default live-session authentication passed with no location message transmitted. Simulation remains enabled as a separate namespace for controlled demos. To repeat the transition after a new deployment, first complete trusted TLS tests, then change this value and run Compose `up -d backend`. Do not send GPS while certificate trust is unresolved.

The signed app connects to the public IP endpoint automatically. For a rebuild, set `EXPO_PUBLIC_API_URL` to the trusted HTTPS origin. Use the numeric IP covered by the certificate.

The backend now runs `af118a1`, which adds the observer GPS sequence to discovery snapshots. The update rebuilt only the backend service. Caddy and Redis continued running. The operator's temporary /32 SSH rule was removed after the update. Trusted HTTPS live-session creation and termination and synthetic WSS discovery with peer speeds of 0 and 36 km/h passed.

Exact manual cleanup IDs, if needed:
```powershell
aws ec2 terminate-instances --profile fogradar --region ap-south-1 --instance-ids i-0f9641d847a7dce48
aws ec2 wait instance-terminated --profile fogradar --region ap-south-1 --instance-ids i-0f9641d847a7dce48
aws ec2 delete-security-group --profile fogradar --region ap-south-1 --group-id sg-035ea928a5be4f98d
aws ec2 delete-key-pair --profile fogradar --region ap-south-1 --key-pair-id key-08dc4b6f9d9d2f0a3
aws ec2 describe-volumes --profile fogradar --region ap-south-1 --volume-ids vol-098ab3965af9da61d
```
The last command should report the deleted volume is not found after termination. Do not manually delete any different volume. Cleanup permissions were verified using dry runs; resources are currently running and were not actually terminated.
