import logging

from App.graph_state import SupportState
from App.policy_router import select_policy_topic
from App.retrieval import retrieve_policies
from App.rag import generate_grounded_answer
from App.tools import get_order_status
from App.llm_classifier import classify_ticket_safely

logger = logging.getLogger(__name__)


def classify_node(state: SupportState) -> dict[str, str | bool]:
    """Classify the incoming support ticket using LLM with fallback."""
    ticket = state["ticket"]
    result = classify_ticket_safely(ticket.message)

    return {
        "category": result.category,
        "needs_clarification": result.needs_clarification,
        "classification_reason": result.reason,
    }



def route_ticket(state: SupportState) -> str:
    """Choose the next workflow branch from the ticket category."""
    if state.get("needs_clarification", False):
        return "clarification"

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
    agent_attempts = state.get("agent_attempts", 0) + 1

    if not ticket.order_id:
        return {
            "status": "needs_clarification",
            "response": "Please provide your order ID so I can check its status.",
            "order_id": None,
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": False,
        }

    try:
        result = get_order_status(
            order_id=ticket.order_id,
            customer_id=ticket.customer_id,
        )
    except Exception:
        logger.exception("Order specialist attempt %s failed", agent_attempts)
        return {
            "status": "error",
            "response": (
                "I couldn't retrieve your order information right now. "
                "Please try again later."
            ),
            "order_id": ticket.order_id,
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": True,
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
            "agent_attempts": agent_attempts,
            "agent_retryable": error == "order_data_unavailable",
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
        "agent_attempts": agent_attempts,
        "agent_retryable": False,
    }



def policy_node(state: SupportState) -> dict:
    """Retrieve an approved policy relevant to the ticket."""
    ticket = state["ticket"]
    category = state["category"]
    agent_attempts = state.get("agent_attempts", 0) + 1

    if category == "refund":
        topic = "refunds"
    else:
        topic = select_policy_topic(ticket.message)

    try:
        result = retrieve_policies(topic, query=ticket.message)
    except Exception:
        logger.exception("Policy specialist attempt %s failed", agent_attempts)
        return {
            "status": "error",
            "response": (
                "I couldn't retrieve the policy information right now. "
                "Please try again later."
            ),
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": True,
        }

    if not result.get("success"):
        error = result.get("error")
        if error == "conflicting_evidence":
            response = (
                "The approved policies don't provide a clear, consistent "
                "answer. Please contact support to confirm the correct policy."
            )
        else:
            response = (
                "I couldn't retrieve the policy information right now. "
                "Please try again later."
            )

        return {
            "status": "error",
            "response": response,
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": (
                error in {
                    "policy_data_unavailable",
                    "embedding_model_unavailable",
                }
            ),
        }

    policies = result.get("policies", [])

    if not policies:
        if topic is None:
            return {
                "status": "needs_clarification",
                "response": (
                    "Which policy do you need help with: "
                    "returns, refunds, or delivery?"
                ),
                "sources": [],
                "agent_attempts": agent_attempts,
                "agent_retryable": False,
            }

        return {
            "status": "error",
            "response": (
                "I couldn't find an approved policy for that request."
            ),
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": False,
        }

    try:
        answer = generate_grounded_answer(ticket.message, policies)
    except Exception:
        logger.exception("Policy answer generation attempt %s failed", agent_attempts)
        return {
            "status": "error",
            "response": (
                "I couldn't prepare a grounded policy answer right now. "
                "Please try again later."
            ),
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": True,
        }

    approved_sources = {policy["policy_id"] for policy in policies}
    if (
        not answer.answerable
        or not answer.answer.strip()
        or not answer.sources
        or not set(answer.sources).issubset(approved_sources)
    ):
        return {
            "status": "error",
            "response": (
                "The approved policies don't provide a clear, consistent "
                "answer. Please contact support to confirm the correct policy."
            ),
            "sources": [],
            "agent_attempts": agent_attempts,
            "agent_retryable": False,
        }

    return {
        "status": "answered",
        "response": answer.answer,
        "sources": list(dict.fromkeys(answer.sources)),
        "agent_attempts": agent_attempts,
        "agent_retryable": False,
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

    if state.get("needs_clarification", False):
        response = (
            "I couldn't confidently identify your request. "
            "Could you explain what you need help with?"
        )
    elif category == "order_status":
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

