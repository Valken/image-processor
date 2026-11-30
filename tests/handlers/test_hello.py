from hello_handler.handler import handler

from .builders import make_http_api_event


def test_get_root_returns_hello(lambda_context) -> None:
    response = handler(make_http_api_event("GET", "/"), lambda_context)
    assert response["statusCode"] == 200
    assert response["body"] == "Hello from image-processor"


def test_unknown_route_returns_404(lambda_context) -> None:
    response = handler(make_http_api_event("GET", "/nope"), lambda_context)
    assert response["statusCode"] == 404
