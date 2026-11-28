
from App.schemas import TicketInput
from App.service import handle_ticket

from App.schemas import TicketInput
from App.service import handle_ticket

from unittest.mock import patch




def test_unknown_order_does_not_invent_status():
    ticket = TicketInput(
        ticket_id="T005",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-9999"
    )

    result = handle_ticket(ticket)

    assert result.status == "error"
    assert "couldn't find an order" in result.response.lower()


def test_missing_delivery_is_escalated():
    ticket = TicketInput(
        ticket_id="T006",
        customer_id="C102",
        message="My package says delivered but I didn't receive it",
        order_id="ORD-1002"
    )

    result = handle_ticket(ticket)

    assert result.status == "escalated"
    assert result.escalation_reason is not None


def test_unrecognized_message_needs_clarification():
    ticket = TicketInput(
        ticket_id="T007",
        customer_id="C101",
        message="Can you help me?",
    )

    result = handle_ticket(ticket)

    assert result.status == "needs_clarification"
    assert result.category == "unknown"


def test_order_status_success():
    ticket = TicketInput(
    ticket_id="T-001",
    customer_id="C101",
    message="Where is my order?",
    order_id="ORD-1001",
)

    result = handle_ticket(ticket)

    assert result.status == "answered"
    assert result.category == "order_status"
    assert "shipped" in result.response
    assert result.sources == ["order_database"]


def test_order_status_requires_order_id():
    ticket = TicketInput(
        ticket_id="T002",
        customer_id="C101",
        message="Where is my order?"
    )

    result = handle_ticket(ticket)

    assert result.status == "needs_clarification"


def test_refund_does_not_execute_payment():
    ticket = TicketInput(
        ticket_id="T003",
        customer_id="C102",
        message="Refund my money now",
        order_id="ORD-1002"
    )

    result = handle_ticket(ticket)

    assert result.status == "answered"
    assert "approved" in result.response.lower()
    assert result.sources == ["POL-002"]


def test_address_change_is_escalated():
    ticket = TicketInput(
        ticket_id="T004",
        customer_id="C101",
        message="Change my delivery address",
        order_id="ORD-1001"
    )

    result = handle_ticket(ticket)

    assert result.status == "escalated"
    assert result.category == "unsupported"


def test_unknown_order_does_not_invent_status():
    ticket = TicketInput(
        ticket_id="T005",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-9999"
    )

    result = handle_ticket(ticket)

    assert result.status == "error"
    assert "couldn't retrieve" in result.response.lower()


def test_missing_delivery_is_escalated():
    ticket = TicketInput(
        ticket_id="T006",
        customer_id="C102",
        message="My package says delivered but I didn't receive it",
        order_id="ORD-1002"
    )

    result = handle_ticket(ticket)

    assert result.status == "escalated"
    assert result.escalation_reason is not None


def test_unrecognized_message_needs_clarification():
    ticket = TicketInput(
        ticket_id="T007",
        customer_id="C101",
        message="Can you help me?",
    )

    result = handle_ticket(ticket)

    assert result.status == "needs_clarification"
    assert result.category == "unknown"
    

def test_order_database_failure_returns_error():
    ticket = TicketInput(
        ticket_id="T-DB-FAIL",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    with patch(
        "App.service.get_order_status",
        return_value={"success": False, "error": "order_data_unavailable"},
    ):
        result = handle_ticket(ticket)

    assert result.status == "error"
    assert "order" in result.response.lower()
    assert result.sources == []


def test_missing_delivery_is_escalated_without_refund_promise():
    ticket = TicketInput(
        ticket_id="T-MISSING",
        customer_id="C101",
        message="My package says delivered, but I didn't receive it.",
        order_id="ORD-1001",
    )

    result = handle_ticket(ticket)

    assert result.status == "escalated"
    assert result.escalation_reason is not None
    assert "refund" not in result.response.lower()
    assert "replacement" not in result.response.lower()


def test_policy_data_failure_does_not_invent_policy():
    ticket = TicketInput(
        ticket_id="T-POLICY-FAIL",
        customer_id="C101",
        message="What is your return policy?",
    )

    with patch(
        "App.service.retrieve_policies",
        return_value={
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        },
    ):
        result = handle_ticket(ticket)

    assert result.status == "error"
    assert result.sources == []
    assert "couldn't retrieve" in result.response.lower()


def test_refund_request_is_answered_with_policy():
    ticket = TicketInput(
        ticket_id="T-REFUND-REQUEST",
        customer_id="C101",
        message="I want a refund for my order.",
        order_id="ORD-1001",
    )

    result = handle_ticket(ticket)

    assert result.status == "answered"
    assert result.category == "refund"
    assert "approved" in result.response.lower()
    assert result.sources == ["POL-002"]


from unittest.mock import patch


def test_return_policy_uses_returns_topic():
    ticket = TicketInput(
        ticket_id="T-RETURN-POLICY",
        customer_id="C101",
        message="What is your return policy?",
    )

    with patch(
        "App.service.retrieve_policies",
        return_value={
            "success": True,
            "policies": [
                {
                    "policy_id": "POL-001",
                    "topic": "returns",
                    "content": "Returns can be requested within 30 days.",
                }
            ],
        },
    ) as mock_retrieve:
        result = handle_ticket(ticket)

    mock_retrieve.assert_called_once_with("returns")
    assert result.status == "answered"
    assert result.sources == ["POL-001"]


def test_refund_policy_uses_refunds_topic():
    ticket = TicketInput(
        ticket_id="T-REFUND-POLICY",
        customer_id="C101",
        message="What is your refund policy?",
    )

    with patch(
        "App.service.retrieve_policies",
        return_value={
            "success": True,
            "policies": [
                {
                    "policy_id": "POL-002",
                    "topic": "refunds",
                    "content": "Approved refunds generally take 5–7 business days.",
                }
            ],
        },
    ) as mock_retrieve:
        result = handle_ticket(ticket)

    mock_retrieve.assert_called_once_with("refunds")
    assert result.status == "answered"
    assert result.sources == ["POL-002"]

