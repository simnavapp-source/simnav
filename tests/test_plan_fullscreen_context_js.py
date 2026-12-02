"""Wrapper pytest para o teste de interface do menu de contexto em tela cheia.

O teste real usa Playwright. Se Playwright/Node não estiverem instalados,
o teste é marcado como skipped com a instrução de instalação.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "plan_fullscreen_context.test.js"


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
                    reason="Playwright/Node não instalados; veja tests/plan_fullscreen_context.test.js")
def test_plan_fullscreen_context_js():
    env = os.environ.copy()
    env.setdefault("SIMNAV_URL", "http://127.0.0.1:8000/?v=fs-context-test#/")
    env.setdefault("SIMNAV_CHANNELS", "chrome")
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        pytest.fail(proc.stdout, pytrace=False)
