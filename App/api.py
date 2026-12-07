import logging
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from App.audit import (
    create_controlled_action,
    decide_controlled_action,
    get_controlled_action,
    complete_idempotency_request,
    get_review_item,
    list_controlled_actions,
    hash_request,
    list_review_items,
    record_audit_event,
    release_idempotency_request,
    resolve_review_item,
    reserve_idempotency_key,
)
from App.auth import (
    authenticate_customer,
    authenticate_reviewer,
    authentication_is_configured,
)
from App.order_schemas import OrderRecord
from App.runner import process_ticket
from App.schemas import (
    ControlledActionDecision,
    ControlledActionRecord,
    ControlledActionRequest,
    ReviewDecision,
    ReviewQueueItem,
    TicketInput,
    TicketResponse,
)
from App.tools import get_order_status

logger = logging.getLogger(__name__)

app = FastAPI(
    title="ResolveAI API",
    description=(
        "A customer support workflow with authenticated ticket processing, "
        "human review, and simulation-only approval-gated actions."
    ),
    version="0.1.0",
)

APP_DIRECTORY = Path(__file__).resolve().parent
app.mount(
    "/static",
    StaticFiles(directory=APP_DIRECTORY / "static"),
    name="static",
)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def support_console() -> HTMLResponse:
    return HTMLResponse(
        (APP_DIRECTORY / "templates" / "index.html").read_text(
            encoding="utf-8"
        )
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


@app.get("/auth/status", include_in_schema=False)
def auth_status() -> dict[str, bool]:
    return {"configured": authentication_is_configured()}


@app.post("/tickets", response_model=TicketResponse)
def create_ticket(
    ticket: TicketInput,
    idempotency_key: str = Header(
        min_length=8,
        max_length=128,
        alias="Idempotency-Key",
    ),
    authenticated_customer: str = Depends(authenticate_customer),
) -> TicketResponse:
    if ticket.customer_id != authenticated_customer:
        record_audit_event(
            authenticated_customer,
            ticket.ticket_id,
            "authorization.customer_mismatch",
            idempotency_key,
            {"denied": True},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ticket customer_id must match the authenticated customer.",
        )

    request_hash = hash_request(ticket.model_dump(mode="json"))
    decision, cached_response = reserve_idempotency_key(
        authenticated_customer,
        ticket.ticket_id,
        idempotency_key,
        request_hash,
    )
    if decision == "conflict":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key was already used for a different request.",
        )
    if decision == "in_progress":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A request with this idempotency key is still in progress.",
        )
    if decision == "replay":
        if cached_response is None:
            raise RuntimeError("Completed idempotency record has no response.")
        return cached_response

    try:
        response = process_ticket(ticket)
    except Exception:
        release_idempotency_request(
            authenticated_customer,
            ticket.ticket_id,
            idempotency_key,
            request_hash,
        )
        raise

    complete_idempotency_request(
        authenticated_customer,
        ticket.ticket_id,
        idempotency_key,
        request_hash,
        response,
        ticket.message,
    )
    return response


@app.get("/reviews", response_model=list[ReviewQueueItem])
def get_review_queue(
    status_filter: Literal["pending", "resolved", "dismissed", "all"] = Query(
        default="pending",
        alias="status",
        pattern="^(pending|resolved|dismissed|all)$",
    ),
    limit: int = Query(default=50, ge=1, le=200),
    reviewer: str = Depends(authenticate_reviewer),
) -> list[ReviewQueueItem]:
    logger.debug("Reviewer %s listed the review queue", reviewer)
    return list_review_items(status_filter, limit)


@app.post(
    "/reviews/{review_id}/decision",
    response_model=ReviewQueueItem,
)
def decide_review_item(
    review_id: int,
    decision: ReviewDecision,
    reviewer: str = Depends(authenticate_reviewer),
) -> ReviewQueueItem:
    outcome = resolve_review_item(
        review_id,
        reviewer,
        decision.decision,
        decision.note,
    )
    if outcome == "not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review item not found.",
        )
    if outcome == "already_reviewed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Review item has already been decided.",
        )
    item = get_review_item(review_id)
    if item is None:
        raise RuntimeError("Review item disappeared after it was resolved.")
    return item


@app.post(
    "/actions",
    response_model=ControlledActionRecord,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_controlled_action(
    action: ControlledActionRequest,
    idempotency_key: str = Header(
        min_length=8,
        max_length=128,
        alias="Idempotency-Key",
    ),
    authenticated_customer: str = Depends(authenticate_customer),
) -> ControlledActionRecord:
    order_result = get_order_status(
        order_id=action.order_id,
        customer_id=authenticated_customer,
    )
    if not order_result.get("success"):
        error = order_result.get("error")
        if error == "order_data_unavailable":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Order information is temporarily unavailable.",
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    order = OrderRecord.model_validate(order_result["order"])
    if action.action_type == "cancel" and order.status != "processing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only processing orders can be submitted for cancellation.",
        )
    if action.action_type == "refund":
        if order.status != "delivered" or order.delivered_at is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Refund requests require a delivered order.",
            )
        days_since_delivery = (date.today() - order.delivered_at).days
        if not 0 <= days_since_delivery <= 30:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Refund requests must be submitted within 30 days of delivery.",
            )

    decision, record = create_controlled_action(
        authenticated_customer,
        action.order_id,
        action.action_type,
        idempotency_key,
    )
    if decision == "conflict":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key was already used for a different action.",
        )
    return record


@app.get(
    "/actions/{action_id}",
    response_model=ControlledActionRecord,
)
def get_customer_action(
    action_id: int,
    authenticated_customer: str = Depends(authenticate_customer),
) -> ControlledActionRecord:
    record = get_controlled_action(action_id)
    if record is None or record.customer_id != authenticated_customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Controlled action not found.",
        )
    return record


@app.get("/actions", response_model=list[ControlledActionRecord])
def get_action_queue(
    status_filter: Literal[
        "pending_approval", "simulated", "rejected", "all"
    ] = Query(
        default="pending_approval",
        alias="status",
    ),
    limit: int = Query(default=50, ge=1, le=200),
    reviewer: str = Depends(authenticate_reviewer),
) -> list[ControlledActionRecord]:
    logger.debug("Reviewer %s listed controlled actions", reviewer)
    return list_controlled_actions(status_filter, limit)


@app.post(
    "/actions/{action_id}/decision",
    response_model=ControlledActionRecord,
)
def decide_controlled_action_request(
    action_id: int,
    decision: ControlledActionDecision,
    reviewer: str = Depends(authenticate_reviewer),
) -> ControlledActionRecord:
    outcome = decide_controlled_action(
        action_id,
        reviewer,
        decision.decision,
        decision.note,
    )
    if outcome == "not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Controlled action not found.",
        )
    if outcome == "already_decided":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Controlled action has already been decided.",
        )
    record = get_controlled_action(action_id)
    if record is None:
        raise RuntimeError("Controlled action disappeared after its decision.")
    return record
