import json
from pathlib import Path
from pydantic import ValidationError
from App.policy_schemas import PolicyRecord

POLICY_FILE = (
    Path(__file__).resolve().parent.parent
    / "Data"
    / "policies.json"
)



def retrieve_policies(topic: str) -> dict:
    """Retrieve validated, approved policies for a given topic."""

    try:
        with POLICY_FILE.open("r", encoding="utf-8") as file:
            policies = json.load(file)
    except (OSError, json.JSONDecodeError):
        return {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        }

    if not isinstance(policies, list):
        return {
            "success": False,
            "error": "policy_data_unavailable",
            "policies": [],
        }

    validated_policies = []

    for raw_policy in policies:
        try:
            policy = PolicyRecord.model_validate(raw_policy)
        except (ValidationError, TypeError):
            return {
                "success": False,
                "error": "policy_data_unavailable",
                "policies": [],
            }

        validated_policies.append(policy.model_dump())

    matches = [
        policy
        for policy in validated_policies
        if policy["topic"] == topic
    ]

    return {
        "success": True,
        "policies": matches,
    }
