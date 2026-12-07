import importlib.util
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

from simnav.config import load_config, save_config
from simnav.terrain.base import (
    GlobePolar,
    GlobeTile,
    LocalTileBase,
    base_status,
    globe_tile_letter,
    iter_land_tiles,
    png_dimensions,
)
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


def _terrarium_png(height_m, size=4):
    encoded = int(round((height_m + 32768.0) * 256.0))
    pixel = [(encoded >> 16) & 0xFF, (encoded >> 8) & 0xFF, encoded & 0xFF]
    return _png([pixel * size for _ in range(size)])


def _write_tile(path, height_m):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_terrarium_png(height_m, size=256))


def _quadrant_png(q00, q01, q10, q11):
    def pixel(height_m):
        encoded = int(round((height_m + 32768.0) * 256.0))
        return [(encoded >> 16) & 0xFF, (encoded >> 8) & 0xFF, encoded & 0xFF]

    rows = []
    for y in range(256):
        top = y < 128
        row = []
        for x in range(256):
            left = x < 128
            row.extend(pixel(q00 if top and left else q01 if top else
                             q10 if left else q11))
        rows.append(row)
    return _png(rows)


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


class _Mask:
    """Máscara sintética: só o tile (2,2) é oceano."""

    available = True

    def is_ocean(self, zoom, x, y):
        return (int(x), int(y)) == (2, 2)


class _FakeGlobe:
    available = True

    def sample(self, lat, lon):
        return 2500.0

    def describe(self):
        return {"dir": "falso", "letters": ["m"], "ready": True}


class LocalBaseTest(unittest.TestCase):
    def test_exact_and_upscaled_tiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_tile(Path(tmp) / "8" / "128" / "128.png", 1000.0)
            base = LocalTileBase(tmp, land_mask=_Mask())
            exact = base.get(8, 128, 128)
            self.assertEqual(len(exact), 256 * 256)
            self.assertAlmostEqual(exact[0], 1000.0, places=2)
            upscaled = base.get(9, 256, 256)
            self.assertEqual(len(upscaled), 256 * 256)
            self.assertAlmostEqual(upscaled[0], 1000.0, places=2)
            self.assertIsNone(base.get(8, 1, 1))
            self.assertEqual(base.get(8, 2, 2), [0.0] * (256 * 256))
            self.assertEqual(base.get(9, 4, 4), [0.0] * (256 * 256))

    def test_upscaled_child_uses_only_its_quadrant(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "8" / "128" / "128.png"
            path.parent.mkdir(parents=True)
            path.write_bytes(_quadrant_png(100.0, 200.0, 300.0, 400.0))
            base = LocalTileBase(tmp, land_mask=_Mask())
            cases = {
                (256, 256): 100.0,  # noroeste
                (257, 256): 200.0,  # nordeste
                (256, 257): 300.0,  # sudoeste
                (257, 257): 400.0,  # sudeste
            }
            for (x, y), expected in cases.items():
                values = base.get(9, x, y)
                self.assertAlmostEqual(values[0], expected, places=2)
                self.assertAlmostEqual(values[-1], expected, places=2)

    def test_cache_reports_local_origin_and_offline_mode(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cache_tmp:
            _write_tile(Path(tmp) / "8" / "128" / "128.png", 1000.0)
            cache = TerrariumCache(cache_dir=cache_tmp, base="local", base_dir=tmp)
            cache.local = LocalTileBase(tmp, land_mask=_Mask())
            values = cache.get(9, 256, 256)
            self.assertEqual(len(values), 256 * 256)
            self.assertEqual(cache.origin(9, 256, 256), "local")
            self.assertFalse(cache.allow_network)
            cache.configure(base="online", base_dir=tmp)
            self.assertIsNone(cache.local)
            self.assertTrue(cache.allow_network)


class OfflineAnalysisTest(unittest.TestCase):
    POINTS = [
        {"lat": -0.05, "lon": 0.05, "ident": "A"},
        {"lat": -0.05, "lon": 0.10, "ident": "B"},
    ]

    def test_local_base_drives_profile_without_network(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cache_tmp:
            _write_tile(Path(tmp) / "8" / "128" / "128.png", 1000.0)
            cache = TerrariumCache(cache_dir=cache_tmp, base="local", base_dir=tmp)
            cache.local = LocalTileBase(tmp, land_mask=_Mask())
            with mock.patch("simnav.terrain.service._open_meteo",
                            side_effect=AssertionError("não deveria usar a rede")):
                result = analyze_route(self.POINTS, corridor_nm=2, cache=cache, zoom=9)
            self.assertTrue(result["available"])
            self.assertEqual(result["source"], "local")
            self.assertEqual(result["base"]["mode"], "local")
            self.assertAlmostEqual(result["peak_elev_ft"], 3281, delta=2)

    def test_offline_missing_tiles_do_not_call_network(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cache_tmp:
            cache = TerrariumCache(cache_dir=cache_tmp, base="local", base_dir=tmp)
            with mock.patch("simnav.terrain.service._open_meteo",
                            side_effect=AssertionError("não deveria usar a rede")):
                result = analyze_route(self.POINTS, corridor_nm=2, cache=cache, zoom=9)
            self.assertFalse(result["available"])
            self.assertEqual(result["source"], "local")

    def test_partial_local_coverage_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cache_tmp:
            _write_tile(Path(tmp) / "8" / "128" / "128.png", 1000.0)
            cache = TerrariumCache(cache_dir=cache_tmp, base="local", base_dir=tmp)
            cache.local = LocalTileBase(tmp, land_mask=_Mask())
            points = [
                {"lat": -0.05, "lon": 0.05, "ident": "A"},
                {"lat": -0.05, "lon": 3.0, "ident": "B"},
            ]
            result = analyze_route(points, corridor_nm=2, cache=cache, zoom=9)
            self.assertTrue(result["available"])
            self.assertTrue(result["partial"])
            self.assertEqual(result["source"], "local")

    def test_polar_route_uses_globe(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cache_tmp:
            cache = TerrariumCache(cache_dir=cache_tmp, base="local", base_dir=tmp)
            cache.globe = _FakeGlobe()
            points = [
                {"lat": -87.0, "lon": -120.0, "ident": "A"},
                {"lat": -87.0, "lon": -110.0, "ident": "B"},
            ]
            with mock.patch("simnav.terrain.service._open_meteo",
                            side_effect=AssertionError("não deveria usar a rede")):
                result = analyze_route(points, corridor_nm=5, cache=cache, zoom=9)
            self.assertTrue(result["available"])
            self.assertEqual(result["source"], "globe")
            self.assertTrue(result["degraded"])
            self.assertAlmostEqual(result["peak_elev_ft"], 8202, delta=2)
            self.assertIn("GLOBE", result["attribution"])


class GlobeTest(unittest.TestCase):
    def test_tile_letter_mapping(self):
        self.assertEqual(globe_tile_letter(60, -100), "a")
        self.assertEqual(globe_tile_letter(10, -10), "f")
        self.assertEqual(globe_tile_letter(-10, 10), "k")
        self.assertEqual(globe_tile_letter(-60, 100), "p")
        self.assertEqual(globe_tile_letter(50, -90), "b")
        self.assertEqual(globe_tile_letter(0, 0), "g")

    def test_row_col_and_nodata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tiny.i2"
            values = [
                10, 20, 30, 40,
                50, 60, 70, 80,
                90, 100, 110, 120,
                -500, 140, 150, 160,
            ]
            path.write_bytes(b"".join(struct.pack("<h", value) for value in values))
            tile = GlobeTile("t", path, 0.0, 4.0 / 120.0, 0.0, 4.0 / 120.0,
                             rows=4, cols=4)
            self.assertEqual(tile.sample(4.0 / 120.0, 0.0), 10.0)
            self.assertEqual(tile.sample(2.5 / 120.0, 1.5 / 120.0), 60.0)
            self.assertEqual(tile.sample(0.0, 0.0), 0.0)  # NODATA vira oceano
            tile.close()

    def test_polar_directory_reports_invalid_tiles_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a10g.i2").write_bytes(b"\0" * 16)
            globe = GlobePolar(tmp)
            self.assertEqual(globe.available_letters, ["a"])
            self.assertIsNone(globe.sample(80, -100))
            self.assertIn("dir", globe.describe())


class LandTilesTest(unittest.TestCase):
    def test_land_mask_covers_world_and_bbox(self):
        brazil = list(iter_land_tiles(8, bbox=(-74.0, -34.0, -34.0, 6.0)))
        self.assertGreater(len(brazil), 100)
        self.assertLess(len(brazil), 5000)
        world = list(iter_land_tiles(8))
        self.assertGreater(len(world), 20000)
        self.assertLess(len(world), 40000)
        with self.assertRaises(ValueError):
            list(iter_land_tiles(7))

    def test_base_status_prefers_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "globe").mkdir()
            (root / "globe" / "a10g.i2").write_bytes(b"\0" * 16)
            (root / "manifest.json").write_text(json.dumps({
                "zooms": {"8": {"tiles": 10, "bytes": 1234}},
            }), encoding="utf-8")
            status = base_status(root)
            self.assertTrue(status["manifest"])
            self.assertEqual(status["zooms"]["8"]["tiles"], 10)
            self.assertEqual(status["globe"], ["a"])
            self.assertTrue(status["ready"])


def _installer_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "install_terrain_base.py"
    spec = importlib.util.spec_from_file_location("install_terrain_base_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InstallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = _installer_module()

    def test_download_is_atomic_and_resumes(self):
        with tempfile.TemporaryDirectory() as tmp:
            png = _terrarium_png(123.0, size=256)
            with mock.patch.object(self.module, "_fetch", return_value=png):
                self.assertEqual(self.module.install_tile(tmp, 8, 2, 3), "ok")
            dest = Path(tmp) / "8" / "2" / "3.png"
            self.assertTrue(dest.is_file())
            self.assertEqual(png_dimensions(dest.read_bytes()[:64]), (256, 256))
            with mock.patch.object(self.module, "_fetch",
                                   side_effect=AssertionError("baixou de novo")):
                self.assertEqual(self.module.install_tile(tmp, 8, 2, 3), "skip")

    def test_dry_run_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(self.module, "iter_land_tiles",
                                   return_value=iter([(1, 1), (1, 2)])):
                summary = self.module.install_tiles(
                    tmp, zoom=8, concurrency=1, dry_run=True, log=lambda *args: None)
            self.assertEqual(summary["tiles"], 2)
            self.assertTrue(summary["dry_run"])
            with mock.patch.object(self.module, "iter_land_tiles",
                                   return_value=iter([(1, 1), (1, 2)])), \
                    mock.patch.object(self.module, "_fetch",
                                      return_value=_terrarium_png(10.0, size=256)):
                summary = self.module.install_tiles(
                    tmp, zoom=8, concurrency=1, log=lambda *args: None)
            self.assertEqual(summary["downloaded"], 2)
            manifest = json.loads((Path(tmp) / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["zooms"]["8"]["tiles"], 2)

    def test_parse_bbox(self):
        self.assertEqual(self.module.parse_bbox("1,2,3,4"), (1.0, 2.0, 3.0, 4.0))
        with self.assertRaises(Exception):
            self.module.parse_bbox("1,2,3")


class ConfigDefaultsTest(unittest.TestCase):
    def test_terrain_base_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(str(Path(tmp) / "missing.json"))
        self.assertEqual(cfg["terrain"]["base"], "auto")
        self.assertEqual(cfg["terrain"]["base_dir"], "cache/terrain-base")


if __name__ == "__main__":
    unittest.main()
