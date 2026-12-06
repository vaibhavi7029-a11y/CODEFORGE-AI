import pytest

from codeforge.quality_audit import audit_challenges, score_challenge_quality


def good_challenge(**overrides):
    item = {
        "challenge_id": "CF-001",
        "title": "Add pagination to list endpoint",
        "summary": "Return bounded pages while preserving existing callers.",
        "requirements": [
            "The endpoint must accept a positive page number.",
            "The endpoint must accept a page size.",
            "Empty results must return an empty collection.",
            "Invalid values must raise a documented error.",
        ],
        "acceptance_criteria": [
            "Returns the requested page.",
            "Returns an empty collection when no rows match.",
            "Raises a documented error for invalid values.",
            "Existing callers remain backward-compatible.",
        ],
        "test_strategy": [
            "Test a normal page.",
            "Test an empty result.",
            "Test boundary page sizes.",
            "Run regression tests for existing callers.",
        ],
        "source_file": "src/api.py",
        "source_symbol": "list_items",
        "source_line": 42,
    }
    item.update(overrides)
    return item


def test_complete_brief_scores_at_least_90():
    report = score_challenge_quality(good_challenge())
    assert report["score"] >= 90
    assert report["status"] == "review_required"


def test_missing_traceability_is_flagged():
    report = score_challenge_quality(good_challenge(source_file="", source_line=0))
    assert report["dimensions"]["source_traceability"] == 0
    assert any("source_file" in warning for warning in report["warnings"])


def test_missing_acceptance_criteria_reduces_score():
    report = score_challenge_quality(good_challenge(acceptance_criteria=[]))
    assert report["dimensions"]["acceptance_criteria"] == 0


def test_vague_language_is_flagged():
    report = score_challenge_quality(good_challenge(requirements=["Make it better and robust."]))
    assert any("vague wording" in warning for warning in report["warnings"])


def test_near_duplicate_titles_are_reported():
    first = good_challenge()
    second = good_challenge(
        challenge_id="CF-002",
        title="Add pagination to list endpoint",
        summary="Return bounded pages while preserving existing callers.",
    )
    report = audit_challenges([first, second])
    assert len(report["duplicate_pairs"]) == 1
    assert report["duplicate_pairs"][0]["status"] == "human_review_required"


def test_invalid_inputs_raise_clear_errors():
    with pytest.raises(ValueError):
        audit_challenges([])
    with pytest.raises(ValueError):
        score_challenge_quality("not an object")
    with pytest.raises(ValueError):
        audit_challenges([good_challenge()], duplicate_threshold=0)
