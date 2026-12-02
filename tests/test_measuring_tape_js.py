"""Executa o teste estático da Measuring Tape do mapa do Plano de Voo."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest


def test_measuring_tape_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("measuring_tape.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"\d+ checks? OK", result.stdout), result.stdout + result.stderr
