from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from App import llm_classifier
from App.llm_schemas import TicketClassification


@pytest.fixture
def mock_groq(monkeypatch):
    fake_client = Mock()

    monkeypatch.setattr(
        llm_classifier,
        "Groq",
        Mock(return_value=fake_client),
    )

    return fake_client


def make_response(classification):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=classification.model_dump_json()
                )
            )
        ]
    )


def test_groq_classifies_order_tracking(mock_groq):
    mock_groq.chat.completions.create.return_value = make_response(
        TicketClassification(
            category="order_status",
            needs_clarification=False,
            reason="The customer asks to track an order.",
        )
    )

    result = llm_classifier.classify_ticket_with_llm(
        "Where is my order?"
    )

    assert result.category == "order_status"
    assert result.needs_clarification is False
    mock_groq.chat.completions.create.assert_called_once()


def test_groq_classifies_refund_request(mock_groq):
    mock_groq.chat.completions.create.return_value = make_response(
        TicketClassification(
            category="refund",
            needs_clarification=False,
            reason="The customer requests money back.",
        )
    )

    result = llm_classifier.classify_ticket_with_llm(
        "I want my money back."
    )

    assert result.category == "refund"
    assert result.needs_clarification is False


def test_groq_rejects_empty_response(mock_groq):
    mock_groq.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="")
            )
        ]
    )

    with pytest.raises(ValueError, match="empty classification"):
        llm_classifier.classify_ticket_with_llm("Where is my order?")
        
        
def test_safe_classifier_falls_back_when_groq_fails(monkeypatch):
    monkeypatch.setattr(
        llm_classifier,
        "classify_ticket_with_llm",
        Mock(side_effect=RuntimeError("Groq unavailable")),
    )

    result = llm_classifier.classify_ticket_safely(
        "Where is my order?"
    )

    assert result.category == "order_status"
    assert result.needs_clarification is False


def test_safe_classifier_marks_unknown_for_unclear_message(monkeypatch):
    monkeypatch.setattr(
        llm_classifier,
        "classify_ticket_with_llm",
        Mock(side_effect=RuntimeError("Groq unavailable")),
    )

    result = llm_classifier.classify_ticket_safely("Hello")

    assert result.category == "unknown"
    assert result.needs_clarification is True