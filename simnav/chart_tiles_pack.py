"""Entrega dos tiles de carta a partir de um arquivo único.

O instalador não pode levar centenas de milhares de arquivinhos WebP: copiar
tudo isso na atualização é lento no Windows (e o antivírus abre cada arquivo).
``tools/build_chart_pack.py`` concatena os tiles em ``tiles.pack`` e grava um
índice ``tiles.index.json`` com o offset/tamanho de cada um. Este módulo lê o
trecho exato do tile e responde no mesmo caminho ``/chart_tiles/...`` usado
pelo Leaflet.

Fora da instalação (desenvolvimento) os arquivos não existem e o app continua
servindo PNGs pelo ``StaticFiles`` normal.
"""

from __future__ import annotations

import asyncio
import json
import mmap
import re
import threading
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

_GROUP_RE = re.compile(r"^[a-z0-9_]+$")
# z é pequeno, mas x/y chegam facilmente a 4–5 dígitos (z13, y=4644).
_COORD_RE = re.compile(r"^\d{1,7}$")


class TilePack:
    """Índice em memória + leitura posicional do arquivo concatenado."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.pack_path = self.root / "tiles.pack"
        self.index_path = self.root / "tiles.index.json"
        self._index: Optional[dict] = None
        self._map: Optional[mmap.mmap] = None
        self._handle = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return self.pack_path.is_file() and self.index_path.is_file()

    def load(self) -> dict:
        with self._lock:
            if self._index is None:
                raw = json.loads(self.index_path.read_text(encoding="utf-8"))
                self._index = raw.get("tiles", raw)
            return self._index

    def _mapped(self) -> Optional[mmap.mmap]:
        # O pack tem 1,5 GB e nunca é lido por inteiro: só os trechos pedidos.
        # O mmap evita abrir/fechar o arquivo a cada tile (no Windows isso
        # também poupa o antivírus de reescanear o arquivo) e mantém a leitura
        # em memória virtual, sem carregar o pacote todo na RAM.
        with self._lock:
            if self._map is None:
                try:
                    self._handle = open(self.pack_path, "rb")
                    self._map = mmap.mmap(
                        self._handle.fileno(), 0, access=mmap.ACCESS_READ
                    )
                except (OSError, ValueError):
                    if self._handle is not None:
                        try:
                            self._handle.close()
                        except OSError:
                            pass
                    self._handle = None
                    self._map = None
            return self._map

    def read(self, key: str) -> Optional[bytes]:
        entry = self.load().get(key)
        if not entry:
            return None
        offset, length = int(entry[0]), int(entry[1])
        if length <= 0:
            return b""
        mapped = self._mapped()
        if mapped is not None:
            return mapped[offset:offset + length]
        with open(self.pack_path, "rb") as handle:
            handle.seek(offset)
            return handle.read(length)

    def close(self) -> None:
        with self._lock:
            if self._map is not None:
                try:
                    self._map.close()
                except (OSError, BufferError):
                    pass
                self._map = None
            if self._handle is not None:
                try:
                    self._handle.close()
                except OSError:
                    pass
                self._handle = None


def build_tile_router(pack: TilePack) -> APIRouter:
    router = APIRouter()

    @router.api_route(
        "/chart_tiles/{group}/{z}/{x}/{y}.{ext}", methods=["GET", "HEAD"]
    )
    async def packed_tile(group: str, z: str, x: str, y: str, ext: str):
        ext = ext.lower()
        if (
            ext not in ("webp", "png")
            or not _GROUP_RE.match(group)
            or not all(_COORD_RE.match(part) for part in (z, x, y))
        ):
            raise HTTPException(
                status_code=404,
                detail=f"Tile inválido: {group}/{z}/{x}/{y}.{ext}",
            )
        key = f"{group}/{z}/{x}/{y}"
        data = await asyncio.to_thread(pack.read, key)
        if data is None:
            raise HTTPException(
                status_code=404,
                detail=f"Tile não encontrado: {key} (índice com {len(pack.load())} entradas)",
            )
        # A URL carrega o token do manifesto (?v=...): quando o pacote muda, a
        # URL muda e o cache imutável continua correto.
        return Response(
            content=data,
            media_type="image/webp" if ext == "webp" else "image/png",
            headers={
                "Cache-Control": "public, max-age=31536000, immutable",
                "X-Content-Type-Options": "nosniff",
            },
        )

    return router
