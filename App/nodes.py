from App.classifier import classify_ticket
from App.graph_state import SupportState
from App.graph_state import SupportState
from App.policy_router import select_policy_topic
from App.retrieval import retrieve_policies
from App.tools import get_order_status



def classify_node(state: SupportState) -> dict:
    """Classify the incoming support ticket."""
    ticket = state["ticket"]
    category = classify_ticket(ticket.message)

    return {"category": category}



def route_ticket(state: SupportState) -> str:
    """Choose the next workflow branch from the ticket category."""
    category = state["category"]

    if category == "order_status":
        return "order_status"

    if category in ("policy", "refund"):
        return "policy"

    if category == "delivery_issue":
        return "delivery_issue"

    if category == "unsupported":
        return "unsupported"

    return "clarification"


def order_status_node(state: SupportState) -> dict:
    """Retrieve order status safely for the requesting customer."""
    ticket = state["ticket"]

    if not ticket.order_id:
        return {
            "status": "needs_clarification",
            "response": "Please provide your order ID so I can check its status.",
            "order_id": None,
            "sources": [],
        }

    
    try:
         result = get_order_status(
        order_id=ticket.order_id,
        customer_id=ticket.customer_id,
    )
    except Exception:
     return {
        "status": "error",
        "response": (
            "I couldn't retrieve your order information right now. "
            "Please try again later."
        ),
        "order_id": ticket.order_id,
        "sources": [],
    }


    if not result.get("success"):
        error = result.get("error")

        if error == "order_not_found":
            response = (
                "I couldn't find an order matching those details. "
                "Please check your order ID."
            )
        else:
            response = (
                "The order lookup service is temporarily unavailable. "
                "Please try again later."
            )

        return {
            "status": "error",
            "response": response,
            "order_id": ticket.order_id,
            "sources": [],
        }

    order = result["order"]
    order_status = order["status"]

    if order_status == "shipped":
        response = (
            f"Your order has shipped. "
            f"Estimated delivery: {order['estimated_delivery']}."
            if order.get("estimated_delivery")
            else "Your order has shipped, but an estimated delivery date is unavailable."
        )
    elif order_status == "delivered":
        response = (
            f"Your order was delivered on {order['delivered_at']}."
            if order.get("delivered_at")
            else "Your order is marked as delivered, but the delivery date is unavailable."
        )
    else:
        response = "Your order is currently being processed."

    return {
        "status": "answered",
        "response": response,
        "order_id": order["order_id"],
        "sources": ["order_database"],
    }



def policy_node(state: SupportState) -> dict:
    """Retrieve an approved policy relevant to the ticket."""
    ticket = state["ticket"]
    category = state["category"]

    if category == "refund":
        topic = "refunds"
    else:
        topic = select_policy_topic(ticket.message)

    if topic is None:
        return {
            "status": "needs_clarification",
            "response": (
                "Which policy do you need help with: "
                "returns, refunds, or delivery?"
            ),
            "sources": [],
        }

    result = retrieve_policies(topic)

    if not result.get("success"):
        return {
            "status": "error",
            "response": (
                "I couldn't retrieve the policy information right now. "
                "Please try again later."
            ),
            "sources": [],
        }

    policies = result.get("policies", [])

    if not policies:
        return {
            "status": "error",
            "response": (
                "I couldn't find an approved policy for that request."
            ),
            "sources": [],
        }

    policy = policies[0]

    return {
        "status": "answered",
        "response": policy["content"],
        "sources": [policy["policy_id"]],
    }


def delivery_issue_node(state: SupportState) -> dict:
    """Escalate reported missing or undelivered packages."""
    return {
        "status": "escalated",
        "response": (
            "I'm sorry your package hasn't arrived. "
            "Your case needs further investigation. "
            "No refund or replacement has been issued."
        ),
        "sources": [],
        "escalation_reason": "Delivered package reported missing",
    }
    
    

def unsupported_node(state: SupportState) -> dict:
    """Escalate requests the system cannot safely perform."""
    return {
        "status": "escalated",
        "response": (
            "I can't perform this operation automatically. "
            "Your request needs assistance from a support representative."
        ),
        "sources": [],
        "escalation_reason": "Unsupported operation",
    }


def clarification_node(state: SupportState) -> dict:
    """Ask the customer for information needed to proceed."""
    category = state.get("category", "unknown")

    if category == "order_status":
        response = "Please provide your order ID so I can check its status."
    elif category == "policy":
        response = (
            "Which policy do you need help with: "
            "returns, refunds, or delivery?"
        )
    else:
        response = (
            "I couldn't confidently identify your request. "
            "Could you explain what you need help with?"
        )

    return {
        "status": "needs_clarification",
        "response": response,
        "sources": [],
        "escalation_reason": None,
    }

