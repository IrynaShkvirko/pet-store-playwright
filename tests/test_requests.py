import pytest
from openapi_core.exceptions import OpenAPIError

from api.requests import ApiError
from api.requests import redact
from api.requests import send
from api.requests import validate_response
from config.settings import settings

SPEC = {
    "swagger": "2.0",
    "basePath": "/v2",
    "info": {"title": "pets", "version": "1"},
    "paths": {
        "/pet/{petId}": {
            "get": {
                "parameters": [
                    {"name": "petId", "in": "path", "required": True, "type": "integer"},
                ],
                "responses": {
                    "200": {
                        "description": "ok",
                        "schema": {
                            "type": "object",
                            "required": ["id"],
                            "properties": {"id": {"type": "integer"}},
                        },
                    }
                },
            }
        }
    },
}


def test_response_matching_schema_passes():
    prefix = settings.petstore_api_prefix_path
    validate_response(
        method="GET",
        request_url=f"https://example.test{prefix}/pet/1",
        status_code=200,
        body=b'{"id": 1}',
        spec=SPEC,
    )


def test_response_missing_required_field_fails():
    prefix = settings.petstore_api_prefix_path
    with pytest.raises(OpenAPIError):
        validate_response(
            method="GET",
            request_url=f"https://example.test{prefix}/pet/1",
            status_code=200,
            body=b"{}",
            spec=SPEC,
        )


def test_redact_masks_secrets_at_any_depth():
    data = {"username": "u", "password": "p", "items": [{"token": "t", "name": "n"}]}
    assert redact(data) == {"username": "u", "password": "***", "items": [{"token": "***", "name": "n"}]}
    assert data["password"] == "p", "original must not be modified"


class _FakeResponse:
    def __init__(self, status: int):
        self.status = status
        self.url = "https://example.test/v2/pet/1"
        self.headers = {"content-type": "application/json"}

    def body(self) -> bytes:
        return b'{"id": 1}'


class _FakeContext:
    """Stands in for Playwright's APIRequestContext, answering with the given statuses in order."""

    def __init__(self, *statuses: int):
        self.statuses = list(statuses)
        self.calls = 0

    def fetch(self, url, **options):
        self.calls += 1
        return _FakeResponse(self.statuses.pop(0))


def test_get_is_retried_on_500(monkeypatch):
    monkeypatch.setattr("api.requests.time.sleep", lambda seconds: None)
    context = _FakeContext(500, 500, 200)
    assert send(context, "pet/1", validate=False).body == {"id": 1}
    assert context.calls == 3


def test_writes_are_not_retried_and_retries_give_up(monkeypatch):
    monkeypatch.setattr("api.requests.time.sleep", lambda seconds: None)
    post = _FakeContext(500)
    with pytest.raises(ApiError):
        send(post, "pet", method="POST", json_body={}, validate=False)
    assert post.calls == 1

    get = _FakeContext(*[500] * 5)
    with pytest.raises(ApiError):
        send(get, "pet/1", validate=False)
    assert get.calls == 5
