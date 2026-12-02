#!/usr/bin/env python3
"""Gera os ícones de aeroporto do SimNav a partir dos PNGs do usuário.

Os cinco desenhos (Principal, Secundário, Terciário, Privado e Heliporto) já
vêm apenas com o símbolo, na cor aprovada ``#68358C``. O pipeline:

1. recorta o alfa no bbox com 3% de margem (não há texto para separar);
2. vetoriza com ``cv2.findContours`` + ``approxPolyDP`` e grava SVG com
   ``fill-rule="evenodd"`` (um único ``path`` em alta definição);
3. gera também uma variante com o ``fill`` fixo em ``#68358C`` para o
   ``L.icon`` dos marcadores;
4. rasteriza o vetor em até 512 px com 4x de supersampling e salva WebP
   lossless neutro;
5. grava manifests, estatísticas de conversão e uma folha de prévia.

Uso (de dentro de `simnav/`)::

    python tools/build_airport_icons.py
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = Path("C:/Users/maiqu/Desktop/SimNav/Indentificar Aeroporto")
DEFAULT_OUT = ROOT / "simnav" / "static" / "assets" / "airport-icons"
COLOR = "#68358C"

ICON_DEFS = [
    {"id": "principal", "name": "Aeroporto principal", "source": "Aeroporto Principal.png", "file": "principal", "color": COLOR},
    {"id": "secundario", "name": "Aeroporto com pista", "source": "Aeroporto Secundario.png", "file": "secundario", "color": COLOR},
    {"id": "terciario", "name": "Aeroporto secundário", "source": "Aeroporto Terciario.png", "file": "terciario", "color": COLOR},
    {"id": "fazenda", "name": "Aeródromo privado (AD PRIV)", "source": "Aeroporto Privado.png", "file": "fazenda", "color": COLOR},
    {"id": "heliporto", "name": "Heliporto", "source": "Heliporto.png", "file": "heliporto", "color": COLOR},
]

EPSILON = 0.7
MIN_AREA = 8.0
RASTER = 512
SUPERSAMPLE = 4


def crop_alpha(alpha: np.ndarray) -> tuple[np.ndarray, dict]:
    """Recorta o símbolo no bbox com margem proporcional."""
    ys, xs = np.where(alpha > 20)
    if not len(xs):
        raise ValueError("PNG sem alfa utilizável")
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    margin = max(3, int(round(max(bw, bh) * 0.03)))
    tight = alpha[y0:y1 + 1, x0:x1 + 1]
    padded = np.pad(tight, ((margin, margin), (margin, margin)), constant_values=0)
    return padded, {
        "source_size": [int(alpha.shape[1]), int(alpha.shape[0])],
        "symbol_bbox": [x0, y0, x1, y1],
        "tight_size": [bw, bh],
        "margin": margin,
        "canvas_size": [int(padded.shape[1]), int(padded.shape[0])],
        "alpha_partial": int(((padded > 0) & (padded < 255)).sum()),
    }


def vectorize(alpha: np.ndarray) -> tuple[str, list[tuple[np.ndarray, int]], dict]:
    mask = (alpha > 128).astype(np.uint8)
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        raise ValueError("nenhum contorno encontrado")

    kept, depths = [], []
    for i, contour in enumerate(contours):
        if abs(cv2.contourArea(contour)) < MIN_AREA:
            continue
        approx = cv2.approxPolyDP(contour, EPSILON, True)
        if len(approx) < 3:
            continue
        depth, parent = 0, int(hierarchy[0][i][3])
        seen = set()
        while parent >= 0 and parent not in seen:
            seen.add(parent)
            depth += 1
            parent = int(hierarchy[0][parent][3])
        kept.append((approx, depth))
        depths.append(depth)

    kept.sort(key=lambda pair: pair[1])

    def path_data() -> str:
        chunks = []
        for contour, _depth in kept:
            pts = contour[:, 0, :]
            chunks.append("M" + " ".join(
                f"{float(x):.1f},{float(y):.1f}" for x, y in pts) + "Z")
        return "".join(chunks)

    return path_data(), kept, {
        "epsilon_px": EPSILON,
        "contours": len(kept),
        "points": int(sum(len(c) for c, _depth in kept)),
        "depths": {str(d): depths.count(d) for d in sorted(set(depths))},
        "mask_pixels": int(mask.sum()),
    }


def svg_document(width: int, height: int, data: str, color: str = "currentColor") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="{color}">\n'
        f'  <path fill-rule="evenodd" d="{data}"/>\n'
        f'</svg>\n'
    )


def rasterize(width: int, height: int, contours: list[tuple[np.ndarray, int]]) -> np.ndarray:
    scale = RASTER / max(width, height)
    out_w, out_h = max(1, round(width * scale)), max(1, round(height * scale))
    big = np.zeros((out_h * SUPERSAMPLE, out_w * SUPERSAMPLE), np.uint8)
    sx = out_w * SUPERSAMPLE / width
    sy = out_h * SUPERSAMPLE / height
    for contour, depth in contours:
        pts = np.rint(contour[:, 0, :] * np.array([sx, sy])).astype(np.int32)
        cv2.fillPoly(big, [pts], color=255 if depth % 2 == 0 else 0, lineType=cv2.LINE_AA)
    return cv2.resize(big, (out_w, out_h), interpolation=cv2.INTER_AREA)


def tint(rgba: np.ndarray, color: str) -> Image.Image:
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    out = np.zeros_like(rgba)
    out[:, :, :3] = rgb
    out[:, :, 3] = rgba[:, :, 3]
    return Image.fromarray(out, "RGBA")


def preview(icons: list, out: Path) -> None:
    cell, cols, pad = 210, len(icons), 12
    sheet = Image.new("RGBA", (cell * cols, cell + 42), (11, 18, 32, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)
    except OSError:
        font = ImageFont.load_default()
    for i, (definition, rgba) in enumerate(icons):
        img = tint(rgba, definition["color"])
        img.thumbnail((cell - 2 * pad, cell - 2 * pad - 24), Image.LANCZOS)
        x = i * cell + (cell - img.width) // 2
        y = pad + (cell - 24 - img.height) // 2
        sheet.alpha_composite(img, (x, y))
        draw.text((i * cell + pad, cell + 4), definition["name"], fill="#e6edf7", font=font)
    sheet.convert("RGB").save(out)


def main() -> None:
    out = DEFAULT_OUT
    out.mkdir(parents=True, exist_ok=True)
    source_manifest, manifest, conversion = [], [], {}
    previews = []

    for definition in ICON_DEFS:
        src = DEFAULT_SRC / definition["source"]
        if not src.exists():
            raise FileNotFoundError(src)
        alpha, crop_info = crop_alpha(np.asarray(Image.open(src).convert("RGBA"))[:, :, 3])
        data, contours, stats = vectorize(alpha)
        width, height = crop_info["canvas_size"]

        svg_name = f"{definition['file']}.svg"
        svg_color_name = f"{definition['file']}-color.svg"
        webp_name = f"{definition['file']}.webp"
        (out / svg_name).write_text(svg_document(width, height, data), encoding="utf-8")
        (out / svg_color_name).write_text(
            svg_document(width, height, data, definition["color"]), encoding="utf-8")

        alpha_small = rasterize(width, height, contours)
        rgba = np.zeros((alpha_small.shape[0], alpha_small.shape[1], 4), np.uint8)
        rgba[:, :, :3] = 255
        rgba[:, :, 3] = alpha_small
        Image.fromarray(rgba).save(out / webp_name, "WEBP", lossless=True, method=6)

        reference = cv2.resize(alpha, (alpha_small.shape[1], alpha_small.shape[0]),
                               interpolation=cv2.INTER_AREA)
        mae = round(float(np.abs(reference.astype(np.float32) -
                                 alpha_small.astype(np.float32)).mean()), 2)
        stats["alpha_mae_0_255"] = mae

        source_manifest.append({
            "id": definition["id"], "source": definition["source"], **crop_info,
        })
        manifest.append({
            "id": definition["id"], "name": definition["name"],
            "svg": svg_name, "svgColor": svg_color_name, "webp": webp_name,
            "color": definition["color"], "legend": True,
            "viewBox": [width, height], "pivotX": 0.5, "pivotY": 0.5,
            "sourceStats": crop_info,
        })
        conversion[definition["id"]] = stats
        previews.append((definition, rgba))
        print(f"{definition['file']}: {width}x{height} viewBox, {stats['contours']} contornos, "
              f"{stats['points']} pontos, MAE alfa {mae}/255")

    (out / "source_manifest.json").write_text(
        json.dumps(source_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "manifest.json").write_text(
        json.dumps({"schema": 1, "style": "outline-silhouette",
                    "source": str(DEFAULT_SRC), "legend": [i["id"] for i in ICON_DEFS],
                    "color": COLOR, "icons": manifest},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "conversion.json").write_text(
        json.dumps(conversion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    preview(previews, out / "preview.png")
    print(f"Assets gravados em {out}")


if __name__ == "__main__":
    main()
