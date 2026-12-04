
import pytest
from App.classifier import classify_ticket


@pytest.mark.parametrize(
    "message, expected",
    [
        ("Where is my order?", "order_status"),
        ("Can I return this item?", "policy"),
        ("Please refund my money", "refund"),
        (
            "My package says delivered but I didn't receive it",
            "delivery_issue"
        ),
        ("Change my delivery address", "unsupported"),
        ("Tell me a joke", "unknown"),
        ("   ", "unknown"),
    ],
)
def test_classify_ticket(message, expected):
    assert classify_ticket(message) == expected



@pytest.mark.parametrize(
    "message, expected",
    [
        (
            "Where is my order? I want a refund.",
            "refund",
        ),
        (
            "My order hasn't arrived, and I want a refund.",
            "delivery_issue",
        ),
        (
            "What is your refund policy?",
            "policy",
        ),
        (
            "My package says delivered, but I didn't receive it.",
            "delivery_issue",
        ),
        (
            "Cancel my order and refund me.",
            "unsupported",
        ),
        (
            "I want my money back.",
            "refund",
        ),
    ],
)
def test_mixed_intent_routing(message, expected):
    assert classify_ticket(message) == expected


def test_late_order_is_delivery_issue():
    assert classify_ticket("My order is late.") == "delivery_issue"


def test_late_delivery_is_delivery_issue():
    assert classify_ticket("My delivery is late.") == "delivery_issue"


def test_package_destination_change_is_unsupported():
    assert (
        classify_ticket(
            "Can you update where my package should be delivered?"
        )
        == "unsupported"
    )
