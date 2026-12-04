
from App.evaluation import evaluate_graph, load_evaluation_cases


def test_evaluation_dataset_contains_cases():
    cases = load_evaluation_cases()

    assert len(cases) == 12
    assert len({case["case_id"] for case in cases}) == len(cases)


def test_evaluation_cases_have_required_fields():
    required_fields = {
        "case_id",
        "message",
        "expected_category",
        "expected_status",
        "order_id",
    }

    for case in load_evaluation_cases():
        assert required_fields.issubset(case.keys())


def test_graph_passes_current_evaluation_dataset():
    report = evaluate_graph()

    assert report["total"] == 12
    assert report["failed"] == 0
    assert report["passed"] == 12
    assert report["accuracy"] == 1.0
