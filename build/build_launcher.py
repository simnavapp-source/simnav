#!/usr/bin/env python3
"""Compila o launcher (``SimNav.exe``) com PyInstaller one-file.

Saída: ``build/out/SimNav.exe``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = BUILD / "out"
WORK = BUILD / "work" / "launcher"
SPEC = BUILD / "spec"


def _run(command: list) -> None:
    print("+", " ".join(command))
    subprocess.check_call(command, cwd=ROOT)


def main() -> int:
    try:
        import PyInstaller  # noqa: F401
    except Exception:
        raise SystemExit("PyInstaller não instalado: python -m pip install pyinstaller")
    _run([sys.executable, str(BUILD / "make_icon.py")])
    icon = BUILD / "SimNav.ico"
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--noconsole",
        "--name",
        "SimNav",
        "--distpath",
        str(OUT),
        "--workpath",
        str(WORK),
        "--specpath",
        str(SPEC),
        "--collect-all",
        "webview",
        "--collect-all",
        "pythonnet",
        "--collect-all",
        "clr_loader",
        "--hidden-import",
        "clr",
        "--hidden-import",
        "webview.platforms.winforms",
        "--hidden-import",
        "webview.platforms.edgechromium",
        "--hidden-import",
        "webview.platforms.mshtml",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "PyInstaller",
    ]
    if icon.is_file():
        command += ["--icon", str(icon)]
    command.append(str(ROOT / "launcher.py"))
    _run(command)
    print(f"Launcher: {OUT / 'SimNav.exe'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
