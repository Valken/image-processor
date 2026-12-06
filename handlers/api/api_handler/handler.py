import os
import uuid

import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler import (
    APIGatewayHttpResolver,
    Response,
    content_types,
)
from aws_lambda_powertools.event_handler.exceptions import NotFoundError
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.data_classes import APIGatewayProxyEventV2
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.config import Config

from common.keys import upload_key
from common.models import Status
from common.store import ImageRecordStore

from .models import StatusResponse, UploadRequest, UploadResponse

tracer = Tracer()
logger = Logger()
app = APIGatewayHttpResolver(enable_validation=True)
bucket_name = os.environ["IMAGE_BUCKET"]
s3_client = boto3.client(
    "s3", config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"})
)
dynamodb_client = boto3.client("dynamodb")
table_name = os.environ["IMAGE_RECORDS_TABLE"]
image_record_store = ImageRecordStore(dynamodb_client, table_name)
distribution_domain_name = os.environ["DISTRIBUTION_DOMAIN_NAME"]


def caller(event: APIGatewayProxyEventV2) -> str:
    claims = event.request_context.authorizer.jwt_claim
    issuer = claims["iss"]
    subject = claims["sub"]
    return f"{issuer}|{subject}"


@app.post("/upload")
@tracer.capture_method
def post_upload(upload_request: UploadRequest) -> Response[UploadResponse]:
    image_id = str(uuid.uuid4())
    image_record_store.create(image_id=image_id, owner=caller(app.current_event))
    upload_url = s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": bucket_name,
            "Key": upload_key(image_id),
            "ContentType": upload_request.content_type,
            "IfNoneMatch": "*",
        },
        ExpiresIn=15 * 60,
    )
    return Response(
        status_code=201,
        content_type=content_types.APPLICATION_JSON,
        body=UploadResponse(image_id=image_id, upload_url=upload_url),
    )


@app.get("/status/<image_id>")
@tracer.capture_method
def get_status(image_id) -> StatusResponse:
    image_record = image_record_store.get(image_id)
    if image_record is None:
        raise NotFoundError(f"No image with id {image_id}")
    record_owner = image_record.get("owner")
    current_caller = caller(app.current_event)
    if record_owner != current_caller:
        logger.warning(
            "Owner mismatch fetching status",
            extra={"owner": record_owner, "caller": current_caller},
        )
        raise NotFoundError(f"No image with id {image_id}")
    response = StatusResponse.model_validate(image_record)
    if response.status is Status.COMPLETE:
        response.image_url = (
            f"https://{distribution_domain_name}/{image_record['image_id']}"
        )
    return response


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
def handler(event: dict, context: LambdaContext) -> dict:
    return app.resolve(event, context)
