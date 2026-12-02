"""Wrapper pytest para a distança porta a porta (origem/destino na rota)."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "route_endpoints.test.js"


def test_route_endpoints_js():
    if shutil.which("node") is None:
        return
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, proc.stdout
