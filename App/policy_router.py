
def select_policy_topic(message: str) -> str | None:
    """Select a policy topic using explicit keyword rules."""

    text = message.lower().strip()

    refund_policy_keywords = [
        "refund policy",
        "refund processing time",
        "how long does a refund take",
        "how long does refund take",
    ]

    return_policy_keywords = [
        "return policy",
        "return window",
        "eligible for return",
        "return this item",
        "return an item",
    ]

    delivery_policy_keywords = [
        "delivery policy",
        "delivery investigation",
        "package marked delivered",
    ]

    if any(keyword in text for keyword in refund_policy_keywords):
        return "refunds"

    if any(keyword in text for keyword in return_policy_keywords):
        return "returns"

    if any(keyword in text for keyword in delivery_policy_keywords):
        return "delivery"

    return None
