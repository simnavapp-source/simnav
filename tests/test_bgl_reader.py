import struct
import tempfile
import unittest
from pathlib import Path

from simnav.navdata import NavDatabase
from simnav.navdata.bgl import _string, convert_bgls


def encode_ident(text, shifted=True):
    codes = {" ": 0}
    for n in range(10):
        codes[str(n)] = n + 2
    for n in range(26):
        codes[chr(ord("A") + n)] = n + 12
    value = 0
    for char in text.upper():
        value = value * 38 + codes.get(char, 0)
    return (value << 5) if shifted else value


def encode_coords(lat, lon):
    lon_raw = int(round((lon + 180.0) / (360.0 / (3 * 0x10000000))))
    lat_raw = int(round((90.0 - lat) / (180.0 / (2 * 0x10000000))))
    return lon_raw, lat_raw


def make_vor_bgl(path):
    name = b"TEST VOR"
    child = struct.pack("<HI", 0x19, 6 + len(name) + 1) + name + b"\0"
    if len(child) % 4:
        child += b"\0" * (4 - len(child) % 4)
    lon_raw, lat_raw = encode_coords(-23.5, -46.6)
    record = struct.pack(
        "<HI BB IIIIf f II",
        0x13, 0x28 + len(child), 3, 0x30,
        lon_raw, lat_raw, int(1200 * 1000), int(116.8 * 1000000),
        120.0 * 1852.0, 0.0,
        encode_ident("TEST"), encode_ident("TB", False),
    ) + child
    header = struct.pack("<6I", 0x19920201, 0x38, 0, 0, 0x08051803, 1) + b"\0" * 32
    section_offset = len(header)
    sub_offset = section_offset + 20
    record_offset = sub_offset + 16
    subsection = struct.pack("<4I", 0, 1, record_offset, len(record))
    section = struct.pack("<5I", 0x13, 1, 1, sub_offset, len(subsection) + len(record))
    path.write_bytes(header + section + subsection + record)


def make_ils_bgl(path):
    localizer = struct.pack("<HI", 0x14, 16) + bytes((18, 1)) + \
        struct.pack("<f", 180.0) + b"\0" * 4
    lon_raw, lat_raw = encode_coords(-23.5, -46.6)
    record = struct.pack(
        "<HI BB IIIIf f II",
        0x13, 0x28 + len(localizer), 4, 0x00,
        lon_raw, lat_raw, int(1200 * 1000), int(109.5 * 1000000),
        120.0 * 1852.0, 180.0,
        encode_ident("ILSX"), encode_ident("KDTO", False) << 11,
    ) + localizer
    header = struct.pack("<6I", 0x19920201, 0x38, 0, 0, 0x08051803, 1) + b"\0" * 32
    sub_offset = len(header) + 20
    record_offset = sub_offset + 16
    subsection = struct.pack("<4I", 0, 1, record_offset, len(record))
    section = struct.pack("<5I", 0x13, 1, 1, sub_offset, len(subsection) + len(record))
    path.write_bytes(header + section + subsection + record)


class BglReaderTest(unittest.TestCase):
    def test_control_bytes_do_not_break_airway_names(self):
        self.assertEqual(_string(b"J1\x01\xd0"), "J1")

    def test_ils_airport_is_decoded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "navigraph"
            source.mkdir()
            make_ils_bgl(source / "ils.bgl")
            out = convert_bgls([str(source)], str(root / "cache"), "2612")
            text = (out / "earth_nav.dat").read_text(encoding="utf-8")
            self.assertIn(" ILSX KDTO 18L ", text)

    def test_bgl_is_converted_to_dat_and_parsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "navigraph"
            source.mkdir()
            make_vor_bgl(source / "nav.bgl")
            out = convert_bgls([str(source)], str(root / "cache"), "2612")
            self.assertIsNotNone(out)
            text = (out / "earth_nav.dat").read_text(encoding="utf-8")
            self.assertIn("data cycle 2612", text)
            self.assertIn(" TEST TB ", text)

            db = NavDatabase(cache_dir=str(root / "db"))
            stats = db.load(custom_data_path=str(out),
                            apt_dat_path=str(out / "apt.dat"))
            self.assertEqual(stats["cycle"], "2612")
            self.assertGreaterEqual(stats["navaids"], 1)
            found = db.resolve("TEST")
            self.assertIsNotNone(found)
            self.assertEqual(found["type"], "VOR")
            self.assertEqual(found["frequency_display"], "116.80 MHz")
            self.assertAlmostEqual(found["lat"], -23.5, places=4)


if __name__ == "__main__":
    unittest.main()
