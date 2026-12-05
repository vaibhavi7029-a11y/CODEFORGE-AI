from codeforge.analyzer import analyze_repository

def test_analyzer_finds_symbols_and_todos(tmp_path):
    (tmp_path / 'sample.py').write_text('''# TODO: add validation\ndef greet(name):\n    """Return a greeting."""\n    return f"hi {name}"\n\nclass Person:\n    pass\n''', encoding='utf-8')
    result = analyze_repository(tmp_path)
    assert result.files_scanned == 1
    assert {symbol.name for symbol in result.symbols} >= {'greet', 'Person'}
    assert result.todos[0].marker == 'TODO'
    assert result.todos[0].text == 'add validation'

def test_analyzer_skips_virtual_environment(tmp_path):
    ignored = tmp_path / '.venv'
    ignored.mkdir()
    (ignored / 'hidden.py').write_text('def hidden(): pass', encoding='utf-8')
    (tmp_path / 'visible.py').write_text('def visible(): pass', encoding='utf-8')
    result = analyze_repository(tmp_path)
    assert result.python_files == ['visible.py']