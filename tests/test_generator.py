from codeforge.analyzer import analyze_repository
from codeforge.generator import generate_challenges

def test_generator_is_repeatable(tmp_path):
    (tmp_path / 'sample.py').write_text('def alpha(x):\n    return x\n\ndef beta(y):\n    return y\n', encoding='utf-8')
    analysis = analyze_repository(tmp_path)
    first = [x.to_dict() for x in generate_challenges(analysis, count=2, seed=13)]
    second = [x.to_dict() for x in generate_challenges(analysis, count=2, seed=13)]
    assert first == second

def test_generator_links_to_source(tmp_path):
    (tmp_path / 'sample.py').write_text('def calculate(value):\n    return value * 2\n', encoding='utf-8')
    analysis = analyze_repository(tmp_path)
    challenges = generate_challenges(analysis, count=1, seed=1)
    assert len(challenges) == 1
    assert challenges[0].source_file == 'sample.py'
    assert challenges[0].source_symbol == 'calculate'
    assert challenges[0].status == 'draft_requires_review'