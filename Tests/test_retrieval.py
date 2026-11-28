from App.retrieval import retrieve_policies
import json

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
