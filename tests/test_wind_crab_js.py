"""Valida a correção de deriva/crab do ícone da aeronave."""
import shutil
import subprocess
from pathlib import Path

import pytest


def test_wind_crab_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("wind_crab.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "checks OK" in result.stdout, result.stdout + result.stderr
