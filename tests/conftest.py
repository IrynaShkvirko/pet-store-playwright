import logging
from contextlib import contextmanager

import pytest
from playwright.sync_api import Playwright

from api.cleanup import CleanupRegistry
from api.client import ApiClient

# faker logs every locale lookup at DEBUG, which buries our own --log-level=DEBUG output.
logging.getLogger("faker").setLevel(logging.INFO)


@contextmanager
def _open(
    playwright: Playwright,
    cleanup: CleanupRegistry,
    username: str | None = None,
    password: str | None = None,
):
    client = (
        ApiClient.login_as(playwright, username, password, cleanup)
        if username is not None
        else ApiClient.unauthorized(playwright, cleanup)
    )
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def cleanup(playwright: Playwright):
    """Collects delete actions for everything the test creates and runs them at teardown, pass or fail.

    Client fixtures depend on this one, so pytest tears it down after they are closed;
    it uses its own client for the deletes.
    """
    registry = CleanupRegistry()
    yield registry
    with ApiClient.unauthorized(playwright) as api:
        registry.run(api)


@pytest.fixture
def client(playwright: Playwright, cleanup: CleanupRegistry):
    with _open(playwright, cleanup) as api:
        yield api


@pytest.fixture
def admin(playwright: Playwright, cleanup: CleanupRegistry):
    with _open(playwright, cleanup, "admin", "admin") as api:
        yield api


@pytest.fixture
def user(playwright: Playwright, cleanup: CleanupRegistry):
    with _open(playwright, cleanup, "user", "user") as api:
        yield api
