import os
import tempfile
import unittest
from pathlib import Path

from simnav.navdata import geo
from simnav.navdata.database import APT_CACHE_VERSION, NavDatabase


class FakeAirports:
    def __init__(self, cache_dir, loaded_at, airports=(1, 2, 3)):
        self.cache_dir = Path(cache_dir)
        self.loaded_at = loaded_at
        self.airports = list(airports)


class FakeNav:
    def __init__(self, cache_dir, cycle="2610", sources=()):
        self.cache_dir = Path(cache_dir)
        self.cycle = cycle
        self.sources = list(sources)


class NavgridCacheKeyTest(unittest.TestCase):
    def _root(self, tmp):
        root = Path(tmp)
        for name in ("airports.csv", "runways.csv", "airport-frequencies.csv"):
            (root / name).write_text("x", encoding="utf-8")
        return root

    def test_key_ignores_loaded_at(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            nav = FakeNav(root)
            first = geo._grid_file(nav, FakeAirports(root, loaded_at=1.0))
            second = geo._grid_file(nav, FakeAirports(root, loaded_at=2.0))
            self.assertEqual(first, second)

    def test_key_changes_with_csv_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            nav = FakeNav(root)
            first = geo._grid_file(nav, FakeAirports(root, loaded_at=1.0))
            (root / "airports.csv").write_text("changed", encoding="utf-8")
            second = geo._grid_file(nav, FakeAirports(root, loaded_at=2.0))
            self.assertNotEqual(first, second)

    def test_prune_keeps_newest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = []
            for index in range(5):
                path = root / f"navgrid_{index:016x}.pkl"
                path.write_bytes(b"x")
                os.utime(path, (1000 + index, 1000 + index))
                paths.append(path)
            geo._prune_grid_files(root, keep=2)
            remaining = sorted(p.name for p in root.glob("navgrid_*.pkl"))
            self.assertEqual(remaining, sorted([paths[3].name, paths[4].name]))


class AptCachePruneTest(unittest.TestCase):
    def test_prune_keeps_recent_and_drops_old_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nav = NavDatabase(cache_dir=str(root))
            key = "abcdef1234"
            names = [
                f"apt_{key}_0.pkl",          # legado sem versão
                f"apt_v2_{key}_1.pkl",       # versão antiga
                f"apt_v3_{key}_2.pkl",       # versão antiga
                f"apt_v{APT_CACHE_VERSION}_{key}_3.pkl",
                f"apt_v{APT_CACHE_VERSION}_{key}_4.pkl",
                f"apt_v{APT_CACHE_VERSION}_{key}_5.pkl",
            ]
            created = []
            for index, name in enumerate(names):
                path = root / name
                path.write_bytes(b"x")
                os.utime(path, (1000 + index, 1000 + index))
                created.append(path)
            nav._prune_apt_cache(key)
            remaining = sorted(p.name for p in root.glob("apt_*.pkl"))
            self.assertEqual(remaining, sorted([created[4].name, created[5].name]))

    def test_prune_drops_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nav = NavDatabase(cache_dir=str(root))
            key = "abcdef1234"
            empty = root / f"apt_v{APT_CACHE_VERSION}_{key}_0.pkl"
            empty.write_bytes(b"")
            good = root / f"apt_v{APT_CACHE_VERSION}_{key}_1.pkl"
            good.write_bytes(b"x")
            os.utime(empty, (2000, 2000))
            os.utime(good, (1000, 1000))
            nav._prune_apt_cache(key)
            self.assertFalse(empty.exists())
            self.assertTrue(good.exists())

    def test_cache_hit_prunes_legacy_file(self):
        import hashlib
        import pickle

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nav = NavDatabase(cache_dir=str(root))
            apt = root / "apt.dat"
            apt.write_text("I\n", encoding="utf-8")
            os.utime(apt, (1700000000, 1700000000))
            key = hashlib.md5(str(apt.resolve()).encode("utf-8")).hexdigest()[:10]
            stamp = int(apt.stat().st_mtime)
            current = root / f"apt_v{APT_CACHE_VERSION}_{key}_{stamp}.pkl"
            current.write_bytes(pickle.dumps(["cacheado"]))
            legacy = root / f"apt_v2_{key}_{stamp}.pkl"
            legacy.write_bytes(b"x")
            self.assertEqual(nav._read_apt(apt), ["cacheado"])
            self.assertFalse(legacy.exists())
            self.assertTrue(current.exists())


if __name__ == "__main__":
    unittest.main()
