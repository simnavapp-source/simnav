"""Wrapper pytest para o glossário (card clicável, IA sob demanda e gírias)."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "glossary_deep.test.js"


def test_glossary_deep_js():
    if shutil.which("node") is None:
        return
    proc = subprocess.run(["node", str(SCRIPT)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, proc.stdout
