import random

from faker import Faker

_fake = Faker()
_STATUSES = ("available", "pending", "sold")


def random_id() -> int:
    # The public Petstore's own id counter is stuck at 2**63-1, so every server-assigned id collides.
    # Our own random ids keep tests (and parallel workers) apart; 2**53 stays exact in JSON viewers.
    return random.randint(10**12, 2**53)


def _random_list(build):
    return [build() for _ in range(random.randint(0, 10))]


def random_pet() -> dict:
    return {
        "id": random_id(),
        "category": {
            "id": _fake.random_int(),
            "name": _fake.job(),
        },
        "name": _fake.first_name(),
        "photoUrls": _random_list(_fake.url),
        "tags": _random_list(lambda: {"id": _fake.random_int(), "name": _fake.word()}),
        "status": random.choice(_STATUSES),
    }
