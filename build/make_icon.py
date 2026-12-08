#!/usr/bin/env python3
"""Gera ``build/SimNav.ico`` a partir do logo do app (Pillow)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simnav" / "static" / "assets" / "icons" / "logo-simnav.png"
TARGET = ROOT / "build" / "SimNav.ico"


def main() -> int:
    if not SOURCE.is_file():
        print(f"[aviso] logo não encontrado: {SOURCE}")
        return 1
    try:
        from PIL import Image
    except Exception:
        print("[aviso] Pillow não instalado; seguindo sem ícone")
        return 1
    image = Image.open(SOURCE).convert("RGBA")
    side = max(image.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(
        TARGET,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"Ícone: {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
