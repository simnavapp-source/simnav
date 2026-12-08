import json

import launcher


def _profile(monkeypatch, tmp_path):
    code = tmp_path / "install"
    data = tmp_path / "data"
    code.mkdir()
    data.mkdir()
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))
    return code, data


def _pending(data, version, staging, previous="0.1.0"):
    path = data / "updates" / "pending.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "version": version,
                "previous": previous,
                "install_root": str(staging.parents[2]),
                "staging": str(staging),
                "mode": "frozen",
                "entry": "SimNavApp.exe",
            }
        ),
        encoding="utf-8",
    )
    return path


def test_launcher_applies_frozen_package(monkeypatch, tmp_path):
    code, data = _profile(monkeypatch, tmp_path)
    staging = code / "app" / "versions" / ".staging-9.9.9"
    (staging / "_internal").mkdir(parents=True)
    (staging / "SimNavApp.exe").write_bytes(b"MZ")
    pending = _pending(data, "9.9.9", staging)

    result = launcher._apply_pending()

    assert result["applied"] is True
    target = code / "app" / "versions" / "9.9.9"
    assert (target / "SimNavApp.exe").is_file()
    current = launcher.read_current(code)
    assert current["version"] == "9.9.9"
    assert current["previous"] == "0.1.0"
    assert current["mode"] == "frozen"
    assert current["entry"] == "SimNavApp.exe"
    assert not pending.exists()


def test_launcher_rejects_staging_outside_install(monkeypatch, tmp_path):
    code, data = _profile(monkeypatch, tmp_path)
    outside = tmp_path / "outside" / ".staging-9.9.9"
    outside.mkdir(parents=True)
    pending = _pending(data, "9.9.9", outside)

    result = launcher._apply_pending()

    assert result["applied"] is False
    assert "staging" in result["error"]
    assert not pending.exists()


def test_launcher_rollback(monkeypatch, tmp_path):
    code, _ = _profile(monkeypatch, tmp_path)
    (code / "app" / "versions" / "0.1.0").mkdir(parents=True)
    (code / "app" / "current.json").write_text(
        json.dumps(
            {
                "version": "9.9.9",
                "previous": "0.1.0",
                "mode": "frozen",
                "entry": "SimNavApp.exe",
            }
        ),
        encoding="utf-8",
    )

    assert launcher._rollback() == "0.1.0"
    current = launcher.read_current(code)
    assert current["version"] == "0.1.0"
    assert not current.get("previous")
    assert current["mode"] == "frozen"
