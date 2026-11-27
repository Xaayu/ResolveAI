from App.tools import get_order_status


def test_valid_order():
    result = get_order_status("ORD-1001", "C101")

    assert result["success"] is True
    assert result["order"]["status"] == "shipped"


def test_wrong_customer_cannot_access_order():
    result = get_order_status("ORD-1002", "C101")

    assert result["success"] is False
    assert result["error"] == "order_not_found"


def test_unknown_order():
    result = get_order_status("ORD-9999", "C101")

    assert result["success"] is False
    assert result["error"] == "order_not_found"
