"""End-to-end smoke test against a deployed environment, through the API.

POST /upload -> PUT to the presigned URL -> poll GET /status -> fetch the
processed image from CloudFront.
"""

import argparse
import io
import json
import sys
import time
import urllib.error
import urllib.request

import boto3
from PIL import Image

from common.keys import processed_key, upload_key

CONTENT_TYPE = "image/jpeg"
POLL_ATTEMPTS = 60  # one second apart, so about a minute


def make_image(size=(1200, 800), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return buf.getvalue()


def request(
    method: str,
    url: str,
    *,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, bytes, dict[str, str]]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, response.read(), dict(response.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers)


def stack_resource(cfn, stack_name: str, resource_type: str) -> str:
    resources = cfn.describe_stack_resources(StackName=stack_name)["StackResources"]
    matches = [r for r in resources if r["ResourceType"] == resource_type]
    if len(matches) != 1:
        sys.exit(f"Expected one {resource_type} in {stack_name}, found {len(matches)}")
    return matches[0]["PhysicalResourceId"]


parser = argparse.ArgumentParser()
parser.add_argument("--environment", required=True, choices=["dev"])
parser.add_argument("--token", required=True, help="JWT access token for the API")
parser.add_argument("--profile")
parser.add_argument("--api-url", help="defaults to the HTTP API in the service stack")
args = parser.parse_args()

session = boto3.Session(profile_name=args.profile)
cfn = session.client("cloudformation")
s3 = session.client("s3")

infra_stack = f"image-processor-infra-{args.environment}"
bucket = stack_resource(cfn, infra_stack, "AWS::S3::Bucket")
distribution_id = stack_resource(cfn, infra_stack, "AWS::CloudFront::Distribution")
distribution_domain = session.client("cloudfront").get_distribution(Id=distribution_id)[
    "Distribution"
]["DomainName"]
api_url = args.api_url or (
    "https://"
    + stack_resource(
        cfn, f"image-processor-service-{args.environment}", "AWS::ApiGatewayV2::Api"
    )
    + f".execute-api.{session.region_name}.amazonaws.com"
)
auth = {"Authorization": f"Bearer {args.token}"}
image = make_image()

status, body, _ = request(
    "POST",
    f"{api_url}/upload",
    body=json.dumps({"content_type": CONTENT_TYPE, "size": len(image)}).encode(),
    headers={**auth, "Content-Type": "application/json"},
)
if status != 201:
    sys.exit(f"POST /upload returned {status}: {body.decode()}")
upload = json.loads(body)
image_id = upload["image_id"]
print(f"Created {image_id}")

start = time.monotonic()
try:
    # The Content-Type is signed into the URL, so it must match exactly.
    put_headers = {"Content-Type": CONTENT_TYPE, "If-None-Match": "*"}
    status, body, _ = request(
        "PUT",
        upload["upload_url"],
        body=image,
        headers=put_headers,
    )
    if status != 200:
        sys.exit(f"Presigned PUT returned {status}: {body.decode()}")

    # Write-once: a second upload to the same key must be refused.
    status, _, _ = request("PUT", upload["upload_url"], body=image, headers=put_headers)
    if status != 412:
        sys.exit(
            f"Second PUT returned {status}, expected 412 (upload isn't write-once)"
        )

    for _ in range(POLL_ATTEMPTS):
        status, body, _ = request("GET", f"{api_url}/status/{image_id}", headers=auth)
        if status != 200:
            sys.exit(f"GET /status returned {status}: {body.decode()}")
        record = json.loads(body)
        if record["status"] in ("complete", "failed"):
            break
        time.sleep(1)
    else:
        sys.exit(
            f"Still {record['status']!r} after ~{POLL_ATTEMPTS}s. Check:\n"
            "  - the EventBridge rule's MatchedEvents metric\n"
            "  - the dead-letter queue\n"
            "  - the processor's log group (the one UvPythonFunction creates)"
        )

    if record["status"] == "failed":
        sys.exit(f"Processing failed: {record.get('failure_reason')}")
    print(f"Processed in {time.monotonic() - start:.1f}s")

    image_url = f"https://{distribution_domain}/{image_id}"
    if record.get("image_url") != image_url:
        sys.exit(
            f"API returned image_url {record.get('image_url')!r}, expected {image_url!r}"
        )

    status, body, headers = request("GET", image_url)
    if status != 200:
        sys.exit(f"GET {image_url} returned {status}")
    if headers.get("Content-Type") != "image/webp":
        sys.exit(f"Unexpected content type: {headers.get('Content-Type')}")

    processed = Image.open(io.BytesIO(body))
    if processed.format != "WEBP" or processed.width != 400:
        sys.exit(f"Unexpected output: {processed.format} {processed.size}")
    print(f"OK: {image_url}")

finally:
    s3.delete_object(Bucket=bucket, Key=upload_key(image_id))
    s3.delete_object(Bucket=bucket, Key=processed_key(image_id))
