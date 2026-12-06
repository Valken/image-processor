import os
import uuid

import boto3
import pytest
from moto import mock_aws

from common.store import ImageRecordStore

os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "eu-west-1"
os.environ["POWERTOOLS_METRICS_NAMESPACE"] = "ImageProcessor"
os.environ["IMAGE_BUCKET"] = "test-bucket"
os.environ["IMAGE_RECORDS_TABLE"] = "test-table"
os.environ["DISTRIBUTION_DOMAIN_NAME"] = "test.cloudfront.test"

TEST_ISSUER = "https://issuer./"
TEST_SUBJECT = "test-client"
TEST_OWNER = f"{TEST_ISSUER}|{TEST_SUBJECT}"


@pytest.fixture
def store():
    with mock_aws():
        client = boto3.client("dynamodb", region_name="eu-west-1")
        table_name = os.environ["IMAGE_RECORDS_TABLE"]
        client.create_table(
            TableName=table_name,
            KeySchema=[{"AttributeName": "image_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "image_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield ImageRecordStore(client, table_name)


@pytest.fixture
def new_record(store):
    """Create a pending record; returns its image_id."""

    def create(image_id: str | None = None, owner: str = TEST_OWNER) -> str:
        image_id = image_id or str(uuid.uuid4())
        store.create(image_id, owner=owner)
        return image_id

    return create
