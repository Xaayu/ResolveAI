from App.retrieval import retrieve_policies


def test_returns_refund_policy():
    result = retrieve_policies("refunds")

    assert result["success"] is True
    assert len(result["policies"]) == 1
    assert result["policies"][0]["policy_id"] == "POL-002"


def test_returns_empty_for_unknown_topic():
    result = retrieve_policies("unknown")

    assert result["success"] is True
    assert result["policies"] == []
