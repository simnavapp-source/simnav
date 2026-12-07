#!/usr/bin/env python3
"""Instala a base local de relevo usada pelo SimNav.

A base principal são os tiles Terrarium em z8 (cerca de 600 m por pixel). Eles
são os mesmos PNGs usados online, mas ficam no disco e deixam o perfil de
relevo determinístico. O script baixa somente tiles que tocam terra; o oceano
é tratado como elevação 0 na hora da análise.

Opcionalmente, ``--polar`` baixa os oito tiles GLOBE de 30" que cobrem as
latitudes acima de 50°, usados como fallback onde o Terrarium (Web Mercator)
não chega.

Exemplos:
    python scripts/install_terrain_base.py --zoom 8
    python scripts/install_terrain_base.py --region brazil
    python scripts/install_terrain_base.py --zoom 9 --bbox=-74,-34,-34,6
    python scripts/install_terrain_base.py --polar
"""

import argparse
import json
import os
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simnav.terrain.base import (  # noqa: E402
    GLOBE_COLS,
    GLOBE_TILES,
    GLOBE_URL,
    POLAR_LETTERS,
    TILE_URL,
    iter_land_tiles,
    png_dimensions,
    scan_zoom_stats,
)
from simnav.terrain.service import TERRAIN_ATTRIBUTION  # noqa: E402

REGIONS = {
    "world": None,
    "brazil": (-74.0, -34.0, -34.0, 6.0),
}
AVG_TILE_BYTES = 76 * 1024


def _headers():
    return {"User-Agent": "SimNav/1.0 (terrain base installer)"}


def _fetch(url, timeout, retries):
    last_error = None
    for attempt in range(max(1, int(retries))):
        try:
            response = httpx.get(
                url,
                timeout=timeout,
                headers=_headers(),
                follow_redirects=True,
            )
            response.raise_for_status()
            return response.content
        except (httpx.HTTPError, OSError) as exc:
            last_error = exc
            time.sleep(0.5 * (2 ** attempt))
    raise last_error


def _valid_png(path):
    try:
        with open(path, "rb") as handle:
            head = handle.read(64)
        return png_dimensions(head) == (256, 256)
    except (OSError, ValueError):
        return False


def install_tile(base_dir, zoom, x, y, timeout=30.0, retries=3, force=False):
    """Baixa um tile PNG de forma atômica; devolve ``ok`` ou ``skip``."""
    dest = Path(base_dir) / str(int(zoom)) / str(int(x)) / ("%d.png" % int(y))
    if dest.is_file() and not force and _valid_png(dest):
        return "skip"
    url = TILE_URL.format(z=int(zoom), x=int(x), y=int(y))
    data = _fetch(url, timeout, retries)
    if png_dimensions(data) != (256, 256):
        raise ValueError("tile com dimensão inesperada: %s" % url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, dest)
    return "ok"


def _write_manifest(base_dir, updates):
    base_dir = Path(base_dir)
    path = base_dir / "manifest.json"
    manifest = {}
    try:
        if path.is_file():
            manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    updates = dict(updates)
    zooms = updates.pop("zooms", None)
    manifest.update(updates)
    if isinstance(zooms, dict):
        merged = dict(manifest.get("zooms") or {})
        merged.update({str(key): value for key, value in zooms.items()})
        manifest["zooms"] = merged
    manifest["schema"] = 1
    manifest["attribution"] = TERRAIN_ATTRIBUTION
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def install_tiles(base_dir, zoom=8, bbox=None, limit=None, concurrency=6,
                  timeout=30.0, retries=3, force=False, dry_run=False, log=print):
    """Baixa os tiles de terra. Retorna um resumo com contagens."""
    base_dir = Path(base_dir)
    tiles = list(iter_land_tiles(zoom, bbox))
    if limit:
        tiles = tiles[:max(0, int(limit))]
    total = len(tiles)
    estimate_gb = total * AVG_TILE_BYTES / (1024 ** 3)
    log("Zoom %s: %d tiles de terra%s." % (
        zoom, total, "" if bbox is None else " na área %s" % (bbox,)
    ))
    log("Destino: %s" % base_dir)
    log("Tamanho estimado: %.2f GB (média de %d KB por tile)." % (
        estimate_gb, AVG_TILE_BYTES // 1024
    ))
    if dry_run:
        if tiles:
            log("Primeiros: %s ... últimos: %s" % (tiles[:3], tiles[-3:]))
        return {"zoom": int(zoom), "tiles": total, "downloaded": 0, "skipped": 0,
                "failed": 0, "dry_run": True}
    if not tiles:
        return {"zoom": int(zoom), "tiles": 0, "downloaded": 0, "skipped": 0,
                "failed": 0}

    counter = {"ok": 0, "skip": 0, "fail": 0}
    failures = []
    lock = threading.Lock()
    step = max(1, total // 20)

    def work(item):
        x, y = item
        return x, y, install_tile(base_dir, zoom, x, y, timeout, retries, force)

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=max(1, int(concurrency))) as pool:
        futures = {pool.submit(work, item): item for item in tiles}
        for done, future in enumerate(as_completed(futures), 1):
            try:
                _x, _y, status = future.result()
                with lock:
                    counter["ok" if status == "ok" else "skip"] += 1
            except Exception as exc:  # noqa: BLE001 - relatório do instalador
                with lock:
                    counter["fail"] += 1
                    if len(failures) < 50:
                        failures.append(str(exc))
            if done % step == 0 or done == total:
                elapsed = max(0.001, time.monotonic() - started)
                rate = done / elapsed
                log("  %d/%d  ok=%d  pulados=%d  falhas=%d  (%.1f tiles/s)" % (
                    done, total, counter["ok"], counter["skip"], counter["fail"], rate
                ))

    stats = scan_zoom_stats(base_dir, zoom)
    _write_manifest(base_dir, {
        "source": TILE_URL,
        "zooms": {str(int(zoom)): stats},
        "last_bbox": list(bbox) if bbox is not None else None,
    })
    if failures:
        log("Falhas (%d):" % counter["fail"])
        for message in failures[:10]:
            log("  " + message)
    log("Concluído: %d baixados, %d já existiam, %d falharam." % (
        counter["ok"], counter["skip"], counter["fail"]
    ))
    return {"zoom": int(zoom), "tiles": total, "downloaded": counter["ok"],
            "skipped": counter["skip"], "failed": counter["fail"]}


def _decompress_gzip_stream(response, dest):
    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
    tmp = dest.with_suffix(".tmp")
    written = 0
    with open(tmp, "wb") as handle:
        for chunk in response.iter_bytes(1024 * 1024):
            data = decompressor.decompress(chunk)
            if data:
                handle.write(data)
                written += len(data)
        tail = decompressor.flush()
        if tail:
            handle.write(tail)
            written += len(tail)
    return tmp, written


def install_globe_polar(base_dir, letters=POLAR_LETTERS, timeout=120.0,
                        retries=3, force=False, log=print):
    """Baixa e descompacta os tiles GLOBE polares para ``<base>/globe``."""
    base_dir = Path(base_dir)
    target = base_dir / "globe"
    target.mkdir(parents=True, exist_ok=True)
    downloaded = skipped = failed = 0
    done_letters = []
    for letter in letters:
        letter = str(letter).lower()
        if letter not in GLOBE_TILES:
            log("Letra GLOBE desconhecida: %s" % letter)
            failed += 1
            continue
        rows = GLOBE_TILES[letter][4]
        expected = int(rows * GLOBE_COLS * 2)
        dest = target / ("%s10g.i2" % letter)
        if dest.is_file() and not force and dest.stat().st_size == expected:
            skipped += 1
            done_letters.append(letter)
            continue
        url = GLOBE_URL.format(letter=letter)
        log("GLOBE %s: baixando %s" % (letter, url))
        last_error = None
        for attempt in range(max(1, int(retries))):
            tmp = None
            try:
                with httpx.stream("GET", url, timeout=timeout, headers=_headers(),
                                  follow_redirects=True) as response:
                    response.raise_for_status()
                    tmp, written = _decompress_gzip_stream(response, dest)
                if written != expected:
                    raise ValueError("tamanho GLOBE inesperado: %d != %d" % (written, expected))
                os.replace(tmp, dest)
                downloaded += 1
                done_letters.append(letter)
                last_error = None
                break
            except (httpx.HTTPError, OSError, ValueError) as exc:
                last_error = exc
                if tmp is not None:
                    try:
                        tmp.unlink()
                    except OSError:
                        pass
                time.sleep(0.5 * (2 ** attempt))
        if last_error is not None:
            failed += 1
            log("  falhou: %s" % last_error)
    _write_manifest(base_dir, {"globe": sorted(set(done_letters))})
    log("GLOBE polar: %d baixados, %d já existiam, %d falharam." % (
        downloaded, skipped, failed
    ))
    return {"downloaded": downloaded, "skipped": skipped, "failed": failed}


def parse_bbox(text):
    if not text:
        return None
    parts = [part.strip() for part in str(text).split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("use minLon,minLat,maxLon,maxLat")
    try:
        values = tuple(float(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("bbox com número inválido") from exc
    if values[0] >= values[2] or values[1] >= values[3]:
        raise argparse.ArgumentTypeError("bbox precisa de mínimo < máximo")
    return values


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", default=str(ROOT / "cache" / "terrain-base"),
                        help="diretório da base local (padrão: cache/terrain-base)")
    parser.add_argument("--zoom", type=int, default=8, choices=(8, 9),
                        help="zoom da base Terrarium (8 = ~600 m, 9 = ~300 m)")
    parser.add_argument("--region", choices=sorted(REGIONS), default="world",
                        help="área a baixar; 'brazil' reduz bastante o volume")
    parser.add_argument("--bbox", type=parse_bbox, default=None,
                        help="área manual minLon,minLat,maxLon,maxLat")
    parser.add_argument("--limit", type=int, default=None,
                        help="limita a quantidade de tiles (teste)")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--force", action="store_true", help="baixa de novo tiles existentes")
    parser.add_argument("--dry-run", action="store_true", help="só lista o plano")
    parser.add_argument("--polar", action="store_true", help="inclui os 8 tiles GLOBE polares")
    parser.add_argument("--polar-only", action="store_true", help="baixa só os tiles GLOBE polares")
    parser.add_argument("--yes", action="store_true", help="não pede confirmação")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    bbox = REGIONS[args.region] if args.region != "world" else None
    if args.bbox is not None:
        bbox = args.bbox
    if args.polar_only:
        result = install_globe_polar(args.dir, timeout=max(120.0, args.timeout),
                                     retries=args.retries, force=args.force)
        return 0 if result["failed"] == 0 else 1
    if not args.dry_run and not args.yes:
        zoom = args.zoom
        count = sum(1 for _ in iter_land_tiles(zoom, bbox))
        if args.limit:
            count = min(count, args.limit)
        estimate = count * AVG_TILE_BYTES / (1024 ** 3)
        if args.polar:
            estimate += 0.83
        answer = input("Baixar %d tiles (~%.2f GB em disco)? [s/N] " % (count, estimate))
        if answer.strip().lower() not in ("s", "sim", "y", "yes"):
            print("Cancelado.")
            return 130
    result = install_tiles(
        args.dir,
        zoom=args.zoom,
        bbox=bbox,
        limit=args.limit,
        concurrency=args.concurrency,
        timeout=args.timeout,
        retries=args.retries,
        force=args.force,
        dry_run=args.dry_run,
    )
    if args.polar and not args.dry_run:
        polar = install_globe_polar(args.dir, timeout=max(120.0, args.timeout),
                                    retries=args.retries, force=args.force)
        result["polar"] = polar
    return 0 if result.get("failed", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
