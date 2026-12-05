"""Compare evidence-readiness reports across generated coding challenges."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Sequence


def build_benchmark(reference_dirs: Sequence[Path]) -> dict[str, Any]:
    """Compare saved evidence only; this does not rank code correctness."""
    if not reference_dirs:
        raise ValueError("provide at least one reference directory")
    entries = []
    seen_ids = set()
    for reference_dir in reference_dirs:
        report_path = reference_dir / "evaluation_report.json"
        try:
            report = json.loads(report_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"could not read evaluation report at {report_path}: {exc}") from exc
        challenge_id = str(report.get("challenge_id") or reference_dir.name)
        if challenge_id in seen_ids:
            raise ValueError(f"duplicate challenge_id in benchmark inputs: {challenge_id}")
        seen_ids.add(challenge_id)
        score = report.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
            raise ValueError(f"invalid evidence-readiness score for {challenge_id}: {score!r}")
        entries.append({
            "challenge_id": challenge_id,
            "challenge_title": str(report.get("challenge_title") or ""),
            "score": round(float(score), 2),
            "evaluation_status": str(report.get("status") or "unknown"),
            "static_validation": report.get("static_validation", {}),
            "execution_results": report.get("execution_results"),
            "report_path": str(report_path),
        })
    entries.sort(key=lambda item: (-item["score"], item["challenge_id"]))
    scores = [item["score"] for item in entries]
    return {
        "benchmark_type": "evidence_readiness_comparison_not_correctness",
        "status": "execution_evidence_recorded" if all(
            item["evaluation_status"] == "execution_evidence_recorded" for item in entries
        ) else "partial_evidence",
        "challenge_count": len(entries),
        "average_score": round(sum(scores) / len(scores), 2),
        "highest_score": max(scores),
        "lowest_score": min(scores),
        "rankings": [{"rank": i, **entry} for i, entry in enumerate(entries, 1)],
        "limitations": [
            "Scores measure available validation evidence, not solution correctness.",
            "Different challenges may have different difficulty and test coverage; scores are not directly comparable as model skill measurements.",
            "A high pass rate does not prove that test expectations are correct or complete.",
            "The benchmark reads saved evaluation reports and does not execute generated code.",
        ],
    }


def write_benchmark_report(reference_dirs: Sequence[Path], output_path: Path) -> Path:
    report = build_benchmark(reference_dirs)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return output_path
