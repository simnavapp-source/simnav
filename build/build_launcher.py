#!/usr/bin/env python3
"""Compila o launcher (``SimNav.exe``) com PyInstaller.

Saída: ``build/out/SimNav/SimNav.exe`` (one-folder).

O modo one-file extraía webview/pythonnet para uma pasta temporária a cada
abertura, atrasando a vinheta em vários segundos. Em one-folder o executável
abre quase imediatamente; o instalador já copia a pasta inteira.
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
        "--onedir",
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
    print(f"Launcher: {OUT / 'SimNav' / 'SimNav.exe'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
