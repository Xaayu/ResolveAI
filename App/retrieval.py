import json
from pathlib import Path

POLICY_FILE = (
    Path(__file__).resolve().parent.parent
    / "Data"
    / "policies.json"
)


def retrieve_policies(topic: str) -> dict:
    """Retrieve approved policies for a given topic."""

    try:
        with POLICY_FILE.open("r", encoding="utf-8") as file:
            policies = json.load(file)

    except (OSError, json.JSONDecodeError):
        return {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": []
        }

    matches = [
        policy for policy in policies
        if policy["topic"] == topic
    ]

    return {
        "success": True,
        "policies": matches
    }
