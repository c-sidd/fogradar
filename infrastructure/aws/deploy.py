"""Small boto3 operator for a dedicated FogRadar CloudFormation stack.
No AWS access keys are accepted as arguments or written into release artifacts.
"""

import argparse
import json
import re
import shlex
import subprocess
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

ROOT = Path(__file__).resolve().parents[2]


def require_stack(client, name):
    stack = client.describe_stacks(StackName=name)["Stacks"][0]
    if not any(
        tag["Key"] == "Project" and tag["Value"] == "FogRadar"
        for tag in stack.get("Tags", [])
    ):
        raise RuntimeError("Refusing to operate on a stack not tagged Project=FogRadar")
    return stack, {
        item["OutputKey"]: item["OutputValue"] for item in stack.get("Outputs", [])
    }


def wait_stack(client, name, deleting=False):
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        try:
            state = client.describe_stacks(StackName=name)["Stacks"][0]["StackStatus"]
        except ClientError as error:
            if deleting and "does not exist" in str(error):
                return
            raise
        print("CloudFormation:", state, flush=True)
        if state in ("CREATE_COMPLETE", "UPDATE_COMPLETE") and not deleting:
            return
        if "FAILED" in state or "ROLLBACK" in state:
            raise RuntimeError(
                "CloudFormation failed; inspect stack events before retrying"
            )
        time.sleep(10)
    raise TimeoutError("Stack operation timed out; inspect AWS before retrying")


def network(ec2, vpc_id, subnet_id):
    if not vpc_id:
        vpcs = ec2.describe_vpcs(Filters=[{"Name": "is-default", "Values": ["true"]}])[
            "Vpcs"
        ]
        if not vpcs:
            raise RuntimeError(
                "No default VPC. Supply --vpc-id and --subnet-id for a public subnet"
            )
        vpc_id = vpcs[0]["VpcId"]
    if not subnet_id:
        subnets = ec2.describe_subnets(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )["Subnets"]
        public = [subnet for subnet in subnets if subnet.get("MapPublicIpOnLaunch")]
        if not public:
            raise RuntimeError(
                "Supply a public --subnet-id with an Internet Gateway route"
            )
        subnet_id = min(public, key=lambda item: item["AvailabilityZone"])["SubnetId"]
    subnet = ec2.describe_subnets(SubnetIds=[subnet_id])["Subnets"][0]
    if subnet["VpcId"] != vpc_id:
        raise ValueError("Subnet must belong to the selected VPC")
    tables = ec2.describe_route_tables(
        Filters=[{"Name": "association.subnet-id", "Values": [subnet_id]}]
    )["RouteTables"]
    if not tables:
        tables = ec2.describe_route_tables(
            Filters=[
                {"Name": "vpc-id", "Values": [vpc_id]},
                {"Name": "association.main", "Values": ["true"]},
            ]
        )["RouteTables"]
    if not any(
        route.get("DestinationCidrBlock") == "0.0.0.0/0"
        and route.get("GatewayId", "").startswith("igw-")
        and route.get("State") == "active"
        for table in tables
        for route in table["Routes"]
    ):
        raise RuntimeError(
            "Selected subnet requires an active public Internet Gateway default route"
        )
    return vpc_id, subnet_id


def run_ssm(ssm, instance, commands):
    deadline = time.monotonic() + 900
    while True:
        info = ssm.describe_instance_information(
            Filters=[{"Key": "InstanceIds", "Values": [instance]}]
        )["InstanceInformationList"]
        if info and info[0]["PingStatus"] == "Online":
            break
        if time.monotonic() > deadline:
            raise TimeoutError("EC2 is not online in Systems Manager")
        print("Waiting for SSM agent...", flush=True)
        time.sleep(10)
    command = ssm.send_command(
        InstanceIds=[instance],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": commands, "executionTimeout": ["1200"]},
        Comment="FogRadar reviewed deployment",
    )["Command"]["CommandId"]
    deadline = time.monotonic() + 1300
    while time.monotonic() < deadline:
        try:
            result = ssm.get_command_invocation(CommandId=command, InstanceId=instance)
        except ssm.exceptions.InvocationDoesNotExist:
            time.sleep(2)
            continue
        if result["Status"] == "Success":
            print("SSM command completed.", flush=True)
            return
        if result["Status"] in ("Failed", "Cancelled", "TimedOut"):
            raise RuntimeError(
                f"SSM command {command} failed. Inspect command output in AWS; no credentials were printed here"
            )
        print("SSM:", result["Status"], flush=True)
        time.sleep(10)
    raise TimeoutError("SSM deployment timed out")


def source_archive(destination):
    if subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True
    ).strip():
        raise RuntimeError(
            "Commit project changes before creating a reviewable release"
        )
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    subprocess.run(
        [
            "git",
            "archive",
            "--format=tar.gz",
            f"--output={destination}",
            commit,
            "backend",
            "infrastructure",
        ],
        cwd=ROOT,
        check=True,
    )
    return commit


def main(args):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]{0,31}", args.stack):
        raise ValueError(
            "Stack name must be 1–32 alphanumeric/hyphen characters, starting with a letter"
        )
    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    identity = session.client("sts").get_caller_identity()
    print("AWS account:", identity["Account"], "region:", args.region, flush=True)
    cloud = session.client("cloudformation")
    if args.command == "provision":
        if not args.domain or not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}", args.domain
        ):
            raise ValueError("A DNS hostname you control is required for public TLS")
        try:
            existing, _ = require_stack(cloud, args.stack)
        except ClientError as error:
            if "does not exist" not in str(error):
                raise
        else:
            raise RuntimeError(
                f"Stack already exists ({existing['StackStatus']}); use release, or review infrastructure updates manually"
            )
        vpc, subnet = network(session.client("ec2"), args.vpc_id, args.subnet_id)
        values = {
            "VpcId": vpc,
            "SubnetId": subnet,
            "DomainName": args.domain,
            "ServiceName": args.stack,
            "InstanceType": args.instance_type,
            "HostedZoneId": args.hosted_zone_id or "",
        }
        cloud.create_stack(
            StackName=args.stack,
            TemplateBody=(ROOT / "infrastructure/aws/stack.json").read_text(),
            Parameters=[
                {"ParameterKey": key, "ParameterValue": value}
                for key, value in values.items()
            ],
            Capabilities=["CAPABILITY_IAM"],
            Tags=[{"Key": "Project", "Value": "FogRadar"}],
        )
        wait_stack(cloud, args.stack)
        _, outputs = require_stack(cloud, args.stack)
        print(json.dumps(outputs, indent=2))
        print("Point the hostname's A record at PublicIp before release/verification.")
    elif args.command == "release":
        _, outputs = require_stack(cloud, args.stack)
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "release.tar.gz"
            commit = source_archive(archive)
            key = f"releases/{commit}.tar.gz"
            session.client("s3").upload_file(
                str(archive),
                outputs["ReleaseBucket"],
                key,
                ExtraArgs={"ServerSideEncryption": "AES256"},
            )
        env = {
            "AWS_REGION": args.region,
            "FOGRADAR_DOMAIN": outputs["DomainName"],
            "FOGRADAR_SERVICE": outputs["ServiceName"],
            "FOGRADAR_APP_LOG_GROUP": outputs["ApplicationLogGroup"],
            "FOGRADAR_PROXY_LOG_GROUP": outputs["ProxyLogGroup"],
            "FOGRADAR_METRIC_LOG_GROUP": outputs["MetricLogGroup"],
            "FOGRADAR_ALLOW_SIMULATION": "true" if args.simulation else "false",
        }
        target = f"/opt/fogradar/releases/{commit}"
        command = "set -eu\n" + "\n".join(
            f"export {name}={shlex.quote(value)}" for name, value in env.items()
        )
        command += f"\nfor i in $(seq 1 60); do test -f /opt/fogradar/bootstrap-ready && break; sleep 5; done\ntest -f /opt/fogradar/bootstrap-ready\nmkdir -p {target}\n"
        command += f"aws s3 cp {shlex.quote('s3://' + outputs['ReleaseBucket'] + '/' + key)} /tmp/fogradar-release.tar.gz --only-show-errors\n"
        command += f"tar -xzf /tmp/fogradar-release.tar.gz -C {target}\nbash {target}/infrastructure/aws/configure.sh"
        run_ssm(session.client("ssm"), outputs["InstanceId"], [command])
        print("Released", commit, "to", outputs["Endpoint"])
    elif args.command == "status":
        stack, outputs = require_stack(cloud, args.stack)
        print(stack["StackStatus"])
        print(json.dumps(outputs, indent=2))
        data = session.client("cloudwatch").list_metrics(
            Namespace="FogRadar",
            Dimensions=[{"Name": "Service", "Value": outputs["ServiceName"]}],
        )
        print(
            "CloudWatch metric names:",
            sorted({item["MetricName"] for item in data["Metrics"]}),
        )
    elif args.command == "verify":
        _, outputs = require_stack(cloud, args.stack)
        now = datetime.now(UTC)
        metrics = session.client("cloudwatch")
        for name in ("BackendReady", "TelemetryAccepted"):
            points = metrics.get_metric_statistics(
                Namespace="FogRadar",
                MetricName=name,
                Dimensions=[{"Name": "Service", "Value": outputs["ServiceName"]}],
                StartTime=now - timedelta(minutes=5),
                EndTime=now,
                Period=60,
                Statistics=["Maximum"],
            )["Datapoints"]
            if not any(point["Maximum"] > 0 for point in points):
                raise RuntimeError(
                    f"No recent positive {name} metric. Run the mobile smoke test and wait for ingestion"
                )
        streams = session.client("logs").describe_log_streams(
            logGroupName=outputs["ApplicationLogGroup"],
            orderBy="LastEventTime",
            descending=True,
            limit=1,
        )["logStreams"]
        if not streams or streams[0].get("lastEventTimestamp", 0) < int(
            (now - timedelta(minutes=15)).timestamp() * 1000
        ):
            raise RuntimeError("No recent application logs in CloudWatch")
        print(
            "PASS: recent CloudWatch readiness, telemetry metrics and application logs."
        )
    elif args.command == "destroy":
        _, outputs = require_stack(cloud, args.stack)
        s3 = session.client("s3")
        bucket = outputs["ReleaseBucket"]
        for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=bucket, Prefix="releases/"
        ):
            if page.get("Contents"):
                s3.delete_objects(
                    Bucket=bucket,
                    Delete={
                        "Objects": [{"Key": item["Key"]} for item in page["Contents"]]
                    },
                )
        cloud.delete_stack(StackName=args.stack)
        wait_stack(cloud, args.stack, deleting=True)
        print(
            "Dedicated FogRadar stack deleted. Remove any manually created DNS record."
        )


def entry():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["provision", "release", "status", "verify", "destroy"]
    )
    parser.add_argument("--profile")
    parser.add_argument("--region", default="ap-south-1")
    parser.add_argument("--stack", default="fogradar-hackathon")
    parser.add_argument("--domain")
    parser.add_argument("--hosted-zone-id")
    parser.add_argument("--vpc-id")
    parser.add_argument("--subnet-id")
    parser.add_argument(
        "--instance-type", choices=["t3.small", "t3.medium"], default="t3.small"
    )
    parser.add_argument(
        "--simulation",
        action="store_true",
        help="Explicitly enable isolated synthetic verification during this release",
    )
    args = parser.parse_args()
    try:
        main(args)
    except (
        BotoCoreError,
        ClientError,
        RuntimeError,
        ValueError,
        TimeoutError,
    ) as error:
        parser.exit(1, f"Deployment stopped: {error}\n")


if __name__ == "__main__":
    entry()
