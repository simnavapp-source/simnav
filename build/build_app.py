#!/usr/bin/env python3
"""Compila o backend do SimNav (``SimNavApp.exe``) com PyInstaller one-folder.

Saída: ``build/out/SimNavApp/SimNavApp.exe`` + ``_internal``.

Para releases assinadas, use ``--public-key`` (ou ``--private-key``) para
embutir a chave pública Ed25519 em ``simnav/update_keys.py`` antes da compilação.
"""

from __future__ import annotations

import argparse
import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = BUILD / "out"
WORK = BUILD / "work" / "app"
SPEC = BUILD / "spec"
STATIC_BUNDLE = BUILD / "static-bundle"
CHART_PACK = BUILD / "chart-pack"
UPDATE_KEYS = ROOT / "simnav" / "update_keys.py"


def _run(command: list) -> None:
    print("+", " ".join(command))
    subprocess.check_call(command, cwd=ROOT)


def prepare_static_bundle() -> Path:
    """Copia o static sem os tiles/cartas gerados em tempo de execução."""
    source = ROOT / "simnav" / "static"
    if STATIC_BUNDLE.exists():
        shutil.rmtree(STATIC_BUNDLE)
    shutil.copytree(
        source,
        STATIC_BUNDLE,
        ignore=shutil.ignore_patterns("charts", "chart_tiles", "*.pyc", "__pycache__"),
    )
    return STATIC_BUNDLE


def prepare_chart_pack(static: Path, skip: bool = False) -> None:
    """Gera (se preciso) e embute o pacote WebP das cartas no bundle.

    O diretório de desenvolvimento tem PNGs em resolução nativa (vários GB);
    o instalador leva a versão enxuta descrita em ``tools/build_chart_pack.py``.
    """
    if skip:
        print("[cartas] pacote não incluído (--skip-charts)")
        return
    if (
        os.environ.get("SIMNAV_REUSE_CHARTS") == "1"
        and (CHART_PACK / "tiles.pack").is_file()
        and (CHART_PACK / "tiles.index.json").is_file()
    ):
        print("[cartas] pacote existente reaproveitado (SIMNAV_REUSE_CHARTS=1)")
    else:
        _run([sys.executable, str(ROOT / "tools" / "build_chart_pack.py")])
    target = static / "chart_tiles"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    packed = (CHART_PACK / "tiles.pack").is_file() and (
        CHART_PACK / "tiles.index.json"
    ).is_file()
    if packed:
        # Instalador: tiles.pack + índice + manifesto. Copiar dezenas de milhares
        # de WebP na atualização era o gargalo de instalação no Windows.
        for name in (
            "manifest.json",
            "manifest.js",
            "pack-meta.json",
            "blank.png",
            "tiles.pack",
            "tiles.index.json",
        ):
            source = CHART_PACK / name
            if source.is_file():
                shutil.copy2(source, target / name)
    else:
        shutil.copytree(CHART_PACK, target, dirs_exist_ok=True)
    size = sum(path.stat().st_size for path in target.rglob("*") if path.is_file())
    count = sum(1 for path in target.rglob("*") if path.is_file())
    print(f"Cartas: {size / 1048576:.1f} MB em {count} arquivos ({target})")


def public_key_from_private(path: Path) -> str:
    from cryptography.hazmat.primitives import serialization

    sys.path.insert(0, str(ROOT / "tools"))
    import make_update

    private = make_update.load_private_key(path)
    raw = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return base64.b64encode(raw).decode("ascii")


def write_update_key(public_key: str, key_id: str) -> str:
    """Grava a chave pública no módulo embutido e devolve o conteúdo original."""
    original = UPDATE_KEYS.read_text(encoding="utf-8")
    UPDATE_KEYS.write_text(
        '"""Chaves públicas de atualização embutidas neste build."""\n\n'
        f"PUBLIC_KEYS = {{\"{key_id}\": \"{public_key}\"}}\n",
        encoding="utf-8",
    )
    return original


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compila o backend do SimNav")
    parser.add_argument(
        "--public-key",
        default=os.environ.get("SIMNAV_UPDATE_PUBLIC_KEY", ""),
        help="chave pública Ed25519 em base64",
    )
    parser.add_argument(
        "--private-key",
        default="",
        help="chave privada Ed25519; a pública correspondente é embutida",
    )
    parser.add_argument("--key-id", default="simnav-2026")
    parser.add_argument(
        "--skip-charts",
        action="store_true",
        help="não embute o pacote de cartas (build de desenvolvimento)",
    )
    args = parser.parse_args(argv)

    if not (ROOT / "simnav_app.py").is_file():
        raise SystemExit("simnav_app.py não encontrado")
    try:
        import PyInstaller  # noqa: F401
    except Exception:
        raise SystemExit("PyInstaller não instalado: python -m pip install pyinstaller")

    public_key = str(args.public_key or "").strip()
    if not public_key and args.private_key:
        public_key = public_key_from_private(Path(args.private_key))
    if not public_key:
        print("[aviso] build sem chave pública; atualizações assinadas serão recusadas")

    _run([sys.executable, str(BUILD / "make_icon.py")])
    static = prepare_static_bundle()
    prepare_chart_pack(static, skip=args.skip_charts)
    icon = BUILD / "SimNav.ico"
    data_sep = os.pathsep
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noconsole",
        "--name",
        "SimNavApp",
        "--distpath",
        str(OUT),
        "--workpath",
        str(WORK),
        "--specpath",
        str(SPEC),
        "--add-data",
        f"{static}{data_sep}simnav/static",
        "--add-data",
        f"{ROOT / 'catalog'}{data_sep}catalog",
        "--add-data",
        f"{ROOT / 'config.example.json'}{data_sep}.",
        # O pacote SimConnect carrega SimConnect.dll ao lado do módulo; sem
        # --collect-all o PyInstaller leva só o Python e o MSFS fica sem
        # telemetria no app congelado.
        "--collect-all",
        "SimConnect",
        # pypdf sem fontTools cai num parser de fonte lento (segundos por
        # página) que travava o servidor ao abrir cartas em PDF.
        "--collect-all",
        "fontTools",
        "--collect-submodules",
        "uvicorn",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "PyInstaller",
        # numpy só é usado pelo script de importação das texturas, que roda no
        # build e não no app. Se estiver instalado no Python do build, o
        # PyInstaller o arrasta para o pacote (~26 MB) sem necessidade.
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "numpy.linalg",
    ]
    if icon.is_file():
        command += ["--icon", str(icon)]
    command.append(str(ROOT / "simnav_app.py"))

    original = write_update_key(public_key, args.key_id) if public_key else None
    try:
        _run(command)
    finally:
        if original is not None:
            UPDATE_KEYS.write_text(original, encoding="utf-8")
    dll = OUT / "SimNavApp" / "_internal" / "SimConnect" / "SimConnect.dll"
    if not dll.is_file():
        raise SystemExit(
            "SimConnect.dll ausente no build; o MSFS ficaria sem telemetria "
            f"({dll})"
        )
    print(f"Backend: {OUT / 'SimNavApp' / 'SimNavApp.exe'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
