"""Testes do arquivo único de tiles usado na instalação."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.chart_tiles_pack import TilePack, build_tile_router


def make_pack(tmp_path: Path) -> Path:
    root = tmp_path / "chart_tiles"
    root.mkdir()
    (root / "tiles.pack").write_bytes(b"abcde")
    (root / "tiles.index.json").write_text(
        json.dumps(
            {
                "tiles": {
                    "wac/10/1/2": [0, 3],
                    "arc/2/0/1": [3, 2],
                    # x/y reais de São Paulo em z10 têm 3 dígitos.
                    "wac/10/379/581": [0, 3],
                }
            }
        ),
        encoding="utf-8",
    )
    return root


def test_reads_exact_offsets(tmp_path):
    tiles = TilePack(make_pack(tmp_path))

    assert tiles.available
    assert tiles.read("wac/10/1/2") == b"abc"
    assert tiles.read("arc/2/0/1") == b"de"
    assert tiles.read("wac/10/9/9") is None


def test_unavailable_without_pack_files(tmp_path):
    root = tmp_path / "chart_tiles"
    root.mkdir()

    assert not TilePack(root).available


def test_router_serves_immutable_webp(tmp_path):
    app = FastAPI()
    app.include_router(build_tile_router(TilePack(make_pack(tmp_path))))
    client = TestClient(app)

    response = client.get("/chart_tiles/wac/10/1/2.webp")
    assert response.status_code == 200
    assert response.content == b"abc"
    assert response.headers["content-type"].startswith("image/webp")
    assert "immutable" in response.headers["cache-control"]

    # Coordenadas x/y reais têm 3+ dígitos; não podem cair na validação.
    response = client.get("/chart_tiles/wac/10/379/581.webp")
    assert response.status_code == 200
    assert response.content == b"abc"

    missing = client.get("/chart_tiles/wac/10/1/3.webp")
    assert missing.status_code == 404
