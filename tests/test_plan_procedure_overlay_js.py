"""Executa o contrato do overlay SID/STAR do mapa do Plano de Voo."""
import shutil
import subprocess
from pathlib import Path

import pytest


def test_plan_procedure_overlay_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("plan_procedure_overlay.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "14 checks OK" in result.stdout, result.stdout + result.stderr
