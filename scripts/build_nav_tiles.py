"""Preprocess the worldwide X-Plane AIRAC navdata into the 5-degree grid cache.

Run once after installing/updating X-Plane navdata (or after an AIRAC update):

    python scripts/build_nav_tiles.py

The grid is saved as ``cache/navgrid_<signature>.pkl`` and loaded automatically
by ``/api/navdata/geo`` on the next start.  If the source files change, the
signature changes and the backend rebuilds it.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simnav.config import load_config  # noqa: E402
from simnav.navdata.database import NavDatabase  # noqa: E402
from simnav.navdata.geo import _grid_file, build_geo_index  # noqa: E402


def main():
    config = load_config(str(ROOT / "config.json"))
    nav = config.get("navdata") or {}
    db = NavDatabase(str(ROOT / "cache"))
    stats = db.load(nav.get("custom_data_path"), nav.get("apt_dat_path"))
    if not db.loaded:
        raise SystemExit("Navdata não carregou; configure navdata em config.json.")
    build_geo_index(db, persist=True)
    path = _grid_file(db)
    counts = {name: len(grid) for name, grid in db._geo_grid["grids"].items()}
    print("build_nav_tiles: AIRAC", stats.get("cycle"))
    print("build_nav_tiles:", stats.get("airports"), "aeroportos,",
          stats.get("navaids"), "navaids,", stats.get("fixes"), "fixos,",
          stats.get("airways"), "segmentos de aerovia")
    print("build_nav_tiles: células por camada", counts)
    print("build_nav_tiles: gravado em", path)


if __name__ == "__main__":
    main()
