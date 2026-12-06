from api.controller.base import BaseController
from api.controller.base import allure_step


class StoreController(BaseController):
    @allure_step("[StoreController] getOrderById")
    def get_order_by_id(self, order_id: int | str):
        return self._send(f"store/order/{order_id}").body

    @allure_step("[StoreController] placeOrder")
    def place_order(self, order: dict):
        placed = self._send("store/order", method="POST", json_body=order).body
        self._register_cleanup(f"order {placed['id']}", lambda api: api.store.delete_order(placed["id"]))
        return placed

    @allure_step("[StoreController] deleteOrder")
    def delete_order(self, order_id: int | str):
        return self._send(f"store/order/{order_id}", method="DELETE").body

    @allure_step("[StoreController] getInventory")
    def get_inventory(self):
        return self._send("store/inventory").body
