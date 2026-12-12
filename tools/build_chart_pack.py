#!/usr/bin/env python3
"""Monta o pacote de cartas que acompanha o instalador.

O ``simnav/static/chart_tiles`` de desenvolvimento guarda PNGs em resolução
nativa (vários GB). O instalador leva essa mesma pirâmide, com os mesmos tetos
de zoom do desenvolvimento:

- converte os tiles para WebP qualidade 95 (visualmente igual ao PNG);
- remove tiles 100% transparentes (o app já usa um PNG vazio para eles);
- reescreve ``manifest.js``/``manifest.json`` só com os tiles existentes;
- empacota tudo em ``tiles.pack`` + ``tiles.index.json`` para o instalador
  copiar poucos arquivos em vez de centenas de milhares.

O resultado fica em ``build/chart-pack`` e é copiado para o bundle estático
pelo ``build/build_app.py``. A conversão é incremental: tiles já convertidos e
mais novos que o PNG de origem são reaproveitados.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simnav" / "static" / "chart_tiles"
OUT = ROOT / "build" / "chart-pack"

# Mesmos tetos do pacote de desenvolvimento: abaixo disso o Leaflet estica o
# tile e a carta fica borrada/distorcida ao aproximar.
DEFAULT_CAPS = {
    "wac": 11,
    "enrcl": 11,
    "enrch": 11,
    "rea": 13,
    "reh": 13,
    "arc": 13,
}
DEFAULT_QUALITY = 95


def parse_caps(text: str) -> dict[str, int]:
    caps = dict(DEFAULT_CAPS)
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        name, _, value = part.partition("=")
        name = name.strip().lower()
        if name not in caps:
            raise SystemExit(f"grupo desconhecido em --caps: {name}")
        caps[name] = int(value)
    return caps


def _convert_one(job: tuple[str, str, str, int]) -> tuple[str, str, int]:
    """Converte um tile. Retorna (chave, status, bytes).

    status: ``ok`` (arquivo gravado/reaproveitado), ``blank`` (100% transparente)
    ou ``error``.
    """
    key, src_name, dst_name, quality = job
    src = Path(src_name)
    dst = Path(dst_name)
    try:
        if dst.is_file() and dst.stat().st_size > 0 and dst.stat().st_mtime >= src.stat().st_mtime:
            return key, "ok", dst.stat().st_size
        from PIL import Image

        with Image.open(src) as raw:
            im = raw.convert("RGBA")
        alpha = im.getchannel("A")
        low, high = alpha.getextrema()
        if high == 0:
            if dst.exists():
                dst.unlink()
            return key, "blank", 0
        # Tiles opacos não precisam carregar o canal alfa no WebP.
        if low == 255:
            im = im.convert("RGB")
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        kwargs = {"quality": quality, "method": 4}
        if im.mode == "RGBA":
            kwargs["alpha_quality"] = 100
        im.save(tmp, "WEBP", **kwargs)
        os.replace(tmp, dst)
        return key, "ok", dst.stat().st_size
    except Exception as exc:  # noqa: BLE001 - tile corrompido não derruba o pacote
        return key, f"error:{exc}", 0


def _jobs_for(group: str, manifest: dict, source: Path, out: Path, quality: int) -> list:
    group_info = manifest["groups"].get(group) or {}
    tiles: dict[str, int] = group_info.get("tiles") or {}
    cap = int(group_info.get("zoomMax") or 0)
    jobs = []
    for key in tiles:
        try:
            zoom = int(str(key).split("/", 1)[0])
        except ValueError:
            continue
        if zoom > cap:
            continue
        src = source / group / f"{key}.png"
        if not src.is_file():
            continue
        dst = out / group / f"{key}.webp"
        jobs.append((key, str(src), str(dst), quality))
    return jobs


def _tile_sort_key(key: str) -> tuple:
    try:
        z, x, y = (int(part) for part in str(key).split("/"))
        return (z, x, y)
    except ValueError:
        return (999, str(key))


def _pack_token(index_bytes: bytes) -> str:
    # Token estável: muda quando qualquer tile muda de posição/tamanho. O app
    # usa esse valor no ?v= dos tiles para invalidar o cache do WebView2.
    return "webp-" + hashlib.sha1(index_bytes).hexdigest()[:12]


def _write_pack(out: Path, groups: dict) -> tuple[str, int]:
    """Concatena os WebP em um único arquivo com índice de offsets."""
    pack_path = out / "tiles.pack"
    tmp = out / "tiles.pack.tmp"
    index: dict[str, list[int]] = {}
    offset = 0
    with open(tmp, "wb") as dst:
        for group in sorted(groups):
            tiles = groups[group].get("tiles") or {}
            for key in sorted(tiles, key=_tile_sort_key):
                src = out / group / f"{key}.webp"
                if not src.is_file():
                    continue
                size = src.stat().st_size
                with open(src, "rb") as handle:
                    shutil.copyfileobj(handle, dst, length=1024 * 1024)
                index[f"{group}/{key}"] = [offset, size]
                offset += size
    os.replace(tmp, pack_path)
    index_bytes = json.dumps(
        {"format": "webp", "tiles": index}, separators=(",", ":")
    ).encode("utf-8")
    (out / "tiles.index.json").write_bytes(index_bytes)
    return _pack_token(index_bytes), offset


def _write_manifest(
    out: Path,
    groups: dict,
    caps: dict[str, int],
    quality: int,
    version: str = "",
) -> None:
    payload = {
        "tileSize": 256,
        # O app escolhe a extensão pelo manifesto: desenvolvimento continua em
        # PNG, instalação usa WebP.
        "format": "webp",
        "version": version,
        "groups": groups,
    }
    (out / "manifest.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out / "manifest.js").write_text(
        "window.SIMNAV_CHART_TILES = "
        + json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )
    (out / "pack-meta.json").write_text(
        json.dumps(
            {"quality": quality, "caps": caps, "format": "webp", "version": version},
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def _meta_matches(out: Path, caps: dict[str, int], quality: int) -> bool:
    try:
        meta = json.loads((out / "pack-meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return meta.get("quality") == quality and meta.get("caps") == caps


def build(source: Path, out: Path, caps: dict[str, int], quality: int,
          jobs_count: int, force: bool) -> int:
    manifest_path = source / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"manifesto de origem não encontrado: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if force or not _meta_matches(out, caps, quality):
        if out.exists():
            shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    groups_out: dict[str, dict] = {}
    total = 0
    total_bytes = 0
    blanks = 0
    errors: list[str] = []
    skipped: list[str] = []

    for name, info in manifest.get("groups", {}).items():
        cap = min(int(caps.get(name, info.get("zoomMax") or 0)), int(info.get("zoomMax") or 0))
        if cap <= 0:
            continue
        scoped = {"groups": {name: dict(info, zoomMax=cap)}}
        jobs = _jobs_for(name, scoped, source, out, quality)
        if not jobs:
            skipped.append(f"{name}: nenhum tile até z{cap}")
            continue
        print(f"[cartas] {name}: {len(jobs)} tiles até z{cap}...", flush=True)
        kept: dict[str, int] = {}
        group_bytes = 0
        blank_count = 0
        error_count = 0
        with ProcessPoolExecutor(max_workers=jobs_count) as pool:
            for key, status, size in pool.map(_convert_one, jobs, chunksize=32):
                total += 1
                if status == "ok":
                    kept[key] = 1
                    group_bytes += size
                    total_bytes += size
                elif status == "blank":
                    blank_count += 1
                    blanks += 1
                else:
                    error_count += 1
                    if len(errors) < 20:
                        errors.append(f"{name}/{key}: {status}")
        entry = dict(info)
        entry["zoomMax"] = cap
        entry["tiles"] = kept
        groups_out[name] = entry
        print(
            f"[cartas] {name}: {len(kept)} tiles, {group_bytes / 1048576:.1f} MB"
            f" (+{blank_count} transparentes, {error_count} erros)",
            flush=True,
        )

    # Fora do diretório de grupos, mantém o PNG vazio usado pelo app.
    blank_src = source / "blank.png"
    if blank_src.is_file():
        shutil.copy2(blank_src, out / "blank.png")

    version, pack_bytes = _write_pack(out, groups_out)
    _write_manifest(out, groups_out, caps, quality, version)
    print(
        f"[cartas] arquivo único: {pack_bytes / 1048576:.1f} MB "
        f"(tiles.pack + index, token {version})",
        flush=True,
    )
    print(f"[cartas] pacote: {total} tiles processados, {total_bytes / 1048576:.1f} MB", flush=True)
    print(f"[cartas] saída: {out}", flush=True)
    if skipped:
        print("[cartas] ignorados:", "; ".join(skipped), flush=True)
    if errors:
        print("[cartas] erros:", "; ".join(errors), flush=True)
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera o pacote WebP de cartas")
    parser.add_argument("--source", default=str(SOURCE))
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--caps", default="", help="ex.: wac=10,rea=12")
    parser.add_argument("--quality", type=int, default=DEFAULT_QUALITY)
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    parser.add_argument("--force", action="store_true", help="refaz todos os tiles")
    args = parser.parse_args(list(argv) if argv is not None else None)
    return build(
        Path(args.source),
        Path(args.out),
        parse_caps(args.caps),
        int(args.quality),
        int(args.jobs),
        bool(args.force),
    )


if __name__ == "__main__":
    raise SystemExit(main())
