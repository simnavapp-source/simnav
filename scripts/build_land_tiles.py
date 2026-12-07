#!/usr/bin/env python3
"""Gera a máscara z8 de tiles que tocam terra.

A máscara evita baixar tiles de oceano no instalador da base local. Ela é
derivada do Natural Earth 10m (domínio público) rasterizado em 16384×8192 e
empacotada em ``simnav/terrain/land_z8_tiles.json.gz``.

Uso (somente quando for necessário atualizar a máscara):
    python scripts/build_land_tiles.py
"""

import argparse
import gzip
import json
import math
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "simnav" / "terrain" / "land_z8_tiles.json.gz"
DEFAULT_SOURCE = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    "master/geojson/ne_10m_land.geojson"
)


def polygons(geometry):
    kind = geometry.get("type")
    coords = geometry.get("coordinates") or []
    if kind == "Polygon":
        return [coords]
    if kind == "MultiPolygon":
        return coords
    return []


def build_mask(source, out, width, height, zoom=8):
    with urllib.request.urlopen(source, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))

    image = Image.new("1", (width, height), 0)
    draw = ImageDraw.Draw(image)
    count = 0
    for feature in data.get("features", []):
        for poly in polygons(feature.get("geometry") or {}):
            if not poly or len(poly[0]) < 3:
                continue
            points = [
                ((float(lon) + 180.0) / 360.0 * width,
                 (90.0 - float(lat)) / 180.0 * height)
                for lon, lat in poly[0]
            ]
            draw.polygon(points, fill=1)
            count += 1

    n = 1 << int(zoom)
    tiles = []
    for y in range(n):
        lat_max = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
        lat_min = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 1) / n))))
        py1 = max(0, min(height - 1, int((90.0 - lat_max) / 180.0 * height) - 1))
        py2 = max(0, min(height, int((90.0 - lat_min) / 180.0 * height) + 1))
        for x in range(n):
            lon_min = x / n * 360.0 - 180.0
            lon_max = (x + 1) / n * 360.0 - 180.0
            px1 = max(0, min(width - 1, int((lon_min + 180.0) / 360.0 * width) - 1))
            px2 = max(0, min(width, int((lon_max + 180.0) / 360.0 * width) + 1))
            if image.crop((px1, py1, px2, py2)).getbbox() is not None:
                tiles.append([x, y])

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"zoom": int(zoom), "source": source, "tiles": tiles}
    with gzip.open(out, "wt", encoding="utf-8") as handle:
        json.dump(payload, handle, separators=(",", ":"))
    return count, len(tiles)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=DEFAULT_SOURCE)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--width", type=int, default=16384)
    parser.add_argument("--height", type=int, default=8192)
    parser.add_argument("--zoom", type=int, default=8)
    args = parser.parse_args(argv)
    polygons_count, tiles = build_mask(
        args.source, args.out, args.width, args.height, args.zoom)
    print("polígonos: %d" % polygons_count, file=sys.stderr)
    print("tiles de terra: %d" % tiles, file=sys.stderr)
    print("gravado: %s" % args.out, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
