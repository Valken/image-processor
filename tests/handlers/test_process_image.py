import io
import uuid

import boto3
import pytest
from moto import mock_aws
from PIL import Image

import processor_handler.processor as processor_module
from common.keys import processed_key, upload_key
from processor_handler.processor import process_image

BUCKET = "test-image-bucket"


@pytest.fixture
def s3(monkeypatch):
    with mock_aws():
        client = boto3.client("s3", region_name="eu-west-1")
        client.create_bucket(
            Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "eu-west-1"}
        )
        monkeypatch.setattr(processor_module, "s3", client)
        yield client


def make_image(size=(1200, 800), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return buf.getvalue()


def test_upload_is_resized_to_webp(s3):
    image_id = str(uuid.uuid4())
    s3.put_object(
        Bucket=BUCKET,
        Key=upload_key(image_id),
        Body=make_image(),
        ContentType="image/jpeg",
    )

    process_image(BUCKET, image_id)

    output = s3.get_object(Bucket=BUCKET, Key=processed_key(image_id))
    image = Image.open(io.BytesIO(output["Body"].read()))
    original = s3.head_object(Bucket=BUCKET, Key=upload_key(image_id))

    assert output["ContentType"] == "image/webp"
    assert image.format == "WEBP"
    assert image.width == 400
    assert original["ContentType"] == "image/jpeg"
