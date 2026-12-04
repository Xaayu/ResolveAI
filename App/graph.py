
from langgraph.graph import END, START, StateGraph

from App.graph_state import SupportState
from App.nodes import (
    classify_node,
    order_status_node,
    policy_node,
    delivery_issue_node,
    unsupported_node,
    clarification_node,
    route_ticket,
)
from App.schemas import TicketInput, TicketResponse

MAX_AGENT_ATTEMPTS = 2


def route_agent_result(state: SupportState) -> str:
    """Retry a specialist only for retryable failures within the attempt limit."""
    if (
        state.get("agent_retryable", False)
        and state.get("agent_attempts", 0) < MAX_AGENT_ATTEMPTS
    ):
        return "retry"

    return "done"


def build_support_graph():
    """Build and compile the customer-support workflow."""
    workflow = StateGraph(SupportState)

    # Register nodes
    workflow.add_node("classify", classify_node)
    workflow.add_node("order_specialist", order_status_node)
    workflow.add_node("policy_specialist", policy_node)
    workflow.add_node("delivery_issue", delivery_issue_node)
    workflow.add_node("unsupported", unsupported_node)
    workflow.add_node("clarification", clarification_node)

    # Define workflow entry point
    workflow.add_edge(START, "classify")

    # Route based on the classified category
    workflow.add_conditional_edges(
        "classify",
        route_ticket,
        {
            "order_status": "order_specialist",
            "policy": "policy_specialist",
            "delivery_issue": "delivery_issue",
            "unsupported": "unsupported",
            "clarification": "clarification",
        },
    )

    workflow.add_conditional_edges(
        "order_specialist",
        route_agent_result,
        {
            "retry": "order_specialist",
            "done": END,
        },
    )
    workflow.add_conditional_edges(
        "policy_specialist",
        route_agent_result,
        {
            "retry": "policy_specialist",
            "done": END,
        },
    )

    workflow.add_edge("delivery_issue", END)
    workflow.add_edge("unsupported", END)
    workflow.add_edge("clarification", END)

    return workflow.compile()


support_graph = build_support_graph()


def run_support_graph(ticket: TicketInput) -> TicketResponse:
    """Execute the graph and validate its final response."""
    initial_state: SupportState = {
        "ticket": ticket,
        "order_id": ticket.order_id,
        "sources": [],
        "escalation_reason": None,
    }

    final_state = support_graph.invoke(initial_state)

    return TicketResponse(
        ticket_id=ticket.ticket_id,
        status=final_state.get("status", "error"),
        response=final_state.get(
            "response",
            "The request could not be processed.",
        ),
        category=final_state["category"],
        order_id=final_state.get("order_id"),
        sources=final_state.get("sources", []),
        escalation_reason=final_state.get("escalation_reason"),
    )
