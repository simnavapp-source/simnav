import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from simnav import config as config_mod


class SimulatorDetectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _xplane_root(self):
        root = self.root / "X-Plane 12"
        (root / "Custom Data").mkdir(parents=True)
        (root / "Resources").mkdir()
        (root / "Custom Data" / "earth_fix.dat").write_text("teste", encoding="utf-8")
        apt = (root / "Resources" / "default scenery" / "default apt dat"
               / "Earth nav data" / "apt.dat")
        apt.parent.mkdir(parents=True)
        apt.write_text("teste", encoding="utf-8")
        return root

    def test_xplane_is_detected_without_user_paths(self):
        root = self._xplane_root()
        with patch.object(config_mod, "_xplane_dirs", return_value=[root]):
            info = config_mod.detect_xplane()
        self.assertTrue(info["found"])
        self.assertEqual(info["xplane_root"], str(root))
        self.assertEqual(info["custom_data_path"], str(root / "Custom Data"))
        self.assertTrue(info["has_dat"])

    def test_msfs_navigraph_cycle_is_detected_from_community(self):
        cache = self.root / "LocalCache"
        packages = self.root / "Packages"
        community = packages / "Community"
        navdata = community / "navigraph-navdata-base"
        cycle_dir = navdata / "ContentInfo" / "navigraph-navdata"
        cycle_dir.mkdir(parents=True)
        (cycle_dir / "cycle_info.txt").write_text(
            "AIRAC cycle    : 2612\nValid (from/to): 26/NOV/2026 - 23/DEC/2026\n",
            encoding="utf-8",
        )
        (navdata / "scenery" / "0000").mkdir(parents=True)
        (navdata / "scenery" / "0000" / "nav.bgl").write_text("bgl", encoding="utf-8")
        (cache / "Packages").mkdir(parents=True)
        (cache / "UserCfg.opt").write_text(
            'InstalledPackagesPath "' + str(packages).replace("\\", "/") + '"',
            encoding="utf-8",
        )
        versions = [("msfs2024", "MSFS 2024", cache)]
        with patch.object(config_mod, "_xplane_dirs", return_value=[]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=versions):
            info = config_mod.discover_simulators({"navdata": {}})
        self.assertTrue(info["found"])
        self.assertEqual(info["msfs"]["cycle"], "2612")
        self.assertTrue(info["msfs"]["has_bgl"])
        self.assertFalse(info["msfs"]["has_dat"])
        self.assertEqual(info["navdata"]["bgl_paths"], [str(navdata)])
        self.assertIn("convertida", info["message"])
        self.assertEqual(info["warning"], "")

    def test_no_simulator_asks_for_navdata_import(self):
        with patch.object(config_mod, "_xplane_dirs", return_value=[]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=[]):
            info = config_mod.discover_simulators({"navdata": {}})
        self.assertFalse(info["found"])
        self.assertIn("Nenhum simulador instalado", info["message"])
        self.assertIn("importe a base", info["message"])

    def test_manual_paths_survive_detection(self):
        root = self._xplane_root()
        manual = self.root / "navdata manual"
        manual.mkdir()
        config = {
            "navdata": {
                "xplane_root": None,
                "custom_data_path": str(manual),
                "apt_dat_path": None,
                "manual_paths": True,
            }
        }
        with patch.object(config_mod, "_xplane_dirs", return_value=[root]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=[]):
            info = config_mod.discover_simulators(config)
            config_mod.resolve_paths(config)
        self.assertEqual(info["navdata"]["custom_data_path"], str(manual))
        self.assertEqual(config["navdata"]["custom_data_path"], str(manual))

    def test_manual_navdata_path_is_not_replaced_by_bgl(self):
        cache = self.root / "LocalCache"
        packages = self.root / "Packages"
        community = packages / "Community"
        navdata = community / "navigraph-navdata-base"
        (navdata / "scenery" / "0000").mkdir(parents=True)
        (navdata / "scenery" / "0000" / "nav.bgl").write_text("bgl", encoding="utf-8")
        (cache / "Packages").mkdir(parents=True)
        (cache / "UserCfg.opt").write_text(
            'InstalledPackagesPath "' + str(packages).replace("\\", "/") + '"',
            encoding="utf-8",
        )
        manual = self.root / "manual navdata"
        manual.mkdir()
        config = {"navdata": {"custom_data_path": str(manual), "manual_paths": True}}
        versions = [("msfs2024", "MSFS 2024", cache)]
        with patch.object(config_mod, "_xplane_dirs", return_value=[]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=versions):
            info = config_mod.discover_simulators(config)
        self.assertEqual(info["navdata"]["bgl_paths"], [])
        self.assertEqual(info["navdata"]["custom_data_path"], str(manual))

    def test_untrusted_mount_point_does_not_crash_detection(self):
        cache = self.root / "LocalCache"
        cache.mkdir()
        versions = [("msfs2020", "MSFS 2020", cache)]
        real_is_dir = Path.is_dir
        real_is_file = Path.is_file

        def guarded_is_dir(self):
            if "LocalCache" in str(self):
                raise OSError(448, "ponto de montagem não confiável")
            return real_is_dir(self)

        def guarded_is_file(self):
            if "LocalCache" in str(self):
                raise OSError(448, "ponto de montagem não confiável")
            return real_is_file(self)

        with patch.object(config_mod, "_xplane_dirs", return_value=[]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=versions), \
             patch.object(Path, "is_dir", guarded_is_dir), \
             patch.object(Path, "is_file", guarded_is_file):
            info = config_mod.discover_simulators({"navdata": {}})
        self.assertTrue(info["found"])
        self.assertEqual(info["navdata"]["bgl_paths"], [])
        self.assertEqual(info["navdata"]["custom_data_path"], "")

    def test_explicit_redetect_ignores_saved_paths(self):
        root = self._xplane_root()
        stale = self.root / "stale custom data"
        stale.mkdir()
        config = {"navdata": {"custom_data_path": str(stale)}}
        with patch.object(config_mod, "_xplane_dirs", return_value=[root]), \
             patch.object(config_mod, "_msfs_local_caches", return_value=[]):
            info = config_mod.discover_simulators(config, ignore_config=True)
        self.assertEqual(info["navdata"]["custom_data_path"],
                         str(root / "Custom Data"))


if __name__ == "__main__":
    unittest.main()
