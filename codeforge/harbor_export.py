"""Export reviewed coding-task specs as Harbor v0.25.x task directories."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ALLOWED_REPOSITORIES = {"pallets/click"}
DEFAULT_CLICK_COMMIT = "08b803cf32ceb2ae6a772c62d5da42757a897d44"
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_SLUG_RE = re.compile(r"[^a-z0-9-]+")


def _slug(value: str) -> str:
    slug = _SLUG_RE.sub("-", value.lower()).strip("-")
    if not slug:
        raise ValueError("task_id must contain letters or digits")
    return slug[:64].rstrip("-")


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def export_task(task: dict[str, Any], output_root: str | Path) -> Path:
    required = ("task_id", "title", "instruction", "repository", "source_commit",
                "reference_solution", "test_code")
    missing = [key for key in required if not task.get(key)]
    if missing:
        raise ValueError(f"missing required reviewed task fields: {', '.join(missing)}")
    repository = str(task["repository"])
    if repository not in ALLOWED_REPOSITORIES:
        raise ValueError(f"repository must be one of: {', '.join(sorted(ALLOWED_REPOSITORIES))}")
    commit = str(task["source_commit"])
    if not _SHA_RE.fullmatch(commit):
        raise ValueError("source_commit must be a full 40-character Git commit SHA")
    task_id = _slug(str(task["task_id"]))
    title = str(task["title"]).strip()
    instruction = str(task["instruction"]).strip()
    solution = str(task["reference_solution"])
    tests = str(task["test_code"])
    if not title or not instruction or not solution.strip() or not tests.strip():
        raise ValueError("title, instruction, reference_solution, and test_code must be non-empty")
    destination = Path(output_root).resolve() / task_id
    if destination.exists():
        raise FileExistsError(f"refusing to overwrite existing task: {destination}")
    difficulty = str(task.get("difficulty", "medium")).lower()
    if difficulty not in {"easy", "medium", "hard"}:
        raise ValueError("difficulty must be easy, medium, or hard")
    (destination / "environment").mkdir(parents=True)
    (destination / "tests").mkdir()
    (destination / "solution").mkdir()
    task_toml = f"""schema_version = "1.0"

[task]
name = "codeforge/{task_id}"
authors = [{{ name = "CODEFORGE AI" }}]
description = {_toml_string(title)}

[metadata]
difficulty = "{difficulty}"
category = "software-engineering"
tags = ["coding-task-factory", "pallets-click", "repository-grounded"]

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 600.0
cpus = 2
memory_mb = 4096
"""
    (destination / "task.toml").write_text(task_toml, encoding="utf-8")
    (destination / "instruction.md").write_text(
        f"# {title}\n\n{instruction}\n\n"
        f"Baseline repository: https://github.com/{repository}\n"
        f"Baseline commit: {commit}\n", encoding="utf-8")
    dockerfile = f"""FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends git less \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
RUN git clone https://github.com/{repository}.git click \\
    && git -C click checkout --detach {commit}
WORKDIR /workspace/click
RUN pip install --no-cache-dir -e . pytest
"""
    (destination / "environment" / "Dockerfile").write_text(dockerfile, encoding="utf-8")
    (destination / "tests" / "test_feature.py").write_text(tests.rstrip() + "\n", encoding="utf-8")
    test_sh = """#!/bin/bash
set +e
mkdir -p /logs/verifier
pytest -q /tests/test_feature.py
status=$?
if [ "$status" -eq 0 ]; then
  echo "1.0" > /logs/verifier/reward.txt
else
  echo "0.0" > /logs/verifier/reward.txt
fi
exit 0
"""
    (destination / "tests" / "test.sh").write_text(test_sh, encoding="utf-8")
    solution_dir = destination / "solution"
    (solution_dir / "solve.sh").write_text(solution.rstrip() + "\n", encoding="utf-8")
    for relative_name, file_content in dict(task.get("solution_files", {})).items():
        relative_path = Path(str(relative_name))
        if relative_path.is_absolute() or ".." in relative_path.parts or not relative_path.parts:
            raise ValueError(f"unsafe solution file path: {relative_name!r}")
        target = solution_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(file_content).rstrip() + "\n", encoding="utf-8")
    (destination / "README.md").write_text(
        f"# {title}\n\nRepository: https://github.com/{repository}\n"
        f"Baseline commit: {commit}\nHarbor format target: v0.25.x\n"
        "Runtime validation is pending until Harbor builds and runs this task.\n",
        encoding="utf-8")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a reviewed task spec to Harbor v0.25.x.")
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, default=Path("harbor_tasks"))
    args = parser.parse_args()
    print(export_task(json.loads(args.spec.read_text(encoding="utf-8")), args.out))


if __name__ == "__main__":
    main()
