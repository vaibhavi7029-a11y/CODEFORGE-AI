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


def test_normalizes_string_assumptions(monkeypatch):
    monkeypatch.setattr(
        reference_factory,
        "generate_json",
        lambda *_: ({
            "solution_code": "def answer():\\n    return 42\\n",
            "test_code": "def test_answer():\\n    assert answer() == 42\\n",
            "explanation": "Returns the answer.",
            "assumptions": "Inputs are valid.",
        }, "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts({
        "challenge_id": "CF-124", "title": "Answer",
        "requirements": [], "acceptance_criteria": [],
    })
    assert artifact["assumptions"] == ["Inputs are valid."]


def test_accepts_null_assumptions_as_empty_list(monkeypatch):
    monkeypatch.setattr(
        reference_factory,
        "generate_json",
        lambda *_: ({
            "solution_code": "def answer():\\n    return 42\\n",
            "test_code": "def test_answer():\\n    assert answer() == 42\\n",
            "explanation": "Returns the answer.",
            "assumptions": None,
        }, "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts({
        "challenge_id": "CF-125", "title": "Answer",
        "requirements": [], "acceptance_criteria": [],
    })
    assert artifact["assumptions"] == []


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


from codeforge.ai_provider import _parse_json_object


def test_parse_json_object_with_markdown_fence():
    parsed = _parse_json_object('\\n```json\\n{"solution_code": "pass", "assumptions": []}\\n```')
    assert parsed["assumptions"] == []


def test_parse_json_object_with_leading_commentary():
    parsed = _parse_json_object('Here is the JSON:\\n{"solution_code": "pass"}')
    assert parsed["solution_code"] == "pass"


def test_parse_json_object_with_typed_text_blocks():
    parsed = _parse_json_object([{"type": "text", "text": '{"ok": true}'}])
    assert parsed["ok"] is True



def test_parse_json_object_with_literal_newline_inside_string():
    parsed = _parse_json_object('{"explanation": "first line\nsecond line", "assumptions": []}')
    assert parsed["explanation"] == "first line\nsecond line"


def test_parse_json_object_with_literal_tab_inside_string():
    parsed = _parse_json_object('{"explanation": "first\tsecond", "assumptions": []}')
    assert parsed["explanation"] == "first\tsecond"
