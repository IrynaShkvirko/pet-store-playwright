import logging
from collections.abc import Callable

import allure

from api.requests import ApiError

# An action receives a fresh ApiClient, because the clients that created the data are closed by teardown.
CleanupAction = Callable[[object], object]
log = logging.getLogger("petstore.cleanup")


class CleanupError(Exception):
    pass


class CleanupRegistry:
    def __init__(self):
        self._actions: list[tuple[str, CleanupAction]] = []

    def add(self, name: str, action: CleanupAction) -> None:
        log.debug("registered %s for cleanup", name)
        self._actions.append((name, action))

    def run(self, api) -> None:
        """Run every action newest-first; one failure never stops the rest. 404 means already gone."""
        errors = []
        with allure.step("Cleanup"):
            while self._actions:
                name, action = self._actions.pop()
                try:
                    action(api)
                    log.info("cleaned up %s", name)
                except ApiError as error:
                    if error.status_code == 404:
                        log.info("%s already gone", name)
                    else:
                        log.error("failed to clean up %s: %s", name, error)
                        errors.append(f"{name}: {error}")
                except Exception as error:
                    log.exception("failed to clean up %s", name)
                    errors.append(f"{name}: {error!r}")
        if errors:
            raise CleanupError("Failed to clean up:\n" + "\n".join(errors))
