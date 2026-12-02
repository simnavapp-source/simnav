"""Valida o card ampliado da Pesquisar (dados locais, derivados e FIR estimada)."""
import shutil
import subprocess
from pathlib import Path

import pytest


def test_airport_search_info_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("airport_search_info.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "checks OK" in result.stdout, result.stdout + result.stderr
