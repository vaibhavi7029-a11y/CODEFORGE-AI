# CODEFORGE AI

Autonomous Coding Challenge Generation & Evaluation Platform

CODEFORGE AI turns an existing software repository into reproducible coding challenges. It analyzes a codebase, drafts a structured task, and records source evidence so challenge quality can be reviewed.

> Status: MVP foundation. The current version provides deterministic static analysis, challenge drafting, and reviewable test-plan skeletons. Tasks and test plans are not automatically verified.

## Challenge 01 — Coding Task Factory

- Generate realistic software-development tasks from an existing codebase.
- Include clear requirements and acceptance criteria.
- Create test-plan skeletons covering normal, boundary, invalid-input, and regression scenarios.
- Keep expected results explicitly unverified until backed by a trusted oracle.
- Demonstrate variety, reliability, and repeatability.

## MVP scope

- Scan local Python repositories without importing or executing their code.
- Extract modules, classes, functions, docstrings, and TODO/FIXME markers.
- Generate evidence-linked challenge briefs.
- Use a stable seed for repeatable generation.
- Export challenge and test-plan JSON/Markdown.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m codeforge.cli analyze .
python -m codeforge.cli generate . --count 3 --seed 42 --out output
python -m codeforge.cli plan-tests output/challenges.json --out output/test_plans
pytest
```

## Test-plan workflow

The `plan-tests` command creates four reviewable scenario types for each challenge:

1. Happy path — normal valid input.
2. Boundary — minimum, maximum, empty, or single-item cases where relevant.
3. Invalid input — malformed or unsupported input.
4. Regression — existing behavior that must remain compatible.

The generated inputs and expected results are intentionally marked `TO_BE_DEFINED`. A human reviewer or trusted reference implementation must provide the oracle before tests can be executed or used for scoring. A test-plan skeleton is not proof that a solution is correct.

## Reliability and safety

- Traceability: every challenge points to a source file and symbol.
- Repeatability: identical challenge data and seed produce the same test-plan IDs and content.
- Reviewability: tasks remain drafts until requirements, reference solution, and tests are verified.
- Safety: repository analysis parses source only; this version does not execute repository code or untrusted generated solutions.

## Roadmap

- [x] Python project foundation and CLI
- [x] Static repository analysis
- [x] Deterministic, evidence-linked challenge drafts
- [x] Deterministic test-plan skeleton generation
- [ ] Reference-solution authoring and provenance workflow
- [ ] Trusted test-oracle creation and isolated execution
- [ ] Duplicate detection and challenge quality scoring
- [ ] Evaluation reports and reproducibility evidence
- [ ] Optional LLM provider integration
