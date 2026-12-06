from datetime import UTC
from datetime import datetime

import pytest

from api.model.pet import random_id
from api.model.pet import random_pet


@pytest.mark.parametrize("status", ["available", "pending", "sold"])
def test_inventory_updates_status(admin, status):
    # Other clients add/delete pets on the shared public Petstore concurrently, so a single
    # before/after delta can be cancelled out. Retry the measurement; one clean increase is enough.
    for _ in range(5):
        inventory = admin.store.get_inventory()
        assert len(inventory) > 0, "List of inventory statuses must not be empty"

        admin.pet.add_new({**random_pet(), "status": status})
        updated = admin.store.get_inventory()
        if updated.get(status, 0) > inventory.get(status, 0):
            return
    pytest.fail(f"{status} value in inventory must be increased by 1")


def test_user_can_place_order_and_admin_can_read_it(user, admin):
    order = {
        "id": random_id(),
        "petId": 1,
        "quantity": 1,
        "shipDate": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "status": "placed",
    }
    placed = user.store.place_order(order)
    assert admin.store.get_order_by_id(placed["id"]) == placed, "Admin must read back the order the user placed"
