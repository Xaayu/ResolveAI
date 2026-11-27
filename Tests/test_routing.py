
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
