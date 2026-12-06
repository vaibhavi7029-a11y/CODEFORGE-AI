"""Command-line interface for CODEFORGE AI."""
import argparse
import json
from pathlib import Path

from .ai_provider import AIProviderError
from .benchmark import write_benchmark_report
from .analyzer import analyze_repository
from .generator import generate_challenges
from .edge_cases import discover_edge_cases
from .evaluation import write_evaluation_report
from .reference_factory import write_reference_artifacts
from .test_factory import build_test_plan
from .quality_audit import audit_challenges


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(prog="codeforge", description="Generate reproducible coding challenges from a codebase.")
    commands = parser.add_subparsers(dest="command", required=True)

    analyze = commands.add_parser("analyze", help="Statically analyze a Python repository.")
    analyze.add_argument("repository", type=Path)
    analyze.add_argument("--out", type=Path, default=Path("output/analysis.json"))

    generate = commands.add_parser("generate", help="Generate challenge drafts.")
    generate.add_argument("repository", type=Path)
    generate.add_argument("--count", type=int, default=3)
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--out", type=Path, default=Path("output"))

    plan = commands.add_parser("plan-tests", help="Create reviewable test-plan skeletons from challenge JSON.")
    plan.add_argument("challenges_json", type=Path, help="JSON file containing one challenge or a list of challenges.")
    plan.add_argument("--out", type=Path, default=Path("output/test_plans"))

    edge_cases = commands.add_parser(
        "discover-edge-cases",
        help="Discover reviewable edge-case scenarios from challenge JSON.",
    )
    edge_cases.add_argument("challenges_json", type=Path)
    edge_cases.add_argument("--out", type=Path, default=Path("output/edge_cases"))

    benchmark = commands.add_parser(
        "benchmark-references",
        help="Compare saved evidence-readiness reports across challenge references.",
    )
    benchmark.add_argument("reference_dirs", nargs="+", type=Path)
    benchmark.add_argument("--out", type=Path, default=Path("output/benchmark_report.json"))

    evaluate = commands.add_parser(
        "evaluate-reference",
        help="Score reference-artifact validation evidence and optional JUnit results.",
    )
    evaluate.add_argument("reference_dir", type=Path)
    evaluate.add_argument("--junit-xml", type=Path, default=None)
    evaluate.add_argument("--out", type=Path, default=None)

    quality = commands.add_parser(
        "audit-quality",
        help="Score challenge-brief quality and flag near-duplicate tasks.",
    )
    quality.add_argument("challenges_json", type=Path)
    quality.add_argument("--out", type=Path, default=Path("output/quality_audit.json"))
    quality.add_argument("--duplicate-threshold", type=float, default=0.82)

    reference = commands.add_parser(
        "generate-reference",
        help="Use a configured AI provider to draft a reference solution and pytest tests.",
    )
    reference.add_argument("challenges_json", type=Path)
    reference.add_argument("--out", type=Path, default=Path("output/references"))

    args = parser.parse_args()

    if args.command == "audit-quality":
        payload = json.loads(args.challenges_json.read_text(encoding="utf-8"))
        challenges = payload if isinstance(payload, list) else [payload]
        try:
            report = audit_challenges(challenges, args.duplicate_threshold)
        except ValueError as exc:
            parser.error(str(exc))
        write_json(args.out, report)
        print(f"Audited {report['challenge_count']} challenge(s).")
        print(f"Average brief-quality score: {report['average_quality_score']:.2f}/100")
        print(f"Near-duplicate pairs: {len(report['duplicate_pairs'])}")
        print(f"Report saved to: {args.out}")
        print("Scores are review heuristics, NOT correctness or model-performance evidence.")
        return

    if args.command == "discover-edge-cases":
        payload = json.loads(args.challenges_json.read_text(encoding="utf-8"))
        challenges = payload if isinstance(payload, list) else [payload]
        if not challenges:
            parser.error("No challenges found in the input JSON.")
        try:
            reports = [discover_edge_cases(challenge) for challenge in challenges]
        except ValueError as exc:
            parser.error(str(exc))
        args.out.mkdir(parents=True, exist_ok=True)
        write_json(args.out / "edge_cases.json", reports)
        for report in reports:
            lines = [
                f"# Edge-case discovery: {report['challenge_title']}", "",
                f"**Challenge ID:** {report['challenge_id']}", "",
                f"**Method:** {report['discovery_method']}", "",
                "## Suggested scenarios",
            ]
            for scenario in report["scenarios"]:
                lines.extend([
                    f"### {scenario['scenario_id']} — {scenario['title']}",
                    f"- Category: {scenario['category']}",
                    f"- Why test it: {scenario['rationale']}",
                    f"- Input: {scenario['input']}",
                    f"- Expected result: {scenario['expected_result']}",
                    f"- Review: {scenario['review_status']}", "",
                ])
            lines.extend([
                "## Limitations",
                *[f"- {item}" for item in report["limitations"]],
                "",
                "**Execution status:** not executed",
                "**Oracle status:** not defined",
                "",
            ])
            (args.out / f"{report['challenge_id']}_edge_cases.md").write_text(
                "\n".join(lines), encoding="utf-8"
            )
        print(f"Discovered reviewable edge-case scenarios for {len(reports)} challenge(s) in: {args.out}")
        print("Inputs and expected results remain placeholders. No generated code was executed.")
        return

    if args.command == "benchmark-references":
        try:
            report_path = write_benchmark_report(args.reference_dirs, args.out)
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except ValueError as exc:
            parser.error(str(exc))
        print("Benchmarked {} challenge(s).".format(report["challenge_count"]))
        print("Average evidence-readiness score: {:.2f}/100".format(report["average_score"]))
        print("Benchmark status: {}".format(report["status"]))
        for item in report["rankings"]:
            print("{rank}. {challenge_id} — {score:.2f}/100 ({evaluation_status})".format(**item))
        print("Report saved to: {}".format(report_path))
        print("This compares evidence readiness, NOT solution correctness or model skill.")
        return

    if args.command == "evaluate-reference":
        try:
            report_path = write_evaluation_report(
                args.reference_dir, args.junit_xml, args.out
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Evidence-readiness score: {report['score']:.2f}/{report['score_out_of']}")
        print(f"Evaluation status: {report['status']}")
        if report["execution_results"] is None:
            print("No JUnit report supplied; execution evidence is pending.")
        else:
            results = report["execution_results"]
            print(
                f"Imported pytest results: {results['passed']} passed, "
                f"{results['failures']} failed, {results['errors']} errors, "
                f"{results['skipped']} skipped."
            )
        print(f"Report saved to: {report_path}")
        print("This is an evidence-readiness score, NOT a correctness certification.")
        return

    if args.command == "generate-reference":
        payload = json.loads(args.challenges_json.read_text(encoding="utf-8"))
        challenges = payload if isinstance(payload, list) else [payload]
        if not challenges:
            parser.error("No challenges found in the input JSON.")
        try:
            for challenge in challenges:
                target = write_reference_artifacts(challenge, args.out)
                print(f"Generated reviewable reference artifacts: {target}")
        except (AIProviderError, ValueError) as exc:
            parser.error(str(exc))
        print("Generated code was NOT executed. Review it before use; correctness is not certified.")
        return

    if args.command == "plan-tests":
        payload = json.loads(args.challenges_json.read_text(encoding="utf-8"))
        challenges = payload if isinstance(payload, list) else [payload]
        args.out.mkdir(parents=True, exist_ok=True)
        plans = [build_test_plan(challenge) for challenge in challenges]
        write_json(args.out / "test_plans.json", plans)
        for item in plans:
            lines = [
                f"# Test plan: {item['challenge_title']}", "",
                f"**Challenge ID:** {item['challenge_id']}", "",
                "## Scenarios",
            ]
            for case in item["test_cases"]:
                lines.extend([
                    f"### {case['test_id']} — {case['title']}",
                    case["purpose"],
                    f"- Input: {case['input']}",
                    f"- Expected result: {case['expected_result']}",
                    f"- Oracle: {case['oracle_status']}",
                    f"- Execution status: {case['status']}", "",
                ])
            lines.extend(["## Validation note", item["validation_note"], ""])
            (args.out / f"{item['challenge_id']}_test_plan.md").write_text(
                "\n".join(lines), encoding="utf-8"
            )
        print(f"Created {len(plans)} reviewable test plan(s) in: {args.out}")
        print("Reminder: fill in inputs and trusted expected results before execution or scoring.")
        return

    analysis = analyze_repository(args.repository)
    if args.command == "analyze":
        write_json(args.out, analysis.to_dict())
        print(f"Scanned {analysis.files_scanned} Python files; found {len(analysis.symbols)} symbols and {len(analysis.todos)} TODOs.")
        print(f"Analysis saved to: {args.out}")
        if analysis.errors:
            print(f"Warnings: {len(analysis.errors)} issue(s); inspect the JSON report.")
        return

    challenges = generate_challenges(analysis, count=args.count, seed=args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    write_json(args.out / "challenges.json", [item.to_dict() for item in challenges])
    for item in challenges:
        lines = [f"# {item.title}", "", f"**ID:** {item.challenge_id}  ", f"**Difficulty:** {item.difficulty}  ", f"**Status:** {item.status}", "", item.summary, "", "## Context", item.context, "", "## Requirements"]
        lines += [f"- {x}" for x in item.requirements]
        lines += ["", "## Acceptance criteria"]
        lines += [f"- [ ] {x}" for x in item.acceptance_criteria]
        lines += ["", "## Test strategy"]
        lines += [f"- {x}" for x in item.test_strategy]
        lines += ["", f"**Traceability:** {item.source_file}:{item.source_line} (symbol: {item.source_symbol})", "", f"**Generation seed:** {item.seed}", "", "> Draft only: review the task and verify a reference solution and tests before using it to score a model."]
        (args.out / f"{item.challenge_id}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated {len(challenges)} challenge draft(s) in: {args.out}")


if __name__ == "__main__":
    main()
