from App.graph_state import SupportState
from App.nodes import classify_node
from App.schemas import TicketInput
from App.nodes import route_ticket
from App.nodes import order_status_node
from App.nodes import delivery_issue_node, unsupported_node


from App.nodes import clarification_node



def test_classify_node_identifies_order_status():
    ticket = TicketInput(
        ticket_id="T-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    state: SupportState = {"ticket": ticket}

    result = classify_node(state)

    assert result == {"category": "order_status"}


def test_classify_node_identifies_delivery_issue():
    ticket = TicketInput(
        ticket_id="T-002",
        customer_id="C101",
        message="My package says delivered but I never received it.",
    )

    state: SupportState = {"ticket": ticket}

    result = classify_node(state)

    assert result == {"category": "delivery_issue"}



def test_route_ticket_sends_refund_to_policy():
    state = {"category": "refund"}

    assert route_ticket(state) == "policy"


def test_route_ticket_sends_unknown_to_clarification():
    state = {"category": "unknown"}

    assert route_ticket(state) == "clarification"


def test_route_ticket_sends_delivery_issue_to_escalation():
    state = {"category": "delivery_issue"}

    assert route_ticket(state) == "delivery_issue"


from unittest.mock import patch

def test_order_status_node_asks_for_missing_order_id():
    ticket = TicketInput(
        ticket_id="T-003",
        customer_id="C101",
        message="Where is my order?",
    )

    result = order_status_node({"ticket": ticket})

    assert result["status"] == "needs_clarification"
    assert "order ID" in result["response"]


@patch("App.nodes.get_order_status")
def test_order_status_node_returns_database_result(mock_lookup):
    mock_lookup.return_value = {
        "success": True,
        "order": {
            "order_id": "ORD-1001",
            "customer_id": "C101",
            "status": "shipped",
            "estimated_delivery": "2026-11-28",
            "delivered_at": None,
        },
    }

    ticket = TicketInput(
        ticket_id="T-004",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = order_status_node({"ticket": ticket})

    assert result["status"] == "answered"
    assert "shipped" in result["response"]
    assert "2026-11-28" in result["response"]
    assert result["sources"] == ["order_database"]

    mock_lookup.assert_called_once_with(
        order_id="ORD-1001",
        customer_id="C101",
    )


@patch("App.nodes.get_order_status")
def test_order_status_node_handles_lookup_failure(mock_lookup):
    mock_lookup.return_value = {
        "success": False,
        "error": "order_data_unavailable",
    }

    ticket = TicketInput(
        ticket_id="T-005",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = order_status_node({"ticket": ticket})

    assert result["status"] == "error"
    assert "temporarily unavailable" in result["response"]
    assert result["sources"] == []


@patch("App.nodes.retrieve_policies")
def test_policy_node_returns_approved_refund_policy(mock_retrieve):
    from App.nodes import policy_node

    mock_retrieve.return_value = {
        "success": True,
        "policies": [
            {
                "policy_id": "POL-002",
                "topic": "refunds",
                "content": "Approved refunds generally take 5–7 business days.",
            }
        ],
    }

    ticket = TicketInput(
        ticket_id="T-006",
        customer_id="C101",
        message="I want a refund.",
    )

    result = policy_node({
        "ticket": ticket,
        "category": "refund",
    })

    assert result["status"] == "answered"
    assert result["sources"] == ["POL-002"]
    assert "5–7 business days" in result["response"]
    mock_retrieve.assert_called_once_with("refunds")


@patch("App.nodes.retrieve_policies")
def test_policy_node_handles_retrieval_failure(mock_retrieve):
    from App.nodes import policy_node

    mock_retrieve.return_value = {
        "success": False,
        "error": "policy_data_unavailable",
    }

    ticket = TicketInput(
        ticket_id="T-007",
        customer_id="C101",
        message="What is your refund policy?",
    )

    result = policy_node({
        "ticket": ticket,
        "category": "policy",
    })

    assert result["status"] == "error"
    assert result["sources"] == []
    assert "couldn't retrieve" in result["response"].lower()



def test_delivery_issue_node_escalates_without_promising_refund():
    result = delivery_issue_node({
        "category": "delivery_issue",
    })

    assert result["status"] == "escalated"
    assert result["escalation_reason"] == "Delivered package reported missing"
    assert "No refund or replacement has been issued." in result["response"]


def test_unsupported_node_escalates_request():
    result = unsupported_node({
        "category": "unsupported",
    })

    assert result["status"] == "escalated"
    assert result["escalation_reason"] == "Unsupported operation"
    assert "support representative" in result["response"]


def test_clarification_node_handles_unknown_category():
    result = clarification_node({"category": "unknown"})

    assert result["status"] == "needs_clarification"
    assert "explain" in result["response"].lower()


def test_clarification_node_handles_missing_order_id():
    result = clarification_node({"category": "order_status"})

    assert result["status"] == "needs_clarification"
    assert "order ID" in result["response"]


def test_clarification_node_handles_ambiguous_policy():
    result = clarification_node({"category": "policy"})

    assert result["status"] == "needs_clarification"
    assert "returns, refunds, or delivery" in result["response"]
