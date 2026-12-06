import json
from urllib.parse import parse_qs, urlparse

from api_handler.handler import handler

from .builders import make_http_api_event


def test_unknown_route_returns_404(lambda_context) -> None:
    response = handler(make_http_api_event("GET", "/nope"), lambda_context)
    assert response["statusCode"] == 404


def test_status_returns_pending_record(lambda_context, store):
    store.create("abc")
    event = make_http_api_event("GET", "/status/abc")

    response = handler(event, lambda_context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "pending"


def test_status_returns_image_url_when_complete(lambda_context, store):
    store.create("abc")
    store.mark_complete("abc")
    event = make_http_api_event("GET", "/status/abc")

    response = handler(event, lambda_context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["status"] == "complete"
    assert (
        json.loads(response["body"])["image_url"] == "https://test.cloudfront.test/abc"
    )


def test_upload_url_is_sigv4_regional(lambda_context, store):
    event = make_http_api_event("POST", "/upload", body={"content_type": "image/jpeg"})
    upload_url = json.loads(handler(event, lambda_context)["body"])["upload_url"]

    parsed = urlparse(upload_url)
    assert parsed.hostname.endswith(".s3.eu-west-1.amazonaws.com")
    assert parse_qs(parsed.query)["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
