import io
import json
import uuid

from identities import TEST_ISSUER, TEST_SUBJECT
from PIL import Image

from common.keys import upload_key

# Pydantic expects a lot more fields than just passing in route event shapes, so specify everything
# based off same events
# https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html#example-standard-queue-message-event
# https://docs.aws.amazon.com/AmazonS3/latest/userguide/ev-events.html#ev-events-list


def make_s3_put_event(
    key: str | None = None, size: int = 215904, bucket: str = "my-bucket"
) -> dict:
    key = key or upload_key(str(uuid.uuid4()))
    return {
        "version": "0",
        "id": str(uuid.uuid4()),
        "detail-type": "Object Created",
        "source": "aws.s3",
        "account": "123456789012",
        "time": "2026-11-27T21:47:47Z",
        "region": "eu-west-1",
        "resources": [f"arn:aws:s3:::{bucket}"],
        "detail": {
            "version": "0",
            "event-version": "1.2",
            "bucket": {"name": bucket},
            "object": {"key": key, "size": size},
            "request-id": "REQ",
            "requester": "123456789012",
            "reason": "PutObject",
        },
    }


def make_sqs_record(body: dict | str, message_id: str | None = None) -> dict:
    return {
        "messageId": message_id or str(uuid.uuid4()),
        "receiptHandle": "receipt-handle",
        "body": body if isinstance(body, str) else json.dumps(body),
        "attributes": {
            "ApproximateReceiveCount": "1",
            "SentTimestamp": "1545082649183",
            "SenderId": "SENDER",
            "ApproximateFirstReceiveTimestamp": "1545082649185",
        },
        "messageAttributes": {},
        "md5OfBody": "md5",
        "eventSource": "aws:sqs",
        "eventSourceARN": "arn:aws:sqs:eu-west-1:123456789012:my-queue",
        "awsRegion": "eu-west-1",
    }


def make_sqs_event(*bodies: dict | str) -> dict:
    return {
        "Records": [
            make_sqs_record(body, message_id=f"m{i}")
            for i, body in enumerate(bodies, 1)
        ]
    }


def make_http_api_event(
    method: str = "GET", path: str = "/", body: dict | None = None
) -> dict:
    """A minimal API Gateway HTTP API (payload v2) event.

    https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html
    """
    event = {
        "version": "2.0",
        "routeKey": "ANY /{proxy+}",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {},
        "requestContext": {
            "http": {"method": method, "path": path},
            "requestId": "request-id",
            "stage": "$default",
            "authorizer": {
                "jwt": {
                    "claims": {"iss": TEST_ISSUER, "sub": TEST_SUBJECT},
                }
            },
        },
        "isBase64Encoded": False,
    }
    if body is not None:
        event["body"] = json.dumps(body)
    return event


def make_image(size=(1200, 800), fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return buf.getvalue()
