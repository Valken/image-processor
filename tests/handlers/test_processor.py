import uuid

import pytest

import processor_handler.handler as handler_module
from common.keys import upload_key
from processor_handler.handler import handler
from processor_handler.image import InvalidImageError

from .builders import make_s3_put_event, make_sqs_event


@pytest.fixture(autouse=True)
def processed_images(monkeypatch):
    calls = []

    def fake_process_image(bucket: str, image_id: str) -> None:
        calls.append(image_id)

    monkeypatch.setattr(handler_module, "process_image", fake_process_image)
    return calls


def test_only_malformed_message_is_reported_as_failure(
    processed_images, lambda_context
):
    event = make_sqs_event(make_s3_put_event(), "nope")
    assert handler(event, lambda_context) == {
        "batchItemFailures": [{"itemIdentifier": "m2"}]
    }


def test_all_messages_are_successful(processed_images, lambda_context):
    event = make_sqs_event(make_s3_put_event(), make_s3_put_event())
    result = handler(event, lambda_context)
    assert len(processed_images) == len(event["Records"])
    assert result == {"batchItemFailures": []}


def test_every_failed_message_is_reported_when_whole_batch_fails(
    processed_images, lambda_context
):
    event = make_sqs_event("{}", "nope")
    result = handler(event, lambda_context)
    assert result == {
        "batchItemFailures": [{"itemIdentifier": "m1"}, {"itemIdentifier": "m2"}]
    }


def test_invalid_keys_are_not_processed(processed_images, lambda_context):
    image_id = str(uuid.uuid4())
    event = make_sqs_event(
        make_s3_put_event(upload_key(image_id)),
        make_s3_put_event("fake/image.png"),
        make_s3_put_event("no_prefix.jpg"),
    )
    result = handler(event, lambda_context)
    assert processed_images == [image_id]
    assert result == {
        "batchItemFailures": []
    }  # No failures because we want these messages out of the queue


def test_invalid_images_are_not_retried(monkeypatch, lambda_context):
    def fake_process_image(bucket: str, image_id: str):
        raise InvalidImageError("unsupported or corrupted image")

    monkeypatch.setattr(handler_module, "process_image", fake_process_image)

    event = make_sqs_event(make_s3_put_event())
    assert handler(event, lambda_context) == {"batchItemFailures": []}
