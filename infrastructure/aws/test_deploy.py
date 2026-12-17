from unittest.mock import Mock

import boto3
import pytest
from botocore.stub import Stubber
from deploy import network, require_stack


def test_refuses_unrelated_stack():
    client = Mock()
    client.describe_stacks.return_value = {
        "Stacks": [{"Tags": [{"Key": "Project", "Value": "Other"}]}]
    }
    with pytest.raises(RuntimeError, match="Refusing"):
        require_stack(client, "existing-project")


def test_public_subnet_route_is_required_before_launch():
    client = boto3.client(
        "ec2",
        region_name="ap-south-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    with Stubber(client) as stub:
        stub.add_response(
            "describe_subnets",
            {"Subnets": [{"SubnetId": "subnet-123", "VpcId": "vpc-123"}]},
            {"SubnetIds": ["subnet-123"]},
        )
        stub.add_response(
            "describe_route_tables",
            {
                "RouteTables": [
                    {
                        "Routes": [
                            {
                                "DestinationCidrBlock": "0.0.0.0/0",
                                "NatGatewayId": "nat-123",
                                "State": "active",
                            }
                        ]
                    }
                ]
            },
            {"Filters": [{"Name": "association.subnet-id", "Values": ["subnet-123"]}]},
        )
        with pytest.raises(RuntimeError, match="Internet Gateway"):
            network(client, "vpc-123", "subnet-123")


def test_existing_public_subnet_is_accepted_without_network_mutations():
    client = boto3.client(
        "ec2",
        region_name="ap-south-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    with Stubber(client) as stub:
        stub.add_response(
            "describe_subnets",
            {"Subnets": [{"SubnetId": "subnet-123", "VpcId": "vpc-123"}]},
            {"SubnetIds": ["subnet-123"]},
        )
        stub.add_response(
            "describe_route_tables",
            {
                "RouteTables": [
                    {
                        "Routes": [
                            {
                                "DestinationCidrBlock": "0.0.0.0/0",
                                "GatewayId": "igw-123",
                                "State": "active",
                            }
                        ]
                    }
                ]
            },
            {"Filters": [{"Name": "association.subnet-id", "Values": ["subnet-123"]}]},
        )
        assert network(client, "vpc-123", "subnet-123") == ("vpc-123", "subnet-123")
        stub.assert_no_pending_responses()
