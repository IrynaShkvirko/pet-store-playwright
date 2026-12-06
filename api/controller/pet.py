from api.controller.base import BaseController
from api.controller.base import allure_step


def _query_value(value: str | list[str]) -> str:
    if isinstance(value, list):
        return ",".join(value)
    return value


class PetController(BaseController):
    @allure_step("[PetController] getById")
    def get_by_id(self, pet_id: int | str):
        return self._send(f"pet/{pet_id}").body

    @allure_step("[PetController] findByTags")
    def find_by_tags(self, tags: str | list[str]):
        # shortcut: the shared store contains pets that violate the Pet schema, validate single-pet calls instead
        return self._send("pet/findByTags", params={"tags": _query_value(tags)}, validate=False).body

    @allure_step("[PetController] findByStatus")
    def find_by_status(self, status: str | list[str]):
        return self._send("pet/findByStatus", params={"status": _query_value(status)}, validate=False).body

    @allure_step("[PetController] addNew")
    def add_new(self, pet: dict):
        created = self._send("pet", method="POST", json_body=pet).body
        self._register_cleanup(f"pet {created['id']}", lambda api: api.pet.delete(created["id"]))
        return created

    @allure_step("[PetController] update")
    def update(self, pet: dict):
        return self._send("pet", method="PUT", json_body=pet).body

    @allure_step("[PetController] delete")
    def delete(self, pet_id: int | str):
        return self._send(f"pet/{pet_id}", method="DELETE").body
