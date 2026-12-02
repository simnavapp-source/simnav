#!/usr/bin/env python3
"""Gera as setas de vento do METAR em SVG a partir dos PNGs do usuário.

O contorno externo é lido do canal alfa (o mesmo pixel a pixel) e simplificado
com cv2.approxPolyDP. O desenho recebe um gradiente horizontal com as cores
amostradas do PNG e um segundo gradiente vertical que reproduz o brilho da
haste/ponta. Os PNGs originais ficam ao lado dos SVGs como fonte.

Uso (de dentro de `simnav/`)::

    python tools/build_wind_arrows.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = Path("C:/Users/maiqu/Desktop/SimNav")
OUT = ROOT / "simnav" / "static" / "assets" / "wind-arrows"

# Paradas do gradiente horizontal lidas do centro de cada PNG (0% → 100%).
GREEN = [(0, "#00c100"), (0.10, "#00cc00"), (0.25, "#00da00"),
         (0.60, "#00cd00"), (0.85, "#00f000"), (1, "#00e700")]
RED = [(0, "#fa0000"), (0.15, "#ff0000"), (0.65, "#ff0a0a"),
       (0.85, "#ff0000"), (1, "#ff0000")]
GRAY = [(0, "#94a3b8"), (1, "#94a3b8")]

# Brilho/fundo da silhueta: claro na borda de cima, escuro na de baixo.
BEVEL = [(0, "#ffffff", 0.38), (0.30, "#ffffff", 0.30),
         (0.45, "#ffffff", 0.05), (0.55, "#000000", 0.05),
         (0.70, "#000000", 0.18), (1, "#000000", 0.28)]


def trace_path(png: Path) -> tuple[str, int, int]:
    rgba = np.asarray(Image.open(png).convert("RGBA"))
    alpha = rgba[:, :, 3]
    ys, xs = np.where(alpha > 127)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    mask = (alpha > 127).astype(np.uint8)
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    contour = max(contours, key=cv2.contourArea)
    points = cv2.approxPolyDP(contour, 1.0, True)[:, 0, :]
    coords = [(int(x) - x0, int(y) - y0) for x, y in points]
    d = "M " + " L ".join(f"{x},{y}" for x, y in coords) + " Z"
    return d, x1 - x0 + 1, y1 - y0 + 1


def stops(gradient: list) -> str:
    parts = []
    for item in gradient:
        if len(item) == 2:
            pos, color = item
            opacity = 1
        else:
            pos, color, opacity = item
        parts.append(f'<stop offset="{pos:.2f}" stop-color="{color}" stop-opacity="{opacity}"/>')
    return "".join(parts)


def svg(geo: str, colors: list, name: str) -> str:
    d, width, height = geo
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{name}">\n'
        '  <defs>\n'
        f'    <linearGradient id="base" x1="0" y1="0" x2="1" y2="0">{stops(colors)}</linearGradient>\n'
        f'    <linearGradient id="brilho" x1="0" y1="0" x2="0" y2="1">{stops(BEVEL)}</linearGradient>\n'
        '  </defs>\n'
        f'  <path d="{d}" fill="url(#base)"/>\n'
        f'  <path d="{d}" fill="url(#brilho)"/>\n'
        '</svg>\n'
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    geo = trace_path(SRC / "Vento de Proa.png")
    print(f"contorno: {geo[1]}x{geo[2]} px")
    for name, source, colors in (
        ("vento-proa", "Vento de Proa.png", GREEN),
        ("vento-cauda", "Vento de Cauda.png", RED),
        ("vento-neutro", None, GRAY),
    ):
        target = OUT / f"{name}.svg"
        target.write_text(svg(geo, colors, name.replace("-", " ")), encoding="utf-8")
        label = name
        if source:
            shutil.copy2(SRC / source, OUT / f"{name}.png")
            label = f"{name} <- {source}"
        print(f"{label:38} {target.stat().st_size:>5} B")


if __name__ == "__main__":
    main()
