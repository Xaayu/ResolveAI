
from fastapi.testclient import TestClient

from App.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_ticket_endpoint():
    payload = {
        "ticket_id": "API-TEST-001",
        "customer_id": "C101",
        "message": "Where is my order?",
        "order_id": "ORD-1001",
        "channel": "web",
    }

    response = client.post("/tickets", json=payload)

    assert response.status_code == 200

    body = response.json()
    assert body["ticket_id"] == "API-TEST-001"
    assert body["status"] == "answered"
    assert body["category"] == "order_status"
    assert body["sources"] == ["order_database"]


def test_create_ticket_rejects_missing_required_fields():
    response = client.post(
        "/tickets",
        json={
            "ticket_id": "API-TEST-002",
            "message": "Where is my order?",
        },
    )

    assert response.status_code == 422


def test_create_ticket_rejects_invalid_channel():
    response = client.post(
        "/tickets",
        json={
            "ticket_id": "API-TEST-003",
            "customer_id": "C101",
            "message": "Hello",
            "channel": "telepathy",
        },
    )

    assert response.status_code == 422



from unittest.mock import patch


def test_unexpected_exception_returns_generic_500():
    payload = {
        "ticket_id": "API-ERR-001",
        "customer_id": "C101",
        "message": "Where is my order?",
        "order_id": "ORD-1001",
        "channel": "web",
    }

    with patch(
        "App.api.process_ticket",
        side_effect=RuntimeError("Internal database details"),
    ):
        with TestClient(app, raise_server_exceptions=False) as test_client:
            response = test_client.post("/tickets", json=payload)

    assert response.status_code == 500
    assert response.json() == {
        "detail": "An unexpected error occurred. Please try again later."
    }
    assert "Internal database details" not in response.text


def test_api_prevents_cross_customer_order_access():
    payload = {
        "ticket_id": "API-SEC-001",
        "customer_id": "C101",
        "message": "Where is my order?",
        "order_id": "ORD-1002",
        "channel": "web",
    }

    response = client.post("/tickets", json=payload)

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "error"
    assert body["sources"] == []
    assert "couldn't find an order matching those details" in (
        body["response"].lower()
    )
    assert "Internal" not in body["response"]
    
    
def test_api_handles_unavailable_policy_data_safely(monkeypatch):
    from App import nodes

    def failing_retrieval(topic, *, query):
        return {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        }

    monkeypatch.setattr(nodes, "retrieve_policies", failing_retrieval)

    response = client.post(
        "/tickets",
        json={
            "ticket_id": "API-POLICY-FAIL-001",
            "customer_id": "C101",
            "message": "What is your refund policy?",
            "channel": "web",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "error"
    assert body["sources"] == []
    assert body["response"] == (
        "I couldn't retrieve the policy information right now. "
        "Please try again later."
    )