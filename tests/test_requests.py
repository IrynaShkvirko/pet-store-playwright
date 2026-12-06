import pytest
from openapi_core.exceptions import OpenAPIError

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


def testredact_masks_secrets_at_any_depth():
    from api.requests import redact

    data = {"username": "u", "password": "p", "items": [{"token": "t", "name": "n"}]}
    assert redact(data) == {"username": "u", "password": "***", "items": [{"token": "***", "name": "n"}]}
    assert data["password"] == "p", "original must not be modified"
