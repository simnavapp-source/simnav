"""Wrapper pytest para o envio do plano ao VATSIM/IVAO."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "network_flightplan.test.js"


def test_network_flightplan_js():
    if shutil.which("node") is None:
        return
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, proc.stdout
