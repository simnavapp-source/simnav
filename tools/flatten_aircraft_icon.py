#!/usr/bin/env python3
"""Converte ícones "miolo branco + contorno escuro" em silhueta chata.

O desenho NÃO é redesenhado: o canal alfa do PNG original é usado como máscara
exata, preservando o contorno externo pixel a pixel. Todo o conteúdo opaco
(branco, contorno preto e detalhes internos) recebe uma única cor sólida.

Uso (de dentro de `simnav/`)::

    python tools/flatten_aircraft_icon.py \
      "C:/Users/maiqu/Desktop/SimNav/Novos Icones ACFT/COMERCIAL REGIONAL.png"

Saída padrão: ``simnav/static/assets/aircraft-icons/flat/`` (staging; o app
ainda não carrega essa pasta).

Se os detalhes internos escuros devem virar **recortes transparentes** em vez
de se fundirem ao preenchimento, use ``--cutouts``.
"""

from __future__ import annotations

import argparse
import unicodedata
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "simnav" / "static" / "assets" / "aircraft-icons" / "flat"


def slug(name: str) -> str:
    value = unicodedata.normalize("NFD", Path(name).stem).encode("ascii", "ignore").decode().casefold()
    return "_".join(value.replace("-", " ").split())


def hex_rgb(value: str) -> tuple[int, int, int]:
    s = value.lstrip("#")
    if len(s) != 6:
        raise ValueError(f"cor inválida: {value}")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def convert(path: Path, out_dir: Path, color: tuple[int, int, int], cutouts: bool) -> dict:
    src = np.asarray(Image.open(path).convert("RGBA"))
    h, w = src.shape[:2]
    alpha = src[:, :, 3].copy()
    gray = cv2.cvtColor(src[:, :, :3], cv2.COLOR_RGB2GRAY)

    dark_before = int(((gray < 80) & (alpha > 128)).sum())
    if cutouts:
        alpha[(gray < 80) & (alpha > 128)] = 0

    out = np.zeros((h, w, 4), np.uint8)
    out[:, :, :3] = color
    out[:, :, 3] = alpha
    target = out_dir / f"{slug(path.name)}.png"
    Image.fromarray(out, "RGBA").save(target, optimize=True)

    ink = (alpha > 128).astype(np.uint8)
    n, labels = cv2.connectedComponents(ink, connectivity=8)
    sizes = np.bincount(labels.ravel()); sizes[0] = 0
    ys, xs = np.where(ink > 0)
    box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
    margins = None
    if box:
        margins = (box[0], w - 1 - box[2], box[1], h - 1 - box[3])

    return {
        "file": path.name,
        "out": str(target),
        "size": (w, h),
        "rgb": color,
        "components": n - 1,
        "largest": int(sizes.max()) if len(sizes) > 1 else 0,
        "bbox": box,
        "margins": margins,
        "dark_before": dark_before,
        "alpha_partial": int(((alpha > 0) & (alpha < 255)).sum()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="PNGs originais")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--color", default="#ffffff", help="cor da silhueta (padrão: #ffffff)")
    parser.add_argument("--cutouts", action="store_true", help="detalhes escuros viram recortes transparentes")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    color = hex_rgb(args.color)
    for path in args.inputs:
        info = convert(path, args.out_dir, color, args.cutouts)
        print(f"{info['file']:<28} -> {Path(info['out']).name}")
        print(f"  tamanho={info['size']} rgb={info['rgb']} componentes={info['components']} "
              f"maior={info['largest']} bbox={info['bbox']} margens={info['margins']}")
        print(f"  escuros originais={info['dark_before']}px "
              f"alfa parcial={info['alpha_partial']}px recortes={args.cutouts}")
    print(f"OK: {len(args.inputs)} ícone(s) em {args.out_dir}")


if __name__ == "__main__":
    main()
