import os
import uuid

import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.exceptions import NotFoundError
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from common.keys import upload_key
from common.store import ImageRecordStore

tracer = Tracer()
logger = Logger()
app = APIGatewayHttpResolver()
bucket_name = os.environ["IMAGE_BUCKET"]
s3_client = boto3.client("s3")
dynamodb_client = boto3.client("dynamodb")
table_name = os.environ["IMAGE_RECORDS_TABLE"]
image_record_store = ImageRecordStore(dynamodb_client, table_name)


@app.get("/")
@tracer.capture_method
def get_todos():
    return "Hello from image-processor"


@app.post("/upload")
@tracer.capture_method
def post_upload():
    image_id = str(uuid.uuid4())
    image_record_store.create(image_id=image_id)
    response = s3_client.generate_presigned_url(
        "put_object",
        Params={"Bucket": bucket_name, "Key": upload_key(image_id)},
        ExpiresIn=15 * 60,
    )
    return {"image_id": image_id, "upload_url": response}, 201


@app.get("/status/<image_id>")
@tracer.capture_method
def get_status(image_id):
    image_record = image_record_store.get(image_id)
    if image_record is None:
        raise NotFoundError(f"No image with id {image_id}")
    return image_record


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
def handler(event: dict, context: LambdaContext) -> dict:
    return app.resolve(event, context)
