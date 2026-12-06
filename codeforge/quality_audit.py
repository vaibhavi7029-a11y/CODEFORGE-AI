"""Deterministic quality audit for generated coding-task briefs.

This is a review aid, not an oracle: scores measure brief completeness and
specificity, not implementation correctness or task difficulty.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

VAGUE_TERMS = {
    "improve", "enhance", "better", "appropriate", "relevant",
    "robust", "user-friendly", "as needed", "etc",
}


def _items(challenge: dict[str, Any], key: str) -> list[str]:
    value = challenge.get(key, [])
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _normalized_text(challenge: dict[str, Any]) -> str:
    raw = " ".join(
        [str(challenge.get("title", "")), str(challenge.get("summary", ""))]
    ).lower()
    return re.sub(r"[^a-z0-9]+", " ", raw).strip()


def score_challenge_quality(challenge: dict[str, Any]) -> dict[str, Any]:
    """Score one challenge brief across five transparent 0–20 dimensions."""
    if not isinstance(challenge, dict):
        raise ValueError("Each challenge must be a JSON object.")

    requirements = _items(challenge, "requirements")
    criteria = _items(challenge, "acceptance_criteria")
    tests = _items(challenge, "test_strategy")
    source_ok = bool(
        str(challenge.get("source_file", "")).strip()
        and str(challenge.get("source_symbol", "")).strip()
        and isinstance(challenge.get("source_line"), int)
        and challenge.get("source_line", 0) > 0
    )

    completeness = min(20, len(requirements) * 5)
    acceptance = min(20, len(criteria) * 5)
    testability = min(20, len(tests) * 5)
    traceability = 20 if source_ok else 0

    text = " ".join(requirements + criteria + tests).lower()
    vague_hits = sorted(term for term in VAGUE_TERMS if term in text)
    concrete_signals = sum(
        bool(re.search(pattern, text))
        for pattern in (r"\bmust\b", r"\breturns?\b", r"\braises?\b",
                        r"\bwhen\b", r"\bempty\b", r"\bboundary\b",
                        r"\bbackward.compatib", r"\bregression\b")
    )
    specificity = max(0, min(20, 8 + concrete_signals * 2 - len(vague_hits) * 3))
    dimensions = {
        "requirements": completeness,
        "acceptance_criteria": acceptance,
        "test_strategy": testability,
        "source_traceability": traceability,
        "specificity": specificity,
    }
    total = sum(dimensions.values())
    return {
        "challenge_id": str(challenge.get("challenge_id", "UNNAMED")),
        "title": str(challenge.get("title", "Untitled challenge")),
        "score": total,
        "score_out_of": 100,
        "dimensions": dimensions,
        "warnings": [
            warning for warning, condition in (
                ("Add at least four concrete requirements.", len(requirements) < 4),
                ("Add at least four acceptance criteria.", len(criteria) < 4),
                ("Add a test strategy covering edge cases and regressions.", len(tests) < 4),
                ("Add source_file, source_symbol and a positive source_line.", not source_ok),
                ("Replace vague wording: " + ", ".join(vague_hits), bool(vague_hits)),
            ) if condition
        ],
        "status": "review_required",
        "interpretation": "Brief-quality heuristic only; not correctness, difficulty, or model-performance evidence.",
    }


def audit_challenges(challenges: list[dict[str, Any]], duplicate_threshold: float = 0.82) -> dict[str, Any]:
    """Audit a challenge collection and flag near-duplicate title/summary pairs."""
    if not isinstance(challenges, list) or not challenges:
        raise ValueError("Provide a non-empty list of challenge objects.")
    if not 0 < duplicate_threshold <= 1:
        raise ValueError("duplicate_threshold must be greater than 0 and at most 1.")

    reports = [score_challenge_quality(item) for item in challenges]
    duplicates = []
    for left in range(len(challenges)):
        for right in range(left + 1, len(challenges)):
            a, b = _normalized_text(challenges[left]), _normalized_text(challenges[right])
            similarity = SequenceMatcher(None, a, b).ratio() if a and b else 0.0
            if similarity >= duplicate_threshold:
                duplicates.append({
                    "left_id": reports[left]["challenge_id"],
                    "right_id": reports[right]["challenge_id"],
                    "similarity": round(similarity, 4),
                    "status": "human_review_required",
                })
    scores = [item["score"] for item in reports]
    return {
        "challenge_count": len(reports),
        "average_quality_score": round(sum(scores) / len(scores), 2),
        "duplicate_threshold": duplicate_threshold,
        "duplicate_pairs": duplicates,
        "challenges": reports,
        "status": "review_required",
        "limitations": [
            "Scores measure brief completeness and wording heuristics only.",
            "Duplicate detection compares normalized titles and summaries, not code semantics.",
            "No generated solution or test is executed and no correctness is certified.",
        ],
    }
