import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Generator, Literal

from App.schemas import (
    ControlledActionRecord,
    ReviewQueueItem,
    TicketResponse,
)

IdempotencyDecision = Literal["claimed", "replay", "conflict", "in_progress"]
ReviewStatus = Literal["pending", "resolved", "dismissed", "all"]
ActionStatus = Literal["pending_approval", "simulated", "rejected", "all"]
PROCESSING_LEASE_SECONDS = 300


def _database_path() -> Path:
    configured_path = os.getenv("RESOLVEAI_STATE_DB")
    if configured_path:
        return Path(configured_path)
    return Path.home() / ".resolveai" / "state.sqlite3"


@contextmanager
def _connection() -> Generator[sqlite3.Connection, None, None]:
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS idempotency_records (
            subject TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            request_hash TEXT NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('processing', 'complete')),
            response_json TEXT,
            updated_at REAL NOT NULL,
            PRIMARY KEY (subject, idempotency_key)
        );
        CREATE TABLE IF NOT EXISTS audit_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            ticket_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS human_review_queue (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            message TEXT NOT NULL,
            category TEXT NOT NULL,
            escalation_reason TEXT,
            status TEXT NOT NULL
                CHECK (status IN ('pending', 'resolved', 'dismissed')),
            created_at TEXT NOT NULL,
            resolved_at TEXT,
            resolved_by TEXT,
            resolution_note TEXT,
            UNIQUE (customer_id, idempotency_key)
        );
        CREATE TABLE IF NOT EXISTS controlled_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            request_hash TEXT NOT NULL,
            order_id TEXT NOT NULL,
            action_type TEXT NOT NULL CHECK (action_type IN ('refund', 'cancel')),
            status TEXT NOT NULL CHECK (
                status IN ('pending_approval', 'simulated', 'rejected')
            ),
            requested_at TEXT NOT NULL,
            decided_at TEXT,
            decided_by TEXT,
            decision_note TEXT,
            result TEXT,
            UNIQUE (customer_id, idempotency_key)
        );
        """
    )
    try:
        yield connection
    finally:
        connection.close()


def hash_request(data: dict[str, Any]) -> str:
    canonical_json = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return sha256(canonical_json.encode("utf-8")).hexdigest()


def _insert_audit_event(
    connection: sqlite3.Connection,
    subject: str,
    ticket_id: str,
    event_type: str,
    idempotency_key: str,
    metadata: dict[str, Any],
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
            subject, ticket_id, event_type, idempotency_key,
            metadata_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            subject,
            ticket_id,
            event_type,
            idempotency_key,
            json.dumps(metadata, sort_keys=True),
            datetime.now(timezone.utc).isoformat(),
        ),
    )


def record_audit_event(
    subject: str,
    ticket_id: str,
    event_type: str,
    idempotency_key: str,
    metadata: dict[str, Any],
) -> None:
    with _connection() as connection:
        _insert_audit_event(
            connection,
            subject,
            ticket_id,
            event_type,
            idempotency_key,
            metadata,
        )


def reserve_idempotency_key(
    subject: str,
    ticket_id: str,
    idempotency_key: str,
    request_hash: str,
) -> tuple[IdempotencyDecision, TicketResponse | None]:
    """Atomically claim a key, replay a completed response, or reject reuse."""
    now = time.time()
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT request_hash, state, response_json, updated_at
            FROM idempotency_records
            WHERE subject = ? AND idempotency_key = ?
            """,
            (subject, idempotency_key),
        ).fetchone()

        if row is not None:
            if row["request_hash"] != request_hash:
                _insert_audit_event(
                    connection,
                    subject,
                    ticket_id,
                    "idempotency.key_conflict",
                    idempotency_key,
                    {},
                )
                connection.commit()
                return "conflict", None

            if row["state"] == "complete":
                response = TicketResponse.model_validate_json(
                    row["response_json"]
                )
                _insert_audit_event(
                    connection,
                    subject,
                    ticket_id,
                    "ticket.replayed",
                    idempotency_key,
                    {"status": response.status},
                )
                connection.commit()
                return "replay", response

            if now - row["updated_at"] < PROCESSING_LEASE_SECONDS:
                _insert_audit_event(
                    connection,
                    subject,
                    ticket_id,
                    "idempotency.request_in_progress",
                    idempotency_key,
                    {},
                )
                connection.commit()
                return "in_progress", None

            connection.execute(
                """
                UPDATE idempotency_records
                SET updated_at = ?
                WHERE subject = ? AND idempotency_key = ?
                """,
                (now, subject, idempotency_key),
            )
        else:
            connection.execute(
                """
                INSERT INTO idempotency_records (
                    subject, idempotency_key, request_hash, state,
                    response_json, updated_at
                ) VALUES (?, ?, ?, 'processing', NULL, ?)
                """,
                (subject, idempotency_key, request_hash, now),
            )

        _insert_audit_event(
            connection,
            subject,
            ticket_id,
            "ticket.accepted",
            idempotency_key,
            {"request_hash": request_hash},
        )
        connection.commit()
        return "claimed", None


def complete_idempotency_request(
    subject: str,
    ticket_id: str,
    idempotency_key: str,
    request_hash: str,
    response: TicketResponse,
    review_message: str,
) -> None:
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        updated = connection.execute(
            """
            UPDATE idempotency_records
            SET state = 'complete', response_json = ?, updated_at = ?
            WHERE subject = ? AND idempotency_key = ?
                AND request_hash = ? AND state = 'processing'
            """,
            (
                response.model_dump_json(),
                time.time(),
                subject,
                idempotency_key,
                request_hash,
            ),
        )
        if updated.rowcount != 1:
            connection.rollback()
            raise RuntimeError("The idempotency reservation was lost.")

        _insert_audit_event(
            connection,
            subject,
            ticket_id,
            "ticket.completed",
            idempotency_key,
            {
                "category": response.category,
                "sources": response.sources,
                "status": response.status,
                "escalation_reason": response.escalation_reason,
            },
        )
        if response.status == "escalated":
            connection.execute(
                """
                INSERT INTO human_review_queue (
                    ticket_id, customer_id, idempotency_key, message,
                    category, escalation_reason, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    ticket_id,
                    subject,
                    idempotency_key,
                    review_message,
                    response.category,
                    response.escalation_reason,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            _insert_audit_event(
                connection,
                subject,
                ticket_id,
                "human_review.required",
                idempotency_key,
                {
                    "category": response.category,
                    "reason": response.escalation_reason,
                },
            )
        connection.commit()


def list_review_items(
    status_filter: ReviewStatus,
    limit: int,
) -> list[ReviewQueueItem]:
    with _connection() as connection:
        if status_filter == "all":
            rows = connection.execute(
                """
                SELECT * FROM human_review_queue
                ORDER BY created_at, review_id LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM human_review_queue
                WHERE status = ?
                ORDER BY created_at, review_id LIMIT ?
                """,
                (status_filter, limit),
            ).fetchall()
    return [_review_item_from_row(row) for row in rows]


def _review_item_from_row(row: sqlite3.Row) -> ReviewQueueItem:
    return ReviewQueueItem(
        review_id=row["review_id"],
        ticket_id=row["ticket_id"],
        customer_id=row["customer_id"],
        message=row["message"],
        category=row["category"],
        escalation_reason=row["escalation_reason"],
        status=row["status"],
        created_at=row["created_at"],
        resolved_at=row["resolved_at"],
        resolved_by=row["resolved_by"],
        resolution_note=row["resolution_note"],
    )


def get_review_item(review_id: int) -> ReviewQueueItem | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT * FROM human_review_queue WHERE review_id = ?",
            (review_id,),
        ).fetchone()
    return _review_item_from_row(row) if row is not None else None


def resolve_review_item(
    review_id: int,
    reviewer: str,
    decision: Literal["resolved", "dismissed"],
    note: str | None,
) -> Literal["resolved", "already_reviewed", "not_found"]:
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT ticket_id, customer_id, idempotency_key, status "
            "FROM human_review_queue WHERE review_id = ?",
            (review_id,),
        ).fetchone()
        if row is None:
            connection.rollback()
            return "not_found"
        if row["status"] != "pending":
            connection.rollback()
            return "already_reviewed"

        resolved_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """
            UPDATE human_review_queue
            SET status = ?, resolved_at = ?, resolved_by = ?,
                resolution_note = ?
            WHERE review_id = ? AND status = 'pending'
            """,
            (decision, resolved_at, reviewer, note, review_id),
        )
        _insert_audit_event(
            connection,
            row["customer_id"],
            row["ticket_id"],
            f"human_review.{decision}",
            row["idempotency_key"],
            {"reviewer": reviewer, "note": note},
        )
        connection.commit()
    return "resolved"


def create_controlled_action(
    customer_id: str,
    order_id: str,
    action_type: Literal["refund", "cancel"],
    idempotency_key: str,
) -> tuple[Literal["created", "replay", "conflict"], ControlledActionRecord]:
    request_hash = hash_request(
        {"order_id": order_id, "action_type": action_type}
    )
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            """
            SELECT * FROM controlled_actions
            WHERE customer_id = ? AND idempotency_key = ?
            """,
            (customer_id, idempotency_key),
        ).fetchone()
        if existing is not None:
            if existing["request_hash"] != request_hash:
                _insert_audit_event(
                    connection,
                    customer_id,
                    order_id,
                    "business_action.key_conflict",
                    idempotency_key,
                    {},
                )
                connection.commit()
                return "conflict", _action_from_row(existing)
            connection.commit()
            return "replay", _action_from_row(existing)

        requested_at = datetime.now(timezone.utc).isoformat()
        cursor = connection.execute(
            """
            INSERT INTO controlled_actions (
                customer_id, idempotency_key, request_hash, order_id,
                action_type, status, requested_at
            ) VALUES (?, ?, ?, ?, ?, 'pending_approval', ?)
            """,
            (
                customer_id,
                idempotency_key,
                request_hash,
                order_id,
                action_type,
                requested_at,
            ),
        )
        action = connection.execute(
            "SELECT * FROM controlled_actions WHERE action_id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        _insert_audit_event(
            connection,
            customer_id,
            order_id,
            "business_action.requested",
            idempotency_key,
            {"action_type": action_type},
        )
        connection.commit()
    return "created", _action_from_row(action)


def list_controlled_actions(
    status_filter: ActionStatus,
    limit: int,
) -> list[ControlledActionRecord]:
    with _connection() as connection:
        if status_filter == "all":
            rows = connection.execute(
                """
                SELECT * FROM controlled_actions
                ORDER BY requested_at, action_id LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM controlled_actions
                WHERE status = ?
                ORDER BY requested_at, action_id LIMIT ?
                """,
                (status_filter, limit),
            ).fetchall()
    return [_action_from_row(row) for row in rows]


def _action_from_row(row: sqlite3.Row) -> ControlledActionRecord:
    return ControlledActionRecord(
        action_id=row["action_id"],
        customer_id=row["customer_id"],
        order_id=row["order_id"],
        action_type=row["action_type"],
        status=row["status"],
        requested_at=row["requested_at"],
        decided_at=row["decided_at"],
        decided_by=row["decided_by"],
        decision_note=row["decision_note"],
        result=row["result"],
    )


def get_controlled_action(action_id: int) -> ControlledActionRecord | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT * FROM controlled_actions WHERE action_id = ?",
            (action_id,),
        ).fetchone()
    return _action_from_row(row) if row is not None else None


def decide_controlled_action(
    action_id: int,
    reviewer: str,
    decision: Literal["approve", "reject"],
    note: str | None,
) -> Literal["decided", "already_decided", "not_found"]:
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT customer_id, idempotency_key, order_id, action_type, status
            FROM controlled_actions WHERE action_id = ?
            """,
            (action_id,),
        ).fetchone()
        if row is None:
            connection.rollback()
            return "not_found"
        if row["status"] != "pending_approval":
            connection.rollback()
            return "already_decided"

        now = datetime.now(timezone.utc).isoformat()
        new_status = "simulated" if decision == "approve" else "rejected"
        result = None
        if decision == "approve" and row["action_type"] == "refund":
            result = (
                "SIMULATED refund approval recorded; no payment was issued "
                "and no payment system was changed."
            )
        elif decision == "approve":
            result = (
                "SIMULATED cancellation recorded; the order record was not "
                "changed."
            )
        connection.execute(
            """
            UPDATE controlled_actions
            SET status = ?, decided_at = ?, decided_by = ?,
                decision_note = ?, result = ?
            WHERE action_id = ? AND status = 'pending_approval'
            """,
            (new_status, now, reviewer, note, result, action_id),
        )
        _insert_audit_event(
            connection,
            row["customer_id"],
            row["order_id"],
            (
                "business_action.approved"
                if decision == "approve"
                else "business_action.rejected"
            ),
            row["idempotency_key"],
            {
                "action_type": row["action_type"],
                "reviewer": reviewer,
                "note": note,
            },
        )
        if decision == "approve":
            _insert_audit_event(
                connection,
                row["customer_id"],
                row["order_id"],
                "business_action.simulated",
                row["idempotency_key"],
                {"action_type": row["action_type"]},
            )
        connection.commit()
    return "decided"


def release_idempotency_request(
    subject: str,
    ticket_id: str,
    idempotency_key: str,
    request_hash: str,
) -> None:
    with _connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            DELETE FROM idempotency_records
            WHERE subject = ? AND idempotency_key = ?
                AND request_hash = ? AND state = 'processing'
            """,
            (subject, idempotency_key, request_hash),
        )
        _insert_audit_event(
            connection,
            subject,
            ticket_id,
            "ticket.processing_failed",
            idempotency_key,
            {},
        )
        connection.commit()
