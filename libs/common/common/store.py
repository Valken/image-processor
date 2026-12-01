from boto3.dynamodb.types import TypeDeserializer, TypeSerializer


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

    def create_record(self, image_id: str) -> None:
        record = {"image_id": image_id, "status": "pending"}
        self.client.put_item(
            TableName=self.table_name,
            Item=python_to_dynamo(record),
            ConditionExpression="attribute_not_exists(image_id)",
        )

    def mark_processing(self, image_id: str) -> None:
        self._update_status(image_id, "processing")

    def mark_complete(self, image_id: str) -> None:
        self._update_status(image_id, "complete")

    def _update_status(self, image_id: str, status: str) -> None:
        self.client.update_item(
            TableName=self.table_name,
            Key=python_to_dynamo({"image_id": image_id}),
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues=python_to_dynamo({":status": status}),
        )
