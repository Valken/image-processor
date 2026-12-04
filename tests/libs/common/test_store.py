import uuid

import pytest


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


def test_image_store_status_does_not_go_backwards(store):
    image_id = str(uuid.uuid4())
    store.create(image_id)

    to_complete = store.mark_complete(image_id)
    to_pending = store.mark_complete(image_id)

    assert to_complete == True
    assert to_pending == False
