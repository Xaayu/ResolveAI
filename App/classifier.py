
def classify_ticket(message: str) -> str:
    """Classify a support ticket using simple keyword rules."""

    text = message.lower().strip()

    if not text:
        return "unknown"

    # Unsupported actions must be detected explicitly
    unsupported_keywords = [
    "change address",
    "update address",
    "change my address",
    "change my delivery address",
    "update my delivery address",
    "cancel my order",
    "change my order"
]


    if any(keyword in text for keyword in unsupported_keywords):
        return "unsupported"

    # Delivery disputes need special handling
    delivery_keywords = [
        "not received",
        "didn't receive",
        "did not receive",
        "never arrived",
        "marked delivered",
        "says delivered"
    ]

    if any(keyword in text for keyword in delivery_keywords):
        return "delivery_issue"

    # Refund requests
    refund_keywords = [
        "refund",
        "money back",
        "return my money"
    ]

    if any(keyword in text for keyword in refund_keywords):
        return "refund"

    # Order tracking
    order_keywords = [
        "where is my order",
        "track my order",
        "order status",
        "has my order shipped",
        "when will my order arrive"
    ]

    if any(keyword in text for keyword in order_keywords):
        return "order_status"

    # General policy questions
    policy_keywords = [
        "return policy",
        "return window",
        "return this item",
        "return an item",
        "eligible for return",
        "refund policy",
        "how long does a refund take"
    ]

    if any(keyword in text for keyword in policy_keywords):
        return "policy"

    return "unknown"
