# AWS preflight — December 17, 2026
Profile `fogradar`, region `ap-south-1`, IAM user `fogradar-developer`. STS verified account 101968407876. No keys copied or requested.

Non-mutating EC2 dry runs returned DryRunOperation for RunInstances (t3.micro / encrypted 12 GB gp3), CreateSecurityGroup and CreateKeyPair. Canonical Ubuntu 24.04 LTS AMI discovered via EC2 DescribeImages: ami-07a348a62693d5f3f (December 11 release), owner 099720109477. Existing default VPC and public subnet have an active Internet Gateway route. Existing instances: none. Existing unrelated groups/key pairs will not be modified.

IAM policy/profile discovery and simulation, SSM discovery/parameters and CloudFormation access were denied. Logs and CloudWatch read access worked. Pricing API denied. Use direct EC2, restricted SSH and Docker Compose; no IAM privilege changes or copied AWS keys. Continuous instance-side CloudWatch requires an administrator-provided role/profile; policy is in infrastructure/aws/cloudwatch-instance-policy.json. Local-profile forwarding can verify AWS metric ingestion without putting keys on EC2, but is not autonomous host monitoring.

## Estimate before provisioning
Planning list-price assumptions (not a quote; no free tier/credits assumed):

| Item | Assumption | Approximate daily cost |
|---|---|---:|
| t3.micro Linux Mumbai | $0.0112/hour, standard credits (no unlimited surplus) | $0.269 |
| One automatically assigned public IPv4 | $0.005/hour | $0.120 |
| Encrypted gp3 root disk | 12 GB, budget $0.10/GB-month | $0.040 |
| Basic five-minute EC2 monitoring | no detailed monitoring enabled | $0 |

Compute/storage/address planning baseline about $0.43–0.45/day. Allow roughly $2–3 total for a four-day light hackathon demo with modest metrics/log ingestion; taxes, larger egress and prolonged operation are additional. Monitoring is usage-priced; no paid dashboard/alarms are provisioned. Public IPv4 is released on termination; no Elastic IP allocation. Stop alone retains billed EBS. No Route53, NAT Gateway, load balancer, managed Redis, S3 release bucket or container registry is needed.

Sources: [t3.micro Mumbai public price reference](https://cloudcostcalc.vercel.app/ec2/t3-micro/ap-south-1), [AWS IPv4 pricing](https://aws.amazon.com/vpc/pricing/), [AWS EBS pricing](https://aws.amazon.com/ebs/pricing/), [CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/). EC2 reference is a third-party view of the AWS Price List; regional gp3 allowance is deliberately rounded. Actual charges depend on account pricing/credits and use.
