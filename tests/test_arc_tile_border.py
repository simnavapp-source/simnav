"""Regressão da carta ARC: tiles fora da folha não podem virar retângulos opacos."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "simnav" / "static"
ARC = STATIC / "chart_tiles" / "arc"


def _tile_stats(key: str) -> tuple[float, float]:
    with Image.open(ARC / Path(*key.split("/")).with_suffix(".png")) as im:
        rgba = np.asarray(im.convert("RGBA"))
    opaque = rgba[..., 3] > 8
    rgb = rgba[..., :3].astype(np.int16)
    black = opaque & (rgb.max(axis=2) < 24)
    return float(opaque.mean()), float(black.mean())


def test_arc_fora_da_folha_e_transparente():
    # 10/344/523 toca só a borda leste de ARC_MANAUS. Com BORDER_REPLICATE o
    # tile inteiro ficava preto/opaco (0,585 de preto); com borda constante a
    # parte sem folha é transparente e o OSM de base aparece.
    opaque, black = _tile_stats("10/344/523")
    assert opaque < 0.25, opaque
    assert black < 0.05, black


def test_arc_dentro_da_folha_continua_opaca():
    opaque, _ = _tile_stats("13/3038/4644")
    assert opaque > 0.9, opaque


def test_gerador_nao_replica_borda_da_arc():
    src = (ROOT / "tools" / "build_chart_tiles.py").read_text(encoding="utf-8")
    assert 'edge_fill=(group == "arc")' not in src
    assert "edge_fill=False" in src
    readme = (ROOT / "tools" / "README_chart_tiles.md").read_text(encoding="utf-8")
    assert "Todas as cartas locais (WAC, ENRC, REA/REH e ARC) usam `BORDER_CONSTANT`" in readme


def test_cache_bust_da_arc_e_fila_mais_larga():
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'const AISWEB_ARC_TILE_VERSION = "20261127arc1";' in app
    assert 'group === "arc" ? AISWEB_ARC_TILE_VERSION : AISWEB_TILE_VERSION' in app
    assert "layer._simnavTileLimit = 16" in app
    assert "const LIMIT = layer._simnavTileLimit || 4;" in app
    assert "cartas7&amp;arc1" in html
