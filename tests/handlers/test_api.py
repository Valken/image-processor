import json
import uuid
from urllib.parse import parse_qs, urlparse

from identities import TEST_OWNER

from api_handler.handler import handler

from .builders import make_http_api_event


def test_unknown_route_returns_404(lambda_context) -> None:
    response = handler(make_http_api_event("GET", "/nope"), lambda_context)
    assert response["statusCode"] == 404


def test_status_returns_pending_record(lambda_context, new_record):
    image_id = new_record()
    event = make_http_api_event("GET", f"/status/{image_id}")

    response = handler(event, lambda_context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "pending"


def test_status_returns_not_found_if_different_owner(lambda_context, new_record):
    image_id = new_record(owner="nobody")
    event = make_http_api_event("GET", f"/status/{image_id}")

    response = handler(event, lambda_context)

    assert response["statusCode"] == 404


def test_status_returns_image_url_when_complete(lambda_context, store, new_record):
    image_id = new_record()
    store.mark_complete(image_id)
    event = make_http_api_event("GET", f"/status/{image_id}")

    response = handler(event, lambda_context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "complete"
    assert (
        json.loads(response["body"])["image_url"]
        == f"https://test.cloudfront.test/{image_id}"
    )


def test_record_with_no_owner_returns_not_found(lambda_context, store):
    image_id = str(uuid.uuid4())
    store.client.put_item(
        TableName=store.table_name,
        Item={"image_id": {"S": image_id}, "status": {"S": "pending"}},
    )
    event = make_http_api_event("GET", f"/status/{image_id}")

    response = handler(event, lambda_context)
    assert response["statusCode"] == 404


def test_upload_saves_caller_as_owner(lambda_context, store):
    event = make_http_api_event("POST", "/upload", body={"content_type": "image/jpeg"})
    response = handler(event, lambda_context)
    response_body = json.loads(response["body"])

    image_record = store.get(response_body["image_id"])

    assert response["statusCode"] == 201
    assert image_record["owner"] == TEST_OWNER


def test_upload_url_is_sigv4_regional(lambda_context, store):
    event = make_http_api_event("POST", "/upload", body={"content_type": "image/jpeg"})
    upload_url = json.loads(handler(event, lambda_context)["body"])["upload_url"]

    parsed = urlparse(upload_url)
    assert parsed.hostname.endswith(".s3.eu-west-1.amazonaws.com")
    assert parse_qs(parsed.query)["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert "if-none-match" in parse_qs(parsed.query)["X-Amz-SignedHeaders"][0].split(
        ";"
    )
