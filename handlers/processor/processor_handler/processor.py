from io import BytesIO

import boto3

from .image import convert_image_to_webp

s3 = boto3.client("s3")


def process_image(bucket: str, key: str):
    s3_object = s3.get_object(Bucket=bucket, Key=key)
    data: bytes = s3_object["Body"].read()
    stuff = BytesIO(data)
    resized_buffer = convert_image_to_webp(stuff)

    s3.put_object(
        Bucket=bucket,
        Key="processed/resized_image.webp",
        Body=resized_buffer,
        ContentType="image/webp",
    )
