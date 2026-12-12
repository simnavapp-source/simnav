#!/usr/bin/env python3
"""Monta a distribuição do SimNav e o pacote de atualização.

Uso:

    python build/build_release.py --version 0.2.0 --base-url https://...

Gera em ``build/release``:

    SimNav/                         instalação portátil (SimNav.exe + app/versions)
    SimNav-<versao>-win64.zip       pacote usado pelo updater (app/versions/<versao>)
    SimNav-<versao>-portable.zip    instalação portátil completa
    latest.json                     manifesto (assina com --private-key)

O instalador Inno Setup é o ``build/SimNav.iss``; use ``--installer`` para
compilá-lo quando ``iscc.exe`` estiver no PATH.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
RELEASE = BUILD / "release"
OUT = BUILD / "out"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from simnav import updates  # noqa: E402
import make_update  # noqa: E402


def _run(command: list) -> None:
    print("+", " ".join(str(part) for part in command))
    subprocess.check_call([str(part) for part in command], cwd=ROOT)


def _source_version() -> str:
    text = (ROOT / "simnav" / "__init__.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__"):
            return line.partition("=")[2].strip().strip("\"'")
    return "0.0.0"


def _zip_directory(source: Path, output: Path) -> None:
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file in sorted(source.rglob("*")):
            if file.is_file():
                rel = file.relative_to(source).as_posix()
                # O pacote de cartas é WebP (já comprimido); recomprimir em
                # deflate nível 9 só gasta CPU e não reduz o download.
                if file.suffix.lower() in {".webp", ".pack"}:
                    archive.write(file, rel, compress_type=zipfile.ZIP_STORED)
                else:
                    archive.write(file, rel)


WEBVIEW2_BOOTSTRAPPER_URL = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
WEBVIEW2_BOOTSTRAPPER = BUILD / "redist" / "MicrosoftEdgeWebview2Setup.exe"


def ensure_webview2_bootstrapper() -> Path:
    """Baixa o instalador oficial do WebView2 para embutir no Setup.

    O arquivo não é versionado (``build/redist`` está no .gitignore); ele é
    baixado uma vez e reaproveitado. O SHA-256 é impresso para conferência.
    """
    if WEBVIEW2_BOOTSTRAPPER.is_file() and WEBVIEW2_BOOTSTRAPPER.stat().st_size > 500_000:
        return WEBVIEW2_BOOTSTRAPPER
    WEBVIEW2_BOOTSTRAPPER.parent.mkdir(parents=True, exist_ok=True)
    print("[webview2] baixando o bootstrapper Evergreen...")
    with urllib.request.urlopen(WEBVIEW2_BOOTSTRAPPER_URL, timeout=90) as response:
        data = response.read()
    if len(data) < 500_000:
        raise SystemExit(
            f"download do WebView2 suspeito: {len(data)} bytes. "
            "Verifique a conexão e tente novamente."
        )
    WEBVIEW2_BOOTSTRAPPER.write_bytes(data)
    print(
        f"[webview2] {len(data)} bytes | "
        f"sha256={hashlib.sha256(data).hexdigest()}"
    )
    return WEBVIEW2_BOOTSTRAPPER


def find_iscc() -> str:
    """Localiza o compilador do Inno Setup no PATH ou nos diretórios padrão."""
    found = shutil.which("iscc") or shutil.which("ISCC")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Inno Setup 6" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return ""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Monta a release do SimNav")
    parser.add_argument("--version", default=_source_version())
    parser.add_argument("--base-url", default="")
    parser.add_argument(
        "--manifest-url",
        default="",
        help="URL fixa do latest.json gravada no config.example.json distribuído",
    )
    parser.add_argument("--notes", default="")
    parser.add_argument("--min-version", default="0.1.0")
    parser.add_argument("--private-key", default="")
    parser.add_argument(
        "--public-key",
        default="",
        help="chave pública Ed25519 em base64 (alternativa ao --private-key)",
    )
    parser.add_argument("--key-id", default="simnav-2026")
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--installer", action="store_true")
    parser.add_argument("--allow-version-mismatch", action="store_true")
    args = parser.parse_args(argv)

    version = str(args.version)
    source_version = _source_version()
    if source_version != version:
        message = (
            f"simnav/__init__.py está em {source_version}, mas a release é {version}. "
            "Atualize __version__ antes de gerar o pacote."
        )
        if not args.allow_version_mismatch:
            raise SystemExit(message)
        print("[aviso]", message)

    if not args.skip_build:
        app_command = [
            sys.executable,
            BUILD / "build_app.py",
            "--key-id",
            args.key_id,
        ]
        if args.private_key:
            app_command += ["--private-key", args.private_key]
        elif args.public_key:
            app_command += ["--public-key", args.public_key]
        _run(app_command)
        _run([sys.executable, BUILD / "build_launcher.py"])
    elif not args.private_key:
        print("[aviso] --skip-build: o binário já compilado não recebe chave pública nova")

    app_dir = OUT / "SimNavApp"
    launcher_dir = OUT / "SimNav"
    launcher = launcher_dir / "SimNav.exe"
    if not (app_dir / "SimNavApp.exe").is_file():
        raise SystemExit(f"build do backend ausente: {app_dir}")
    if not launcher.is_file():
        raise SystemExit(f"build do launcher ausente: {launcher}")

    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    install = RELEASE / "SimNav"
    version_dir = install / "app" / "versions" / version
    version_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(app_dir, version_dir)
    (version_dir / "version.json").write_text(
        json.dumps({"version": version}, indent=2) + "\n", encoding="utf-8"
    )
    shutil.copy2(launcher, install / "SimNav.exe")
    # Launcher one-folder: copia também o _internal ao lado do executável.
    shutil.copytree(launcher_dir, install, dirs_exist_ok=True)

    example_source = ROOT / "config.example.json"
    example_data = json.loads(example_source.read_text(encoding="utf-8"))
    if args.manifest_url:
        example_data.setdefault("updates", {})["manifest_url"] = args.manifest_url
    example_text = json.dumps(example_data, indent=2, ensure_ascii=False) + "\n"
    (version_dir / "config.example.json").write_text(example_text, encoding="utf-8")
    (install / "config.example.json").write_text(example_text, encoding="utf-8")

    for name in ("README.md",):
        source = ROOT / name
        if source.is_file():
            shutil.copy2(source, install / name)
    docs = ROOT / "docs" / "ATUALIZACOES.md"
    if docs.is_file():
        (install / "docs").mkdir(exist_ok=True)
        shutil.copy2(docs, install / "docs" / "ATUALIZACOES.md")
    (install / "app" / "current.json").write_text(
        json.dumps(
            {
                "version": version,
                "previous": None,
                "mode": "frozen",
                "entry": "SimNavApp.exe",
                "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    update_zip = RELEASE / f"SimNav-{version}-win64.zip"
    _zip_directory(version_dir, update_zip)
    # O pacote de cartas tem ~1,5 GB: hash em streaming para não carregar o
    # zip inteiro na memória.
    digest = hashlib.sha256()
    size = 0
    with update_zip.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    sha = digest.hexdigest()

    portable = RELEASE / f"SimNav-{version}-portable.zip"
    _zip_directory(install, portable)

    url = f"{args.base_url.rstrip('/')}/{update_zip.name}" if args.base_url else update_zip.name
    manifest = {
        "schema": 2,
        "version": version,
        "channel": "stable",
        "published_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "notes": args.notes,
        "min_version": args.min_version,
        "platforms": {
            updates.platform_keys()[0]: {
                "package": {
                    "url": url,
                    "sha256": sha,
                    "size": size,
                    "format": "zip",
                    "mode": "frozen",
                    "entry": "SimNavApp.exe",
                }
            }
        },
    }
    if args.private_key:
        private = make_update.load_private_key(Path(args.private_key))
        signature = private.sign(updates.signature_payload(manifest))
        manifest["signature"] = {
            "alg": "ed25519",
            "key_id": args.key_id,
            "value": base64.b64encode(signature).decode("ascii"),
        }
        print("Chave pública (base64):", make_update.public_key_b64(private))
    (RELEASE / "latest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"Instalação : {install}")
    print(f"Atualização: {update_zip} ({size / 1_048_576:.1f} MiB)")
    print(f"Portátil   : {portable}")
    print(f"Manifesto  : {RELEASE / 'latest.json'}")

    if args.installer:
        iscc = find_iscc()
        if not iscc:
            print("[aviso] iscc.exe não encontrado; instale o Inno Setup 6")
        else:
            ensure_webview2_bootstrapper()
            _run(
                [
                    iscc,
                    f"/DVersion={version}",
                    str(BUILD / "SimNav.iss"),
                ]
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
