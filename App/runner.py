from App.graph import run_support_graph
from App.schemas import TicketInput, TicketResponse


def process_ticket(ticket: TicketInput) -> TicketResponse:
    """Process a support ticket through the LangGraph workflow."""
    return run_support_graph(ticket)