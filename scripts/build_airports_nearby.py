"""Gera o índice local de aeroportos brasileiros usado pelo card de clique.

Fonte: cache/ourairports/airports.csv (domínio público, já usado pela busca do
app). Nenhuma rede é consultada e nenhum dado é inventado: só latitudes,
longitudes, nomes, cidades e códigos presentes no CSV.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cache" / "ourairports" / "airports.csv"
TARGET = ROOT / "simnav" / "static" / "data" / "airports-nearby.json"


def build():
    rows = []
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            if (raw.get("iso_country") or "").strip() != "BR":
                continue
            try:
                lat = float(raw["latitude_deg"])
                lon = float(raw["longitude_deg"])
            except (KeyError, TypeError, ValueError):
                continue
            # No CSV do OurAirports o código ICAO brasileiro costuma vir em
            # gps_code (ex.: SJXA), enquanto ident é o ID interno (BR-1322).
            code = (raw.get("icao_code") or raw.get("gps_code") or
                    raw.get("ident") or "").strip()
            if not code:
                continue
            rows.append([
                code,
                (raw.get("name") or "").strip(),
                (raw.get("municipality") or "").strip(),
                round(lat, 6),
                round(lon, 6),
                (raw.get("type") or "").strip(),
            ])
    payload = {
        "source": "OurAirports · cache/ourairports/airports.csv",
        "country": "BR",
        "airports": rows,
    }
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with TARGET.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
    return len(rows)


if __name__ == "__main__":
    print("aeroportos indexados:", build())
