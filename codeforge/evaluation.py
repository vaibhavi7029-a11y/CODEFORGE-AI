"""Evidence-based evaluation of reference artifacts and reviewed pytest results."""
from __future__ import annotations

import ast
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def _read_junit_results(path: Path) -> dict[str, Any]:
    """Read pytest JUnit XML; never execute tests or trust captured output."""
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise ValueError(f"could not read JUnit XML: {exc}") from exc

    testcases = root.findall(".//testcase")
    if root.tag == "testcase":
        testcases = [root]
    total = len(testcases)
    failures = 0
    errors = 0
    skipped = 0
    failed_cases = []

    for case in testcases:
        failure = case.find("failure")
        error = case.find("error")
        skip = case.find("skipped")
        if failure is not None:
            failures += 1
            failed_cases.append({
                "test": case.get("name", "unknown"),
                "class": case.get("classname", ""),
                "kind": "failure",
                "message": (failure.get("message") or "assertion failed")[:300],
            })
        elif error is not None:
            errors += 1
            failed_cases.append({
                "test": case.get("name", "unknown"),
                "class": case.get("classname", ""),
                "kind": "error",
                "message": (error.get("message") or "test error")[:300],
            })
        elif skip is not None:
            skipped += 1

    passed = total - failures - errors - skipped
    return {
        "source": str(path),
        "tests": total,
        "passed": passed,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "failed_cases": failed_cases,
    }


def evaluate_reference_artifacts(
    reference_dir: Path, junit_xml: Path | None = None
) -> dict[str, Any]:
    """Score evidence readiness from static metadata and optional JUnit XML.

    This is not a correctness score. A passing generated test suite is only
    evidence about those tests; it does not establish that their oracle is valid.
    """
    metadata_path = reference_dir / "reference_metadata.json"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read reference metadata: {exc}") from exc

    validation = metadata.get("static_validation", {})
    static_errors = []
    solution_path = reference_dir / "reference_solution.py"
    test_path = reference_dir / "test_reference_solution.py"
    try:
        solution_tree = ast.parse(solution_path.read_text(encoding="utf-8-sig"))
        solution_syntax = True
    except (OSError, SyntaxError) as exc:
        solution_tree = None
        solution_syntax = False
        static_errors.append(f"solution syntax/file check: {exc}")

    try:
        test_tree = ast.parse(test_path.read_text(encoding="utf-8-sig"))
        test_syntax = True
    except (OSError, SyntaxError) as exc:
        test_tree = None
        test_syntax = False
        static_errors.append(f"test syntax/file check: {exc}")

    test_functions = [] if test_tree is None else [
        node for node in test_tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    ]
    imports_reference = False if test_tree is None else any(
        (isinstance(node, ast.ImportFrom) and node.module == "reference_solution")
        or (
            isinstance(node, ast.Import)
            and any(alias.name == "reference_solution" for alias in node.names)
        )
        for node in test_tree.body
    )
    test_discovery = bool(test_functions) and imports_reference
    if test_tree is not None and not test_discovery:
        static_errors.append(
            "test discovery/import check: expected a module-level test_ function "
            "and an import from reference_solution"
        )
    checks = {
        "solution_syntax": solution_syntax,
        "test_syntax": test_syntax,
        "test_discovery": test_discovery,
    }
    weights = {"solution_syntax": 20, "test_syntax": 20, "test_discovery": 10}
    static_score = sum(weights[name] for name, passed in checks.items() if passed)

    execution = None
    execution_score = 0.0
    status = "pending_execution_evidence"
    if junit_xml is not None:
        execution = _read_junit_results(junit_xml)
        if execution["tests"] == 0:
            status = "invalid_execution_report"
        else:
            rate = execution["passed"] / execution["tests"]
            execution_score = round(50 * rate, 2)
            status = "execution_evidence_recorded"

    score = round(static_score + execution_score, 2)
    return {
        "challenge_id": metadata.get("challenge_id", reference_dir.name),
        "challenge_title": metadata.get("challenge_title", ""),
        "evaluation_type": "evidence_readiness_not_correctness",
        "status": status,
        "score": score,
        "score_out_of": 100,
        "score_breakdown": {
            "solution_syntax": {"passed": checks["solution_syntax"], "weight": 20},
            "test_syntax": {"passed": checks["test_syntax"], "weight": 20},
            "test_discovery": {"passed": checks["test_discovery"], "weight": 10},
            "pytest_execution": {
                "score": execution_score,
                "weight": 50,
                "available": execution is not None and execution["tests"] > 0,
            },
        },
        "static_errors": static_errors,
        "static_validation": {
            "solution_syntax": "passed" if checks["solution_syntax"] else "failed",
            "test_syntax": "passed" if checks["test_syntax"] else "failed",
            "test_discovery": "passed" if checks["test_discovery"] else "failed",
            "source": "rechecked_current_artifact_files",
        },
        "execution_results": execution,
        "limitations": [
            "This score measures available validation evidence, not solution correctness.",
            "Passing tests do not prove that test expectations are correct or complete.",
            "Generated code must be reviewed before a user chooses to execute it.",
            "Execution results are imported from a user-supplied JUnit XML report; this tool does not run code.",
        ],
    }


def write_evaluation_report(
    reference_dir: Path, junit_xml: Path | None = None, output_path: Path | None = None
) -> Path:
    report = evaluate_reference_artifacts(reference_dir, junit_xml)
    target = output_path or reference_dir / "evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target
