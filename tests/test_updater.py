import base64
import hashlib
import http.server
import json
import threading
import time
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from simnav import __version__, paths, updates
from simnav import updater


def _make_package(root: Path, version: str, name: str = "pkg.zip"):
    source = root / f"src-{version}"
    (source / "simnav").mkdir(parents=True, exist_ok=True)
    (source / "simnav" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )
    (source / "run.py").write_text("print('ok')\n", encoding="utf-8")
    (source / "version.json").write_text(
        json.dumps({"version": version}), encoding="utf-8"
    )
    package = root / name
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in source.rglob("*"):
            if file.is_file():
                archive.write(file, file.relative_to(source).as_posix())
    data = package.read_bytes()
    return package, hashlib.sha256(data).hexdigest(), len(data)


def _manifest(version, package_url, sha256, size, platform=None):
    platform = platform or updates.platform_keys()[0]
    return {
        "schema": 2,
        "version": version,
        "channel": "stable",
        "notes": "Correções e melhorias.",
        "min_version": "0.1.0",
        "platforms": {
            platform: {
                "package": {
                    "url": package_url,
                    "sha256": sha256,
                    "size": size,
                    "format": "zip",
                    "mode": "python",
                    "entry": "run.py",
                }
            }
        },
    }


class _Server:
    def __init__(self, directory: Path):
        handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(  # noqa: E731
            *args, directory=str(directory), **kwargs
        )
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)


def _profile(monkeypatch, tmp_path):
    code = tmp_path / "install"
    data = tmp_path / "data"
    code.mkdir()
    data.mkdir()
    monkeypatch.setenv("SIMNAV_CODE_DIR", str(code))
    monkeypatch.setenv("SIMNAV_DATA_DIR", str(data))
    return code, data


def _config(base_url):
    return {
        "updates": {
            "manifest_url": base_url + "/latest.json",
            "verify_signature": False,
            "allow_http": True,
        }
    }


def _wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError("tempo esgotado esperando o updater")


def test_check_update_reads_schema_2(tmp_path):
    package, sha, size = _make_package(tmp_path, "9.9.9")
    manifest = _manifest(
        "9.9.9", package.as_uri(), sha, size
    )
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    info = updates.check_update({"updates": {"manifest_url": path.as_uri()}}, force=True)
    assert info["update_available"] is True
    assert info["latest"] == "9.9.9"
    assert info["sha256"] == sha
    assert info["size"] == size
    assert info["mode"] == "python"
    assert info["entry"] == "run.py"
    assert info["schema"] == 2


def test_check_update_blocks_below_min_version(tmp_path):
    package, sha, size = _make_package(tmp_path, "9.9.9")
    manifest = _manifest("9.9.9", package.as_uri(), sha, size)
    manifest["min_version"] = "5.0.0"
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    info = updates.check_update({"updates": {"manifest_url": path.as_uri()}}, force=True)
    assert info["update_available"] is False
    assert "5.0.0" in info["error"]


def test_extract_rejects_path_traversal(tmp_path):
    package = tmp_path / "evil.zip"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("simnav/__init__.py", "")
        archive.writestr("../evil.txt", "bad")
    destination = tmp_path / "staging"
    with pytest.raises(updater.UpdateError):
        updater.extract_package(package, destination)
    assert not (tmp_path / "evil.txt").exists()


def test_signature_round_trip():
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    payload = {
        "schema": 2,
        "version": "9.9.9",
        "platforms": {},
    }
    signature = private.sign(updates.signature_payload(payload))
    payload["signature"] = {
        "alg": "ed25519",
        "key_id": "test",
        "value": base64.b64encode(signature).decode("ascii"),
    }
    config = {
        "updates": {
            "public_key": base64.b64encode(public).decode("ascii"),
            "verify_signature": True,
        }
    }
    assert updater.verify_manifest(payload, config) is True

    payload["version"] = "9.9.8"
    with pytest.raises(updater.UpdateError):
        updater.verify_manifest(payload, config)


def test_signature_required_when_configured():
    with pytest.raises(updater.UpdateError):
        updater.verify_manifest(
            {"version": "9.9.9"}, {"updates": {"verify_signature": True, "public_key": "x"}}
        )
    assert updater.verify_manifest(
        {"version": "9.9.9"}, {"updates": {"verify_signature": False}}
    ) is False


def test_manager_downloads_and_applies(monkeypatch, tmp_path):
    code, data = _profile(monkeypatch, tmp_path)
    package, sha, size = _make_package(tmp_path, "9.9.9")

    restarts = []
    with _Server(tmp_path) as base:
        manifest = _manifest("9.9.9", base + "/" + package.name, sha, size)
        (tmp_path / "latest.json").write_text(json.dumps(manifest), encoding="utf-8")
        manager = updater.UpdateManager(
            _config(base), restart_cb=lambda: restarts.append(True)
        )
        manager.start()
        status = _wait_for(
            lambda: manager.status()
            if manager.status()["phase"] in ("restarting", "ready", "error")
            else None
        )
        assert status["phase"] == "restarting", status
        assert status["error"] is None
        assert restarts == [True]
        assert updater.pending_path().is_file()

        pending = updater.read_json(updater.pending_path())
        assert pending["version"] == "9.9.9"
        assert Path(pending["staging"]).is_dir()

        result = updater.apply_pending()
        assert result["applied"] is True
        target = code / "app" / "versions" / "9.9.9"
        assert (target / "run.py").is_file()
        assert (target / "simnav" / "__init__.py").is_file()
        current = updater.read_current(code)
        assert current["version"] == "9.9.9"
        assert current["previous"] == __version__
        assert not updater.pending_path().exists()


def test_manager_rejects_sha_mismatch(monkeypatch, tmp_path):
    _profile(monkeypatch, tmp_path)
    package, sha, size = _make_package(tmp_path, "9.9.9")

    with _Server(tmp_path) as base:
        manifest = _manifest("9.9.9", base + "/" + package.name, "0" * 64, size)
        (tmp_path / "latest.json").write_text(json.dumps(manifest), encoding="utf-8")
        manager = updater.UpdateManager(_config(base))
        manager.start()
        status = _wait_for(
            lambda: manager.status()
            if manager.status()["phase"] in ("error", "ready", "restarting")
            else None
        )
    assert status["phase"] == "error"
    assert "SHA-256" in status["error"]


def test_apply_pending_replaces_version_and_writes_current(monkeypatch, tmp_path):
    code, data = _profile(monkeypatch, tmp_path)
    staging = code / "app" / "versions" / ".staging-9.9.9"
    (staging / "simnav").mkdir(parents=True)
    (staging / "simnav" / "__init__.py").write_text("", encoding="utf-8")
    (staging / "run.py").write_text("", encoding="utf-8")
    updater.write_json_atomic(
        updater.pending_path(),
        {
            "version": "9.9.9",
            "previous": "0.1.0",
            "install_root": str(code),
            "staging": str(staging),
            "mode": "python",
            "entry": "run.py",
        },
    )
    result = updater.apply_pending()
    assert result["applied"] is True
    assert (code / "app" / "versions" / "9.9.9" / "run.py").is_file()
    current = updater.read_current(code)
    assert current["version"] == "9.9.9"
    assert current["previous"] == "0.1.0"


def test_rollback_returns_to_previous(monkeypatch, tmp_path):
    code, _ = _profile(monkeypatch, tmp_path)
    previous = code / "app" / "versions" / "0.1.0"
    previous.mkdir(parents=True)
    updater.write_current("9.9.9", "0.1.0", code)
    assert updater.rollback(code) == "0.1.0"
    current = updater.read_current(code)
    assert current["version"] == "0.1.0"
    assert not current.get("previous")


def test_apply_if_pending_is_safe_without_file(monkeypatch, tmp_path):
    _profile(monkeypatch, tmp_path)
    assert updater.apply_if_pending() is None


def test_local_server_package_download(tmp_path):
    package, sha, size = _make_package(tmp_path, "9.9.9")
    with _Server(tmp_path) as base:
        result = updater.download_package(
            base + "/" + package.name,
            tmp_path / "download.zip",
            expected_sha256=sha,
            expected_size=size,
            allow_http=True,
        )
    assert result["size"] == size
    assert result["sha256"] == sha
