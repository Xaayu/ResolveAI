
from App.runner import process_ticket
from App.schemas import TicketInput


def test_runner_processes_order_status_ticket():
    ticket = TicketInput(
        ticket_id="RUN-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = process_ticket(ticket)

    assert result.ticket_id == "RUN-001"
    assert result.status == "answered"
    assert result.category == "order_status"
    assert result.sources == ["order_database"]


def test_runner_returns_refund_policy_without_issuing_refund():
    ticket = TicketInput(
        ticket_id="RUN-002",
        customer_id="C101",
        message="I want a refund.",
    )

    result = process_ticket(ticket)

    assert result.status == "answered"
    assert result.sources == ["POL-002"]
    assert "refund" in result.response.lower()
