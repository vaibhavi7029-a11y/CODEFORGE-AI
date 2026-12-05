"""Tests for evidence-based reference evaluation."""
import json

import pytest

from codeforge.evaluation import evaluate_reference_artifacts, write_evaluation_report


def make_reference(tmp_path):
    (tmp_path / "reference_metadata.json").write_text(json.dumps({
        "challenge_id": "CF-001",
        "challenge_title": "Add two numbers",
        "static_validation": {
            "solution_syntax": "passed",
            "test_syntax": "passed",
            "test_discovery": "passed",
            "execution": "not_run",
        },
    }), encoding="utf-8")
    (tmp_path / "reference_solution.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8"
    )
    (tmp_path / "test_reference_solution.py").write_text(
        "from reference_solution import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        encoding="utf-8",
    )
    return tmp_path


def test_without_junit_reports_pending_evidence(tmp_path):
    report = evaluate_reference_artifacts(make_reference(tmp_path))
    assert report["score"] == 50
    assert report["status"] == "pending_execution_evidence"
    assert report["evaluation_type"] == "evidence_readiness_not_correctness"
    assert report["execution_results"] is None


def test_scores_junit_pass_rate(tmp_path):
    reference = make_reference(tmp_path)
    junit = tmp_path / "results.xml"
    junit.write_text(
        '<testsuite tests="3"><testcase name="one"/>'
        '<testcase name="two"/><testcase name="three">'
        '<failure message="wrong output"/></testcase></testsuite>',
        encoding="utf-8",
    )
    report = evaluate_reference_artifacts(reference, junit)
    assert report["score"] == pytest.approx(83.33)
    assert report["execution_results"]["passed"] == 2
    assert report["execution_results"]["failures"] == 1
    assert report["status"] == "execution_evidence_recorded"


def test_counts_skips_and_errors(tmp_path):
    reference = make_reference(tmp_path)
    junit = tmp_path / "results.xml"
    junit.write_text(
        '<testsuite><testcase name="ok"/><testcase name="skip">'
        '<skipped message="not supported"/></testcase><testcase name="err">'
        '<error message="runtime error"/></testcase></testsuite>',
        encoding="utf-8",
    )
    report = evaluate_reference_artifacts(reference, junit)
    assert report["execution_results"]["passed"] == 1
    assert report["execution_results"]["skipped"] == 1
    assert report["execution_results"]["errors"] == 1


def test_empty_junit_is_not_treated_as_pass(tmp_path):
    reference = make_reference(tmp_path)
    junit = tmp_path / "empty.xml"
    junit.write_text('<testsuite tests="0"/>', encoding="utf-8")
    report = evaluate_reference_artifacts(reference, junit)
    assert report["status"] == "invalid_execution_report"
    assert report["score"] == 50


def test_missing_metadata_raises_clear_error(tmp_path):
    with pytest.raises(ValueError, match="reference metadata"):
        evaluate_reference_artifacts(tmp_path)


def test_invalid_junit_raises_clear_error(tmp_path):
    reference = make_reference(tmp_path)
    junit = tmp_path / "bad.xml"
    junit.write_text("<not-closed>", encoding="utf-8")
    with pytest.raises(ValueError, match="JUnit XML"):
        evaluate_reference_artifacts(reference, junit)



def test_rechecks_current_files_instead_of_trusting_old_metadata(tmp_path):
    reference = make_reference(tmp_path)
    (reference / "reference_solution.py").write_text("def add(:\n pass", encoding="utf-8")
    report = evaluate_reference_artifacts(reference)
    assert report["score"] == 30
    assert report["static_validation"]["solution_syntax"] == "failed"
    assert report["static_errors"]


def test_rejects_test_file_without_discoverable_import(tmp_path):
    reference = make_reference(tmp_path)
    (reference / "test_reference_solution.py").write_text(
        "def helper():\n    return 3\n", encoding="utf-8"
    )
    report = evaluate_reference_artifacts(reference)
    assert report["static_validation"]["test_discovery"] == "failed"


def test_writes_report_file(tmp_path):
    reference = make_reference(tmp_path)
    target = write_evaluation_report(reference)
    data = json.loads(target.read_text(encoding="utf-8"))
    assert target.name == "evaluation_report.json"
    assert data["score"] == 50


def test_accepts_utf8_bom_in_reference_test_file(tmp_path):
    reference = make_reference(tmp_path)
    test_file = reference / "test_reference_solution.py"
    test_file.write_text(
        "\\ufefffrom reference_solution import add\\n\\ndef test_add():\\n    assert add(1, 2) == 3\\n",
        encoding="utf-8",
    )
    report = evaluate_reference_artifacts(reference)
    assert report["static_validation"]["test_syntax"] == "passed"
    assert report["static_validation"]["test_discovery"] == "passed"
