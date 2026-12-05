# CODEFORGE AI

Autonomous Coding Challenge Generation & Evaluation Platform

CODEFORGE AI turns an existing software repository into reproducible coding challenges. It analyzes a codebase, drafts a structured task, and records source evidence so challenge quality can be reviewed.

> Status: MVP foundation. The first version focuses on deterministic static analysis and challenge generation. Generated tasks are drafts, not automatically verified production tasks.

## Challenge 01 — Coding Task Factory

- Generate realistic software-development tasks from an existing codebase.
- Include clear requirements and acceptance criteria.
- Define a reference-solution and automated-test workflow.
- Demonstrate variety, reliability, and repeatability.

## MVP scope

- Scan local Python repositories without importing or executing their code.
- Extract modules, classes, functions, docstrings, and TODO/FIXME markers.
- Generate evidence-linked challenge briefs.
- Use a stable seed for repeatable generation.
- Export JSON and Markdown.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m codeforge.cli analyze .
python -m codeforge.cli generate . --count 3 --seed 42 --out output
pytest
```

## Reliability and safety

- Traceability: every challenge points to a source file and symbol.
- Repeatability: identical inputs and seed produce the same challenge set.
- Reviewability: tasks are marked draft until requirements, reference solution, and tests are verified.
- Safety: this version parses source only; it does not execute repository code or untrusted generated solutions.

## Roadmap

- [x] Python project foundation and CLI
- [x] Static repository analysis
- [x] Deterministic, evidence-linked challenge drafts
- [ ] Reference-solution workflow
- [ ] Automated test generation and isolated execution
- [ ] Duplicate detection and challenge quality scoring
- [ ] Evaluation reports and reproducibility evidence
- [ ] Optional LLM provider integration