import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from App import rag
from App.rag import GroundedPolicyAnswer


@pytest.fixture
def mock_groq(monkeypatch):
    client = Mock()
    monkeypatch.setattr(rag, "Groq", Mock(return_value=client))
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    return client


def policy_evidence():
    return [
        {
            "policy_id": "POL-002",
            "topic": "refunds",
            "title": "Refund Processing",
            "content": (
                "A refund must be approved before processing. "
                "After approval, it generally takes 5-7 business days."
            ),
        }
    ]


def set_response(client, answer):
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=answer.model_dump_json(),
                )
            )
        ]
    )


def test_grounded_answer_returns_only_valid_policy_citations(mock_groq):
    set_response(
        mock_groq,
        GroundedPolicyAnswer(
            answerable=True,
            answer="Approved refunds generally take 5-7 business days.",
            sources=["POL-002"],
        ),
    )

    answer = rag.generate_grounded_answer(
        "How long do approved refunds take?",
        policy_evidence(),
    )

    assert answer.answerable is True
    assert answer.sources == ["POL-002"]
    request = mock_groq.chat.completions.create.call_args.kwargs
    sent_user_content = json.loads(request["messages"][1]["content"])
    assert sent_user_content["approved_policy_evidence"][0]["policy_id"] == (
        "POL-002"
    )


def test_grounded_answer_safely_abstains_when_model_cannot_answer(mock_groq):
    set_response(
        mock_groq,
        GroundedPolicyAnswer(
            answerable=False,
            answer="Unsupported claim",
            sources=["POL-002"],
        ),
    )

    answer = rag.generate_grounded_answer(
        "Will my refund be approved?",
        policy_evidence(),
    )

    assert answer.answerable is False
    assert answer.answer == ""
    assert answer.sources == []


def test_grounded_answer_rejects_unknown_citations(mock_groq):
    set_response(
        mock_groq,
        GroundedPolicyAnswer(
            answerable=True,
            answer="The order was shipped.",
            sources=["POL-UNKNOWN"],
        ),
    )

    answer = rag.generate_grounded_answer(
        "Where is my order?",
        policy_evidence(),
    )

    assert answer.answerable is False
    assert answer.answer == ""
    assert answer.sources == []
