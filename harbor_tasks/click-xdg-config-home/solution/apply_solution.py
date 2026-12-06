from pathlib import Path

path = Path("/workspace/click/src/click/utils.py")
source = path.read_text(encoding="utf-8")
old = '''    return os.path.join(
        os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
        _posixify(app_name),
    )'''
new = '''    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if not xdg_config_home or not os.path.isabs(xdg_config_home):
        xdg_config_home = os.path.expanduser("~/.config")
    return os.path.join(xdg_config_home, _posixify(app_name))'''
if old not in source:
    raise SystemExit("Expected get_app_dir implementation was not found; refusing to patch.")
path.write_text(source.replace(old, new, 1), encoding="utf-8")
