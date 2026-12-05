import uuid

import pytest

from common.models import Status


def test_image_store_creates_pending_record(store):
    image_id = str(uuid.uuid4())
    store.create(image_id)

    item = store.client.get_item(
        TableName=store.table_name, Key={"image_id": {"S": image_id}}
    )
    assert item["Item"]["image_id"] == {"S": image_id}
    assert item["Item"]["status"] == {"S": "pending"}


def test_image_store_duplicate_record_raises_exception(store):
    image_id = str(uuid.uuid4())
    store.create(image_id)

    with pytest.raises(store.client.exceptions.ConditionalCheckFailedException):
        store.create(image_id)


def test_image_store_marks_processing_status(store):
    image_id = str(uuid.uuid4())
    store.create(image_id)

    store.mark_processing(image_id)

    item = store.client.get_item(
        TableName=store.table_name, Key={"image_id": {"S": image_id}}
    )
    assert item["Item"]["status"] == {"S": "processing"}


def test_image_store_marks_failed_status(store):
    image_id = str(uuid.uuid4())
    store.create(image_id)

    store.mark_failed(image_id, "test failure")

    item = store.client.get_item(
        TableName=store.table_name, Key={"image_id": {"S": image_id}}
    )
    assert item["Item"]["status"] == {"S": "failed"}
    assert item["Item"]["failure_reason"] == {"S": "test failure"}


TRANSITIONS = [
    # (current,          new,               allowed)
    (Status.PENDING, Status.PROCESSING, True),
    (Status.PENDING, Status.COMPLETE, True),
    (Status.PROCESSING, Status.PROCESSING, True),  # a retry
    (Status.PROCESSING, Status.COMPLETE, True),
    (Status.COMPLETE, Status.PROCESSING, False),  # backwards
    (Status.COMPLETE, Status.COMPLETE, False),
    (Status.FAILED, Status.PROCESSING, False),
    (Status.FAILED, Status.COMPLETE, False),
]


def put_record(store, image_id, status):
    store.client.put_item(
        TableName=store.table_name,
        Item={"image_id": {"S": image_id}, "status": {"S": status}},
    )


@pytest.mark.parametrize(("current", "new", "allowed"), TRANSITIONS)
def test_status_transitions(store, current, new, allowed):
    image_id = str(uuid.uuid4())
    put_record(store, image_id, current)

    changed = getattr(store, f"mark_{new}")(image_id)

    assert changed is allowed
    assert store.get(image_id)["status"] == (new if allowed else current)
