from collections.abc import Mapping
from typing import Any

from boto3.dynamodb.types import TypeDeserializer, TypeSerializer

from .models import Status

# Allowed status changes:
#   pending    -> processing, complete, failed
#   processing -> processing (a retry), complete, failed
#   complete, failed: final
#
# Stored inverted, because the DynamoDB condition needs it that way: for each
# new status, the statuses the record may currently have.
# PENDING is missing on purpose: only create() sets it.
ALLOWED_FROM: dict[Status, tuple[Status, ...]] = {
    Status.PROCESSING: (Status.PENDING, Status.PROCESSING),
    Status.COMPLETE: (Status.PENDING, Status.PROCESSING),
    Status.FAILED: (Status.PENDING, Status.PROCESSING),
}


def dynamo_to_python(dynamo_object: dict) -> dict:
    deserializer = TypeDeserializer()
    return {k: deserializer.deserialize(v) for k, v in dynamo_object.items()}


def python_to_dynamo(python_object: dict) -> dict:
    serializer = TypeSerializer()
    return {k: serializer.serialize(v) for k, v in python_object.items()}


class ImageRecordStore:
    def __init__(self, client, table_name) -> None:
        self.client = client
        self.table_name = table_name

    def create(self, image_id: str, owner: str) -> None:
        record = {"image_id": image_id, "status": "pending", "owner": owner}
        self.client.put_item(
            TableName=self.table_name,
            Item=python_to_dynamo(record),
            ConditionExpression="attribute_not_exists(image_id)",
        )

    def get(self, image_id: str) -> dict | None:
        response = self.client.get_item(
            TableName=self.table_name,
            Key=python_to_dynamo({"image_id": image_id}),
            ConsistentRead=True,  # Uploader could start polling for status right away and get a 404 otherwise
        )
        return dynamo_to_python(response["Item"]) if "Item" in response else None

    def mark_processing(self, image_id: str) -> bool:
        return self._update_status(image_id, Status.PROCESSING)

    def mark_complete(self, image_id: str) -> bool:
        return self._update_status(image_id, Status.COMPLETE)

    def mark_failed(self, image_id: str, reason: str) -> bool:
        return self._update_status(image_id, Status.FAILED, {"failure_reason": reason})

    def _update_status(
        self, image_id: str, new_status: Status, extra: Mapping[str, Any] | None = None
    ) -> bool:
        allowed_from = ALLOWED_FROM.get(new_status)
        if not allowed_from:
            raise ValueError(f"No valid transition to {new_status}")

        extra = extra or {}
        names = {"#status": "status"}
        values = {":new_status": new_status.value}
        set_clauses = ["#status = :new_status"]
        for i, (attr, value) in enumerate(extra.items()):
            names[f"#extra{i}"] = attr
            values[f":extra{i}"] = value
            set_clauses.append(f"#extra{i} = :extra{i}")

        from_values = {f":from_{i}": s.value for i, s in enumerate(allowed_from)}
        try:
            self.client.update_item(
                TableName=self.table_name,
                Key=python_to_dynamo({"image_id": image_id}),
                UpdateExpression="SET " + ", ".join(set_clauses),
                ConditionExpression=f"attribute_exists(image_id) AND #status IN ({', '.join(from_values)})",
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=python_to_dynamo({**values, **from_values}),
            )
        except self.client.exceptions.ConditionalCheckFailedException:
            return False
        return True
