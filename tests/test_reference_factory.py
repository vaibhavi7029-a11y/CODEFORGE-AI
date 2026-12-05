"""Unit tests for AI-generated reference artifact validation."""
import pytest

from codeforge import reference_factory
from codeforge.ai_provider import _parse_json_object


def _challenge():
    return {
        "challenge_id": "CF-123",
        "title": "Implement add",
        "requirements": ["Add two values"],
        "acceptance_criteria": ["Return the sum"],
    }


def _payload(solution=None, tests=None):
    return {
        "solution_code": solution or "def add(a, b):\n    return a + b\n",
        "test_code": tests or (
            "from reference_solution import add\n\n"
            "def test_add():\n    assert add(1, 2) == 3\n"
        ),
        "explanation": "Adds two values.",
        "assumptions": ["Inputs are numeric."],
    }


def test_requires_core_challenge_fields():
    with pytest.raises(ValueError, match="challenge_id"):
        reference_factory.build_reference_artifacts({"title": "Missing ID"})


def test_validates_provider_payload(monkeypatch):
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (_payload(), "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts(_challenge())
    assert artifact["provider_model"] == "test-model"
    assert artifact["status"] == "ai_generated_requires_review"
    assert artifact["execution_status"] == "not_executed"
    assert artifact["static_validation"] == {
        "solution_syntax": "passed",
        "test_syntax": "passed",
        "test_discovery": "passed",
        "execution": "not_run",
    }


def test_normalizes_string_assumptions(monkeypatch):
    payload = _payload()
    payload["assumptions"] = "Inputs are valid."
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts(_challenge())
    assert artifact["assumptions"] == ["Inputs are valid."]


def test_accepts_null_assumptions_as_empty_list(monkeypatch):
    payload = _payload()
    payload["assumptions"] = None
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    artifact = reference_factory.build_reference_artifacts(_challenge())
    assert artifact["assumptions"] == []


def test_rejects_missing_provider_fields(monkeypatch):
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: ({"solution_code": "x"}, "test-model"),
    )
    with pytest.raises(ValueError, match="test_code"):
        reference_factory.build_reference_artifacts(_challenge())


def test_rejects_malformed_test_file(monkeypatch):
    payload = _payload(tests="from reference_solution import add\n\ndef:\n    pass\n")
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    with pytest.raises(ValueError, match="pytest file has Python syntax errors"):
        reference_factory.build_reference_artifacts(_challenge())


def test_rejects_malformed_solution_file(monkeypatch):
    payload = _payload(solution="def add(:\n    return 1\n")
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    with pytest.raises(ValueError, match="reference solution has Python syntax errors"):
        reference_factory.build_reference_artifacts(_challenge())


def test_rejects_tests_without_reference_import(monkeypatch):
    payload = _payload(tests="def test_add():\n    assert 1 + 1 == 2\n")
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    with pytest.raises(ValueError, match="must import the implementation"):
        reference_factory.build_reference_artifacts(_challenge())


def test_rejects_tests_without_module_level_test_function(monkeypatch):
    payload = _payload(
        tests="from reference_solution import add\n\ndef helper():\n    return add(1, 2)\n"
    )
    monkeypatch.setattr(
        reference_factory, "generate_json",
        lambda *_: (payload, "test-model"),
    )
    with pytest.raises(ValueError, match="at least one module-level test_ function"):
        reference_factory.build_reference_artifacts(_challenge())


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
    parsed = _parse_json_object('{"explanation": "first line\\nsecond line", "assumptions": []}')
    assert parsed["explanation"] == "first line\\nsecond line"


def test_parse_json_object_with_literal_tab_inside_string():
    parsed = _parse_json_object('{"explanation": "first\\tsecond", "assumptions": []}')
    assert parsed["explanation"] == "first\\tsecond"
