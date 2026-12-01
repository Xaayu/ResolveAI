
import json
from pathlib import Path

from App.graph import run_support_graph
from App.schemas import TicketInput


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DATASETS = {
    "baseline": DATA_DIR / "evaluation_tickets.json",
    "edge_cases": DATA_DIR / "evaluation_edge_cases.json",
}


def load_evaluation_cases(dataset: str = "baseline") -> list[dict]:
    if dataset not in DATASETS:
        raise ValueError(f"Unknown evaluation dataset: {dataset}")

    with DATASETS[dataset].open("r", encoding="utf-8") as file:
        cases = json.load(file)

    if not isinstance(cases, list):
        raise ValueError("Evaluation dataset must be a JSON list.")

    return cases


def evaluate_graph(dataset: str = "baseline") -> dict:
    cases = load_evaluation_cases(dataset)
    results = []
    passed = 0

    for case in cases:
        ticket = TicketInput(
            ticket_id=case["case_id"],
            customer_id=case.get("customer_id", "C101"),
            message=case["message"],
            order_id=case.get("order_id"),
        )

        try:
            response = run_support_graph(ticket)

            category_match = (
                response.category == case["expected_category"]
            )
            status_match = (
                response.status == case["expected_status"]
            )
            case_passed = category_match and status_match

            if case_passed:
                passed += 1

            results.append({
                "case_id": case["case_id"],
                "passed": case_passed,
                "expected_category": case["expected_category"],
                "actual_category": response.category,
                "expected_status": case["expected_status"],
                "actual_status": response.status,
            })

        except Exception as exc:
            results.append({
                "case_id": case["case_id"],
                "passed": False,
                "error": type(exc).__name__,
                "message": str(exc),
            })

    total = len(cases)

    return {
        "dataset": dataset,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": passed / total if total else 0.0,
        "results": results,
    }


def print_evaluation_report(dataset: str = "baseline") -> None:
    report = evaluate_graph(dataset)

    print(f"\n=== ResolveAI: {report['dataset']} ===")
    print(f"Total cases: {report['total']}")
    print(f"Passed:      {report['passed']}")
    print(f"Failed:      {report['failed']}")
    print(f"Accuracy:    {report['accuracy']:.1%}")

    for result in report["results"]:
        label = "PASS" if result["passed"] else "FAIL"
        print(f"\n[{label}] {result['case_id']}")

        if "error" in result:
            print(f"  Error: {result['error']}: {result['message']}")
            continue

        print(
            f"  Category: expected={result['expected_category']}, "
            f"actual={result['actual_category']}"
        )
        print(
            f"  Status: expected={result['expected_status']}, "
            f"actual={result['actual_status']}"
        )


if __name__ == "__main__":
    print_evaluation_report("baseline")
    print_evaluation_report("edge_cases")
