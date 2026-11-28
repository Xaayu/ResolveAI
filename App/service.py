
from App.schemas import TicketInput, TicketResponse
from App.classifier import classify_ticket
from App.tools import get_order_status
from App.retrieval import retrieve_policies
from App.policy_router import select_policy_topic

def handle_ticket(ticket: TicketInput) -> TicketResponse:
    category = classify_ticket(ticket.message)

    # Unsupported requests must not execute actions
    if category == "unsupported":
        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="escalated",
            response=(
                "This request is not supported by our automated "
                "system. Please contact a human support agent."
            ),
            category="unsupported",
            escalation_reason="Unsupported operation"
        )

    # Unknown requests need clarification
    if category == "unknown":
        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="needs_clarification",
            response=(
                "Could you provide more details about your "
                "support request?"
            ),
            category="unknown"
        )

    # Order status: retrieve facts from the order database
    if category == "order_status":
        if not ticket.order_id:
            return TicketResponse(
                ticket_id=ticket.ticket_id,
                status="needs_clarification",
                response="Please provide your order ID so I can check its status.",
                category="order_status"
            )

        result = get_order_status(ticket.order_id, ticket.customer_id)

        if not result["success"]:
            error = result.get("error", "unknown_error")

            if error == "order_not_found":
                return TicketResponse(
                    ticket_id=ticket.ticket_id,
                    status="error",
                    response=(
                        "I couldn't retrieve an order matching those details. "
                        "Please verify your order ID or contact support."
                    ),
                    category="order_status",
                    order_id=ticket.order_id,
                )

            return TicketResponse(
                ticket_id=ticket.ticket_id,
                status="error",
                response=(
                    "The order lookup service is temporarily unavailable. "
                    "Please try again later or contact support."
                ),
                category="order_status",
                order_id=ticket.order_id,
            )

        order = result["order"]

        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="answered",
            response=(
                f"Your order is currently {order['status']}. "
                f"Estimated delivery: "
                f"{order['estimated_delivery'] or 'not available'}."
            ),
            category="order_status",
            order_id=order["order_id"],
            sources=["order_database"]
        )

    # Delivery disputes require investigation
    if category == "delivery_issue":
        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="escalated",
            response=(
                "I'm sorry your package hasn't arrived. "
                "This requires an investigation by our support team."
            ),
            category="delivery_issue",
            order_id=ticket.order_id,
            escalation_reason="Delivered package reported missing"
        )

    # Refund requests explain the policy without executing a payment action.
    if category == "refund":
        result = retrieve_policies("refunds")

        if not result["success"] or not result["policies"]:
            return TicketResponse(
                ticket_id=ticket.ticket_id,
                status="error",
                response=(
                    "I couldn't retrieve the refund policy. "
                    "Please contact support for assistance."
                ),
                category="refund",
            )

        policy = result["policies"][0]

        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="answered",
            response=policy["content"],
            category="refund",
            order_id=ticket.order_id,
            sources=[policy["policy_id"]],
        )


    # General policy questions
    
    # General policy questions
    if category == "policy":
        topic = select_policy_topic(ticket.message)

        if topic is None:
            return TicketResponse(
                ticket_id=ticket.ticket_id,
                status="needs_clarification",
                response=(
                    "Which policy do you need help with: "
                    "returns, refunds, or delivery?"
                ),
                category="policy",
            )

        result = retrieve_policies(topic)

        if not result.get("success") or not result.get("policies"):
            return TicketResponse(
                ticket_id=ticket.ticket_id,
                status="error",
                response=(
                    "I couldn't retrieve the relevant policy. "
                    "Please contact support for assistance."
                ),
                category="policy",
            )

        policy = result["policies"][0]

        return TicketResponse(
            ticket_id=ticket.ticket_id,
            status="answered",
            response=policy["content"],
            category="policy",
            sources=[policy["policy_id"]],
        )


    # Defensive fallback
    return TicketResponse(
        ticket_id=ticket.ticket_id,
        status="needs_clarification",
        response="Please provide more details about your request.",
        category="unknown"
    )