"""Direct EC2-only Ubuntu hackathon deployment. AWS keys stay on the operator machine."""

import argparse
import base64
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".deployment/ec2.local.json"
NAME = "fogradar-hackathon"


def save(state):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")


def client():
    return boto3.Session(profile_name="fogradar", region_name="ap-south-1").client(
        "ec2"
    )


def launch(admin_ip):
    import ipaddress

    address = ipaddress.IPv4Address(admin_ip)
    if not address.is_global:
        raise ValueError("A global operator IPv4 is required")
    if STATE.exists():
        raise RuntimeError(
            "Resource manifest exists; inspect status before launching again"
        )
    ec = client()
    existing = ec.describe_instances(
        Filters=[
            {"Name": "tag:Project", "Values": ["FogRadar"]},
            {
                "Name": "instance-state-name",
                "Values": ["pending", "running", "stopping", "stopped"],
            },
        ]
    )["Reservations"]
    if existing:
        raise RuntimeError(
            "FogRadar instance already exists; do not create a duplicate"
        )
    images = ec.describe_images(
        Owners=["099720109477"],
        Filters=[
            {
                "Name": "name",
                "Values": [
                    "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"
                ],
            },
            {"Name": "state", "Values": ["available"]},
        ],
    )["Images"]
    image = max(images, key=lambda value: value["CreationDate"])
    subnets = ec.describe_subnets(
        Filters=[{"Name": "default-for-az", "Values": ["true"]}]
    )["Subnets"]
    subnet = min(
        [item for item in subnets if item["MapPublicIpOnLaunch"]],
        key=lambda item: item["AvailabilityZone"],
    )
    # Permission preflight is non-mutating. DryRunOperation is the expected success exception.
    tags = [{"Key": "Project", "Value": "FogRadar"}, {"Key": "Name", "Value": NAME}]
    state = {
        "profile": "fogradar",
        "region": "ap-south-1",
        "name": NAME,
        "ami_id": image["ImageId"],
        "vpc_id": subnet["VpcId"],
        "subnet_id": subnet["SubnetId"],
        "operator_cidr": f"{address}/32",
    }
    save(state)
    key_path = ROOT / ".deployment/fogradar-hackathon.pem"
    if key_path.exists():
        raise RuntimeError("Refusing to overwrite existing SSH private key")
    key = ec.create_key_pair(
        KeyName=NAME,
        KeyType="ed25519",
        KeyFormat="pem",
        TagSpecifications=[{"ResourceType": "key-pair", "Tags": tags}],
    )
    key_path.write_text(key["KeyMaterial"])
    state.update(
        key_pair_id=key["KeyPairId"],
        key_name=NAME,
        key_path=".deployment/fogradar-hackathon.pem",
    )
    save(state)
    group = ec.create_security_group(
        GroupName=NAME,
        Description="FogRadar TLS; restricted operator SSH; private Redis",
        VpcId=subnet["VpcId"],
        TagSpecifications=[{"ResourceType": "security-group", "Tags": tags}],
    )
    state["security_group_id"] = group["GroupId"]
    save(state)
    ec.authorize_security_group_ingress(
        GroupId=group["GroupId"],
        IpPermissions=[
            {
                "IpProtocol": "tcp",
                "FromPort": 22,
                "ToPort": 22,
                "IpRanges": [
                    {"CidrIp": f"{address}/32", "Description": "Operator SSH only"}
                ],
            },
            *[
                {
                    "IpProtocol": "tcp",
                    "FromPort": port,
                    "ToPort": port,
                    "IpRanges": [
                        {"CidrIp": "0.0.0.0/0", "Description": "TLS and ACME"}
                    ],
                }
                for port in (80, 443)
            ],
        ],
    )
    result = ec.run_instances(
        ImageId=image["ImageId"],
        InstanceType="t3.micro",
        MinCount=1,
        MaxCount=1,
        KeyName=NAME,
        NetworkInterfaces=[
            {
                "DeviceIndex": 0,
                "SubnetId": subnet["SubnetId"],
                "AssociatePublicIpAddress": True,
                "Groups": [group["GroupId"]],
            }
        ],
        BlockDeviceMappings=[
            {
                "DeviceName": image["RootDeviceName"],
                "Ebs": {
                    "VolumeSize": 12,
                    "VolumeType": "gp3",
                    "Encrypted": True,
                    "DeleteOnTermination": True,
                },
            }
        ],
        CreditSpecification={"CpuCredits": "standard"},
        Monitoring={"Enabled": False},
        MetadataOptions={"HttpTokens": "required", "HttpPutResponseHopLimit": 1},
        UserData=(ROOT / "infrastructure/aws/ubuntu-bootstrap.sh").read_text(),
        TagSpecifications=[
            {"ResourceType": kind, "Tags": tags} for kind in ("instance", "volume")
        ],
        ClientToken=NAME + "-20261217",
    )
    state["instance_id"] = result["Instances"][0]["InstanceId"]
    save(state)
    print(json.dumps(state, indent=2))


def status():
    state = json.loads(STATE.read_text())
    ec = client()
    if "instance_id" not in state:
        print(json.dumps(state, indent=2))
        return
    instance = ec.describe_instances(InstanceIds=[state["instance_id"]])[
        "Reservations"
    ][0]["Instances"][0]
    state.update(
        state=instance["State"]["Name"],
        public_ip=instance.get("PublicIpAddress"),
        public_dns=instance.get("PublicDnsName"),
        volume_ids=[
            item["Ebs"]["VolumeId"] for item in instance.get("BlockDeviceMappings", [])
        ],
    )
    save(state)
    print(json.dumps(state, indent=2))


def hostkey():
    state = json.loads(STATE.read_text())
    ec = client()
    output = ec.get_console_output(InstanceId=state["instance_id"], Latest=True).get(
        "Output", ""
    )
    match = re.search(r"^ssh-ed25519 [A-Za-z0-9+/=]+(?: .*)?$", output, re.MULTILINE)
    if match:
        key = " ".join(match.group().split()[:2])
    else:
        fingerprint = re.search(
            r"Generating public/private ed25519 key pair.*?(SHA256:[A-Za-z0-9+/]+)",
            output,
            re.DOTALL,
        )
        if not fingerprint:
            raise RuntimeError(
                "Host-key fingerprint not yet available in EC2 console; retry after boot"
            )
        scan = subprocess.run(
            ["ssh-keyscan", "-T", "10", "-t", "ed25519", state["public_ip"]],
            capture_output=True,
            text=True,
            check=True,
        )
        fields = next(
            line.split()
            for line in scan.stdout.splitlines()
            if not line.startswith("#")
        )
        actual = "SHA256:" + base64.b64encode(
            hashlib.sha256(base64.b64decode(fields[2])).digest()
        ).decode().rstrip("=")
        if actual != fingerprint.group(1):
            raise RuntimeError(
                "SSH host key does not match the authenticated EC2 console fingerprint"
            )
        key = fields[1] + " " + fields[2]
    (ROOT / ".deployment/known_hosts").write_text(state["public_ip"] + " " + key + "\n")
    print("Trusted SSH host key matched authenticated EC2 console output")


def cleanup():
    state = json.loads(STATE.read_text())
    ec = client()
    if "instance_id" in state:
        instance = ec.describe_instances(InstanceIds=[state["instance_id"]])[
            "Reservations"
        ][0]["Instances"][0]
        if not any(
            tag["Key"] == "Project" and tag["Value"] == "FogRadar"
            for tag in instance.get("Tags", [])
        ):
            raise RuntimeError(
                "Refusing to terminate an instance without FogRadar ownership tag"
            )
        ec.terminate_instances(InstanceIds=[state["instance_id"]])
        print("Termination requested; waiting for the exact instance", flush=True)
        ec.get_waiter("instance_terminated").wait(InstanceIds=[state["instance_id"]])
    if state.get("security_group_id"):
        ec.delete_security_group(GroupId=state["security_group_id"])
    if state.get("key_pair_id"):
        ec.delete_key_pair(KeyPairId=state["key_pair_id"])
    state["cleaned_up_at"] = time.time()
    save(state)
    print(
        "Instance terminated; delete-on-termination root volume/public IP released; group and key pair removed"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["launch", "status", "hostkey", "cleanup"])
    parser.add_argument("--admin-ip")
    args = parser.parse_args()
    if args.command == "launch":
        launch(args.admin_ip)
    else:
        globals()[args.command]()
