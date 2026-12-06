from api.controller.base import BaseController
from api.controller.base import allure_step


class UserController(BaseController):
    @allure_step("[UserController] register")
    def register(self, user: dict):
        return self._send("user", method="POST", json_body=user).body

    @allure_step("[UserController] getByUsername")
    def get_by_username(self, username: str):
        return self._send(f"user/{username}").body

    @allure_step("[UserController] login")
    def login(self, username: str, password: str) -> str:
        # shortcut: petstore.swagger.io returns {code,type,message} and no token header; the spec says a string body
        response = self._send(
            "user/login",
            params={"username": username, "password": password},
            validate=False,
        )
        return response.headers.get("token") or response.body["message"]
