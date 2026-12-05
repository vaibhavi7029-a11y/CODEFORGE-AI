"""Generate repeatable, evidence-linked challenge briefs."""
import hashlib
import random
from .models import CodingChallenge, RepositoryAnalysis

def generate_challenges(analysis: RepositoryAnalysis, count: int = 3, seed: int = 42) -> list[CodingChallenge]:
    """Create deterministic challenge drafts without modifying source code."""
    if count < 1:
        raise ValueError("count must be at least 1")
    candidates = []
    for todo in analysis.todos:
        candidates.append((todo.file_path, todo.marker, todo.line, todo.text))
    for symbol in analysis.symbols:
        if symbol.kind in {'function', 'async_function', 'class'}:
            detail = symbol.docstring.strip() or f'Review and extend the {symbol.kind.replace("_", " ")} {symbol.name}.'
            candidates.append((symbol.file_path, symbol.name, symbol.line, detail))
    if not candidates:
        candidates = [(p, 'module', 1, 'Add a focused, testable improvement to this module.') for p in analysis.python_files]
    if not candidates:
        return []
    candidates.sort(key=lambda x: (x[0], x[2], x[1], x[3]))
    rng = random.Random(seed)
    selected = rng.sample(candidates, count) if count <= len(candidates) else [candidates[i % len(candidates)] for i in range(count)]
    output = []
    for index, (file_path, symbol_name, line, detail) in enumerate(selected, 1):
        raw = f'{analysis.root}|{seed}|{index}|{file_path}|{symbol_name}|{line}'
        short_hash = hashlib.sha256(raw.encode()).hexdigest()[:8]
        subject = symbol_name.replace('_', ' ').strip() or 'module'
        output.append(CodingChallenge(
            challenge_id=f'CF-{short_hash}',
            title=f'Improve {subject}',
            difficulty=('beginner', 'intermediate', 'advanced')[(index - 1) % 3],
            summary=f'Design and implement a focused improvement related to {subject}.',
            context=f'Repository evidence: {file_path} at line {line}. Source detail: {detail}',
            requirements=[f'Inspect {file_path} before changing behavior.', f'Implement a backward-compatible improvement related to {symbol_name}.', 'Handle invalid inputs and relevant edge cases.', 'Document behavior and assumptions.'],
            acceptance_criteria=['The change satisfies all stated requirements.', 'Existing public behavior remains compatible unless documented.', 'Tests cover the normal path and at least two edge cases.', 'The relevant test suite passes.'],
            source_file=file_path, source_symbol=symbol_name, source_line=line, seed=seed,
            test_strategy=['Add a unit test for expected behavior.', 'Test invalid and boundary inputs.', 'Run tests in an isolated environment before accepting a solution.']
        ))
    return output