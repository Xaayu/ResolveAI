
import logging

from App.graph import run_support_graph
from App.logging_config import configure_logging
from App.schemas import TicketInput, TicketResponse

configure_logging()
logger = logging.getLogger(__name__)


def process_ticket(ticket: TicketInput) -> TicketResponse:
    logger.info(
        "Processing ticket_id=%s channel=%s",
        ticket.ticket_id,
        ticket.channel,
    )

    try:
        result = run_support_graph(ticket)
    except Exception:
        logger.exception(
            "Ticket processing failed for ticket_id=%s",
            ticket.ticket_id,
        )
        raise

    logger.info(
        "Completed ticket_id=%s status=%s category=%s",
        result.ticket_id,
        result.status,
        result.category,
    )

    return result
