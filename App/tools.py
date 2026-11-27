import json
from pathlib import Path


# Locate orders.json relative to this file's project
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "orders.json"


def get_order_status(
    order_id: str,
    customer_id: str
) -> dict:
    """Return an order only if it belongs to the requesting customer."""

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            orders = json.load(file)

    except (OSError, json.JSONDecodeError):
        return {
            "success": False,
            "error": "order_data_unavailable"
        }

    for order in orders:
        if order["order_id"] == order_id:

            # Never disclose another customer's order
            if order["customer_id"] != customer_id:
                return {
                    "success": False,
                    "error": "order_not_found"
                }

            return {
                "success": True,
                "order": order
            }

    return {
        "success": False,
        "error": "order_not_found"
    }
