import click.utils as click_utils


def _use_posix(monkeypatch, home, xdg):
    monkeypatch.setattr(click_utils, "WIN", False)
    monkeypatch.setattr(click_utils.sys, "platform", "linux")
    monkeypatch.setenv("HOME", str(home))
    if xdg is None:
        monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    else:
        monkeypatch.setenv("XDG_CONFIG_HOME", xdg)


def test_absolute_xdg_config_home_is_preserved(monkeypatch, tmp_path):
    config_home = tmp_path / "xdg"
    config_home.mkdir()
    _use_posix(monkeypatch, tmp_path, str(config_home))
    assert click_utils.get_app_dir("My App") == str(config_home / "my-app")


def test_relative_xdg_config_home_falls_back_to_home_config(monkeypatch, tmp_path):
    _use_posix(monkeypatch, tmp_path, "relative/config")
    assert click_utils.get_app_dir("My App") == str(tmp_path / ".config" / "my-app")


def test_empty_xdg_config_home_falls_back_to_home_config(monkeypatch, tmp_path):
    _use_posix(monkeypatch, tmp_path, "")
    assert click_utils.get_app_dir("My App") == str(tmp_path / ".config" / "my-app")


def test_unset_xdg_config_home_falls_back_to_home_config(monkeypatch, tmp_path):
    _use_posix(monkeypatch, tmp_path, None)
    assert click_utils.get_app_dir("My App") == str(tmp_path / ".config" / "my-app")


def test_force_posix_takes_precedence_over_xdg(monkeypatch, tmp_path):
    _use_posix(monkeypatch, tmp_path, "relative/config")
    assert click_utils.get_app_dir("My App", force_posix=True) == str(tmp_path / ".my-app")
