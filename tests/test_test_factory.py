"""Tests for deterministic test-plan generation."""
import pytest

from codeforge.test_factory import build_test_plan


@pytest.fixture
def challenge():
    return {
        "challenge_id": "CF-12345678",
        "title": "Improve discount calculation",
        "seed": 42,
        "requirements": ["Apply a valid discount code."],
        "acceptance_criteria": ["Reject expired codes."],
        "source_file": "shop/pricing.py",
        "source_symbol": "calculate_total",
    }


def test_plan_has_four_reviewable_scenarios(challenge):
    plan = build_test_plan(challenge)
    assert [case["scenario"] for case in plan["test_cases"]] == [
        "happy_path", "boundary", "invalid_input", "regression"
    ]
    assert all(case["status"] == "not_executed" for case in plan["test_cases"])
    assert all(case["oracle_status"] == "requires_human_or_reference_oracle" for case in plan["test_cases"])


def test_plan_is_repeatable(challenge):
    assert build_test_plan(challenge) == build_test_plan(challenge)


def test_seed_changes_test_case_ids(challenge):
    first = build_test_plan(challenge)
    challenge["seed"] = 99
    second = build_test_plan(challenge)
    assert [x["test_id"] for x in first["test_cases"]] != [
        x["test_id"] for x in second["test_cases"]
    ]


def test_missing_required_field_is_reported(challenge):
    del challenge["challenge_id"]
    with pytest.raises(ValueError, match="challenge_id"):
        build_test_plan(challenge)
