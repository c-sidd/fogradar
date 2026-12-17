# Deployment status
Status: **blocked before AWS provisioning**.

Required inputs: an authenticated AWS profile/account (or confirmed AWS Core connection) and a DNS hostname under the team's control. Defaults prepared: ap-south-1, t3.small, one EC2 instance. Optional: Route53 hosted-zone ID; otherwise DNS A-record setup is manual. No keys should be pasted into chat.

Prepared and locally validated: aggregate CloudWatch EMF metrics, EC2/SSM CloudFormation, IAM instance role, private temporary source bucket, Caddy HTTPS/WSS, application/host monitoring configuration, dashboard/alarms, release/teardown tooling and mobile networking verification. See [operator instructions](../infrastructure/aws/README.md) and [actual test results](TEST_RESULTS.md).

Not yet verified: real AWS resource creation, AL2023 bootstrap, public DNS/ACME certificate, public endpoint, CloudWatch ingestion or physical-device connection. No public endpoint exists to share. Local TLS validation is not an AWS deployment.

Once credentials and hostname are supplied, continue the authorized deployment: provision; resolve DNS; release temporarily with isolated simulation enabled; verify HTTPS/WSS and exact mobile code; verify fresh CloudWatch metrics/logs; disable simulation; record actual endpoint and evidence; commit that deployment stage.
