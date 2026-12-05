"""Deterministic, reviewable edge-case scenario discovery for coding challenges."""
from __future__ import annotations

from typing import Any


_BASE_SCENARIOS = [
    {
        "category": "normal",
        "title": "Typical valid input",
        "rationale": "Confirm the main behavior for a representative valid input.",
        "input": "TO_BE_DEFINED",
        "expected_result": "TO_BE_DEFINED",
    },
    {
        "category": "boundary",
        "title": "Smallest or empty boundary",
        "rationale": "Check the smallest valid input, including empty or single-item input when applicable.",
        "input": "TO_BE_DEFINED",
        "expected_result": "TO_BE_DEFINED",
    },
    {
        "category": "invalid",
        "title": "Invalid or unsupported input",
        "rationale": "Check that malformed, missing, or unsupported input is handled according to the specification.",
        "input": "TO_BE_DEFINED",
        "expected_result": "TO_BE_DEFINED",
    },
    {
        "category": "regression",
        "title": "Existing behavior remains stable",
        "rationale": "Protect documented behavior and compatibility while implementing the change.",
        "input": "TO_BE_DEFINED",
        "expected_result": "TO_BE_DEFINED",
    },
]

_CUE_SCENARIOS = [
    (
        ("list", "array", "sequence", "collection", "items"),
        {
            "category": "boundary",
            "title": "Single-item and duplicate-item collection",
            "rationale": "Collection behavior can differ for one element, duplicates, or repeated values.",
            "input": "A collection with one item and a collection containing duplicates.",
            "expected_result": "TO_BE_DEFINED",
        },
    ),
    (
        ("string", "text", "name", "message", "character"),
        {
            "category": "invalid",
            "title": "Whitespace and Unicode text",
            "rationale": "Text processing should define behavior for whitespace-only and non-ASCII input.",
            "input": "Whitespace-only text and text containing Unicode characters.",
            "expected_result": "TO_BE_DEFINED",
        },
    ),
    (
        ("number", "numeric", "integer", "float", "count", "length", "size", "amount"),
        {
            "category": "boundary",
            "title": "Numeric limits and sign boundaries",
            "rationale": "Numeric behavior may change at zero, negative values, or documented limits.",
            "input": "Zero, a negative value, and values at documented minimum or maximum limits.",
            "expected_result": "TO_BE_DEFINED",
        },
    ),
    (
        ("optional", "none", "null", "default", "missing"),
        {
            "category": "invalid",
            "title": "Missing and null values",
            "rationale": "Optional fields and defaults need explicit behavior when omitted or set to null.",
            "input": "Omitted field and explicit null value.",
            "expected_result": "TO_BE_DEFINED",
        },
    ),
    (
        ("sort", "排序", "order", "ascending", "descending"),
        {
            "category": "boundary",
            "title": "Already ordered and reverse-ordered input",
            "rationale": "Ordering logic should be checked with already sorted, reverse sorted, and equal values.",
            "input": "Already ordered values, reverse-ordered values, and equal values.",
            "expected_result": "TO_BE_DEFINED",
        },
    ),
]


def discover_edge_cases(challenge: dict[str, Any]) -> dict[str, Any]:
    """Suggest edge-case scenarios from challenge wording; never execute code.

    Inputs and expected results remain placeholders until a reviewer supplies a
    trusted specification/oracle. This is heuristic discovery, not proof of coverage.
    """
    required = ("challenge_id", "title", "requirements", "acceptance_criteria")
    missing = [key for key in required if key not in challenge]
    if missing:
        raise ValueError(f"challenge is missing required fields: {', '.join(missing)}")

    requirements = challenge["requirements"]
    acceptance = challenge["acceptance_criteria"]
    if not isinstance(requirements, list) or not all(isinstance(x, str) for x in requirements):
        raise ValueError("challenge requirements must be a list of strings")
    if not isinstance(acceptance, list) or not all(isinstance(x, str) for x in acceptance):
        raise ValueError("challenge acceptance_criteria must be a list of strings")

    description = " ".join(
        [str(challenge["title"])] + requirements + acceptance
    ).lower()
    scenarios = [dict(item) for item in _BASE_SCENARIOS]
    seen = {(item["category"], item["title"]) for item in scenarios}

    for cues, template in _CUE_SCENARIOS:
        if any(cue in description for cue in cues):
            key = (template["category"], template["title"])
            if key not in seen:
                scenarios.append(dict(template))
                seen.add(key)

    for index, scenario in enumerate(scenarios, start=1):
        scenario["scenario_id"] = f"EC-{index:02d}"
        scenario["review_status"] = "needs_human_oracle"
        scenario["source"] = "heuristic_from_challenge_text"

    categories = sorted({item["category"] for item in scenarios})
    return {
        "challenge_id": str(challenge["challenge_id"]),
        "challenge_title": str(challenge["title"]),
        "discovery_method": "deterministic_keyword_heuristics",
        "scenario_count": len(scenarios),
        "categories_covered": categories,
        "scenarios": scenarios,
        "execution_status": "not_executed",
        "oracle_status": "not_defined",
        "limitations": [
            "Suggestions are heuristic and may miss challenge-specific edge cases.",
            "Inputs and expected results require review and a trusted oracle.",
            "No generated solution or test code is executed.",
        ],
    }
