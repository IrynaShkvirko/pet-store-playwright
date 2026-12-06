import inspect
import json
from functools import wraps

import allure
from playwright.sync_api import APIRequestContext

from api.cleanup import CleanupRegistry
from api.requests import redact
from api.requests import send


def allure_step(message: str, secret_result: bool = False):
    """Wrap a controller call in an Allure step with its arguments and result attached, secrets masked.

    secret_result: hide the whole return value (e.g. a session token).
    """

    def decorate(method):
        signature = inspect.signature(method)

        @wraps(method)
        def wrapper(self, *args, **kwargs):
            # Name the arguments so redact() can recognise e.g. "password" even when passed positionally.
            arguments = dict(signature.bind(self, *args, **kwargs).arguments)
            arguments.pop("self")
            with allure.step(message):
                allure.attach(
                    json.dumps(redact(arguments), default=str, indent=2),
                    name=f"{message} ARGUMENTS",
                    attachment_type=allure.attachment_type.JSON,
                )
                result = method(self, *args, **kwargs)
                allure.attach(
                    json.dumps("***" if secret_result else redact(result), default=str, indent=2),
                    name=f"{message} RESULT",
                    attachment_type=allure.attachment_type.JSON,
                )
                return result

        return wrapper

    return decorate


class BaseController:
    def __init__(self, context: APIRequestContext, cleanup: CleanupRegistry | None = None):
        self._context = context
        self._cleanup = cleanup

    def _register_cleanup(self, name: str, action) -> None:
        if self._cleanup is not None:
            self._cleanup.add(name, action)

    def _send(
        self,
        url: str,
        *,
        method: str = "GET",
        params: dict | None = None,
        json_body: object = None,
        validate: bool = True,
        secret_response: bool = False,
    ):
        return send(
            self._context,
            url,
            method=method,
            params=params,
            json_body=json_body,
            validate=validate,
            secret_response=secret_response,
        )
