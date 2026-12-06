from playwright.sync_api import Playwright

from api.cleanup import CleanupRegistry
from api.controller.pet import PetController
from api.controller.store import StoreController
from api.controller.user import UserController
from config.settings import settings


class ApiClient:
    def __init__(self, playwright: Playwright, token: str | None = None, cleanup: CleanupRegistry | None = None):
        headers = {"token": token} if token else {}
        self._context = playwright.request.new_context(
            base_url=settings.base_url,
            extra_http_headers=headers,
        )
        self.pet = PetController(self._context, cleanup)
        self.store = StoreController(self._context, cleanup)
        self.user = UserController(self._context, cleanup)

    def close(self) -> None:
        self._context.dispose()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @classmethod
    def unauthorized(cls, playwright: Playwright, cleanup: CleanupRegistry | None = None) -> "ApiClient":
        return cls(playwright, cleanup=cleanup)

    @classmethod
    def login_as(
        cls, playwright: Playwright, username: str, password: str, cleanup: CleanupRegistry | None = None
    ) -> "ApiClient":
        with cls(playwright) as guest:
            token = guest.user.login(username, password)
        return cls(playwright, token, cleanup)
