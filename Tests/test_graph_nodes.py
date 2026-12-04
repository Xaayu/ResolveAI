from App.graph_state import SupportState
from App.nodes import classify_node
from App.schemas import TicketInput
from App.nodes import route_ticket
from App.nodes import order_status_node
from App.nodes import delivery_issue_node, unsupported_node
from App.nodes import policy_node



from App.nodes import clarification_node



def test_classify_node_identifies_order_status():
    from App.llm_schemas import TicketClassification
    from unittest.mock import patch

    ticket = TicketInput(
        ticket_id="T-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    state: SupportState = {"ticket": ticket}

    classification = TicketClassification(
        category="order_status",
        needs_clarification=False,
        reason="The customer asks to track an order.",
    )
    with patch(
        "App.nodes.classify_ticket_safely",
        return_value=classification,
    ):
        result = classify_node(state)

    assert result == {
        "category": "order_status",
        "needs_clarification": False,
        "classification_reason": "The customer asks to track an order.",
    }


def test_classify_node_preserves_uncertainty():
    from App.llm_schemas import TicketClassification
    from unittest.mock import patch

    ticket = TicketInput(
        ticket_id="T-UNCERTAIN",
        customer_id="C101",
        message="Maybe my order?",
    )

    classification = TicketClassification(
        category="order_status",
        needs_clarification=True,
        reason="The intended request is ambiguous.",
    )
    with patch(
        "App.nodes.classify_ticket_safely",
        return_value=classification,
    ):
        result = classify_node({"ticket": ticket})

    assert result["needs_clarification"] is True
    assert result["classification_reason"] == (
        "The intended request is ambiguous."
    )


def test_classify_node_identifies_delivery_issue():
    from App.llm_schemas import TicketClassification
    from unittest.mock import patch

    ticket = TicketInput(
        ticket_id="T-002",
        customer_id="C101",
        message="My package says delivered but I never received it.",
    )

    state: SupportState = {"ticket": ticket}

    classification = TicketClassification(
        category="delivery_issue",
        needs_clarification=False,
        reason="The package is marked delivered but was not received.",
    )
    with patch(
        "App.nodes.classify_ticket_safely",
        return_value=classification,
    ):
        result = classify_node(state)

    assert result == {
        "category": "delivery_issue",
        "needs_clarification": False,
        "classification_reason": (
            "The package is marked delivered but was not received."
        ),
    }



def test_route_ticket_sends_refund_to_policy():
    state = {"category": "refund"}

    assert route_ticket(state) == "policy"


def test_route_ticket_sends_unknown_to_clarification():
    state = {"category": "unknown"}

    assert route_ticket(state) == "clarification"


def test_route_ticket_clarifies_uncertain_known_category():
    state = {
        "category": "order_status",
        "needs_clarification": True,
        "classification_reason": "The intended request is ambiguous.",
    }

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
    from App.rag import GroundedPolicyAnswer

    mock_retrieve.return_value = {
        "success": True,
        "policies": [
            {
                "policy_id": "POL-002",
                "topic": "refunds",
                "title": "Refund Processing",
                "content": "Approved refunds generally take 5–7 business days.",
            }
        ],
    }

    ticket = TicketInput(
        ticket_id="T-006",
        customer_id="C101",
        message="I want a refund.",
    )

    grounded_answer = GroundedPolicyAnswer(
        answerable=True,
        answer="Approved refunds generally take 5–7 business days.",
        sources=["POL-002"],
    )
    with patch(
        "App.nodes.generate_grounded_answer",
        return_value=grounded_answer,
    ) as mock_generate:
        result = policy_node({
            "ticket": ticket,
            "category": "refund",
        })

    assert result["status"] == "answered"
    assert result["sources"] == ["POL-002"]
    assert "5–7 business days" in result["response"]
    mock_retrieve.assert_called_once_with(
        "refunds",
        query="I want a refund.",
    )
    mock_generate.assert_called_once_with(
        "I want a refund.",
        mock_retrieve.return_value["policies"],
    )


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


def test_policy_node_rejects_unretrieved_source_citations(monkeypatch):
    from App import nodes
    from App.rag import GroundedPolicyAnswer

    monkeypatch.setattr(
        nodes,
        "retrieve_policies",
        lambda topic, *, query: {
            "success": True,
            "policies": [
                {
                    "policy_id": "POL-002",
                    "topic": "refunds",
                    "title": "Refund Processing",
                    "content": "Refunds require approval.",
                }
            ],
        },
    )
    monkeypatch.setattr(
        nodes,
        "generate_grounded_answer",
        lambda query, policies: GroundedPolicyAnswer(
            answerable=True,
            answer="A fabricated answer.",
            sources=["POL-999"],
        ),
    )

    result = nodes.policy_node({
        "ticket": TicketInput(
            ticket_id="T-UNCITED",
            customer_id="C101",
            message="What is your refund policy?",
        ),
        "category": "policy",
    })

    assert result["status"] == "error"
    assert result["sources"] == []
    assert "clear, consistent answer" in result["response"].lower()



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


def test_clarification_node_does_not_assume_uncertain_intent():
    result = clarification_node({
        "category": "order_status",
        "needs_clarification": True,
        "classification_reason": "The intended request is ambiguous.",
    })

    assert result["status"] == "needs_clarification"
    assert "confidently identify" in result["response"].lower()


def test_clarification_node_handles_missing_order_id():
    result = clarification_node({"category": "order_status"})

    assert result["status"] == "needs_clarification"
    assert "order ID" in result["response"]


def test_clarification_node_handles_ambiguous_policy():
    result = clarification_node({"category": "policy"})

    assert result["status"] == "needs_clarification"
    assert "returns, refunds, or delivery" in result["response"]


def test_policy_node_handles_unavailable_policy_data(monkeypatch):
    from App import nodes

    monkeypatch.setattr(
        nodes,
        "retrieve_policies",
        lambda topic, *, query: {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        },
    )

    state = {
        "ticket": {
            "message": "What is your refund policy?",
        },
        "category": "refund",
    }

    result = policy_node(state)

    assert result["status"] == "error"
    assert result["sources"] == []
    assert "couldn't retrieve the policy information" in (
        result["response"].lower()
    )
