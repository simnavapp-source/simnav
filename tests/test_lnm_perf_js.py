"""Executa os testes unitários JavaScript do parser .lnmperf (quando Node está disponível)."""
import shutil
import subprocess
from pathlib import Path

import pytest


def test_lnm_perf_unit_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("lnm_perf.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "3 formatos OK" in result.stdout
