
from App.graph import run_support_graph
from App.schemas import TicketInput


def test_graph_answers_order_status():
    ticket = TicketInput(
        ticket_id="TG-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.ticket_id == "TG-001"
    assert result.status == "answered"
    assert result.category == "order_status"
    assert result.sources == ["order_database"]
    assert "shipped" in result.response.lower()


def test_graph_escalates_missing_delivery():
    ticket = TicketInput(
        ticket_id="TG-002",
        customer_id="C102",
        message="My package says delivered but I never received it.",
        order_id="ORD-1002",
    )

    result = run_support_graph(ticket)

    assert result.status == "escalated"
    assert result.category == "delivery_issue"
    assert result.escalation_reason is not None
    assert "refund or replacement" in result.response.lower()


def test_graph_requests_clarification():
    ticket = TicketInput(
        ticket_id="TG-003",
        customer_id="C101",
        message="Hello",
    )

    result = run_support_graph(ticket)

    assert result.status == "needs_clarification"
    assert result.category == "unknown"



def test_graph_returns_refund_policy():
    ticket = TicketInput(
        ticket_id="TG-004",
        customer_id="C101",
        message="I want a refund.",
    )

    result = run_support_graph(ticket)

    assert result.status == "answered"
    assert result.category == "refund"
    assert "POL-002" in result.sources


def test_graph_escalates_unsupported_request():
    ticket = TicketInput(
        ticket_id="TG-005",
        customer_id="C101",
        message="Please change my delivery address.",
    )

    result = run_support_graph(ticket)

    assert result.status == "escalated"
    assert result.category == "unsupported"
    assert result.escalation_reason == "Unsupported operation"


def test_graph_handles_unknown_order():
    ticket = TicketInput(
        ticket_id="TG-006",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-9999",
    )

    result = run_support_graph(ticket)

    assert result.status == "error"
    assert "couldn't find an order" in result.response.lower()
    assert result.sources == []



from App.graph import run_support_graph
from App.schemas import TicketInput


def test_graph_answers_order_status():
    ticket = TicketInput(
        ticket_id="TG-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.ticket_id == "TG-001"
    assert result.status == "answered"
    assert result.category == "order_status"
    assert result.sources == ["order_database"]
    assert "shipped" in result.response.lower()


def test_graph_escalates_missing_delivery():
    ticket = TicketInput(
        ticket_id="TG-002",
        customer_id="C102",
        message="My package says delivered but I never received it.",
        order_id="ORD-1002",
    )

    result = run_support_graph(ticket)

    assert result.status == "escalated"
    assert result.category == "delivery_issue"
    assert result.escalation_reason is not None
    assert "refund or replacement" in result.response.lower()


def test_graph_requests_clarification():
    ticket = TicketInput(
        ticket_id="TG-003",
        customer_id="C101",
        message="Hello",
    )

    result = run_support_graph(ticket)

    assert result.status == "needs_clarification"
    assert result.category == "unknown"


from App.service import handle_ticket


def assert_graph_matches_service(ticket):
    service_result = handle_ticket(ticket)
    graph_result = run_support_graph(ticket)

    assert graph_result.status == service_result.status
    assert graph_result.category == service_result.category
    assert graph_result.order_id == service_result.order_id
    assert graph_result.sources == service_result.sources
    assert graph_result.escalation_reason == service_result.escalation_reason


def test_graph_matches_service_for_order_status():
    ticket = TicketInput(
        ticket_id="PAR-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )
    assert_graph_matches_service(ticket)


def test_graph_matches_service_for_refund():
    ticket = TicketInput(
        ticket_id="PAR-002",
        customer_id="C101",
        message="I want a refund.",
    )
    assert_graph_matches_service(ticket)


def test_graph_matches_service_for_missing_delivery():
    ticket = TicketInput(
        ticket_id="PAR-003",
        customer_id="C102",
        message="My package says delivered but I never received it.",
        order_id="ORD-1002",
    )
    assert_graph_matches_service(ticket)


def test_graph_matches_service_for_unsupported_request():
    ticket = TicketInput(
        ticket_id="PAR-004",
        customer_id="C101",
        message="Please change my delivery address.",
    )
    assert_graph_matches_service(ticket)


def test_graph_matches_service_for_unknown_order():
    ticket = TicketInput(
        ticket_id="PAR-005",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-9999",
    )
    assert_graph_matches_service(ticket)
