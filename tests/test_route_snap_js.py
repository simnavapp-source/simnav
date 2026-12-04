"""Executa o teste do snap da aeronave na magenta da rota."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest


def test_route_snap_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("route_snap.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"\d+ checks OK", result.stdout), result.stdout + result.stderr
