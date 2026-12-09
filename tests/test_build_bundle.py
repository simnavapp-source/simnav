"""O build congelado precisa levar o SimConnect.dll junto do pacote.

Sem ele o app instalado abre, mas a telemetria do MSFS fica com
"Failed to load dynlib/dll ... SimConnect.dll" e nunca conecta.
"""

from pathlib import Path

BUILD_SCRIPT = Path(__file__).resolve().parent.parent / "build" / "build_app.py"


def test_build_collects_simconnect_package():
    text = BUILD_SCRIPT.read_text(encoding="utf-8")
    assert '"--collect-all",' in text
    assert '"SimConnect",' in text


def test_build_fails_when_dll_is_missing():
    text = BUILD_SCRIPT.read_text(encoding="utf-8")
    assert "SimConnect.dll ausente no build" in text
    assert '"_internal" / "SimConnect" / "SimConnect.dll"' in text
