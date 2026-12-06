import json
from functools import wraps

import allure
from playwright.sync_api import APIRequestContext

from api.cleanup import CleanupRegistry
from api.requests import send


def allure_step(message: str):
    def decorate(method):
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            with allure.step(message):
                allure.attach(
                    json.dumps({"args": args, "kwargs": kwargs}, default=str, indent=2),
                    name=f"{message} ARGUMENTS",
                    attachment_type=allure.attachment_type.JSON,
                )
                result = method(self, *args, **kwargs)
                allure.attach(
                    json.dumps(result, default=str, indent=2),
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
    ):
        return send(self._context, url, method=method, params=params, json_body=json_body, validate=validate)
