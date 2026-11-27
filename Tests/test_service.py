
from App.schemas import TicketInput
from App.service import handle_ticket

from App.schemas import TicketInput
from App.service import handle_ticket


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


def test_order_status_success():
    ticket = TicketInput(
        ticket_id="T001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001"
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
