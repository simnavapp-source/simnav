"""Valida a geometria da rota (DCT/aerovias), rótulos e aeronave em qualquer zoom."""
import shutil
import subprocess
from pathlib import Path

import pytest


def test_zoom_route_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("zoom_route.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "checks OK" in result.stdout, result.stdout + result.stderr
