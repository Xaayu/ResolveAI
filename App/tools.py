
import json
from pathlib import Path

from pydantic import ValidationError
from App.order_schemas import OrderRecord

DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "orders.json"
)



def get_order_status(order_id: str, customer_id: str) -> dict:
    """Return a validated order only if it belongs to the customer."""

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            orders = json.load(file)
    except (OSError, json.JSONDecodeError):
        return {
            "success": False,
            "error": "order_data_unavailable",
        }

    if not isinstance(orders, list):
        return {
            "success": False,
            "error": "order_data_unavailable",
        }

    for raw_order in orders:
        try:
            order = OrderRecord.model_validate(raw_order)
        except (ValidationError, TypeError):
            return {
                "success": False,
                "error": "order_data_unavailable",
            }

        if order.order_id == order_id:
            if order.customer_id != customer_id:
                return {
                    "success": False,
                    "error": "order_not_found",
                }

            return {
                "success": True,
                "order": order.model_dump(mode="json"),
            }

    return {
        "success": False,
        "error": "order_not_found",
    }
