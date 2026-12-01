
def classify_ticket(message: str) -> str:
    """Classify a support ticket using prioritized keyword rules."""

    text = message.lower().strip()

    if not text:
        return "unknown"

    # 1. Unsupported operations
    unsupported_keywords = [
        "change address",
        "update address",
        "change my address",
        "change my delivery address",
        "update my delivery address",
        "cancel my order",
        "change my order",
        "update where my package should be delivered",
        "change where my package should be delivered",
    ]

    if any(keyword in text for keyword in unsupported_keywords):
        return "unsupported"

    # 2. Delivery problems take priority over refund requests
    delivery_keywords = [
        "not received",
        "didn't receive",
        "did not receive",
        "never arrived",
        "marked delivered",
        "says delivered",
        "hasn't arrived",
        "has not arrived",
        "not delivered",
        "didn't arrive",
        "did not arrive",
        "package hasn't come",
        "my order is late",
        "order is late",
        "my delivery is late",
        "delivery is late",
    ]

    if any(keyword in text for keyword in delivery_keywords):
        return "delivery_issue"

    # 3. Policy questions must be checked before refund requests
    policy_keywords = [
        "return policy",
        "return window",
        "return this item",
        "return an item",
        "eligible for return",
        "refund policy",
        "how long does a refund take",
        "how long does refund take",
        "refund processing time",
    ]

    if any(keyword in text for keyword in policy_keywords):
        return "policy"

    # 4. Explicit refund requests
    refund_keywords = [
        "refund",
        "money back",
        "return my money",
    ]

    if any(keyword in text for keyword in refund_keywords):
        return "refund"

    # 5. Order tracking
    order_keywords = [
        "where is my order",
        "track my order",
        "order status",
        "has my order shipped",
        "when will my order arrive",
    ]

    if any(keyword in text for keyword in order_keywords):
        return "order_status"

    return "unknown"
