# CODEFORGE AI

Autonomous Coding Challenge Generation & Evaluation Platform

CODEFORGE AI turns an existing Python repository into reviewable coding challenges. It analyzes a codebase, drafts tasks, creates test-plan skeletons, and can use a configured AI provider to draft reference solutions and pytest tests.

> Status: Hackathon MVP in progress. AI-generated solutions and tests are drafts, not trusted oracles. They are not executed or certified by the current version.

## Challenge 01 — Coding Task Factory

- Analyze an existing Python codebase without importing or executing it.
- Generate deterministic, evidence-linked challenge drafts.
- Create reviewable test-plan skeletons.
- Optionally call an OpenAI-compatible AI provider to draft reference solution and pytest artifacts.
- Preserve provenance and explicit unverified statuses.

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

## Edge-case discovery

Generate deterministic, reviewable edge-case suggestions from challenge wording:

```bash
python -m codeforge.cli discover-edge-cases output/challenges.json --out output/edge_cases
```

The command suggests normal, boundary, invalid-input, regression, and keyword-specific scenarios. Inputs and expected results remain `TO_BE_DEFINED` until a reviewer supplies a trusted oracle. This heuristic feature does not execute generated code or certify correctness.

## Challenge quality audit and duplicate detection

Audit generated challenge briefs before using them in a benchmark:

```bash
python -m codeforge.cli audit-quality output/challenges.json --out output/quality_audit.json
```

The audit scores each brief across requirements, acceptance criteria, test strategy, source traceability, and wording specificity. It also flags near-duplicate tasks by comparing normalized titles and summaries. Use `--duplicate-threshold 0.82` to adjust the similarity threshold.

This is a deterministic review heuristic, not a correctness score, difficulty rating, semantic duplicate detector, or model-performance benchmark. Human review is still required.

## Evidence-based reference evaluation

Create a transparent evaluation report from static validation metadata. Optionally import a JUnit XML report produced by a test run that you reviewed and explicitly chose to execute:

```bash
python -m codeforge.cli evaluate-reference output/references/CF-4e1bf172
python -m codeforge.cli evaluate-reference output/references/CF-4e1bf172 --junit-xml output/references/CF-4e1bf172/junit.xml
```

The score is an **evidence-readiness score**, not a correctness score. Static checks contribute up to 50 points; imported pytest pass-rate evidence contributes up to 50 points. The evaluator does not execute generated code. Passing tests do not prove that expected results are correct or complete.

To create JUnit XML, only after reviewing the generated solution and tests and deciding they are safe to run, you can run pytest yourself with `--junitxml=junit.xml` from that challenge's reference directory. Do not run untrusted generated code on systems or data containing secrets.

## Evidence-readiness benchmark

Compare saved evaluation reports across challenge reference folders:

    python -m codeforge.cli benchmark-references output/references/CF-4e1bf172 output/references/CF-5d623cc0 output/references/CF-92bf21e7 --out output/benchmark_report.json

The benchmark ranks challenges by evidence-readiness score and reports the average. It reads existing evaluation reports only; it does not execute code. Scores are not correctness certifications and should not be interpreted as a direct comparison of model skill across challenges with different difficulty or test coverage.

## AI-assisted reference generation

The reference generator uses an OpenAI-compatible Chat Completions API. Configure credentials in your local environment; never commit API keys.

Windows PowerShell:

```powershell
$env:CODEFORGE_AI_API_KEY="your-provider-api-key"
$env:CODEFORGE_AI_BASE_URL="https://api.openai.com/v1"
$env:CODEFORGE_AI_MODEL="gpt-4o-mini"
```

Optional variables:
- `CODEFORGE_AI_BASE_URL`: provider API base URL (defaults to OpenAI).
- `CODEFORGE_AI_MODEL`: model name (defaults to `gpt-4o-mini`).

Generate reference artifacts after creating challenges:

```bash
python -m codeforge.cli generate-reference output/challenges.json --out output/references
```

For each challenge, this writes:
- `reference_solution.py`
- `test_reference_solution.py`
- `reference_metadata.json`

The metadata records provider model, assumptions, and the explicit statuses `ai_generated_requires_review` and `not_executed`. The current command does not run generated code. Review all generated artifacts before use. Do not use untrusted generated code against real data or credentials.

## Test-plan workflow

The `plan-tests` command creates four reviewable scenario types:
1. Happy path — normal valid input.
2. Boundary — minimum, maximum, empty, or single-item cases where relevant.
3. Invalid input — malformed or unsupported input.
4. Regression — existing behavior that must remain compatible.

Inputs and expected results remain `TO_BE_DEFINED` until a human reviewer or trusted reference implementation supplies the oracle.

## Reliability and safety

- Traceability: each challenge points to source evidence.
- Repeatability: deterministic challenge and test-plan generation uses a seed.
- AI provenance: provider model and assumptions are recorded.
- Reviewability: AI outputs remain drafts until independently reviewed and tested.
- Safety: repository analysis parses source only; generated solution/test code is not executed by this version.

## Roadmap

- [x] Python project foundation and CLI
- [x] Static repository analysis
- [x] Deterministic, evidence-linked challenge drafts
- [x] Deterministic test-plan skeleton generation
- [x] Configurable AI provider client
- [x] AI-assisted reference solution and test draft generation
- [x] Deterministic edge-case scenario discovery (review-only)
- [x] Evidence-readiness benchmark across challenge reports (not correctness ranking)
- [x] Duplicate detection and challenge quality scoring
- [x] Evidence-readiness evaluation reports with optional JUnit import (no code execution)
- [x] Static dashboard with configurable task generation, quality audit, export and local task history
- [ ] Hosted dashboard connected to a secure backend for AI generation and persisted evaluation results
- [ ] Isolated execution and trusted test-oracle verification


## GitHub Pages web app — Track 1

**Direct website:** https://vaibhavi7029-a11y.github.io/CODEFORGE-AI/

The website source is the root [`index.html`](index.html). GitHub Actions deploys it automatically whenever `index.html` changes on `main`.

The GitHub Pages edition accepts public GitHub repository URLs, pins the selected branch's commit, inspects Python source files, identifies functions and classes, and creates a deterministic feature-task package with requirements, acceptance criteria, implementation steps, feature-test and regression-test plans, plus provenance. It includes a browser-side Challenge Quality Audit checklist and lets users export the task package and audit as JSON. It is read-only.

The dashboard also supports configurable challenge difficulty (Beginner / Intermediate / Advanced), challenge focus (input validation, edge cases, backward compatibility, performance, error handling, or API behavior), source-symbol selection after an initial scan, Markdown export, copyable task briefs, and a five-item browser-local recent-task history. History stays in the current browser and is not uploaded. The JSON export includes the selected configuration.

**Architecture limitation:** GitHub Pages is static hosting; it cannot securely run a private AI API key or a server-side model call. The browser-side quality audit is a transparent heuristic and is separate from the Python CLI audit. This Pages edition therefore uses deterministic task scaffolding, not live AI generation. It does not modify the target repository or execute generated code. The `hosted_app/` folder contains a separate optional server-backed prototype, but it is not required for the direct GitHub Pages website. Never put API keys in `index.html` or any public GitHub file.


## Harbor v0.25.x — designated Click repository

The main branch includes the Harbor task exporter and a runnable sample task grounded in the required `pallets/click` repository.

- Required repository: https://github.com/pallets/click
- Verified baseline commit: `08b803cf32ceb2ae6a772c62d5da42757a897d44`
- Harbor target: `v0.25.0`
- Sample package: `harbor_tasks/click-xdg-config-home/`
- Exporter: `codeforge/harbor_export.py`

The sample challenge asks the agent to ignore a relative or empty `XDG_CONFIG_HOME` value when resolving the Click application config directory, while preserving existing absolute-path and platform behavior. It includes a pinned Docker environment, verifier tests, and a reference solution.

The exporter refuses to create a Harbor package unless the task specification supplies a designated repository, a full 40-character baseline SHA, a reference solution, and verifier test code. This prevents draft-only challenge descriptions from being silently represented as runnable tasks.

Generate a Harbor package from a reviewed JSON specification:

```bash
python -m codeforge.harbor_export specs/click-xdg-config-home.json --out output/harbor
```

**Validation evidence:** GitHub Actions installed Harbor v0.25.0, accepted both the checked-in sample and an exporter-generated package, built the pinned Docker image, applied the reference solution, passed the task verifier with reward `1.0`, and passed the Click regression suite. The exporter unit-test workflow also passed. See the [Actions runs](https://github.com/vaibhavi7029-a11y/CODEFORGE-AI/actions).
