import random

from faker import Faker

_fake = Faker()
_STATUSES = ("available", "pending", "sold")


def _random_list(build, length: int | None = None):
    if length is None:
        length = random.randint(0, 10)
    return [build() for _ in range(length)]


def random_pet() -> dict:
    return {
        "category": {
            "id": _fake.random_int(),
            "name": _fake.job(),
        },
        "name": _fake.first_name(),
        "photoUrls": _random_list(_fake.url),
        "tags": _random_list(lambda: {"id": _fake.random_int(), "name": _fake.word()}),
        "status": random.choice(_STATUSES),
    }
