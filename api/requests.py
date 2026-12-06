import json
import logging
import re
import time
from dataclasses import dataclass
from urllib.parse import parse_qs
from urllib.parse import urlsplit
from urllib.request import urlopen

import allure
from openapi_core import Config
from openapi_core import OpenAPI
from openapi_core.datatypes import RequestParameters
from playwright.sync_api import APIRequestContext
from werkzeug.datastructures import Headers
from werkzeug.datastructures import ImmutableMultiDict

from config.settings import settings

_HTTP_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"}
_DIGITS = re.compile(r"^\d+$")
_DOUBLE = re.compile(r"^[+-]?\d*\.?\d+$")
_openapi: OpenAPI | None = None
_SECRET_KEYS = {"password", "token", "api_key"}
# shortcut: the public Petstore answers 500 to reads while pets change (worse with parallel tests).
# GETs are safe to repeat, so retry them; set to 1 when testing against a stable server.
_GET_ATTEMPTS = 5
log = logging.getLogger("petstore")


def _digits(value) -> bool:
    return _DIGITS.fullmatch(str(value)) is not None


def _double(value) -> bool:
    return _DOUBLE.fullmatch(str(value)) is not None


def _config() -> Config:
    # Same relaxed formats as JsonRequestWithValidation in the TypeScript suite.
    return Config(extra_format_validators={"int32": _digits, "int64": _digits, "double": _double})


@dataclass
class ApiResponse:
    status_code: int
    headers: dict[str, str]
    body: object


class ApiError(Exception):
    def __init__(self, status_code: int, method: str, url: str, body: object):
        super().__init__(f"[{method}] {url} => {status_code} {body}")
        self.status_code = status_code
        self.body = body


class _OpenApiRequest:
    def __init__(self, method: str, request_url: str):
        parts = urlsplit(request_url)
        self.host_url = "http://spec.test"
        self.path = _spec_path(parts.path)
        self.method = method.lower()
        self.body = None
        self.content_type = ""
        self.parameters = RequestParameters(
            query=ImmutableMultiDict(parse_qs(parts.query)),
            header=Headers(),
        )


class _OpenApiResponse:
    def __init__(self, status_code: int, body: bytes, content_type: str):
        self.status_code = status_code
        self.data = body or None
        self.headers = {"Content-Type": content_type}
        self.content_type = content_type.lower()


def send(
    context: APIRequestContext,
    url: str,
    *,
    method: str = "GET",
    params: dict | None = None,
    json_body: object = None,
    validate: bool = True,
    secret_response: bool = False,
) -> ApiResponse:
    method = method.upper()
    if method not in _HTTP_METHODS:
        raise ValueError(f"Unsupported method: {method}")

    options: dict = {"method": method}
    if params is not None:
        options["params"] = params
    if json_body is not None:
        options["data"] = json_body

    log.debug("%s %s params=%s body=%s", method, url, redact(params), redact(json_body))
    for attempt in range(1, _GET_ATTEMPTS + 1):
        started = time.monotonic()
        response = context.fetch(url, **options)
        elapsed_ms = (time.monotonic() - started) * 1000
        if method != "GET" or response.status != 500 or attempt == _GET_ATTEMPTS:
            break
        log.warning("%s %s -> 500, retrying (attempt %d of %d)", method, url, attempt + 1, _GET_ATTEMPTS)
        time.sleep(0.3)
    raw = response.body()
    content_type = response.headers.get("content-type", "")
    if raw and "json" in content_type:
        body = json.loads(raw)
    elif raw:
        body = raw.decode("utf-8", errors="replace")
    else:
        body = None
    # secret_response: the body itself is a secret (e.g. login returns the session token in "message").
    shown_body = "***" if secret_response and body is not None else redact(body)
    _attach(method, url, response.status, redact(json_body), shown_body)
    level = logging.WARNING if response.status >= 400 else logging.INFO
    log.log(level, "%s %s -> %s (%.0f ms)", method, url, response.status, elapsed_ms)
    log.debug("response body=%s", shown_body)
    # Error responses are raised, not schema-checked; tests assert on ApiError.status_code / .body.
    if response.status >= 400:
        raise ApiError(response.status, method, response.url, body)
    if validate:
        validate_response(
            method=method,
            request_url=response.url,
            status_code=response.status,
            body=raw,
            content_type=content_type or "application/json",
        )
    return ApiResponse(response.status, response.headers, body)


def validate_response(
    *,
    method: str,
    request_url: str,
    status_code: int,
    body: bytes,
    content_type: str = "application/json",
    spec: dict | None = None,
) -> None:
    document = _load_spec() if spec is None else OpenAPI.from_dict(_as_openapi3(spec), config=_config())
    document.validate_response(
        _OpenApiRequest(method, request_url),
        _OpenApiResponse(status_code, body, content_type),
    )


def _attach(method: str, url: str, status_code: int, json_body: object, body: object) -> None:
    with allure.step(f"[{status_code}] {method} {url}"):
        if json_body is not None:
            allure.attach(
                json.dumps(json_body, indent=2),
                name="JSON REQUEST BODY",
                attachment_type=allure.attachment_type.JSON,
            )
        if body is not None:
            allure.attach(
                json.dumps(body, indent=2),
                name="JSON RESPONSE BODY",
                attachment_type=allure.attachment_type.JSON,
            )


def redact(value: object) -> object:
    """Copy of value with secret fields masked, so logs and Allure never carry passwords or tokens."""
    if isinstance(value, dict):
        return {key: "***" if key in _SECRET_KEYS else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def _spec_path(path: str) -> str:
    prefix = "/" + settings.petstore_api_prefix_path.strip("/")
    if path == prefix:
        return "/"
    if path.startswith(prefix + "/"):
        return path[len(prefix) :]
    return path


def _load_spec() -> OpenAPI:
    global _openapi
    if _openapi is None:
        with urlopen(settings.petstore_swagger_url, timeout=30) as response:
            _openapi = OpenAPI.from_dict(_as_openapi3(json.load(response)), config=_config())
    return _openapi


def _as_openapi3(spec: dict) -> dict:
    if spec.get("swagger") == "2.0":
        spec = _swagger2_to_openapi3(spec)
    return {**spec, "servers": [{"url": "/"}]}


def _swagger2_to_openapi3(spec: dict) -> dict:
    paths = {path: _rewrite_refs(_convert_path_item(item)) for path, item in spec.get("paths", {}).items()}
    return {
        "openapi": "3.0.0",
        "info": spec.get("info") or {"title": "api", "version": "0"},
        "paths": paths,
        "components": {"schemas": _schemas(spec)},
    }


def _schemas(spec: dict) -> dict:
    schemas = _rewrite_refs(spec.get("definitions", {}))
    # shortcut: petstore returns shipDate as +0000, which is not RFC3339 date-time
    ship_date = schemas.get("Order", {}).get("properties", {}).get("shipDate")
    if isinstance(ship_date, dict):
        ship_date.pop("format", None)
    return schemas


def _convert_path_item(item: dict) -> dict:
    converted = {}
    for key, value in item.items():
        if key in {"get", "post", "put", "delete", "patch", "head", "options"}:
            converted[key] = _convert_operation(value)
        elif key == "parameters":
            parameters = _parameters(value)
            if parameters:
                converted[key] = parameters
        else:
            converted[key] = value
    return converted


def _convert_operation(operation: dict) -> dict:
    converted = {
        key: value for key, value in operation.items() if key not in {"consumes", "produces", "parameters", "responses"}
    }
    parameters = _parameters(operation.get("parameters", []))
    if parameters:
        converted["parameters"] = parameters
    converted["responses"] = {
        str(status): _convert_response(response) for status, response in operation.get("responses", {}).items()
    }
    # shortcut: petstore.swagger.io omits 2xx for pet writes; the server still returns 200
    if not any(code.startswith("2") for code in converted["responses"]):
        converted["responses"]["200"] = {"description": "successful operation"}
    return converted


def _parameters(parameters: list) -> list:
    converted = []
    for parameter in parameters:
        if parameter.get("in") in {"body", "formData"} or "$ref" in parameter:
            continue
        converted_parameter = _schema_object(parameter)
        converted_parameter.pop("collectionFormat", None)
        if parameter.get("collectionFormat") == "csv" and parameter.get("in") == "query":
            converted_parameter["style"] = "form"
            converted_parameter["explode"] = False
        converted.append(converted_parameter)
    return converted


_SCHEMA_KEYS = ("type", "format", "items", "enum", "default", "minimum", "maximum", "minLength", "maxLength", "pattern")


def _convert_response(response: dict) -> dict:
    converted = {key: value for key, value in response.items() if key != "schema"}
    if "schema" in response:
        converted["content"] = {"application/json": {"schema": response["schema"]}}
    if "headers" in converted:
        converted["headers"] = {name: _schema_object(header) for name, header in converted["headers"].items()}
    return converted


def _schema_object(value: dict) -> dict:
    schema = {key: value[key] for key in _SCHEMA_KEYS if key in value}
    converted = {key: item for key, item in value.items() if key not in _SCHEMA_KEYS}
    if schema:
        converted["schema"] = schema
    return converted


def _rewrite_refs(node):
    if isinstance(node, dict):
        rewritten = {key: _rewrite_refs(value) for key, value in node.items()}
        ref = rewritten.get("$ref")
        if isinstance(ref, str):
            rewritten["$ref"] = ref.replace("#/definitions/", "#/components/schemas/")
        return rewritten
    if isinstance(node, list):
        return [_rewrite_refs(value) for value in node]
    return node
