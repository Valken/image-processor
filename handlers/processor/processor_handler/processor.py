import os
from io import BytesIO

import boto3

from common.keys import processed_key, upload_key
from common.store import ImageRecordStore

from .image import convert_image_to_webp

s3 = boto3.client("s3")
dynamodb = boto3.client("dynamodb")
table_name = os.environ["IMAGE_RECORDS_TABLE"]
image_records = ImageRecordStore(dynamodb, table_name)


def process_image(bucket: str, image_id: str):
    image_records.mark_processing(image_id)
    s3_object = s3.get_object(Bucket=bucket, Key=upload_key(image_id))
    data: bytes = s3_object["Body"].read()
    stuff = BytesIO(data)
    resized_buffer = convert_image_to_webp(stuff)

    s3.put_object(
        Bucket=bucket,
        Key=processed_key(image_id),
        Body=resized_buffer,
        ContentType="image/webp",
    )
    image_records.mark_complete(image_id)
