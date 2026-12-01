from dataclasses import dataclass

import pytest


@dataclass
class FakeLambdaContext:
    function_name: str = "test"
    invoked_function_arn: str = "arn:aws:lambda:us-east-1:123456789012:function:test"
    memory_limit_in_mb: int = 128
    aws_request_id: str = "12345678-1234-5678-1234-567812345678"


@pytest.fixture()
def lambda_context():
    return FakeLambdaContext()
