from App.tools import get_order_status
import json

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
    

def test_invalid_json_root_returns_error(tmp_path, monkeypatch):
    data_file = tmp_path / "orders.json"
    data_file.write_text(
        json.dumps({"order_id": "ORD-1001"}),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.tools.DATA_FILE", data_file)

    result = get_order_status("ORD-1001", "C101")

    assert result == {
        "success": False,
        "error": "order_data_unavailable",
    }


def test_missing_customer_id_returns_error(tmp_path, monkeypatch):
    data_file = tmp_path / "orders.json"
    data_file.write_text(
        json.dumps([{"order_id": "ORD-1001"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.tools.DATA_FILE", data_file)

    result = get_order_status("ORD-1001", "C101")

    assert result == {
        "success": False,
        "error": "order_data_unavailable",
    }


def test_non_dictionary_record_returns_error(tmp_path, monkeypatch):
    data_file = tmp_path / "orders.json"
    data_file.write_text(
        json.dumps(["invalid-record"]),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.tools.DATA_FILE", data_file)

    result = get_order_status("ORD-1001", "C101")

    assert result == {
        "success": False,
        "error": "order_data_unavailable",
    }
    

def test_invalid_order_status_returns_error(tmp_path, monkeypatch):
    data_file = tmp_path / "orders.json"
    data_file.write_text(
        json.dumps([
            {
                "order_id": "ORD-1001",
                "customer_id": "C101",
                "status": "flying",
                "estimated_delivery": "2026-11-28",
                "delivered_at": None,
            }
        ]),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.tools.DATA_FILE", data_file)

    result = get_order_status("ORD-1001", "C101")

    assert result == {
        "success": False,
        "error": "order_data_unavailable",
    }



import json

from App.tools import get_order_status


def test_order_lookup_handles_missing_order_file(monkeypatch, tmp_path):
    missing_file = tmp_path / "missing_orders.json"

    monkeypatch.setattr(
        "App.tools.DATA_FILE",
        missing_file,
    )

    result = get_order_status(
        order_id="ORD-1001",
        customer_id="C101",
    )

    assert result["success"] is False
    assert result["error"] == "order_data_unavailable"


def test_order_lookup_handles_malformed_json(monkeypatch, tmp_path):
    invalid_file = tmp_path / "orders.json"
    invalid_file.write_text("{invalid json", encoding="utf-8")

    monkeypatch.setattr(
        "App.tools.DATA_FILE",
        invalid_file,
    )

    result = get_order_status(
        order_id="ORD-1001",
        customer_id="C101",
    )

    assert result["success"] is False
    assert result["error"] == "order_data_unavailable"
