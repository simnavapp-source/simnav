"""Legado: os ícones da aeronave não são mais convertidos em SVG.

Os nove modelos finais são silhuetas chatas (uma cor sólida aplicada ao canal
alfa, sem halo, contorno, sombra ou acentos) geradas por::

    python tools/build_aircraft_icons.py

As entradas ficam em ``source_manifest.json`` e os resultados em
``simnav/static/assets/aircraft-icons/{base,base512}/``. Arquivos antigos em
``map/``, ``mask/``, ``flat/``, ``png/`` e ``svg/`` não são carregados.
"""

from pathlib import Path

NEW_PIPELINE = Path(__file__).resolve().parents[1] / "tools" / "build_aircraft_icons.py"


def main() -> None:
    print(f"Use o pipeline novo: python {NEW_PIPELINE}")


if __name__ == "__main__":
    main()
