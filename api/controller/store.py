import logging
import time

from api.controller.base import BaseController
from api.controller.base import allure_step
from api.requests import ApiError

log = logging.getLogger("petstore")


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
        # shortcut: the public Petstore answers 500 when pets change while inventory is counted (worse with
        # parallel tests), so retry a few times; drop this when testing against a stable server.
        for attempt in range(5):
            try:
                return self._send("store/inventory").body
            except ApiError as error:
                if error.status_code != 500 or attempt == 4:
                    raise
                log.warning("inventory returned 500, retrying (attempt %d of 5)", attempt + 2)
                time.sleep(0.3)
