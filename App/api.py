
from fastapi import FastAPI

from App.runner import process_ticket
from App.schemas import TicketInput, TicketResponse

app = FastAPI(
    title="ResolveAI API",
    description="A rule-based customer support workflow powered by LangGraph.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/tickets", response_model=TicketResponse)
def create_ticket(ticket: TicketInput) -> TicketResponse:
    return process_ticket(ticket)



import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from App.runner import process_ticket
from App.schemas import TicketInput, TicketResponse

logger = logging.getLogger(__name__)

app = FastAPI(
    title="ResolveAI API",
    description="A rule-based customer support workflow powered by LangGraph.",
    version="0.1.0",
)


@app.middleware("http")
async def handle_unexpected_exception(
    request: Request,
    call_next,
) -> JSONResponse:
    try:
        return await call_next(request)
    except Exception:
        logger.exception(
            "Unhandled API exception on %s %s",
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An unexpected error occurred. Please try again later."
            },
        )


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/tickets", response_model=TicketResponse)
def create_ticket(ticket: TicketInput) -> TicketResponse:
    return process_ticket(ticket)
