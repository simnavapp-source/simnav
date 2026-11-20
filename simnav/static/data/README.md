# Dados geográficos locais

## `fir-uir.json`

GeoJSON simplificado de FIR/UIR mundial (110 feições), obtido de:

- Projeto: https://github.com/jaluebbe/FlightMapEuropeSimple (`static/flightmap_europe_fir_uir.json`)
- Licença do repositório: MIT
- Derivado de: EUROCONTROL ATM Atlas (`FirUir_NM.zip`, `FirUir_EAD.zip`) e FAA airspace boundary open data.

O arquivo é servido localmente para não depender de rede em tempo de voo. Cada
feição traz `AV_AIRSPAC` (designador), `AV_NAME`, `MIN_FLIGHT`, `MAX_FLIGHT` e
`UL_VISIBLE` (`lower`, `upper` ou `both`), usado para separar FIR de UIR.

A simplificação reduz a precisão das fronteiras; não é fonte certificada para
navegação.
