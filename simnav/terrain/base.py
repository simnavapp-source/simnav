"""Base local de relevo Terrarium e fallback polar GLOBE.

Este módulo concentra o que não depende de rede: decodificação dos tiles,
máscara de terra, leitura da base local (z8/z9), leitura dos tiles GLOBE para
as latitudes polares e o status exibido nas configurações.

A base local usa os mesmos PNGs Terrarium do serviço online. O GLOBE entra
somente onde o Terrarium não chega (|latitude| > 84°), com resolução de 30".
Nada aqui altera rota, posição ou limites oficiais: é apenas uma estimativa.
"""

import gzip
import json
import math
import mmap
import os
import struct
import threading
import time
import zlib
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path

TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
GLOBE_URL = "https://www.ngdc.noaa.gov/mgg/topo/DATATILES/elev/{letter}10g.gz"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
GLOBE_COLS = 10800
GLOBE_SAMPLES_PER_DEG = 120.0
GLOBE_NODATA = -500

GLOBE_ATTRIBUTION = (
    "GLOBE v1.0 (NOAA/NCEI, 1999) — fallback polar de 30″; "
    "citação: GLOBE Task Team e outros, 1999, The Global Land One-kilometer Base Elevation "
    "(GLOBE) Digital Elevation Model, Version 1.0."
)

# letra: (lat_min, lat_max, lon_min, lon_max, linhas)
GLOBE_TILES = {
    "a": (50.0, 90.0, -180.0, -90.0, 4800),
    "b": (50.0, 90.0, -90.0, 0.0, 4800),
    "c": (50.0, 90.0, 0.0, 90.0, 4800),
    "d": (50.0, 90.0, 90.0, 180.0, 4800),
    "e": (0.0, 50.0, -180.0, -90.0, 6000),
    "f": (0.0, 50.0, -90.0, 0.0, 6000),
    "g": (0.0, 50.0, 0.0, 90.0, 6000),
    "h": (0.0, 50.0, 90.0, 180.0, 6000),
    "i": (-50.0, 0.0, -180.0, -90.0, 6000),
    "j": (-50.0, 0.0, -90.0, 0.0, 6000),
    "k": (-50.0, 0.0, 0.0, 90.0, 6000),
    "l": (-50.0, 0.0, 90.0, 180.0, 6000),
    "m": (-90.0, -50.0, -180.0, -90.0, 4800),
    "n": (-90.0, -50.0, -90.0, 0.0, 4800),
    "o": (-90.0, -50.0, 0.0, 90.0, 4800),
    "p": (-90.0, -50.0, 90.0, 180.0, 4800),
}

POLAR_LETTERS = ("a", "b", "c", "d", "m", "n", "o", "p")
LAND_TILES_PATH = Path(__file__).with_name("land_z8_tiles.json.gz")


def png_dimensions(data):
    """Lê largura/altura de um PNG sem descomprimir os pixels."""
    if not data or data[:8] != PNG_SIGNATURE:
        raise ValueError("PNG inválido")
    pos = 8
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        if kind == b"IHDR":
            if length < 8 or pos + 16 > len(data):
                raise ValueError("IHDR inválido")
            return struct.unpack(">II", data[pos + 8:pos + 16])
        if kind == b"IEND":
            break
        pos += 12 + length
    raise ValueError("IHDR ausente")


def decode_terrarium_png(data):
    """Decodifica um PNG Terrarium 8-bit RGB/RGBA em metros (não entrelaçado)."""
    if not data or data[:8] != PNG_SIGNATURE:
        raise ValueError("PNG inválido")
    pos = 8
    idat = bytearray()
    width = height = bit_depth = color_type = interlace = None
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        if pos + 12 + length > len(data):
            raise ValueError("PNG truncado")
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            if len(payload) < 13:
                raise ValueError("IHDR inválido")
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", payload[:13]
            )
        elif kind == b"IDAT":
            idat.extend(payload)
        elif kind == b"IEND":
            break
    if not width or not height or bit_depth != 8 or color_type not in (2, 6) or interlace:
        raise ValueError("formato de tile não suportado")
    if not idat:
        raise ValueError("PNG sem dados")

    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    raw = zlib.decompress(bytes(idat))
    if len(raw) < height * (stride + 1):
        raise ValueError("dados de imagem incompletos")
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        filt = raw[pos]
        pos += 1
        row = bytearray(raw[pos:pos + stride])
        pos += stride
        if filt == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                row[i] = (row[i] + pred) & 0xFF
        elif filt != 0:
            raise ValueError("filtro PNG desconhecido: %s" % filt)
        rows.append(row)
        prev = row

    elevations = []
    for row in rows:
        for x in range(width):
            o = x * bpp
            elevations.append(row[o] * 256.0 + row[o + 1] + row[o + 2] / 256.0 - 32768.0)
    return width, height, elevations


class LandMask:
    """Máscara z8 de tiles que tocam terra, empacotada com o SimNav."""

    def __init__(self, path=None):
        self.path = Path(path) if path else LAND_TILES_PATH
        self._tiles = None
        self._lock = threading.Lock()

    @property
    def tiles(self):
        with self._lock:
            if self._tiles is None:
                try:
                    with gzip.open(self.path, "rt", encoding="utf-8") as handle:
                        payload = json.load(handle)
                    self._tiles = {
                        (int(item[0]), int(item[1]))
                        for item in payload.get("tiles") or []
                    }
                except (OSError, ValueError, TypeError, KeyError):
                    self._tiles = set()
            return self._tiles

    @property
    def available(self):
        return bool(self.tiles)

    def is_ocean(self, zoom, x, y):
        """True quando o tile não tem terra na máscara z8."""
        if not self.available or zoom < 8:
            return False
        factor = 1 << (int(zoom) - 8)
        return (int(x) // factor, int(y) // factor) not in self.tiles


class LocalTileBase:
    """Tiles Terrarium locais em ``<dir>/<zoom>/<x>/<y>.png``.

    Se o zoom pedido for maior que 8, a base tenta o tile exato e depois o
    tile z8 pai, ampliado por vizinho mais próximo. Tiles de oceano não são
    baixados pelo instalador; para eles a base devolve elevação 0.
    """

    def __init__(self, directory, land_mask=None, max_memory=64):
        self.root = Path(directory)
        self.land_mask = land_mask if land_mask is not None else LandMask()
        self.max_memory = int(max_memory)
        self._memory = OrderedDict()
        self._lock = threading.RLock()

    def _path(self, zoom, x, y):
        return self.root / str(int(zoom)) / str(int(x)) / ("%d.png" % int(y))

    @property
    def available_zooms(self):
        zooms = []
        for zoom in (9, 8, 7, 6):
            if (self.root / str(zoom)).is_dir():
                zooms.append(zoom)
        return zooms

    @property
    def has_data(self):
        return bool(self.available_zooms)

    @property
    def best_zoom(self):
        zooms = self.available_zooms
        return zooms[0] if zooms else None

    def _remember(self, key, values):
        with self._lock:
            self._memory[key] = values
            self._memory.move_to_end(key)
            while len(self._memory) > self.max_memory:
                self._memory.popitem(last=False)

    def _load_exact(self, zoom, x, y):
        key = (int(zoom), int(x), int(y))
        with self._lock:
            cached = self._memory.get(key)
            if cached is not None:
                self._memory.move_to_end(key)
                return cached
        path = self._path(*key)
        try:
            if not path.is_file():
                return None
            width, height, values = decode_terrarium_png(path.read_bytes())
        except (OSError, ValueError, zlib.error):
            return None
        if width != 256 or height != 256:
            return None
        self._remember(key, values)
        return values

    @staticmethod
    def _upscale_region(values, offset_x, offset_y, factor):
        """Amplia só o quadrante do tile pai que pertence ao tile filho."""
        factor = int(factor)
        if factor <= 1 and offset_x == 0 and offset_y == 0:
            return list(values)
        out = [0.0] * (256 * 256)
        for py in range(256):
            src_row = (offset_y + (py // factor)) * 256
            row_start = py * 256
            for px in range(256):
                out[row_start + px] = values[src_row + offset_x + (px // factor)]
        return out

    def get(self, zoom, x, y):
        zoom, x, y = int(zoom), int(x), int(y)
        values = self._load_exact(zoom, x, y)
        if values is not None:
            return values
        if zoom > 8:
            factor = 1 << (zoom - 8)
            px, py = x // factor, y // factor
            parent = self._load_exact(8, px, py)
            if parent is not None:
                size = 256 // factor
                offset_x = (x % factor) * size
                offset_y = (y % factor) * size
                values = self._upscale_region(parent, offset_x, offset_y, factor)
                self._remember((zoom, x, y), values)
                return values
        # O oceano não tem tile no instalador: ele não contribui para o relevo.
        if self.has_data and self.land_mask.is_ocean(zoom, x, y):
            values = [0.0] * (256 * 256)
            self._remember((zoom, x, y), values)
            return values
        return None

    def describe(self):
        return {
            "dir": str(self.root),
            "zooms": self.available_zooms,
            "best_zoom": self.best_zoom,
            "ready": self.has_data,
        }


class GlobeTile:
    """Um tile GLOBE int16 little-endian, lido por mmap."""

    def __init__(self, letter, path, lat_min, lat_max, lon_min, lon_max,
                 rows, cols=GLOBE_COLS):
        self.letter = str(letter)
        self.path = Path(path)
        self.lat_min = float(lat_min)
        self.lat_max = float(lat_max)
        self.lon_min = float(lon_min)
        self.lon_max = float(lon_max)
        self.rows = int(rows)
        self.cols = int(cols)
        self._file = None
        self._map = None
        self._lock = threading.Lock()

    @property
    def size_bytes(self):
        return self.rows * self.cols * 2

    def _open(self):
        if self._map is not None:
            return
        with self._lock:
            if self._map is not None:
                return
            size = self.path.stat().st_size
            if size < self.size_bytes:
                raise ValueError("tile GLOBE incompleto")
            handle = open(self.path, "rb")
            try:
                mapped = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
            except Exception:
                handle.close()
                raise
            self._file = handle
            self._map = mapped

    def row_col(self, lat, lon):
        lat = min(self.lat_max, max(self.lat_min, float(lat)))
        lon = min(self.lon_max - 1e-9, max(self.lon_min, float(lon)))
        row = int((self.lat_max - lat) * GLOBE_SAMPLES_PER_DEG)
        col = int((lon - self.lon_min) * GLOBE_SAMPLES_PER_DEG)
        if row < 0:
            row = 0
        elif row >= self.rows:
            row = self.rows - 1
        if col < 0:
            col = 0
        elif col >= self.cols:
            col = self.cols - 1
        return row, col

    def sample(self, lat, lon):
        self._open()
        row, col = self.row_col(lat, lon)
        offset = (row * self.cols + col) * 2
        (value,) = struct.unpack("<h", self._map[offset:offset + 2])
        return 0.0 if value == GLOBE_NODATA else float(value)

    def close(self):
        mapped, handle = self._map, self._file
        self._map = self._file = None
        if mapped is not None:
            try:
                mapped.close()
            except OSError:
                pass
        if handle is not None:
            try:
                handle.close()
            except OSError:
                pass


def globe_tile_letter(lat, lon):
    """Letra do tile GLOBE que cobre a coordenada (bordas sem lacuna)."""
    lat = max(-90.0, min(90.0, float(lat)))
    lon = float(lon)
    while lon < -180.0:
        lon += 360.0
    while lon >= 180.0:
        lon -= 360.0
    if lat >= 50.0:
        row = 0
    elif lat >= 0.0:
        row = 1
    elif lat >= -50.0:
        row = 2
    else:
        row = 3
    if lon < -90.0:
        col = 0
    elif lon < 0.0:
        col = 1
    elif lon < 90.0:
        col = 2
    else:
        col = 3
    return "abcdefghijklmnop"[row * 4 + col]


class GlobePolar:
    """Leitura dos tiles GLOBE, usados apenas como fallback polar."""

    def __init__(self, directory):
        self.dir = Path(directory)
        self._tiles = {}
        self._failed = set()
        self._lock = threading.Lock()

    @property
    def available_letters(self):
        if not self.dir.is_dir():
            return []
        letters = []
        for path in self.dir.glob("*.i2"):
            letter = path.stem[:1].lower()
            if letter in GLOBE_TILES:
                letters.append(letter)
        return sorted(set(letters))

    @property
    def available(self):
        return bool(self.available_letters)

    def _tile(self, letter):
        if letter in self._failed:
            return None
        with self._lock:
            tile = self._tiles.get(letter)
            if tile is not None:
                return tile
            if letter in self._failed:
                return None
            lat_min, lat_max, lon_min, lon_max, rows = GLOBE_TILES[letter]
            path = self.dir / ("%s10g.i2" % letter)
            if not path.is_file():
                # Pode ser instalado com o servidor rodando; não marca como
                # falha permanente, apenas tenta de novo na próxima consulta.
                return None
            try:
                tile = GlobeTile(letter, path, lat_min, lat_max, lon_min, lon_max, rows)
            except (OSError, ValueError):
                self._failed.add(letter)
                return None
            self._tiles[letter] = tile
            return tile

    def sample(self, lat, lon):
        letter = globe_tile_letter(lat, lon)
        tile = self._tile(letter)
        if tile is None:
            return None
        try:
            return tile.sample(lat, lon)
        except (OSError, ValueError, IndexError):
            self._failed.add(letter)
            return None

    def describe(self):
        return {
            "dir": str(self.dir),
            "letters": self.available_letters,
            "ready": self.available,
        }

    def close(self):
        for tile in list(self._tiles.values()):
            tile.close()
        self._tiles.clear()


def scan_zoom_stats(root, zoom):
    """Conta e soma os PNGs de um zoom da base local."""
    directory = Path(root) / str(zoom)
    count = 0
    total = 0
    if not directory.is_dir():
        return {"tiles": 0, "bytes": 0}
    for dirpath, _dirnames, filenames in os.walk(directory):
        for name in filenames:
            if not name.endswith(".png"):
                continue
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
                count += 1
            except OSError:
                pass
    return {"tiles": count, "bytes": total}


_STATUS_CACHE = {}
_STATUS_TTL_S = 30.0


def base_status(base_dir, globe_dir=None):
    """Resumo da base local para a tela de configurações.

    Prefere o manifesto gravado pelo instalador; sem manifesto, varre as
    pastas uma vez e mantém o resultado por 30 segundos.
    """
    root = Path(base_dir) if base_dir else None
    if root is None:
        return {"dir": None, "zooms": {}, "globe": [], "ready": False, "manifest": False}
    globe = Path(globe_dir) if globe_dir else root / "globe"
    key = (str(root), str(globe))
    now = time.monotonic()
    cached = _STATUS_CACHE.get(key)
    if cached and now - cached[0] < _STATUS_TTL_S:
        return deepcopy(cached[1])

    manifest_path = root / "manifest.json"
    manifest = None
    try:
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = None

    zooms = {}
    if isinstance(manifest, dict) and isinstance(manifest.get("zooms"), dict):
        for zoom, stats in manifest["zooms"].items():
            try:
                zooms[str(int(zoom))] = {
                    "tiles": int(stats.get("tiles") or 0),
                    "bytes": int(stats.get("bytes") or 0),
                }
            except (TypeError, ValueError):
                continue
    else:
        for zoom in (8, 9):
            stats = scan_zoom_stats(root, zoom)
            if stats["tiles"]:
                zooms[str(zoom)] = stats

    letters = []
    if globe.is_dir():
        letters = sorted({
            path.stem[:1].lower()
            for path in globe.glob("*.i2")
            if path.stem[:1].lower() in GLOBE_TILES
        })
    result = {
        "dir": str(root),
        "zooms": zooms,
        "globe": letters,
        "ready": bool(zooms or letters),
        "manifest": manifest is not None,
    }
    _STATUS_CACHE[key] = (now, deepcopy(result))
    return result


def xyz_tile_bounds(zoom, x, y):
    """(lon_min, lat_min, lon_max, lat_max) de um tile XYZ."""
    n = float(1 << int(zoom))
    lon_min = x / n * 360.0 - 180.0
    lon_max = (x + 1) / n * 360.0 - 180.0
    lat_max = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
    lat_min = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 1) / n))))
    return lon_min, lat_min, lon_max, lat_max


def iter_land_tiles(zoom=8, bbox=None):
    """Gera os tiles de terra para o zoom pedido, derivados da máscara z8.

    ``bbox`` é ``(lon_min, lat_min, lon_max, lat_max)``. Para zoom 9 cada tile
    z8 gera quatro filhos; os filhos de oceano só aparecem se o pai tocar terra.
    """
    zoom = int(zoom)
    if zoom < 8:
        raise ValueError("a máscara de terra começa no zoom 8")
    mask = LandMask()
    base = sorted(mask.tiles)
    if not base:
        raise RuntimeError("máscara de terra ausente: %s" % mask.path)
    factor = 1 << (zoom - 8)
    for px, py in base:
        for dy in range(factor):
            for dx in range(factor):
                x = px * factor + dx
                y = py * factor + dy
                if bbox is not None:
                    lon_min, lat_min, lon_max, lat_max = xyz_tile_bounds(zoom, x, y)
                    if (lon_max < bbox[0] or lon_min > bbox[2] or
                            lat_max < bbox[1] or lat_min > bbox[3]):
                        continue
                yield x, y
