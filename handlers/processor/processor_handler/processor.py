from io import BytesIO

import boto3

from common.keys import image_id_from_upload_key, processed_key, upload_key

from .image import convert_image_to_webp

s3 = boto3.client("s3")


def process_image(bucket: str, image_id: str):
    s3_object = s3.get_object(Bucket=bucket, Key=upload_key(image_id))
    data: bytes = s3_object["Body"].read()
    stuff = BytesIO(data)
    resized_buffer = convert_image_to_webp(stuff)

    s3.put_object(
        Bucket=bucket,
        Key=processed_key(image_id_from_upload_key(image_id)),
        Body=resized_buffer,
        ContentType="image/webp",
    )
