"""Static, non-executing analysis of Python repositories."""
import ast
import os
import re
from pathlib import Path
from .models import CodeSymbol, RepositoryAnalysis, TodoItem

IGNORED_DIRS = {'.git', '.hg', '.svn', '.venv', 'venv', 'env', '__pycache__', '.pytest_cache', '.mypy_cache', '.tox', 'node_modules', 'dist', 'build'}
TODO_PATTERN = re.compile(r'\b(TODO|FIXME|XXX)\b[:\s-]*(.*)', re.IGNORECASE)

def analyze_repository(root: str | Path) -> RepositoryAnalysis:
    """Analyze Python source with AST; never imports or executes project code."""
    root_path = Path(root).expanduser().resolve()
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Repository path is not a directory: {root_path}")
    result = RepositoryAnalysis(root=str(root_path))
    for current, dirs, filenames in os.walk(root_path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for filename in sorted(filenames):
            path = Path(current) / filename
            if path.suffix != '.py':
                continue
            rel_path = path.relative_to(root_path).as_posix()
            result.files_scanned += 1
            result.python_files.append(rel_path)
            try:
                source = path.read_text(encoding='utf-8')
            except (OSError, UnicodeError) as exc:
                result.errors.append(f"{rel_path}: unable to read ({exc})")
                continue
            for line_no, line in enumerate(source.splitlines(), 1):
                match = TODO_PATTERN.search(line)
                if match:
                    result.todos.append(TodoItem(match.group(1).upper(), match.group(2).strip() or 'Review and complete this item', rel_path, line_no))
            try:
                tree = ast.parse(source, filename=rel_path)
            except SyntaxError as exc:
                result.errors.append(f"{rel_path}:{exc.lineno}: syntax error: {exc.msg}")
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    kind = 'function' if isinstance(node, ast.FunctionDef) else 'async_function'
                    result.symbols.append(CodeSymbol(node.name, kind, rel_path, node.lineno, ast.get_docstring(node) or '', tuple(a.arg for a in node.args.args)))
                elif isinstance(node, ast.ClassDef):
                    result.symbols.append(CodeSymbol(node.name, 'class', rel_path, node.lineno, ast.get_docstring(node) or ''))
    result.symbols.sort(key=lambda x: (x.file_path, x.line, x.name))
    result.todos.sort(key=lambda x: (x.file_path, x.line))
    return result