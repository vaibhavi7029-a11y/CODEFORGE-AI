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
- [ ] Duplicate detection and challenge quality scoring
- [x] Evidence-readiness evaluation reports with optional JUnit import (no code execution)
- [ ] Isolated execution and trusted test-oracle verification
- [ ] Dashboard for challenge and evaluation results


## Hosted web app — Track 1

A hosted repository-driven Coding Task Factory is available at:

- App: https://codeforge-ai-coding.hatchable.site
- Project console (visibility and AI provider setup): https://hatchable.com/console/projects/codeforge-ai-coding

The hosted app accepts public GitHub repository URLs, reads a pinned commit snapshot, inspects Python source files, and returns a feature-task package with requirements, acceptance criteria, an implementation draft, feature-test draft, regression-test draft, and provenance metadata. It does not modify the target repository or execute generated code.

Hosted source files are mirrored in [hosted_app/](hosted_app/):
- `hosted_app/public/index.html` — web interface
- `hosted_app/api/analyze.js` — repository analysis endpoint
- `hosted_app/hatchable.toml` — Google AI provider declaration

**Important setup:** the hosted project is private by default. To let judges access it, change project visibility to Public in the Hatchable console Settings. To enable AI task generation, add a fresh Google Gemini API key in the project's Setup page; never commit or paste the key into GitHub. Add a read-only GitHub personal access token as `GITHUB_TOKEN` in Setup if GitHub's unauthenticated API rate limit is reached. Until credentials are configured, the app returns a deterministic review scaffold. AI-generated code and tests remain untrusted drafts requiring human review; no execution or correctness certification is claimed.
