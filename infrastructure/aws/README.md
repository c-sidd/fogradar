# Active FogRadar deployment
Deployed in `ap-south-1` on one Ubuntu 24.04 LTS `t3.micro` using the Windows AWS profile `fogradar`.

**Endpoint: https://13.232.160.232**

**WebSocket: wss://13.232.160.232/ws/v1/vehicles**

Public certificate trust, synthetic multi-client discovery, exact mobile networking code and seven hazard scenarios passed over HTTPS/WSS. Normal live-session authentication also passed without transmitting real location data. See [verification](../../docs/AWS_DEPLOYMENT_VERIFICATION.md).

Use the IP URL above; the certificate covers the public IP, not the AWS-generated DNS hostname. No custom domain, Route53, NAT Gateway, load balancer, Elastic IP, IAM role/profile, SSM or S3 release bucket was created. No AWS credentials were copied to EC2. Only 80/443 are public; SSH is operator-IP restricted; Redis and backend ports remain private.

Monitoring is bounded Docker logs, Docker stats and verified default EC2 CloudWatch metrics. CloudWatch Agent/custom app metric shipping and SSM are unavailable under the current permissions, as agreed with the user. No broader IAM permissions were requested.

- [Operation, deploy and cleanup guide](MINIMAL_DEPLOYMENT.md)
- [Created resources](../../docs/AWS_RESOURCES.json)
- [Preflight and estimated costs](../../docs/AWS_PREFLIGHT.md)
- [Actual verification results](../../docs/AWS_DEPLOYMENT_VERIFICATION.md)

Cleanup after the hackathon from this workstation:
```powershell
.venv\Scripts\python.exe infrastructure/aws/minimal.py cleanup
```
This terminates the dedicated instance, releases the automatic public IPv4, deletes its encrypted delete-on-termination root disk, then removes the dedicated security group and key-pair record. Leave unrelated VPC/network/key resources alone. The planning baseline is about $0.45/day, before tax/egress and without assuming credits; stopping alone still bills EBS.

The older [CloudFormation/AL2023/SSM alternative](CLOUDFORMATION_ALTERNATIVE.md) remains in source for reference but is not the active deployment and must not be confused with created AWS resources.
