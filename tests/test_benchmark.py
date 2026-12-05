"""Tests for evidence-readiness benchmarking."""
import json
import pytest
from codeforge.benchmark import build_benchmark, write_benchmark_report


def make_report(directory, challenge_id, score, status="execution_evidence_recorded"):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "evaluation_report.json").write_text(json.dumps({
        "challenge_id": challenge_id,
        "challenge_title": f"Challenge {challenge_id}",
        "score": score,
        "status": status,
        "static_validation": {"solution_syntax": "passed"},
        "execution_results": {"tests": 2, "passed": 2, "failures": 0},
    }), encoding="utf-8")
    return directory


def test_builds_sorted_benchmark_and_average(tmp_path):
    first = make_report(tmp_path / "a", "CF-A", 75)
    second = make_report(tmp_path / "b", "CF-B", 100)
    report = build_benchmark([first, second])
    assert report["challenge_count"] == 2
    assert report["average_score"] == 87.5
    assert report["rankings"][0]["challenge_id"] == "CF-B"
    assert report["rankings"][1]["rank"] == 2
    assert report["status"] == "execution_evidence_recorded"


def test_marks_pending_reports_as_partial_evidence(tmp_path):
    pending = make_report(tmp_path / "pending", "CF-P", 50, "pending_execution_evidence")
    assert build_benchmark([pending])["status"] == "partial_evidence"


def test_rejects_empty_inputs():
    with pytest.raises(ValueError, match="at least one"):
        build_benchmark([])


def test_rejects_duplicate_challenge_ids(tmp_path):
    first = make_report(tmp_path / "a", "CF-DUP", 50)
    second = make_report(tmp_path / "b", "CF-DUP", 70)
    with pytest.raises(ValueError, match="duplicate"):
        build_benchmark([first, second])


def test_rejects_invalid_scores(tmp_path):
    invalid = make_report(tmp_path / "bad", "CF-BAD", 120)
    with pytest.raises(ValueError, match="invalid evidence-readiness score"):
        build_benchmark([invalid])


def test_writes_json_report(tmp_path):
    item = make_report(tmp_path / "one", "CF-ONE", 90)
    target = tmp_path / "out" / "benchmark.json"
    write_benchmark_report([item], target)
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["rankings"][0]["score"] == 90
