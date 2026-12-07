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

## `airspaces-br.json`

Snapshot dos espaços aéreos brasileiros, gerado por
`scripts/build_airspaces_br.py` a partir do WFS oficial do DECEA GeoAISWEB:

- Geoserviço: https://geoaisweb.decea.mil.br/geoserver/ows
- Camada: `ICA:airspace`
- Tipos incluídos: FIR, UIR, UTA, CTA, TMA, CTR, ATZ, P, R, D, ADIZ, setores
  ATC, AMA e outras áreas publicadas.
- Campos normalizados por feição: `p` (tipo), `id` (ident), `n` (nome),
  `lo`/`hi` (limites vertical inferior/superior), `fir`, `mil`, `lv`, `e`
  (emenda) e `b` (bbox).

A geometria é simplificada (tolerância padrão de 0,0012°) para desenho no mapa.
Não substitui o AIP-Brasil, as cartas ENRC/ARC ou os NOTAM. A base pública do
GeoAISWEB não traz a classe ICAO A-G (`codeclass` vem nulo em 100% das feições);
por isso o app mostra "não publicada nesta camada" em vez de inventar a classe.

Fonte: Departamento de Controle do Espaço Aéreo - DECEA.
