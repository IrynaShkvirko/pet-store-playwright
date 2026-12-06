from uuid import uuid4

import pytest

from api.model.pet import random_pet


def test_pet_can_be_received_by_id(client):
    created = client.pet.add_new(random_pet())
    pet = client.pet.get_by_id(created["id"])
    client.pet.delete(created["id"])
    assert pet["id"] == created["id"]


@pytest.mark.parametrize("status", ["available", "pending", "sold"])
def test_pet_can_be_received_by_status(client, status):
    pets = client.pet.find_by_status(status)
    assert len(pets) > 0
    assert all(pet["status"] == status for pet in pets)


def test_pet_can_be_received_by_several_statuses(client):
    pets = client.pet.find_by_status(["pending", "available"])
    assert len(pets) > 0
    assert any(pet["status"] == "available" for pet in pets)
    assert any(pet["status"] == "pending" for pet in pets)
    assert all(pet["status"] != "sold" for pet in pets)


def test_pet_can_be_received_by_tag(client):
    tag = f"tag-{uuid4().hex}"
    created = client.pet.add_new({**random_pet(), "tags": [{"id": 1, "name": tag}]})
    try:
        pets = client.pet.find_by_tags(tag)
    finally:
        client.pet.delete(created["id"])
    assert any(pet["id"] == created["id"] for pet in pets)
    assert any(any(item["name"] == tag for item in pet["tags"]) for pet in pets)


def test_pet_can_be_added_updated_and_deleted(admin):
    pet_to_create = random_pet()
    added = admin.pet.add_new(pet_to_create)
    assert added == {**pet_to_create, "id": added["id"]}, "Expected created pet to match data used upon creation"

    found = admin.pet.get_by_id(added["id"])
    assert found == {**pet_to_create, "id": added["id"]}, "Expected found pet to match created pet"

    newer = {**random_pet(), "id": added["id"]}
    updated = admin.pet.update(newer)
    assert updated == {**newer, "id": added["id"]}, "Expected updated pet to equal data used upon updating"

    admin.pet.delete(added["id"])
    # TODO: assert 404 on get of the deleted pet
