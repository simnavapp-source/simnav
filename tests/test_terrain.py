import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from simnav.config import load_config, save_config
from simnav.terrain.service import (
    TerrainJobRegistry,
    TerrariumCache,
    analyze_route,
    decode_terrarium_png,
    latlon_to_tile,
    suggested_fl,
)


def _png(rows, color_type=2, stride=None):
    """PNG RGB/RGBA 8-bit, filtro zero; stride opcionalmente maior para filtros."""
    bpp = 3 if color_type == 2 else 4
    width = len(rows[0]) // bpp
    if stride is None:
        stride = width * bpp
        raw = b"".join(b"\x00" + bytes(row) for row in rows)
    else:
        raw = b"".join(b"\x00" + bytes(row) for row in rows)
        if len(raw) != (stride + 1) * len(rows):
            raise ValueError("raw mismatch")

    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, len(rows), 8, color_type, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _terrarium_height(r, g, b):
    return r * 256.0 + g + b / 256.0 - 32768.0


def _terrarium_png(height_m):
    encoded = int(round((height_m + 32768.0) * 256.0))
    pixel = [(encoded >> 16) & 0xFF, (encoded >> 8) & 0xFF, encoded & 0xFF]
    return _png([pixel * 4 for _ in range(4)])


class TerrariumDecodeTest(unittest.TestCase):
    def test_rgb_decoding_formula(self):
        width, height, values = decode_terrarium_png(_terrarium_png(1234.5))
        self.assertEqual((width, height), (4, 4))
        self.assertEqual(len(values), 16)
        self.assertAlmostEqual(values[0], 1234.5, places=2)

    def test_rgba_decoding(self):
        row = [0, 0, 0, 255] * 4
        width, height, values = decode_terrarium_png(_png([row, row], color_type=6))
        self.assertEqual((width, height), (4, 2))
        self.assertEqual(values[0], -32768.0)
        self.assertEqual(values[-1], -32768.0)

    def test_all_png_filters_are_applied(self):
        # Cada linha usa um filtro diferente; o resultado reconstruído deve
        # sempre ser a mesma imagem plana de 4 pixels.
        base = [10, 20, 30] * 4
        bpp = 3
        rows = []
        prev = [0] * len(base)
        for filt in range(5):
            encoded = bytearray([filt])
            for i, value in enumerate(base):
                a = base[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                if filt == 0:
                    pred = 0
                elif filt == 1:
                    pred = a
                elif filt == 2:
                    pred = b
                elif filt == 3:
                    pred = (a + b) // 2
                else:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                encoded.append((value - pred) & 0xFF)
            rows.append(bytes(encoded))
            prev = base

        def chunk(kind, payload):
            return (struct.pack(">I", len(payload)) + kind + payload +
                    struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", 4, len(rows), 8, 2, 0, 0, 0)
        data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))
        width, height, values = decode_terrarium_png(data)
        self.assertEqual((width, height), (4, len(rows)))
        expected = _terrarium_height(*base[:3])
        for value in values:
            self.assertAlmostEqual(value, expected, places=4)

    def test_rejects_invalid_png(self):
        with self.assertRaises(ValueError):
            decode_terrarium_png(b"not a png")


class SuggestedFlightLevelTest(unittest.TestCase):
    def test_rounds_up_to_nearest_fl010(self):
        self.assertEqual(suggested_fl(6500), 90)  # >5000 ft => folga de 2000 ft
        self.assertEqual(suggested_fl(5000), 60)

    def test_high_terrain_uses_2000ft_clearance(self):
        self.assertEqual(suggested_fl(5100), 80)
        self.assertEqual(suggested_fl(10000), 120)

    def test_missing_elevation(self):
        self.assertIsNone(suggested_fl(None))


class TileGeometryTest(unittest.TestCase):
    def test_latlon_to_tile_known_values(self):
        self.assertEqual(latlon_to_tile(0, 0, 1), (1, 1))
        x, y = latlon_to_tile(-16.633, -49.223, 9)
        self.assertTrue(0 <= x < 512 and 0 <= y < 512)


PEAK_TILE = latlon_to_tile(0.0, 0.0, 9)  # (256, 256)


class FakeCache:
    """Cache em memória: devolve elevações em metros, como o TerrariumCache."""

    def __init__(self, elevation_m=0, peak_at=None, peak_m=4000, peak_only_tile=None):
        self.elevation_m = float(elevation_m)
        self.peak_at = peak_at
        self.peak_m = float(peak_m)
        self.peak_only_tile = peak_only_tile
        self.timeout_s = 1
        self.stats = {}

    @staticmethod
    def _path(*args):
        return None

    def get(self, zoom, x, y, cancel=None):
        values = [self.elevation_m] * (256 * 256)
        if self.peak_at and (self.peak_only_tile is None or (x, y) == self.peak_only_tile):
            values[self.peak_at[1] * 256 + self.peak_at[0]] = self.peak_m
        return values


class CorridorAnalysisTest(unittest.TestCase):
    def test_corridor_limits_tall_peak_outside_range(self):
        points = [
            {"lat": 0.0, "lon": -1.0, "ident": "A"},
            {"lat": 0.0, "lon": 1.0, "ident": "B"},
        ]
        # Pico no canto superior esquerdo do tile (256,256), junto a (0°,0°),
        # portanto sobre a linha do trecho e dentro da faixa de 10 NM.
        near = analyze_route(points, corridor_nm=10,
                             cache=FakeCache(peak_at=(0, 0), peak_only_tile=PEAK_TILE), zoom=9)
        self.assertTrue(near["available"])
        self.assertGreater(near["peak_elev_ft"], 1000)
        self.assertGreaterEqual(near["suggested_fl"], 80)

        # O mesmo pico, com faixa de 0,5 NM, continua dentro do trecho; para
        # testar a exclusão usamos um trecho deslocado em latitude.
        offset = [
            {"lat": 3.0, "lon": -1.0, "ident": "A"},
            {"lat": 3.0, "lon": 1.0, "ident": "B"},
        ]
        far = analyze_route(offset, corridor_nm=0.5,
                            cache=FakeCache(peak_at=(0, 0), peak_only_tile=PEAK_TILE), zoom=9)
        self.assertTrue(far["available"])
        self.assertLess(far["peak_elev_ft"], 1000)
        self.assertEqual(far["suggested_fl"], 10)

    def test_airway_minimum_is_not_mixed_with_terrain(self):
        points = [
            {"lat": 0.0, "lon": -0.1, "ident": "A"},
            {"lat": 0.0, "lon": 0.1, "ident": "B"},
        ]
        result = analyze_route(points, corridor_nm=5, cache=FakeCache(1000), zoom=9,
                               airway_limits=[300])
        self.assertEqual(result["legs"][0]["airway_min_fl"], 300)
        self.assertEqual(result["legs"][0]["suggested_fl"], result["suggested_fl"])

    def test_route_max_elev_is_max_of_legs(self):
        points = [
            {"lat": 0.0, "lon": -0.2, "ident": "A"},
            {"lat": 0.0, "lon": 0.0, "ident": "B"},
            {"lat": 0.0, "lon": 0.2, "ident": "C"},
        ]
        result = analyze_route(points, corridor_nm=5, cache=FakeCache(2000), zoom=9)
        self.assertEqual(result["peak_elev_ft"], result["legs"][0]["max_elev_ft"])
        self.assertEqual(result["peak_leg"], 0)

    def test_short_route_and_cancel(self):
        self.assertFalse(analyze_route([{"lat": 0, "lon": 0}])["available"])
        event = type("Cancel", (), {"__call__": lambda self: True})()
        result = analyze_route(
            [{"lat": 0, "lon": 0}, {"lat": 0, "lon": 1}], cache=FakeCache(), cancel=event
        )
        self.assertFalse(result["available"])


class JobRegistryTest(unittest.TestCase):
    def test_cancel_known_job(self):
        registry = TerrainJobRegistry()
        event = registry.start("abc")
        self.assertTrue(callable(event))
        self.assertFalse(event())
        self.assertTrue(registry.cancel("abc"))
        self.assertTrue(event.is_set())
        self.assertTrue(event())
        self.assertFalse(registry.cancel("absent"))
        registry.finish("abc", event)
        self.assertFalse(registry.cancel("abc"))


class CacheTest(unittest.TestCase):
    def test_memory_lru(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = TerrariumCache(cache_dir=tmp, max_memory=2)
            data = _terrarium_png(0)
            cache._remember((9, 1, 1), [0.0])
            cache._remember((9, 1, 2), [1.0])
            cache._remember((9, 1, 1), [0.0])
            self.assertEqual(list(cache._memory.keys()), [(9, 1, 2), (9, 1, 1)])
            self.assertEqual(cache.stats["tiles_hit"], 0)


class LegacyScenarioConfigTest(unittest.TestCase):
    def test_old_preferences_are_ignored_without_losing_navdata_or_terrain(self):
        with tempfile.TemporaryDirectory() as tmp:
            apt = Path(tmp) / "apt.dat"
            apt.write_text("", encoding="utf-8")
            source = Path(tmp) / "config.json"
            source.write_text(json.dumps({
                "scenarios": {"auto_detect": True, "sources": [{"id": "old"}]},
                "map": {
                    "layers": {"scenery": True, "airports": True},
                    "plan": {"layers": {"scenery": True, "route": True}},
                },
                "navdata": {"apt_dat_path": str(apt)},
                "terrain": {"corridor_nm": 20},
            }), encoding="utf-8")

            cfg = load_config(str(source))
            self.assertNotIn("scenarios", cfg)
            self.assertNotIn("scenery", cfg["map"]["layers"])
            self.assertNotIn("scenery", cfg["map"]["plan"]["layers"])
            self.assertEqual(cfg["navdata"]["apt_dat_path"], str(apt))
            self.assertEqual(cfg["terrain"]["corridor_nm"], 20)

            saved = Path(tmp) / "saved.json"
            save_config(cfg, str(saved))
            payload = json.loads(saved.read_text(encoding="utf-8"))
            self.assertNotIn("scenarios", payload)
            self.assertNotIn("scenery", payload["map"]["layers"])
            self.assertNotIn("scenery", payload["map"]["plan"]["layers"])
            self.assertEqual(payload["navdata"]["apt_dat_path"], str(apt))


if __name__ == "__main__":
    unittest.main()
