from contextlib import contextmanager

import pytest
from playwright.sync_api import Playwright

from api.client import ApiClient


@contextmanager
def _open(playwright: Playwright, username: str | None = None, password: str | None = None):
    client = (
        ApiClient.login_as(playwright, username, password)
        if username is not None
        else ApiClient.unauthorized(playwright)
    )
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def client(playwright: Playwright):
    with _open(playwright) as api:
        yield api


@pytest.fixture
def admin(playwright: Playwright):
    with _open(playwright, "admin", "admin") as api:
        yield api


@pytest.fixture
def user(playwright: Playwright):
    with _open(playwright, "user", "user") as api:
        yield api
