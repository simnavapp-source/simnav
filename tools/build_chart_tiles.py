#!/usr/bin/env python3
"""Gera tiles PNG locais a partir dos GeoTIFF oficiais da DECEA/AISWEB.

Origem: https://geoaisweb.decea.mil.br/src/geotiffs/<FOLHA>.tif
Extensoes: GetCapabilities do GeoAISWEB, ja replicadas em app.js.

Os TIFFs ficam somente em um diretorio de trabalho temporario; o que é
publicado no aplicativo é apenas o pyramid de PNG 256 px + manifesto.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageFile

Image.MAX_IMAGE_PIXELS = None
ImageFile.LOAD_TRUNCATED_IMAGES = True

import cv2
import numpy as np

AISWEB_TIFF = "https://geoaisweb.decea.mil.br/src/geotiffs/{name}.tif"
AISWEB_CAPS = "https://geoaisweb.decea.mil.br/geoserver/ows?service=WMS&request=GetCapabilities&version=1.1.1"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GROUPS = ("rea", "reh", "enrcl", "enrch", "wac", "arc")
# Mesmo teto de detalhe do provedor público: REA/REH/ARC têm resolução maior
# e vão até z13; WAC/ENRC param em z11 (acima disso o TIFF não acrescenta detalhe).
GROUP_ZOOM_MAX = {"rea": 13, "reh": 13, "arc": 13, "wac": 11, "enrcl": 11, "enrch": 11}


def app_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def read_app_layers() -> tuple[dict[str, list[str]], dict[str, list[float]]]:
    src = (app_dir() / "simnav" / "static" / "app.js").read_text(encoding="utf-8")
    arrays: dict[str, list[str]] = {}
    for key, const in (
        ("wac", "AISWEB_WAC_LAYERS"),
        ("enrcl", "AISWEB_ENRC_L_LAYERS"),
        ("enrch", "AISWEB_ENRC_H_LAYERS"),
        ("rea", "AISWEB_CCV_REA_LAYERS"),
        ("reh", "AISWEB_CCV_REH_LAYERS"),
    ):
        m = re.search(r"const " + const + r" = \[(.*?)\];", src, re.S)
        if not m:
            raise RuntimeError(f"lista nao encontrada: {const}")
        arrays[key] = re.findall(r'"([^"]+)"', m.group(1))
    bboxes: dict[str, list[float]] = {}
    for name, a, b, c, d in re.findall(
        r'"(ICA:[^"]+)":\s*\[\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\]',
        src,
    ):
        bboxes[name] = [float(a), float(b), float(c), float(d)]
    return arrays, bboxes


def read_arc_layers() -> tuple[list[str], dict[str, list[float]]]:
    req = urllib.request.Request(AISWEB_CAPS, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        root = ET.fromstring(r.read())
    names: list[str] = []
    bboxes: dict[str, list[float]] = {}
    ns = ""
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag == "Name" and node.text and re.fullmatch(r"ICA:ARC_[A-Za-z0-9_-]+", node.text.strip()):
            names.append(node.text.strip())
        if tag == "LatLonBoundingBox" and node.get("minx"):
            parent = None
            for cand in root.iter():
                if node in list(cand):
                    parent = cand
                    break
            label = None
            if parent is not None:
                nm = [c for c in parent if c.tag.split("}")[-1] == "Name"]
                if nm and nm[0].text:
                    label = nm[0].text.strip()
            if label and label.startswith("ICA:ARC_"):
                bboxes[label] = [
                    float(node.get("minx")), float(node.get("miny")),
                    float(node.get("maxx")), float(node.get("maxy")),
                ]
    return sorted(set(names)), bboxes


def tile_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    n = 2 ** z
    west = x / n * 360.0 - 180.0
    east = (x + 1) / n * 360.0 - 180.0
    north = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    south = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    return west, south, east, north


def y_index(lat: float, z: int) -> int:
    n = 2 ** z
    v = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return max(0, min(n - 1, int(v)))


def _geokey_value(keys, key_id):
    """Valor de um GeoKey inline (TIFFTagLocation == 0)."""
    for i in range(0, len(keys) - 3, 4):
        if keys[i] == key_id and keys[i + 1] == 0:
            return keys[i + 3]
    return None


def _utm_params(zone: int, south: bool):
    a = 6378137.0
    f = 1 / 298.257223563
    e2 = f * (2 - f)
    return {
        "a": a, "e2": e2, "ep2": e2 / (1 - e2), "k0": 0.9996,
        "lon0": math.radians((zone - 1) * 6 - 180 + 3),
        "false_e": 500000.0,
        "false_n": 10000000.0 if south else 0.0,
    }


def _utm_forward(lon, lat, zone: int, south: bool):
    p = _utm_params(zone, south)
    lon = np.deg2rad(np.asarray(lon, dtype=np.float64))
    lat = np.deg2rad(np.asarray(lat, dtype=np.float64))
    a, e2, ep2, k0 = p["a"], p["e2"], p["ep2"], p["k0"]
    n1 = a / np.sqrt(1 - e2 * np.sin(lat) ** 2)
    t = np.tan(lat) ** 2
    c = ep2 * np.cos(lat) ** 2
    aa = np.cos(lat) * (lon - p["lon0"])
    m = a * (
        (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * lat
        - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * np.sin(2 * lat)
        + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * np.sin(4 * lat)
        - (35 * e2 ** 3 / 3072) * np.sin(6 * lat)
    )
    east = p["false_e"] + k0 * n1 * (
        aa + (1 - t + c) * aa ** 3 / 6
        + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * aa ** 5 / 120
    )
    north = p["false_n"] + k0 * (
        m + n1 * np.tan(lat) * (
            aa * aa / 2 + (5 - t + 9 * c + 4 * c * c) * aa ** 4 / 24
            + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * aa ** 6 / 720
        )
    )
    return east, north


def _utm_inverse(east, north, zone: int, south: bool):
    p = _utm_params(zone, south)
    x = np.asarray(east, dtype=np.float64) - p["false_e"]
    y = np.asarray(north, dtype=np.float64) - p["false_n"]
    a, e2, ep2, k0 = p["a"], p["e2"], p["ep2"], p["k0"]
    mu = (y / k0) / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - np.sqrt(1 - e2)) / (1 + np.sqrt(1 - e2))
    phi = (
        mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * np.sin(2 * mu)
        + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * np.sin(4 * mu)
        + (151 * e1 ** 3 / 96) * np.sin(6 * mu)
        + (1097 * e1 ** 4 / 512) * np.sin(8 * mu)
    )
    t = np.tan(phi) ** 2
    c = ep2 * np.cos(phi) ** 2
    n1 = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * np.sin(phi) ** 2) ** 1.5
    d = x / (n1 * k0)
    phi = phi - (n1 * np.tan(phi) / r1) * (
        d * d / 2
        - (5 + 3 * t + 10 * c - 4 * c * c - 9 * ep2) * d ** 4 / 24
        + (61 + 90 * t + 298 * c + 45 * t * t - 252 * ep2 - 3 * c * c) * d ** 6 / 720
    )
    lon = p["lon0"] + (
        d - (1 + 2 * t + c) * d ** 3 / 6
        + (5 - 2 * c + 28 * t - 3 * c * c + 8 * ep2 + 24 * t * t) * d ** 5 / 120
    ) / np.cos(phi)
    return np.rad2deg(lon), np.rad2deg(phi)


class GeoRef:
    """Georreferência lida das tags do GeoTIFF oficial (nunca do bbox do WMS)."""

    def __init__(self, bbox, to_pixel):
        self.bbox = bbox
        self.to_pixel = to_pixel


def read_georef(path: Path) -> GeoRef:
    with Image.open(path) as im:
        tags = im.tag_v2
        width, height = im.size
    zone_code = _geokey_value(tags.get(34735, ()), 3072)
    if 34264 in tags:
        m = tags[34264]
        if abs(m[1]) > 1e-10 or abs(m[4]) > 1e-10:
            raise RuntimeError(f"{path.name}: matriz com rotação não suportada")
        x0, sx = m[3], m[0]
        y0, sy = m[7], m[5]
        y_bottom = y0 + sy * height
    else:
        scale = tags.get(33550)
        tie = tags.get(33922)
        if not scale or not tie:
            raise RuntimeError(f"{path.name}: sem ModelPixelScale/ModelTiepoint")
        sx, sy = scale[0], scale[1]
        x0, y0 = tie[3], tie[4]
        y_bottom = y0 - abs(sy) * height

    if zone_code and 32601 <= zone_code <= 32760:
        utm = ((zone_code - 32600, False) if zone_code < 32700
               else (zone_code - 32700, True))
    elif abs(sx) < 0.01:
        utm = None  # geográfico: as coordenadas do modelo já são lon/lat
    else:
        raise RuntimeError(f"{path.name}: CRS projetado sem zona UTM ({zone_code})")

    def model_to_lonlat(mx, my):
        if utm:
            return _utm_inverse(mx, my, *utm)
        return np.asarray(mx, dtype=np.float64), np.asarray(my, dtype=np.float64)

    x1 = x0 + sx * width
    corners = [(x0, y0), (x1, y0), (x0, y_bottom), (x1, y_bottom)]
    lons, lats = [], []
    for mx, my in corners:
        lo, la = model_to_lonlat(mx, my)
        lons.append(float(np.asarray(lo)))
        lats.append(float(np.asarray(la)))
    bbox = (min(lons), min(lats), max(lons), max(lats))

    def to_pixel(lon, lat):
        lon = np.asarray(lon, dtype=np.float64)
        lat = np.asarray(lat, dtype=np.float64)
        if utm:
            mx, my = _utm_forward(lon, lat, *utm)
        else:
            mx, my = lon, lat
        px = (mx - x0) / sx
        py = (my - y0) / sy if 34264 in tags else (y0 - my) / abs(sy)
        return px, py

    return GeoRef(bbox, to_pixel)


def fetch_tiff(name: str, work: Path) -> Path:
    dst = work / f"{name}.tif"
    if dst.exists() and dst.stat().st_size > 1024:
        return dst
    req = urllib.request.Request(AISWEB_TIFF.format(name=name), headers={"User-Agent": UA, "Referer": "https://geoaisweb.decea.mil.br/"})
    with urllib.request.urlopen(req, timeout=300) as r:
        ctype = r.headers.get("Content-Type", "")
        if "tiff" not in ctype.lower():
            raise RuntimeError(f"{name}: Content-Type inesperado {ctype}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("wb") as f:
            shutil.copyfileobj(r, f)
    return dst


_PNG_POOL: ThreadPoolExecutor | None = None


def png_pool() -> ThreadPoolExecutor:
    # Pillow libera o GIL ao comprimir; manter poucas compressões em paralelo
    # esconde a escrita dos PNGs atrás do remap, sem estourar memória.
    global _PNG_POOL
    if _PNG_POOL is None:
        _PNG_POOL = ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1))
    return _PNG_POOL


def flush_pngs(futures: list) -> int:
    sizes = sum(fut.result() for fut in futures) if futures else 0
    futures.clear()
    return sizes


def _write_png(png: Path, tile: np.ndarray) -> int:
    png.parent.mkdir(parents=True, exist_ok=True)
    # optimize=True refaz a compressão inteira e custava ~8x mais; nível 3
    # gera praticamente o mesmo tamanho.
    Image.fromarray(tile, "RGBA").save(png, compress_level=3)
    return png.stat().st_size


def blend_tile(previous: np.ndarray | None, tile: np.ndarray) -> np.ndarray:
    """Compoe folhas sobrepostas; a folha menor é desenhada por último."""
    if previous is None:
        return tile
    a = tile[:, :, 3:4].astype(np.float32) / 255.0
    pa = previous[:, :, 3:4].astype(np.float32) / 255.0
    out_a = a + pa * (1.0 - a)
    rgb = (tile[:, :, :3].astype(np.float32) * a
           + previous[:, :, :3].astype(np.float32) * pa * (1.0 - a))
    rgb /= np.maximum(out_a, 1e-6)
    return np.dstack((np.clip(rgb, 0, 255).astype(np.uint8),
                      np.clip(out_a * 255.0, 0, 255).astype(np.uint8)))


def save_tile(png: Path, tile: np.ndarray, tiles: dict[str, int], key: str,
              futures: list) -> None:
    if png.exists():
        with Image.open(png) as im:
            previous = np.asarray(im.convert("RGBA"))
        tile = blend_tile(previous, tile)
    tiles[key] = 1
    futures.append(png_pool().submit(_write_png, png, tile))


def make_sheet(layer: str, work: Path, out: Path, tiles: dict[str, int],
               zoom_min: int, zoom_max: int, edge_fill: bool = False) -> tuple[int, int]:
    """Renderiza UMA folha. Fora da folha o alpha deve ser 0: as folhas se
    sobrepoem e blend_tile compoe as partes corretas de cada uma.

    Nao ha mascara por luminosidade: os TIFFs oficiais sao paletizados e usam
    preto tanto na moldura quanto em grade, textos e contornos da carta.
    Remover "escuro conectado a borda" apagava elementos legitimos e o
    preenchimento posterior substituia tudo pelo pixel claro mais proximo.
    """
    name = layer.split(":", 1)[1]
    path = fetch_tiff(name, work)
    geo = read_georef(path)
    west, south, east, north = geo.bbox
    with Image.open(path) as im:
        rgba = np.asarray(im.convert("RGBA"))
    h, w = rgba.shape[:2]
    count = 0
    total_bytes = 0
    futures: list = []
    cols = np.arange(256, dtype=np.float64) / 256.0
    rows = np.arange(256, dtype=np.float32)[:, None] / 256.0
    # Todas as cartas locais, inclusive ARC, usam borda constante: fora da
    # georreferenciacao real da folha o tile fica com alpha=0 e a folha
    # sobreposta (ou o OSM por baixo) aparece sem retangulos pretos/brancos.
    # Replicar a borda da ARC tornava opaco o area fora da folha e fazia a
    # ultima folha apagar as anteriores com moldura/texto esticado.
    border_mode = cv2.BORDER_CONSTANT if not edge_fill else cv2.BORDER_REPLICATE
    for z in range(zoom_min, zoom_max + 1):
        n = 2 ** z
        x0 = max(0, math.floor((west + 180.0) / 360.0 * n))
        x1 = min(n - 1, math.floor((east + 180.0) / 360.0 * n))
        y0 = y_index(north, z)
        y1 = y_index(south, z)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                l, b, r, t = tile_bounds(z, x, y)
                if r < west or l > east or b > north or t < south:
                    continue
                lon = l + cols * (r - l)
                lat_top = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
                lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
                xt, yt = geo.to_pixel(lon, np.full(256, lat_top))
                xb, yb = geo.to_pixel(lon, np.full(256, lat_bot))
                if (max(xt.max(), xb.max()) < -1 or max(yt.max(), yb.max()) < -1
                        or min(xt.min(), xb.min()) > w or min(yt.min(), yb.min()) > h):
                    continue
                mapx = (xt[None, :] + rows * (xb[None, :] - xt[None, :])).astype(np.float32)
                mapy = (yt[None, :] + rows * (yb[None, :] - yt[None, :])).astype(np.float32)
                # Recortar a área usada antes do remap é ~78x mais rápido que
                # amostrar direto do TIFF inteiro (milhares de pixels de lado).
                sx0 = max(0, int(np.floor(mapx.min())) - 2)
                sx1 = min(w, int(np.ceil(mapx.max())) + 3)
                sy0 = max(0, int(np.floor(mapy.min())) - 2)
                sy1 = min(h, int(np.ceil(mapy.max())) + 3)
                if sx1 <= sx0 or sy1 <= sy0:
                    continue
                crop = rgba[sy0:sy1, sx0:sx1]
                # Um único remap RGBA é ~60x mais rápido que remap RGB + alpha
                # separados e produz exatamente os mesmos pixels.
                tile = cv2.remap(crop, mapx - sx0, mapy - sy0, cv2.INTER_LINEAR,
                                 borderMode=border_mode, borderValue=(255, 255, 255, 0))
                key = f"{z}/{x}/{y}"
                save_tile(out / str(z) / str(x) / f"{y}.png", tile, tiles, key, futures)
                if len(futures) >= 32:
                    total_bytes += flush_pngs(futures)
                count += 1
    total_bytes += flush_pngs(futures)
    return count, total_bytes


def write_manifest(out_root: Path, manifests: dict[str, dict]) -> None:
    payload = {"tileSize": 256, "groups": manifests}
    files = {
        out_root / "manifest.js": "window.SIMNAV_CHART_TILES = "
                                  + json.dumps(payload, separators=(",", ":")) + ";\n",
        out_root / "manifest.json": json.dumps(payload, indent=2),
    }
    for target, text in files.items():
        tmp = target.with_name("." + target.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(target)


def sheet_order(layers: list[str], work: Path) -> list[str]:
    """Folhas grandes primeiro; as menores sobem por último nas sobreposições."""
    ranked = []
    for layer in layers:
        geo = read_georef(fetch_tiff(layer.split(":", 1)[1], work))
        west, south, east, north = geo.bbox
        ranked.append(((east - west) * (north - south), layer))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [layer for _, layer in ranked]


def swap_group_dir(tmp: Path, final: Path, backup: Path) -> None:
    if backup.exists():
        shutil.rmtree(backup)
    if final.exists():
        final.rename(backup)
    try:
        tmp.rename(final)
    except Exception:
        if backup.exists():
            backup.rename(final)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default=",".join(GROUPS))
    ap.add_argument("--zoom-min", type=int, default=3)
    ap.add_argument("--zoom-max", type=int, default=None,
                    help="sobrescreve o teto de cada grupo (padrão: REA/REH/ARC z13, demais z11)")
    ap.add_argument("--out", default=str(app_dir() / "simnav" / "static" / "chart_tiles"))
    ap.add_argument("--work", default=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "chart_tiffs"))
    ap.add_argument("--keep-old", action="store_true", help="não apaga os PNGs antigos do grupo")
    args = ap.parse_args()
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    bad = [g for g in groups if g not in GROUPS]
    if bad:
        raise SystemExit(f"grupo desconhecido: {bad}")
    out_root, work = Path(args.out), Path(args.work)
    out_root.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    arrays, bboxes = read_app_layers()
    if "arc" in groups:
        arrays["arc"], arcbb = read_arc_layers()
        bboxes.update(arcbb)
    old = out_root / "manifest.json"
    manifests: dict[str, dict] = {}
    if old.exists():
        manifests = json.loads(old.read_text(encoding="utf-8")).get("groups", {})
    for group in groups:
        zmax = args.zoom_max if args.zoom_max is not None else GROUP_ZOOM_MAX[group]
        layers = arrays[group]
        known = [layer for layer in layers if layer in bboxes]
        if len(known) != len(layers):
            raise RuntimeError(f"{group}: {len(layers) - len(known)} folhas sem bbox")
        final = out_root / group
        tmp = out_root / f".{group}.tmp"
        backup = out_root / f".{group}.old"
        if tmp.exists():
            shutil.rmtree(tmp)
        if args.keep_old and final.exists():
            shutil.copytree(final, tmp)
        else:
            tmp.mkdir(parents=True)
        known = sheet_order(known, work)
        tiles: dict[str, int] = {}
        t0 = time.time()
        total = 0
        for i, layer in enumerate(known, 1):
            # ARC passou a usar a mesma borda transparente das demais cartas:
            # replicar a borda criava retângulos opacos fora da folha oficial.
            n, size = make_sheet(layer, work, tmp, tiles, args.zoom_min, zmax,
                                 edge_fill=False)
            total += n
            print(f"[{group}] {i}/{len(known)} {layer}: {n} tiles, {size / 1048576:.1f} MB", flush=True)
        swap_group_dir(tmp, final, backup)
        manifests[group] = {
            "tileSize": 256, "zoomMin": args.zoom_min, "zoomMax": zmax,
            "tiles": tiles, "sheets": known,
        }
        print(f"[{group}] TOTAL {total} tiles em {time.time() - t0:.1f}s", flush=True)
        write_manifest(out_root, manifests)
    return 0


if __name__ == "__main__":
    sys.exit(main())
