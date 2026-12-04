
import logging

import pytest

from App import runner
from App.schemas import TicketInput


def test_runner_logs_ticket_processing(caplog):
    ticket = TicketInput(
        ticket_id="LOG-001",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    with caplog.at_level(logging.INFO):
        result = runner.process_ticket(ticket)

    assert result.status == "answered"
    assert "Processing ticket_id=LOG-001" in caplog.text
    assert "Completed ticket_id=LOG-001" in caplog.text


def test_runner_logs_unexpected_failure(monkeypatch, caplog):
    def fail_graph(ticket):
        raise RuntimeError("Simulated graph failure")

    monkeypatch.setattr(runner, "run_support_graph", fail_graph)

    ticket = TicketInput(
        ticket_id="LOG-002",
        customer_id="C101",
        message="Where is my order?",
        order_id="ORD-1001",
    )

    with caplog.at_level(logging.ERROR):
        with pytest.raises(RuntimeError, match="Simulated graph failure"):
            runner.process_ticket(ticket)

    assert "Ticket processing failed for ticket_id=LOG-002" in caplog.text
