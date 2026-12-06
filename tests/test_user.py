import time


def test_user_can_register(client):
    stamp = int(time.time() * 1000)
    user = {
        "firstName": "Test",
        "lastName": "Test",
        "email": f"user+{stamp}@93.126.97.71",
        "phone": "12312312",
        "username": f"user{stamp}",
        "password": "123456",
    }
    client.user.register(user)
    created = client.user.get_by_username(user["username"])

    assert created == {
        **user,
        "id": created["id"],
        "userStatus": created["userStatus"],
    }
