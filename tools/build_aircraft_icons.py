#!/usr/bin/env python3
"""Gera os ícones de aeronave finais do SimNav a partir dos PNGs do usuário.

Pipeline deliberadamente simples (sem halo, contorno, sombra ou detalhes):

1. lê apenas o **canal alfa** do PNG de origem — o formato externo é mantido
   pixel a pixel, inclusive o anti-aliasing;
2. descarta o RGB original (preto/branco) e pinta a silhueta de branco;
3. recorta no bbox, adiciona 4% de margem e centraliza em canvas quadrado;
4. exporta 256/512 px em ``base/`` e ``base512/``;
5. calcula o pivô na linha/coluna mais larga da silhueta (raiz das asas ou
   cubo do rotor) e grava em ``manifest.json``;
6. gera ``fallback.png`` e a folha ``preview.png`` (9 modelos × 5 cores).

O aplicativo recoloriza o canal alfa com a cor escolhida; não existem mais
mapas de tint, acentos escuros nem halo branco.

Uso (de dentro de `simnav/`)::

    python tools/build_aircraft_icons.py
"""

from __future__ import annotations

import argparse
import json
import shutil
import unicodedata
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = Path("C:/Users/maiqu/Desktop/SimNav/Novos Icones ACFT")
DEFAULT_OUT = ROOT / "simnav" / "static" / "assets" / "aircraft-icons"
MANIFEST_IN = DEFAULT_OUT / "source_manifest.json"

PREVIEW_COLORS = [
    ("Vermelho", "#dc2626"),
    ("Azul claro", "#38bdf8"),
    ("Azul escuro", "#1e3a8a"),
    ("Rosa", "#db2777"),
    ("Ciano", "#35e0c0"),
]

# Pastas geradas pela versão antiga que não são mais usadas pelo aplicativo.
STALE_DIRS = ("map", "map512", "mask", "mask512", "flat")


def norm_name(value: str) -> str:
    return unicodedata.normalize("NFD", str(value)).encode("ascii", "ignore").decode().casefold()


def find_source(src_dir: Path, filename: str) -> Path:
    direct = src_dir / filename
    if direct.exists():
        return direct
    target = norm_name(filename)
    for candidate in sorted(src_dir.glob("*.png")):
        if norm_name(candidate.name) == target:
            return candidate
    raise FileNotFoundError(f"PNG de origem não encontrado: {filename} em {src_dir}")


def flatten_source(path: Path, margin_ratio: float) -> tuple[np.ndarray, dict]:
    """Silhueta branca sobre transparente, recortada e centralizada."""
    alpha = np.asarray(Image.open(path).convert("RGBA"))[:, :, 3]
    h, w = alpha.shape
    ys, xs = np.where(alpha > 0)
    if not len(xs):
        raise ValueError(f"silhueta vazia: {path.name}")
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    side = max(bw, bh)
    margin = max(8, int(round(side * margin_ratio)))
    canvas_side = side + 2 * margin
    dx, dy = (canvas_side - bw) // 2, (canvas_side - bh) // 2

    rgba = np.zeros((canvas_side, canvas_side, 4), np.uint8)
    rgba[:, :, :3] = 255
    box = alpha[y0:y1 + 1, x0:x1 + 1]
    rgba[dy:dy + bh, dx:dx + bw, 3] = box

    n, labels = cv2.connectedComponents((alpha > 128).astype(np.uint8), connectivity=8)
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0

    info = {
        "source_size": [w, h],
        "source_bbox": [x0, y0, x1, y1],
        "canvas_side": canvas_side,
        "offset": [dx, dy],
        "components": n - 1,
        "largest_component": int(sizes.max()) if n > 1 else 0,
        "alpha_partial": int(((alpha > 0) & (alpha < 255)).sum()),
    }
    return rgba, info


def find_pivot(alpha: np.ndarray, info: dict) -> tuple[float, float]:
    """Pivô no cruzamento asas/fuselagem (ou cubo do rotor no helicóptero)."""
    solid = alpha > 128
    row_sums = solid.sum(axis=1).astype(np.float32)
    col_sums = solid.sum(axis=0).astype(np.float32)
    if not row_sums.any():
        return 0.5, 0.5
    row_core = max(1.0, float(row_sums.max()) * 0.98)
    col_core = max(1.0, float(col_sums.max()) * 0.98)
    rows = np.where(row_sums >= row_core)[0]
    cols = np.where(col_sums >= col_core)[0]
    row = float(np.average(rows, weights=row_sums[rows]))
    col = float(np.average(cols, weights=col_sums[cols]))

    # `alpha` já é o canvas recortado e centralizado; as coordenadas são diretas.
    side = info["canvas_side"]
    px = col / side
    py = row / side
    return round(float(px), 4), round(float(py), 4)


def resize_silhouette(rgba: np.ndarray, size: int) -> np.ndarray:
    return cv2.resize(rgba, (size, size), interpolation=cv2.INTER_AREA)


def tint(rgba: np.ndarray, color: str) -> Image.Image:
    """Aplica uma cor sólida ao canal alfa, sem halo nem acentos."""
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    out = np.zeros_like(rgba)
    out[:, :, :3] = rgb
    out[:, :, 3] = rgba[:, :, 3]
    return Image.fromarray(out, "RGBA")


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
    except OSError:
        return ImageFont.load_default()


def write_preview(out_dir: Path, rendered: list[dict]) -> None:
    cols, rows = len(rendered), len(PREVIEW_COLORS)
    cw, ch, header, label = 150, 150, 54, 38
    width = label + cols * cw
    height = header + rows * (ch + label)
    sheet = Image.new("RGB", (width, height), "#f1f5f9")
    draw = ImageDraw.Draw(sheet)
    f_title = load_font(19, True)
    f_label = load_font(13, True)
    f_name = load_font(12)
    draw.text((12, 12), f"SimNav · ícones de aeronave ({cols} modelos × {rows} cores) · silhueta chata",
              font=f_title, fill="#0f172a")

    for row, (cname, chex) in enumerate(PREVIEW_COLORS):
        y = header + row * (ch + label)
        draw.rectangle((0, y + ch // 2, label, y + ch), fill="#152032")
        draw.text((8, y + 20), cname, font=f_label, fill="#0f172a")
        draw.text((8, y + 36), chex, font=f_name, fill="#475569")
        for col, item in enumerate(rendered):
            x = label + col * cw
            cell = Image.new("RGB", (cw, ch), "#e2e8f0")
            cd = ImageDraw.Draw(cell)
            cd.rectangle((cw // 2, 0, cw, ch), fill="#152032")
            icon = item["preview"][(cname, chex)].resize((126, 126), Image.Resampling.LANCZOS)
            cell.paste(icon, ((cw - 126) // 2, (ch - 126) // 2), icon)
            sheet.paste(cell, (x, y))
            draw.text((x + 6, y + ch + 4), item["name"], font=f_name, fill="#0f172a")
    sheet.save(out_dir / "preview.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_IN)
    args = parser.parse_args()

    cfg = json.loads(args.manifest.read_text(encoding="utf-8"))
    out = args.out_dir
    (out / "base").mkdir(parents=True, exist_ok=True)
    (out / "base512").mkdir(parents=True, exist_ok=True)
    for name in STALE_DIRS:
        stale = out / name
        if stale.exists():
            shutil.rmtree(stale)

    manifest_out = {"schema": 1, "style": "flat-silhouette", "models": []}
    rendered = []
    for spec in cfg["models"]:
        source = find_source(args.source_dir, spec["file"])
        rgba, info = flatten_source(source, float(cfg.get("crop_margin_ratio", 0.04)))
        px, py = find_pivot(rgba[:, :, 3], info)

        for size, folder in ((256, "base"), (512, "base512")):
            image = resize_silhouette(rgba, size)
            Image.fromarray(image, "RGBA").save(out / folder / f"{spec['id']}.png", optimize=True)

        entry = {
            **{k: spec[k] for k in ("id", "name", "file", "aliases") if k in spec},
            "pivotX": px,
            "pivotY": py,
            "sourceStats": info,
        }
        manifest_out["models"].append(entry)

        previews = {}
        for cname, chex in PREVIEW_COLORS:
            previews[(cname, chex)] = tint(rgba, chex)
        if spec["id"] == "monomotor":
            previews[("Ciano", "#35e0c0")].resize((256, 256), Image.Resampling.LANCZOS).save(
                out / "fallback.png", optimize=True)
        rendered.append({"name": spec["name"], "preview": previews})
        print(f"{spec['id']:<13} pivot=({px:.4f},{py:.4f}) componentes={info['components']} "
              f"bbox={info['source_bbox']} alfa_parcial={info['alpha_partial']}")

    (out / "manifest.json").write_text(
        json.dumps(manifest_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_preview(out, rendered)
    print(f"OK: {len(rendered)} modelos, sem halo/contorno, preview.png em {out}")


if __name__ == "__main__":
    main()
