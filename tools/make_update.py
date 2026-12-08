#!/usr/bin/env python3
"""Gera o pacote zip e o manifesto de uma versão do SimNav.

Uso para testar o updater localmente:

    python tools/make_update.py --version 0.2.0 --out dist \
        --base-url http://127.0.0.1:9000

Depois sirva a pasta ``dist`` (por exemplo ``python -m http.server 9000 -d dist``)
e aponte ``updates.manifest_url`` para ``http://127.0.0.1:9000/latest.json``.
Para http local, use também ``updates.allow_http: true``.

Para assinar (produção):

    python tools/make_update.py --version 0.2.0 --private-key chave.b64 \
        --key-id simnav-2026

A chave privada pode ser um seed Ed25519 em base64 ou um PEM. A chave pública
gerada é impressa no final para ser embutida em ``simnav/update_keys.py``.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simnav import updates  # noqa: E402

EXCLUDE_PREFIXES = (
    ".git/",
    "app/",
    "cache/",
    "logs/",
    "node_modules/",
    "recordings/",
    "tests/",
    "updates/",
)
EXCLUDE_FILES = {
    "config.json",
    "config.local.json",
    "simnav.db",
    "simnav.db-journal",
    "simnav.db-wal",
    "simnav.db-shm",
    "simnav.lock",
}


def tracked_files() -> list:
    """Arquivos versionados, excluindo dados locais e artefatos de build."""
    try:
        raw = subprocess.check_output(
            ["git", "ls-files", "-co", "--exclude-standard", "-z"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        )
        names = [os.fsdecode(item) for item in raw.split(b"\0") if item]
    except (OSError, subprocess.CalledProcessError):
        names = [
            str(path.relative_to(ROOT)).replace(os.sep, "/")
            for path in ROOT.rglob("*")
            if path.is_file()
        ]
    result = []
    for name in names:
        if not name or name in EXCLUDE_FILES:
            continue
        if any(name.startswith(prefix) for prefix in EXCLUDE_PREFIXES):
            continue
        path = ROOT / name
        if path.is_file():
            result.append(name)
    return sorted(result)


def build_package(version: str, output: Path) -> tuple:
    output.mkdir(parents=True, exist_ok=True)
    name = f"SimNav-{version}-win64.zip"
    package = output / name
    files = tracked_files()
    source_init = ROOT / "simnav" / "__init__.py"
    source_version = ""
    for line in source_init.read_text(encoding="utf-8").splitlines():
        if line.startswith("__version__"):
            source_version = line.partition("=")[2].strip().strip("\"'")
    if source_version and source_version != version:
        print(
            f"[aviso] simnav/__init__.py está em {source_version}; "
            f"o pacote será gravado como {version}."
        )
    init_content = (
        '"""SimNav - a free, simulator-oriented flight planning & moving-map app."""\n\n'
        f'__version__ = "{version}"\n'
    )
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name_in_zip in files:
            if name_in_zip == "simnav/__init__.py":
                continue
            archive.write(ROOT / name_in_zip, name_in_zip)
        archive.writestr("simnav/__init__.py", init_content)
        archive.writestr(
            "version.json",
            json.dumps({"version": version}, indent=2) + "\n",
        )
    data = package.read_bytes()
    return package, hashlib.sha256(data).hexdigest(), len(data), len(files) + 1


def load_private_key(path: Path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    raw = path.read_text(encoding="utf-8").strip()
    if "BEGIN" in raw:
        key = serialization.load_pem_private_key(raw.encode("utf-8"), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise SystemExit("a chave PEM não é Ed25519")
        return key
    seed = base64.b64decode(raw)
    return Ed25519PrivateKey.from_private_bytes(seed)


def public_key_b64(private) -> str:
    from cryptography.hazmat.primitives import serialization

    raw = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return base64.b64encode(raw).decode("ascii")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gera pacote e manifesto do SimNav")
    parser.add_argument("--version", required=True)
    parser.add_argument("--out", default="dist")
    parser.add_argument("--channel", default="stable")
    parser.add_argument("--notes", default="")
    parser.add_argument("--min-version", default="0.1.0")
    parser.add_argument(
        "--base-url",
        default="",
        help="URL pública da pasta; vazio usa apenas o nome do zip",
    )
    parser.add_argument("--mode", default="python", choices=("python", "frozen"))
    parser.add_argument("--entry", default="run.py")
    parser.add_argument("--private-key", default="")
    parser.add_argument("--key-id", default="simnav-2026")
    args = parser.parse_args(argv)

    output = Path(args.out)
    package, sha, size, count = build_package(args.version, output)
    url = f"{args.base_url.rstrip('/')}/{package.name}" if args.base_url else package.name

    manifest = {
        "schema": 2,
        "version": args.version,
        "channel": args.channel,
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
                    "mode": args.mode,
                    "entry": args.entry,
                }
            }
        },
    }

    if args.private_key:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        private = load_private_key(Path(args.private_key))
        assert isinstance(private, Ed25519PrivateKey)
        signature = private.sign(updates.signature_payload(manifest))
        manifest["signature"] = {
            "alg": "ed25519",
            "key_id": args.key_id,
            "value": base64.b64encode(signature).decode("ascii"),
        }
        print("Chave pública (base64):", public_key_b64(private))

    manifest_path = output / "latest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Pacote : {package} ({count} arquivos, {size / 1_048_576:.1f} MiB)")
    print(f"SHA-256: {sha}")
    print(f"Manifesto: {manifest_path}")
    print(f"URL    : {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
