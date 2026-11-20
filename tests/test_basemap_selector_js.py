"""Executa o teste estático do seletor de mapa base e da mira de follow."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest


def test_basemap_selector_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js não disponível")
    script = Path(__file__).with_name("basemap_selector.test.js")
    result = subprocess.run(
        [node, str(script)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"\d+ checks OK", result.stdout), result.stdout + result.stderr
