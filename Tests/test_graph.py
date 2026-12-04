
from App.graph import run_support_graph
from App.schemas import TicketInput
import pytest
from pydantic import ValidationError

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



def test_graph_does_not_expose_another_customers_order():
    ticket = TicketInput(
        ticket_id="SEC-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1002",
    )

    result = run_support_graph(ticket)

    assert result.status == "error"
    assert result.sources == []
    assert "delivered" not in result.response.lower()
    assert "2026-11-25" not in result.response



def test_graph_handles_unavailable_policy_data(monkeypatch):
    from App import nodes
    from App.graph import run_support_graph
    from App.schemas import TicketInput

    monkeypatch.setattr(
        nodes,
        "retrieve_policies",
        lambda topic, *, query: {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        },
    )

    ticket = TicketInput(
        ticket_id="FAIL-POL-001",
        customer_id="C101",
        message="What is your refund policy?",
    )

    result = run_support_graph(ticket)

    assert result.status == "error"
    assert result.sources == []
    assert "couldn't retrieve the policy information" in (
        result.response.lower()
    )


def test_ticket_input_rejects_empty_message():
    with pytest.raises(ValidationError) as exc_info:
        TicketInput(
            ticket_id="EDGE-EMPTY-001",
            customer_id="C101",
            message="",
        )

    assert "message" in str(exc_info.value)


def test_graph_clarifies_ambiguous_policy_request():
    from App.graph import run_support_graph
    from App.schemas import TicketInput

    ticket = TicketInput(
        ticket_id="EDGE-AMB-001",
        customer_id="C101",
        message="Tell me about your policy.",
    )

    result = run_support_graph(ticket)

    assert result.status == "needs_clarification"
    assert result.sources == []


def test_graph_prioritizes_unsupported_action_over_refund():
    ticket = TicketInput(
        ticket_id="EDGE-CONFLICT-001",
        customer_id="C101",
        message="Cancel my order and give me a refund.",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.category == "unsupported"
    assert result.status == "escalated"
    assert result.sources == []



def test_graph_handles_unexpected_order_tool_failure(monkeypatch):
    from App import nodes
    from App.graph import run_support_graph
    from App.schemas import TicketInput

    def failing_order_lookup(*args, **kwargs):
        raise RuntimeError("Internal database connection details")

    monkeypatch.setattr(
        nodes,
        "get_order_status",
        failing_order_lookup,
    )

    ticket = TicketInput(
        ticket_id="FAIL-ORDER-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.status in {"error", "escalated"}
    assert "internal database connection details" not in (
        result.response.lower()
    )

def test_graph_falls_back_when_groq_fails(monkeypatch):
    from App import llm_classifier
    from App.graph import run_support_graph
    from App.schemas import TicketInput

    def failing_llm(message):
        raise RuntimeError("Groq unavailable")

    monkeypatch.setattr(
        llm_classifier,
        "classify_ticket_with_llm",
        failing_llm,
    )

    ticket = TicketInput(
        ticket_id="LLM-FALLBACK-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.category == "order_status"
    assert result.status == "answered"


def test_graph_clarifies_when_classification_is_uncertain(monkeypatch):
    from App import nodes
    from App.llm_schemas import TicketClassification

    monkeypatch.setattr(
        nodes,
        "classify_ticket_safely",
        lambda message: TicketClassification(
            category="order_status",
            needs_clarification=True,
            reason="The intended request is ambiguous.",
        ),
    )

    ticket = TicketInput(
        ticket_id="UNCERTAIN-001",
        customer_id="C101",
        message="Maybe my order?",
        order_id="ORD-1001",
    )

    result = run_support_graph(ticket)

    assert result.status == "needs_clarification"
    assert result.category == "order_status"
    assert result.sources == []
    assert "confidently identify" in result.response.lower()


def test_graph_retries_order_specialist_and_recovers(monkeypatch):
    from App import nodes
    from App.llm_schemas import TicketClassification

    monkeypatch.setattr(
        nodes,
        "classify_ticket_safely",
        lambda message: TicketClassification(
            category="order_status",
            needs_clarification=False,
            reason="The customer asks for order status.",
        ),
    )
    attempts = 0

    def lookup_order(*, order_id, customer_id):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("Temporary database failure")
        return {
            "success": True,
            "order": {
                "order_id": order_id,
                "status": "shipped",
                "estimated_delivery": "2026-12-10",
                "delivered_at": None,
            },
        }

    monkeypatch.setattr(nodes, "get_order_status", lookup_order)

    result = run_support_graph(
        TicketInput(
            ticket_id="RETRY-ORDER-001",
            customer_id="C101",
            message="Where is my order?",
            order_id="ORD-1001",
        )
    )

    assert attempts == 2
    assert result.status == "answered"
    assert result.sources == ["order_database"]


def test_graph_stops_retrying_policy_specialist_after_attempt_limit(monkeypatch):
    from App import nodes
    from App.llm_schemas import TicketClassification

    monkeypatch.setattr(
        nodes,
        "classify_ticket_safely",
        lambda message: TicketClassification(
            category="policy",
            needs_clarification=False,
            reason="The customer asks about policy.",
        ),
    )
    attempts = 0

    def fail_policy_lookup(topic, *, query):
        nonlocal attempts
        attempts += 1
        raise RuntimeError("Internal policy database details")

    monkeypatch.setattr(nodes, "retrieve_policies", fail_policy_lookup)

    result = run_support_graph(
        TicketInput(
            ticket_id="RETRY-POLICY-001",
            customer_id="C101",
            message="What is your refund policy?",
        )
    )

    assert attempts == 2
    assert result.status == "error"
    assert result.sources == []
    assert "internal policy database details" not in result.response.lower()
    assert "couldn't retrieve" in result.response.lower()