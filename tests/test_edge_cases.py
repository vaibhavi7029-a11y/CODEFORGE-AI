"""Tests for deterministic edge-case scenario discovery."""
import pytest

from codeforge.edge_cases import discover_edge_cases


def challenge(**overrides):
    value = {
        "challenge_id": "CF-001",
        "title": "Normalize user text",
        "requirements": ["Accept a string and return normalized text."],
        "acceptance_criteria": ["Handle empty input and Unicode characters."],
    }
    value.update(overrides)
    return value


def test_discovers_base_scenarios():
    result = discover_edge_cases(challenge())
    categories = {item["category"] for item in result["scenarios"]}
    assert {"normal", "boundary", "invalid", "regression"} <= categories
    assert result["execution_status"] == "not_executed"
    assert result["oracle_status"] == "not_defined"


def test_adds_text_specific_scenario():
    result = discover_edge_cases(challenge())
    titles = {item["title"] for item in result["scenarios"]}
    assert "Whitespace and Unicode text" in titles


def test_adds_collection_specific_scenario():
    result = discover_edge_cases(challenge(
        title="Process a list of records",
        requirements=["Accept an array of items."],
    ))
    titles = {item["title"] for item in result["scenarios"]}
    assert "Single-item and duplicate-item collection" in titles


def test_adds_numeric_specific_scenario():
    result = discover_edge_cases(challenge(
        title="Calculate total amount",
        requirements=["Accept a numeric amount and count."],
    ))
    titles = {item["title"] for item in result["scenarios"]}
    assert "Numeric limits and sign boundaries" in titles


def test_adds_optional_value_scenario():
    result = discover_edge_cases(challenge(
        requirements=["The optional field may be missing or None."]
    ))
    titles = {item["title"] for item in result["scenarios"]}
    assert "Missing and null values" in titles


def test_scenarios_are_placeholders_not_claimed_oracles():
    result = discover_edge_cases(challenge())
    assert all(item["expected_result"] == "TO_BE_DEFINED" for item in result["scenarios"])
    assert all(item["review_status"] == "needs_human_oracle" for item in result["scenarios"])


def test_is_deterministic():
    value = challenge()
    assert discover_edge_cases(value) == discover_edge_cases(value)


def test_rejects_missing_fields():
    with pytest.raises(ValueError, match="challenge_id"):
        discover_edge_cases({"title": "Incomplete"})


def test_rejects_invalid_requirements_shape():
    with pytest.raises(ValueError, match="requirements must be a list of strings"):
        discover_edge_cases(challenge(requirements="not a list"))
