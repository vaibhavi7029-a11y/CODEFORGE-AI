import pytest

from codeforge.harbor_export import DEFAULT_CLICK_COMMIT, export_task


def valid_task():
    return {
        "task_id": "click-xdg-config-home",
        "title": "Ignore relative XDG_CONFIG_HOME values",
        "instruction": "Add validation for XDG_CONFIG_HOME while preserving existing platform behavior.",
        "repository": "pallets/click",
        "source_commit": DEFAULT_CLICK_COMMIT,
        "reference_solution": "#!/bin/bash\nset -e\n",
        "test_code": "def test_placeholder():\n    assert True\n",
        "solution_files": {"apply_solution.py": "print('reference')"},
    }


def test_exports_harbor_task_layout(tmp_path):
    task_dir = export_task(valid_task(), tmp_path)
    assert (task_dir / "task.toml").is_file()
    assert (task_dir / "instruction.md").is_file()
    assert (task_dir / "environment" / "Dockerfile").is_file()
    assert (task_dir / "tests" / "test.sh").is_file()
    assert (task_dir / "tests" / "test_feature.py").is_file()
    assert (task_dir / "solution" / "solve.sh").is_file()
    assert (task_dir / "solution" / "apply_solution.py").is_file()
    assert 'schema_version = "1.0"' in (task_dir / "task.toml").read_text()


def test_rejects_non_designated_repository(tmp_path):
    task = valid_task()
    task["repository"] = "psf/requests"
    with pytest.raises(ValueError, match="repository must be one of"):
        export_task(task, tmp_path)


def test_rejects_non_full_commit_sha(tmp_path):
    task = valid_task()
    task["source_commit"] = "main"
    with pytest.raises(ValueError, match="40-character"):
        export_task(task, tmp_path)


def test_requires_solution_and_verifier_tests(tmp_path):
    task = valid_task()
    task["test_code"] = ""
    with pytest.raises(ValueError, match="missing required"):
        export_task(task, tmp_path)


def test_refuses_to_overwrite_existing_task(tmp_path):
    export_task(valid_task(), tmp_path)
    with pytest.raises(FileExistsError):
        export_task(valid_task(), tmp_path)


def test_rejects_solution_path_traversal(tmp_path):
    task = valid_task()
    task["solution_files"] = {"../outside.py": "print('unsafe')"}
    with pytest.raises(ValueError, match="unsafe solution file path"):
        export_task(task, tmp_path)
