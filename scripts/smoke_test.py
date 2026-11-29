import argparse
import io
import sys
import time
import uuid

import boto3
from botocore.exceptions import WaiterError
from PIL import Image

from common.keys import processed_key, upload_key


def make_image(size=(1200, 800), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return buf.getvalue()


parser = argparse.ArgumentParser()
parser.add_argument("--environment", required=True, choices=["dev"])
parser.add_argument("--profile")
args = parser.parse_args()

session = boto3.Session(profile_name=args.profile)
cfn = session.client("cloudformation")

bucket = cfn.describe_stack_resource(
    StackName=f"image-processor-infra-{args.environment}",
    LogicalResourceId="ImageBucket97210811",
)["StackResourceDetail"]["PhysicalResourceId"]

image_id = str(uuid.uuid4())

s3 = session.client("s3")

start = time.monotonic()
try:
    s3.put_object(
        Bucket=bucket,
        Key=upload_key(image_id),
        Body=make_image(),
        ContentType="image/jpeg",
    )

    s3.get_waiter("object_exists").wait(
        Bucket=bucket,
        Key=processed_key(image_id),
        WaiterConfig={"Delay": 1, "MaxAttempts": 60},  # about a minute
    )
    print(f"Processed in {time.monotonic() - start:.1f}s")

    processed_image = s3.get_object(Bucket=bucket, Key=processed_key(image_id))
    if processed_image["ContentType"] != "image/webp":
        sys.exit(f"Unexpected content type: {processed_image['ContentType']}")

    buffer = io.BytesIO(processed_image["Body"].read())
    image = Image.open(buffer)

    if image.format != "WEBP" or image.width != 400:
        sys.exit(f"Unexpected output: {image.format} {image.size}")

except WaiterError:
    sys.exit(
        f"No output at {processed_key(image_id)} after ~60s. Check:\n"
        "  - the EventBridge rule's MatchedEvents metric\n"
        "  - the dead-letter queue\n"
        "  - the processor's log group (the one UvPythonFunction creates)"
    )
finally:
    s3.delete_object(Bucket=bucket, Key=upload_key(image_id))
    s3.delete_object(Bucket=bucket, Key=processed_key(image_id))
