from App.audit import create_controlled_action, reserve_idempotency_key


def test_idempotency_reservation_is_scoped_and_rejects_concurrent_reuse():
    decision, response = reserve_idempotency_key(
        "C101",
        "AUDIT-001",
        "shared-key-001",
        "request-hash-1",
    )

    assert decision == "claimed"
    assert response is None

    same_subject_decision, same_subject_response = reserve_idempotency_key(
        "C101",
        "AUDIT-001",
        "shared-key-001",
        "request-hash-1",
    )
    different_subject_decision, different_subject_response = (
        reserve_idempotency_key(
            "C102",
            "AUDIT-002",
            "shared-key-001",
            "request-hash-1",
        )
    )

    assert (same_subject_decision, same_subject_response) == (
        "in_progress",
        None,
    )
    assert (different_subject_decision, different_subject_response) == (
        "claimed",
        None,
    )


def test_idempotency_key_conflicts_when_payload_hash_changes():
    reserve_idempotency_key(
        "C101",
        "AUDIT-003",
        "changed-key-001",
        "original-hash",
    )

    decision, response = reserve_idempotency_key(
        "C101",
        "AUDIT-003",
        "changed-key-001",
        "different-hash",
    )

    assert decision == "conflict"
    assert response is None


def test_controlled_action_idempotency_replays_and_conflicts():
    decision, created = create_controlled_action(
        "C103",
        "ORD-1003",
        "cancel",
        "action-idem-key-001",
    )
    replay_decision, replay = create_controlled_action(
        "C103",
        "ORD-1003",
        "cancel",
        "action-idem-key-001",
    )
    conflict_decision, conflict = create_controlled_action(
        "C103",
        "ORD-1004",
        "cancel",
        "action-idem-key-001",
    )

    assert decision == "created"
    assert replay_decision == "replay"
    assert created.action_id == replay.action_id
    assert conflict_decision == "conflict"
    assert conflict.action_id == created.action_id
