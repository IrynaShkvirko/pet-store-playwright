import pytest

from api.cleanup import CleanupError
from api.cleanup import CleanupRegistry
from api.requests import ApiError


def test_runs_all_actions_newest_first_and_reports_real_failures():
    calls = []
    registry = CleanupRegistry()
    registry.add("first", lambda api: calls.append("first"))
    registry.add("gone", lambda api: (_ for _ in ()).throw(ApiError(404, "DELETE", "pet/1", None)))
    registry.add("broken", lambda api: (_ for _ in ()).throw(ApiError(500, "DELETE", "pet/2", None)))
    registry.add("last", lambda api: calls.append(f"last:{api}"))

    with pytest.raises(CleanupError) as error:
        registry.run("api")

    assert calls == ["last:api", "first"]
    assert "broken" in str(error.value)
    assert "gone" not in str(error.value)

    registry.run("api")  # actions are consumed, a second run is a no-op
