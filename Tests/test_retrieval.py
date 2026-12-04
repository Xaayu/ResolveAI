from App.retrieval import retrieve_policies
import json

from App import retrieval


def test_returns_refund_policy():
    result = retrieve_policies("refunds")

    assert result["success"] is True
    assert len(result["policies"]) == 1
    assert result["policies"][0]["policy_id"] == "POL-002"


def test_returns_empty_for_unknown_topic():
    result = retrieve_policies("unknown")

    assert result["success"] is True
    assert result["policies"] == []

def test_invalid_policy_root_returns_error(tmp_path, monkeypatch):
    policy_file = tmp_path / "policies.json"
    policy_file.write_text(
        json.dumps({"policy_id": "POL-001"}),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.retrieval.POLICY_FILE", policy_file)

    result = retrieve_policies("returns")

    assert result["success"] is False
    assert result["error"] == "policy_data_unavailable"
    assert result["policies"] == []


def test_missing_policy_content_returns_error(tmp_path, monkeypatch):
    policy_file = tmp_path / "policies.json"
    policy_file.write_text(
        json.dumps([
            {
                "policy_id": "POL-001",
                "topic": "returns",
            }
        ]),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.retrieval.POLICY_FILE", policy_file)

    result = retrieve_policies("returns")

    assert result["success"] is False
    assert result["error"] == "policy_data_unavailable"
    assert result["policies"] == []


def test_empty_policy_content_is_rejected(tmp_path, monkeypatch):
    policy_file = tmp_path / "policies.json"
    policy_file.write_text(
        json.dumps([
            {
                "policy_id": "POL-001",
                "topic": "returns",
                "content": "",
            }
        ]),
        encoding="utf-8",
    )
    monkeypatch.setattr("App.retrieval.POLICY_FILE", policy_file)

    result = retrieve_policies("returns")

    assert result["success"] is False
    assert result["error"] == "policy_data_unavailable"
    assert result["policies"] == []

def test_policy_retrieval_handles_missing_file(monkeypatch, tmp_path):
    missing_file = tmp_path / "missing_policies.json"

    monkeypatch.setattr("App.retrieval.POLICY_FILE", missing_file)

    result = retrieve_policies(topic="refund")

    assert result["success"] is False
    assert result["error"] == "policy_data_unavailable"
    assert result["policies"] == []


def test_policy_retrieval_handles_malformed_json(monkeypatch, tmp_path):
    invalid_file = tmp_path / "policies.json"
    invalid_file.write_text("{invalid json", encoding="utf-8")

    monkeypatch.setattr("App.retrieval.POLICY_FILE", invalid_file)

    result = retrieve_policies(topic="refund")

    assert result["success"] is False
    assert result["error"] == "policy_data_unavailable"
    assert result["policies"] == []


def test_semantic_query_retrieves_paraphrased_policy():
    result = retrieve_policies(
        topic="refunds",
        query="How soon will my money come back?",
    )

    assert result["success"] is True
    assert [policy["policy_id"] for policy in result["policies"]] == [
        "POL-002"
    ]


def test_semantic_query_rejects_irrelevant_evidence():
    result = retrieve_policies(query="Tell me a joke about cats.")

    assert result["success"] is True
    assert result["policies"] == []


def test_retrieval_rejects_tied_cross_topic_evidence(
    monkeypatch,
    tmp_path,
):
    policy_file = tmp_path / "policies.json"
    policy_file.write_text(
        json.dumps([
            {
                "policy_id": "POL-A",
                "topic": "returns",
                "title": "Returns",
                "content": "Return evidence.",
            },
            {
                "policy_id": "POL-B",
                "topic": "refunds",
                "title": "Refunds",
                "content": "Refund evidence.",
            },
        ]),
        encoding="utf-8",
    )
    monkeypatch.setattr(retrieval, "POLICY_FILE", policy_file)
    monkeypatch.setattr(
        retrieval,
        "_embed_text",
        lambda text, is_query=False: (1.0, 0.0),
    )

    result = retrieve_policies(query="ambiguous policy question")

    assert result["success"] is False
    assert result["error"] == "conflicting_evidence"
    assert result["policies"] == []


def test_embedding_failure_returns_error(monkeypatch):
    def fail_embedding(text, is_query=False):
        raise RuntimeError("Embedding model unavailable")

    monkeypatch.setattr(retrieval, "_embed_text", fail_embedding)

    result = retrieve_policies("refunds")

    assert result["success"] is False
    assert result["error"] == "embedding_model_unavailable"
    assert result["policies"] == []


def test_long_policy_is_returned_as_retrievable_chunks(tmp_path, monkeypatch):
    content = " ".join(
        ["support terms"] * 130 + ["refund approval details"]
    )
    policy_file = tmp_path / "policies.json"
    policy_file.write_text(
        json.dumps([
            {
                "policy_id": "POL-LONG",
                "topic": "refunds",
                "title": "Long Refund Policy",
                "content": content,
            }
        ]),
        encoding="utf-8",
    )
    monkeypatch.setattr(retrieval, "POLICY_FILE", policy_file)
    monkeypatch.setattr(
        retrieval,
        "_embed_text",
        lambda text, is_query=False: (
            (0.0, 1.0)
            if is_query or "approval details" in text.lower()
            else (1.0, 0.0)
        ),
    )

    result = retrieve_policies(
        topic="refunds",
        query="approval details",
    )

    assert result["success"] is True
    assert len(result["policies"]) == 1
    assert result["policies"][0]["policy_id"] == "POL-LONG"
    assert "refund approval details" in result["policies"][0]["content"]
