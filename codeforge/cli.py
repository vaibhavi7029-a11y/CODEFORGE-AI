"""Command-line interface for CODEFORGE AI."""
import argparse
import json
from pathlib import Path
from .analyzer import analyze_repository
from .generator import generate_challenges

def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

def main() -> None:
    parser = argparse.ArgumentParser(prog='codeforge', description='Generate reproducible coding challenges from a codebase.')
    commands = parser.add_subparsers(dest='command', required=True)
    analyze = commands.add_parser('analyze', help='Statically analyze a Python repository.')
    analyze.add_argument('repository', type=Path)
    analyze.add_argument('--out', type=Path, default=Path('output/analysis.json'))
    generate = commands.add_parser('generate', help='Generate challenge drafts.')
    generate.add_argument('repository', type=Path)
    generate.add_argument('--count', type=int, default=3)
    generate.add_argument('--seed', type=int, default=42)
    generate.add_argument('--out', type=Path, default=Path('output'))
    args = parser.parse_args()
    analysis = analyze_repository(args.repository)
    if args.command == 'analyze':
        write_json(args.out, analysis.to_dict())
        print(f'Scanned {analysis.files_scanned} Python files; found {len(analysis.symbols)} symbols and {len(analysis.todos)} TODOs.')
        print(f'Analysis saved to: {args.out}')
        if analysis.errors:
            print(f'Warnings: {len(analysis.errors)} issue(s); inspect the JSON report.')
        return
    challenges = generate_challenges(analysis, count=args.count, seed=args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    write_json(args.out / 'challenges.json', [item.to_dict() for item in challenges])
    for item in challenges:
        lines = [f'# {item.title}', '', f'**ID:** {item.challenge_id}  ', f'**Difficulty:** {item.difficulty}  ', f'**Status:** {item.status}', '', item.summary, '', '## Context', item.context, '', '## Requirements']
        lines += [f'- {x}' for x in item.requirements]
        lines += ['', '## Acceptance criteria']
        lines += [f'- [ ] {x}' for x in item.acceptance_criteria]
        lines += ['', '## Test strategy']
        lines += [f'- {x}' for x in item.test_strategy]
        lines += ['', f'**Traceability:** {item.source_file}:{item.source_line} (symbol: {item.source_symbol})', '', f'**Generation seed:** {item.seed}', '', '> Draft only: review the task and verify a reference solution and tests before using it to score a model.']
        (args.out / f'{item.challenge_id}.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Generated {len(challenges)} challenge draft(s) in: {args.out}')

if __name__ == '__main__':
    main()