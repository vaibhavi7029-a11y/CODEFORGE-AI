"""Unit tests for AI-generated reference artifact validation."""
import pytest

from codeforge import reference_factory


def test_requires_core_challenge_fields():
    with pytest.raises(ValueError, match="challenge_id"):
        reference_factory.build_reference_artifacts({"title": "Missing ID"})


def test_validates_provider_payload(monkeypatch):
    monkeypatch.setattr(
        reference_factory,
        "generate_json",
        lambda *_: ({
            "solution_code": "def add(a, b):\n    return a + b\n",
            "test_code": "def test_add():\n    assert add(1, 2) == 3\n",
            "explanation": "Adds two values.",
            "assumptions": ["Inputs are numeric."],
        }, "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts({
        "challenge_id": "CF-123",
        "title": "Implement add",
        "requirements": ["Add two values"],
        "acceptance_criteria": ["Return the sum"],
    })
    assert artifact["provider_model"] == "test-model"
    assert artifact["status"] == "ai_generated_requires_review"
    assert artifact["execution_status"] == "not_executed"


def test_rejects_missing_provider_fields(monkeypatch):
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: ({"solution_code": "x"}, "test-model"),
    )
    with pytest.raises(ValueError, match="test_code"):
        reference_factory.build_reference_artifacts({
            "challenge_id": "CF-123", "title": "T",
            "requirements": [], "acceptance_criteria": [],
        })
