import io
import uuid

import boto3
import pytest
from botocore.exceptions import ClientError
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


@pytest.fixture(autouse=True)
def image_records(monkeypatch, store):
    monkeypatch.setattr(processor_module, "image_records", store)
    return store


def make_image(size=(1200, 800), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return buf.getvalue()


def test_upload_is_resized_to_webp(s3, store):
    image_id = str(uuid.uuid4())
    store.create_record(image_id)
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
    image_record = store.client.get_item(
        TableName=store.table_name, Key={"image_id": {"S": image_id}}
    )

    assert output["ContentType"] == "image/webp"
    assert image.format == "WEBP"
    assert image.width == 400
    assert original["ContentType"] == "image/jpeg"
    assert image_record["Item"]["status"] == {"S": "complete"}


# Another placeholder since I'm still deciding what to do on these ging of error
# This one feels permanent, if the file's not there will it ever be there?
def test_missing_upload_raises_error(s3, store):
    image_id = str(uuid.uuid4())
    store.create_record(image_id)

    with pytest.raises(ClientError) as exc:
        process_image(BUCKET, image_id)
    assert exc.value.response["Error"]["Code"] == "NoSuchKey"
    assert exc.value.operation_name == "GetObject"


# Two kinds of conversion failure, once process_image handles them:
# - PermanentImageError (bad image): mark the status `failed` with a reason, return normally, don't retry.
# - Anything else (e.g. OSError from a bug, MemoryError): propagate, so it's retried and ends in the DLQ.
# Today every error propagates; this test covers the second case.
def test_conversion_error_propagates(monkeypatch, s3, store):
    def fake_convert_image_to_webp(_data):
        raise OSError("simulated")

    monkeypatch.setattr(
        processor_module, "convert_image_to_webp", fake_convert_image_to_webp
    )
    image_id = str(uuid.uuid4())
    store.create_record(image_id)

    s3.put_object(
        Bucket=BUCKET,
        Key=upload_key(image_id),
        Body=make_image(),
        ContentType="image/jpeg",
    )

    with pytest.raises(OSError, match="simulated"):
        process_image(BUCKET, image_id)

    with pytest.raises(ClientError) as exc:
        s3.head_object(Bucket=BUCKET, Key=processed_key(image_id))
    assert exc.value.response["Error"]["Code"] == "404"
