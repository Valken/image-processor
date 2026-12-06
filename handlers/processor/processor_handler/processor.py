import os
from io import BytesIO

import boto3
from aws_lambda_powertools import Logger, Metrics
from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from common.keys import processed_key, upload_key
from common.store import ImageRecordStore

from .image import InvalidImageError, convert_image_to_webp

logger = Logger(child=True)
metrics = Metrics()
s3 = boto3.client("s3")
dynamodb = boto3.client("dynamodb")
table_name = os.environ["IMAGE_RECORDS_TABLE"]
image_records = ImageRecordStore(dynamodb, table_name)


def process_image(bucket: str, image_id: str):
    claimed = image_records.mark_processing(image_id)
    if not claimed:
        logger.info(
            "Image already final or unknown, skipping", extra={"image_id": image_id}
        )
        return

    try:
        s3_object = s3.get_object(Bucket=bucket, Key=upload_key(image_id))
    except ClientError as e:
        if e.response["Error"]["Code"] != "NoSuchKey":
            raise
        image_records.mark_failed(image_id, reason="image not found")
        logger.warning("Upload missing; marking failed", extra={"image_id": image_id})
        raise InvalidImageError(f"Image with id {image_id} does not exist") from e

    data: bytes = s3_object["Body"].read()
    stuff = BytesIO(data)

    try:
        resized_buffer = convert_image_to_webp(stuff)
    except InvalidImageError as e:
        logger.exception("Image conversion failed", extra={"image_id": image_id})
        image_records.mark_failed(image_id, reason=str(e))
        raise

    s3.put_object(
        Bucket=bucket,
        Key=processed_key(image_id),
        Body=resized_buffer,
        ContentType="image/webp",
    )
    completed = image_records.mark_complete(image_id)
    if not completed:
        logger.warning("Status changed during processing; not marking complete")
        metrics.add_metric(name="LostCompleteRace", unit=MetricUnit.Count, value=1)
