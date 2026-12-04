"""Wrapper pytest para inversão de rota e menu de aeroporto do Plano de Voo."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "plan_route_actions.test.js"


def test_plan_route_actions_js():
    if shutil.which("node") is None:
        return
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, proc.stdout
