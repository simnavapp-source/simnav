import json

from simnav import updates


def _manifest(tmp_path, version="0.2.0"):
    path = tmp_path / "latest.json"
    path.write_text(
        json.dumps(
            {
                "version": version,
                "notes": "melhorias",
                "platforms": {
                    "windows": {"url": "https://example.test/SimNav.exe"},
                    "android": {"url": "https://example.test/SimNav.apk"},
                },
            }
        ),
        encoding="utf-8",
    )
    return path.as_uri()


def test_version_comparison_is_numeric():
    assert updates.is_newer("0.2.0", "0.1.0")
    assert updates.is_newer("0.10.0", "0.9.0")
    assert updates.is_newer("v1.0.0", "0.9.9")
    assert not updates.is_newer("0.1.0", "0.1.0")
    assert not updates.is_newer("0.1.0-beta", "0.1.0")


def test_version_info_has_version():
    info = updates.version_info()
    assert info["version"]
    assert info["platform"] in {"windows", "linux", "macos"} or info["platform"]


def test_unconfigured_update_check():
    result = updates.check_update({"updates": {"manifest_url": ""}})
    assert result["configured"] is False
    assert result["update_available"] is False
    assert result["error"] is None


def test_update_available_from_manifest(tmp_path):
    url = _manifest(tmp_path)
    result = updates.check_update({"updates": {"manifest_url": url}})
    assert result["configured"] is True
    assert result["latest"] == "0.2.0"
    assert result["update_available"] is True
    assert result["notes"] == "melhorias"
    assert result["download_url"]


def test_update_not_available_when_same_or_older(tmp_path):
    url = _manifest(tmp_path, version="0.0.1")
    result = updates.check_update({"updates": {"manifest_url": url}})
    assert result["configured"] is True
    assert result["update_available"] is False
