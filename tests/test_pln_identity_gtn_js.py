"""Wrapper pytest para identidade do waypoint no PLN e exportação GTN 750."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "pln_identity_gtn.test.js"


def _playwright_available() -> bool:
    try:
        proc = subprocess.run(
            ["node", "-e", "require.resolve('playwright')"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        return proc.returncode == 0
    except FileNotFoundError:
        return False


@pytest.mark.skipif(shutil.which("node") is None or not _playwright_available(),
                    reason="Playwright/Node não instalados; veja tests/pln_identity_gtn.test.js")
def test_pln_identity_gtn_js():
    env = os.environ.copy()
    env.setdefault("SIMNAV_URL", "http://127.0.0.1:8000/?v=pln-gtn#/")
    env.setdefault("SIMNAV_CHANNELS", "chrome")
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, proc.stdout
