
import pytest

from App.policy_router import select_policy_topic


@pytest.mark.parametrize(
    "message, expected",
    [
        ("What is your refund policy?", "refunds"),
        ("How long does a refund take?", "refunds"),
        ("What is your return policy?", "returns"),
        ("Am I eligible for return?", "returns"),
        ("What is your delivery policy?", "delivery"),
        ("Can you explain your policies?", None),
    ],
)
def test_select_policy_topic(message, expected):
    assert select_policy_topic(message) == expected
