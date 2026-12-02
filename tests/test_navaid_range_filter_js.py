"""Wrapper pytest para o filtro de alcance dos VOR/NDB no mapa principal.

O teste real usa Playwright. Se Playwright/Node não estiverem instalados,
o teste é marcado como skipped com a instrução de instalação.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "navaid_range_filter.test.js"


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
                    reason="Playwright/Node não instalados; veja tests/navaid_range_filter.test.js")
def test_navaid_range_filter_js():
    env = os.environ.copy()
    env.setdefault("SIMNAV_URL", "http://127.0.0.1:8000/?v=navaid-range-test#/mapa")
    env.setdefault("SIMNAV_CHANNELS", "chrome")
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        pytest.fail(proc.stdout, pytrace=False)
