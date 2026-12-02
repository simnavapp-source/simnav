"""Contadores de solo do apt.dat usados pela Pesquisar (sem LittleNavMap)."""
from pathlib import Path

from simnav.navdata import NavDatabase
from simnav.navdata.parser import parse_apt_file

APT = """I
1000 Version - data cycle 2401
1 21 1 0 SBGO Goiania
100 45.00 1 0 0.15 0 2 1 14 -16.6272479 -49.2295144 0 265 7 0 0 0 32 -16.6376174 -49.2109868 0 60 7 0 0 0
1200
1201 -16.630393 -49.230523 both 0
1202 1 0 oneway taxiway_C
1206 79 113 twoway
111 -16.6368629 -49.2160167
115 -16.6275122 -49.2152855
1300 -16.635588 -49.220154 302.5 hangar large Hangar 01
1300 -16.635688 -49.220295 42.5 tie_down heavy Stand 01
1300 -16.635988 -49.220595 42.5 tie_down jets|turboprops|props Stand 02
1301 A none
1302 city Goiania
99
"""


def test_parse_apt_ground_counts(tmp_path: Path):
    path = tmp_path / "apt.dat"
    path.write_text(APT, encoding="utf-8")

    airports = parse_apt_file(path)
    assert len(airports) == 1
    ground = airports[0].ground
    assert ground["parking_positions"] == 3
    assert ground["parking_types"] == {"hangar": 1, "tie_down": 2}
    assert ground["parking_sizes"] == {"large": 1, "heavy": 1, "jets": 1}
    assert ground["taxiway_nodes"] == 1
    assert ground["taxiway_segments"] == 3
    assert ground["lighting_elements"] == 2


def test_api_payload_exposes_ground_and_cache_is_v5(tmp_path: Path):
    path = tmp_path / "apt.dat"
    path.write_text(APT, encoding="utf-8")
    db = NavDatabase(cache_dir=str(tmp_path / "cache"))
    db.load(apt_dat_path=str(path))

    airport = db.find_airport("SBGO")
    assert airport is not None
    payload = airport.to_dict()
    assert payload["ground"]["parking_positions"] == 3
    assert payload["ground"]["parking_sizes"] == {"large": 1, "heavy": 1, "jets": 1}
    assert payload["ground"]["taxiway_segments"] == 3
    assert db._cache_file(path).name.startswith("apt_v5_")
