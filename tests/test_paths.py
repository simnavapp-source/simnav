import os
from pathlib import Path

from simnav import paths


def test_data_dir_defaults_to_code_dir(monkeypatch):
    monkeypatch.delenv("SIMNAV_DATA_DIR", raising=False)
    monkeypatch.delenv("SIMNAV_CODE_DIR", raising=False)
    assert paths.data_dir() == paths.code_dir()


def test_env_overrides(monkeypatch, tmp_path):
    code = tmp_path / "code"
    data = tmp_path / "data"
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))
    assert paths.code_dir() == code.resolve()
    assert paths.data_dir() == data.resolve()
    assert paths.data_path("config.json") == data.resolve() / "config.json"
    assert paths.code_path("simnav", "main.py") == code.resolve() / "simnav" / "main.py"


def test_ensure_data_dirs_creates_runtime_folders(monkeypatch, tmp_path):
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(tmp_path / "profile"))
    root = paths.ensure_data_dirs()
    assert root == (tmp_path / "profile").resolve()
    for name in ("cache", "logs", "navdata/imported", "recordings",
                 "updates/staging", "updates/backup"):
        assert (root / name).is_dir()


def test_resource_path_prefers_code_dir(monkeypatch, tmp_path):
    code = tmp_path / "code"
    data = tmp_path / "data"
    (code / "catalog").mkdir(parents=True)
    (data / "catalog").mkdir(parents=True)
    (code / "catalog" / "sources.json").write_text("{}", encoding="utf-8")
    (data / "catalog" / "sources.json").write_text('{"data": true}', encoding="utf-8")
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))
    assert paths.resource_path("catalog", "sources.json") == code / "catalog" / "sources.json"


def test_prepare_runtime_separates_data_and_copies_config(monkeypatch, tmp_path):
    code = tmp_path / "code"
    data = tmp_path / "profile"
    code.mkdir()
    (code / "config.example.json").write_text('{"server": {"port": 8123}}', encoding="utf-8")
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))

    original = Path.cwd()
    try:
        root = paths.prepare_runtime()
        assert root == data.resolve()
        assert Path.cwd() == data.resolve()
        copied = data / "config.json"
        assert copied.is_file()
        assert '"port": 8123' in copied.read_text(encoding="utf-8")
    finally:
        os.chdir(original)


def test_prepare_runtime_keeps_existing_config(monkeypatch, tmp_path):
    code = tmp_path / "code"
    data = tmp_path / "profile"
    code.mkdir()
    (code / "config.example.json").write_text('{"server": {"port": 8000}}', encoding="utf-8")
    data.mkdir()
    (data / "config.json").write_text('{"server": {"port": 9000}}', encoding="utf-8")
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))

    original = Path.cwd()
    try:
        paths.prepare_runtime()
        assert '"port": 9000' in (data / "config.json").read_text(encoding="utf-8")
    finally:
        os.chdir(original)


def test_load_and_save_config_use_data_dir(monkeypatch, tmp_path):
    from simnav import config as config_module

    data = tmp_path / "profile"
    data.mkdir()
    (data / "config.json").write_text('{"server": {"port": 8123}}', encoding="utf-8")
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))
    monkeypatch.delenv("SIMNAV_CONFIG", raising=False)

    loaded = config_module.load_config()
    assert loaded["server"]["port"] == 8123

    loaded["server"]["port"] = 8321
    config_module.save_config(loaded)
    assert '"port": 8321' in (data / "config.json").read_text(encoding="utf-8")
