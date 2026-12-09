"""Prepara as texturas de pista para o app.

Recebe os arquivos originais (1024 px, gerados por IA), normaliza a luminância
para o texto branco continuar legível sobre a pista e grava a versão usada pelo
app em `simnav/static/assets/surfaces` (512 px, WebP sem metadados).

Uso:
    python build/import_surface_textures.py --source "E:\\...\\Texturas de Pistas"

O manifesto `surface-textures.json` é gravado junto das imagens e serve de
contrato para os testes: grupo -> arquivo, luminância alvo e tamanho.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "simnav" / "static" / "assets" / "surfaces"

# Luminância média alvo (0-255) por grupo. Mantém contraste >= 4,5:1 com o texto
# branco (#f8fafc) do desenho. Areia e neve são naturalmente claras: o app usa
# texto escuro nelas, então não precisam ser escurecidas até virar concreto.
TARGET_LUM = {
    "asphalt": 85,
    "concrete": 105,
    "paved": 105,
    "gravel": 110,
    "grass": 90,
    "dirt": 105,
    "sand": 125,
    "water": 80,
    "snow": 165,
    "other": 100,
}

LABELS = {
    "asphalt": "asfalto",
    "concrete": "cimento",
    "paved": "pavimentada",
    "gravel": "cascalho",
    "grass": "grama",
    "dirt": "terra",
    "sand": "areia",
    "water": "água",
    "snow": "neve/gelo",
    "other": "outro",
}

# Grupos que recebem texto escuro no card (fundo claro demais para branco).
DARK_INK = {"sand", "snow"}

SIZE = 512
TILE = 256

ALIASES = {"Outros_artificiais": "other", "outros_artificiais": "other"}


def group_from_name(path: Path) -> str:
    stem = path.stem
    if stem in ALIASES:
        return ALIASES[stem]
    if stem.startswith("surface-"):
        return stem[len("surface-"):]
    return stem


def normalize(im: Image.Image, target: float) -> Image.Image:
    arr = np.asarray(im.convert("RGB")).astype(np.float32)
    mean = float(arr.mean())
    if mean <= 1:
        return im.convert("RGB")
    scaled = np.clip(arr * (target / mean), 0, 255)
    return Image.fromarray(scaled.round().astype(np.uint8))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="pasta com as texturas originais")
    parser.add_argument("--quality", type=int, default=90)
    args = parser.parse_args()

    src = Path(args.source)
    if not src.is_dir():
        raise SystemExit(f"pasta nao encontrada: {src}")

    files = {}
    for path in sorted(src.glob("*.webp")) + sorted(src.glob("*.png")):
        group = group_from_name(path)
        if group in TARGET_LUM:
            files[group] = path

    missing = sorted(set(TARGET_LUM) - set(files))
    if missing:
        raise SystemExit("faltam texturas: " + ", ".join(missing))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    groups = {}
    print(f"{'grupo':10s} {'origem':9s} {'lum antes':>9s} {'lum depois':>10s} {'KB':>6s}")
    for group in sorted(TARGET_LUM):
        source = files[group]
        im = Image.open(source)
        if im.size[0] != im.size[1]:
            raise SystemExit(f"{source.name}: precisa ser quadrada, veio {im.size}")
        before = float(np.asarray(im.convert("RGB")).mean())
        im = normalize(im, TARGET_LUM[group])
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
        after = float(np.asarray(im).mean())
        out = OUT_DIR / f"surface-{group}.webp"
        im.save(out, format="WEBP", quality=args.quality, method=6)
        data = out.read_bytes()
        groups[group] = {
            "file": out.name,
            "label": LABELS[group],
            "ink": "escuro" if group in DARK_INK else "claro",
            "target_lum": TARGET_LUM[group],
            "lum": round(after, 1),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        print(f"{group:10s} {source.suffix:9s} {before:9.1f} {after:10.1f} {len(data) / 1024:6.1f}")

    manifest = {
        "version": 1,
        "size": SIZE,
        "tile": TILE,
        "generated": date.today().isoformat(),
        "source": "texturas 1024 px normalizadas por luminância",
        "groups": groups,
    }
    manifest_path = OUT_DIR / "surface-textures.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    total = sum(g["bytes"] for g in groups.values())
    print(f"\n{len(groups)} texturas, {total / 1024:.0f} KB no total")
    print(f"manifesto: {manifest_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
