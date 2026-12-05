"""Create explicit, reviewable test plans for generated coding challenges.

This module creates test specifications, not executable tests or trusted oracles.
Expected results must be supplied or verified by a human/reference implementation.
"""
import hashlib
from typing import Any

SCENARIOS = (
    ("happy_path", "Normal valid input", "Verify the primary behavior described by the challenge."),
    ("boundary", "Boundary input", "Exercise minimum, maximum, empty, or single-item boundaries where relevant."),
    ("invalid_input", "Invalid input", "Check the documented behavior for malformed or unsupported input."),
    ("regression", "Regression behavior", "Confirm existing behavior remains compatible."),
)


def build_test_plan(challenge: dict[str, Any]) -> dict[str, Any]:
    """Build a deterministic test-plan skeleton from one challenge dictionary."""
    required = ("challenge_id", "title", "requirements", "acceptance_criteria", "seed")
    missing = [key for key in required if key not in challenge]
    if missing:
        raise ValueError(f"challenge is missing required fields: {', '.join(missing)}")

    challenge_id = str(challenge["challenge_id"])
    seed = int(challenge["seed"])
    cases = []
    for index, (kind, label, purpose) in enumerate(SCENARIOS, start=1):
        raw = f"{challenge_id}|{seed}|{kind}"
        case_id = "TC-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
        cases.append({
            "test_id": case_id,
            "scenario": kind,
            "title": label,
            "purpose": purpose,
            "input": "TO_BE_DEFINED",
            "expected_result": "TO_BE_DEFINED",
            "oracle_status": "requires_human_or_reference_oracle",
            "status": "not_executed",
        })

    return {
        "challenge_id": challenge_id,
        "challenge_title": str(challenge["title"]),
        "seed": seed,
        "source_file": challenge.get("source_file", ""),
        "source_symbol": challenge.get("source_symbol", ""),
        "requirements": list(challenge["requirements"]),
        "acceptance_criteria": list(challenge["acceptance_criteria"]),
        "test_cases": cases,
        "validation_note": (
            "Plan only. Inputs and expected results are placeholders; "
            "do not score a solution until each oracle is reviewed and tests are executed."
        ),
    }
