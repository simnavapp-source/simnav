import json

import launcher


def _write_version(code_dir, version):
    package = code_dir / "simnav"
    package.mkdir(parents=True, exist_ok=True)
    (package / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )


def test_dev_layout_uses_repository_as_data(tmp_path):
    _write_version(tmp_path, "0.7.0")
    layout = launcher.resolve_layout(tmp_path, frozen=False, environ={})
    assert layout["code_dir"] == tmp_path.resolve()
    assert layout["data_dir"] == tmp_path.resolve()
    assert layout["version"] == "0.7.0"
    assert layout["versioned"] is False


def test_versioned_layout_uses_appdata(tmp_path):
    version = "0.4.0"
    code = tmp_path / "app" / "versions" / version
    _write_version(code, version)
    (tmp_path / "app" / "current.json").write_text(
        json.dumps({"version": version, "previous": "0.3.0"}), encoding="utf-8"
    )
    local = tmp_path / "local"
    layout = launcher.resolve_layout(
        tmp_path, frozen=True, environ={"LOCALAPPDATA": str(local)}
    )
    assert layout["code_dir"] == code.resolve()
    assert layout["data_dir"] == (local / "SimNav").resolve()
    assert layout["version"] == version
    assert layout["versioned"] is True


def test_data_dir_env_wins(tmp_path):
    _write_version(tmp_path, "0.7.0")
    custom = tmp_path / "custom-data"
    layout = launcher.resolve_layout(
        tmp_path, frozen=False, environ={"SIMNAV_DATA_DIR": str(custom)}
    )
    assert layout["data_dir"] == custom.resolve()
    assert layout["code_dir"] == tmp_path.resolve()


def test_missing_version_falls_back_to_root(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "current.json").write_text(
        json.dumps({"version": "9.9.9"}), encoding="utf-8"
    )
    layout = launcher.resolve_layout(tmp_path, frozen=False, environ={})
    assert layout["code_dir"] == tmp_path.resolve()
    assert layout["versioned"] is False


def test_read_port_from_config(tmp_path):
    (tmp_path / "config.json").write_text(
        json.dumps({"server": {"port": 8123}}), encoding="utf-8"
    )
    assert launcher.read_port(tmp_path) == 8123


def test_read_port_defaults_when_missing(tmp_path):
    assert launcher.read_port(tmp_path) == launcher.DEFAULT_PORT
