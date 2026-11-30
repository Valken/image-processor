import os
from dataclasses import dataclass

import pytest

os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "eu-west-1"
os.environ["POWERTOOLS_METRICS_NAMESPACE"] = "ImageProcessor"
os.environ["IMAGE_BUCKET"] = "test-bucket"
os.environ["IMAGE_BUCKET"] = "test-bucket"
os.environ["IMAGE_RECORDS_TABLE"] = "test-table"


@dataclass
class FakeLambdaContext:
    function_name: str = "test"
    invoked_function_arn: str = "arn:aws:lambda:us-east-1:123456789012:function:test"
    memory_limit_in_mb: int = 128
    aws_request_id: str = "12345678-1234-5678-1234-567812345678"


@pytest.fixture()
def lambda_context():
    return FakeLambdaContext()
