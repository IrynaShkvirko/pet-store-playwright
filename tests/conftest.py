import logging

import pytest
from playwright.sync_api import Playwright

from api.cleanup import CleanupRegistry
from api.client import ApiClient
from config.settings import settings

# faker logs every locale lookup at DEBUG, which buries our own --log-level=DEBUG output.
logging.getLogger("faker").setLevel(logging.INFO)

# Note: the public petstore.swagger.io accepts any password and ignores the token, so on it `admin`
# and `user` behave like `client`. They matter on a server that enforces auth (logins come from Settings).


@pytest.fixture(scope="session")
def admin_token(playwright: Playwright) -> str:
    # Session scope: one login per run (per worker with -n), not one per test.
    return ApiClient.login(playwright, settings.petstore_admin_username, settings.petstore_admin_password)


@pytest.fixture(scope="session")
def user_token(playwright: Playwright) -> str:
    return ApiClient.login(playwright, settings.petstore_user_username, settings.petstore_user_password)


@pytest.fixture
def cleanup(playwright: Playwright, admin_token: str):
    """Collects delete actions for everything the test creates and runs them at teardown, pass or fail.

    Client fixtures depend on this one, so pytest tears it down after they are closed;
    it deletes with its own admin client, so it also works where deletes need auth.
    """
    registry = CleanupRegistry()
    yield registry
    with ApiClient(playwright, admin_token) as api:
        registry.run(api)


@pytest.fixture
def client(playwright: Playwright, cleanup: CleanupRegistry):
    with ApiClient(playwright, cleanup=cleanup) as api:
        yield api


@pytest.fixture
def admin(playwright: Playwright, admin_token: str, cleanup: CleanupRegistry):
    with ApiClient(playwright, admin_token, cleanup) as api:
        yield api


@pytest.fixture
def user(playwright: Playwright, user_token: str, cleanup: CleanupRegistry):
    with ApiClient(playwright, user_token, cleanup) as api:
        yield api
