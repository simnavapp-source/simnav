"""Testes do pacote de cartas embutido no instalador.

Não depende dos PNGs gigantes: valida a seleção de tiles, o manifesto WebP e a
ligação com o build do app.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "build_chart_pack.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("build_chart_pack", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_parse_caps_overrides_only_informed_groups():
    tool = load_tool()
    caps = tool.parse_caps("wac=9,arc=12")
    assert caps["wac"] == 9
    assert caps["arc"] == 12
    assert caps["rea"] == tool.DEFAULT_CAPS["rea"]


def test_jobs_skip_zooms_above_cap_and_missing_files(tmp_path):
    tool = load_tool()
    source = tmp_path / "source"
    out = tmp_path / "out"
    (source / "wac" / "3" / "1").mkdir(parents=True)
    (source / "wac" / "3" / "1" / "1.png").write_bytes(b"tile")
    manifest = {
        "groups": {
            "wac": {
                "zoomMin": 3,
                "zoomMax": 3,
                "tiles": {"3/1/1": 1, "4/1/1": 1},
            }
        }
    }
    jobs = tool._jobs_for("wac", manifest, source, out, 82)
    assert len(jobs) == 1
    assert jobs[0][0] == "3/1/1"
    assert Path(jobs[0][2]).name == "1.webp"


def test_write_pack_builds_index_and_token(tmp_path):
    tool = load_tool()
    out = tmp_path / "out"
    (out / "wac" / "10" / "1").mkdir(parents=True)
    (out / "wac" / "10" / "1" / "2.webp").write_bytes(b"abc")
    (out / "arc" / "2" / "0").mkdir(parents=True)
    (out / "arc" / "2" / "0" / "1.webp").write_bytes(b"de")
    groups = {"wac": {"tiles": {"10/1/2": 1}}, "arc": {"tiles": {"2/0/1": 1}}}

    version, size = tool._write_pack(out, groups)

    assert size == 5
    assert version.startswith("webp-")
    index = json.loads((out / "tiles.index.json").read_text(encoding="utf-8"))
    # Grupos são gravados em ordem alfabética: arc antes de wac.
    assert index["tiles"]["arc/2/0/1"] == [0, 2]
    assert index["tiles"]["wac/10/1/2"] == [2, 3]
    assert (out / "tiles.pack").read_bytes() == b"deabc"


def test_manifest_declares_webp_and_matches_meta(tmp_path):
    tool = load_tool()
    groups = {"wac": {"zoomMin": 3, "zoomMax": 10, "tiles": {"10/1/1": 1}}}
    caps = dict(tool.DEFAULT_CAPS)
    caps["wac"] = 10
    tool._write_manifest(tmp_path, groups, caps, 82)

    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["format"] == "webp"
    assert manifest["groups"]["wac"]["zoomMax"] == 10
    js = (tmp_path / "manifest.js").read_text(encoding="utf-8")
    assert js.startswith("window.SIMNAV_CHART_TILES = ")
    assert '"format":"webp"' in js
    assert tool._meta_matches(tmp_path, caps, 82)
    assert not tool._meta_matches(tmp_path, caps, 86)


def test_app_uses_manifest_format_and_build_embeds_pack():
    app = (ROOT / "simnav" / "static" / "app.js").read_text(encoding="utf-8")
    assert 'manifest.format === "webp"' in app
    assert "key}.${ext}?v=${version}" in app or "${key}.${ext}" in app

    build = (ROOT / "build" / "build_app.py").read_text(encoding="utf-8")
    assert "prepare_chart_pack" in build
    assert "build_chart_pack.py" in build
    assert 'target = static / "chart_tiles"' in build
    assert "tiles.pack" in build
    assert "tiles.index.json" in build


def test_webp_mime_type_is_registered():
    import mimetypes

    from simnav import main  # noqa: F401 - registra o tipo no import

    assert mimetypes.guess_type("tile.webp")[0] == "image/webp"
