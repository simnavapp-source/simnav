# Fontes de navegação do mapa (mundial)

## Fonte principal — X-Plane AIRAC local

Os dados navegais desenhados no mapa vêm da instalação local do X-Plane configurada
em `config.json` → `navdata`:

| Arquivo | Conteúdo | Uso no mapa |
| --- | --- | --- |
| `Custom Data/earth_nav.dat` | VOR, NDB, ILS/DME etc. | VOR/NDB |
| `Custom Data/earth_fix.dat` | waypoints/fixos mundiais | Waypoints |
| `Custom Data/earth_awy.dat` | segmentos de aerovia com FL mín/máx | Aerovias (High/Low/All) |
| `Global Scenery/.../apt.dat` | aeroportos e pistas | Aeroportos |

A cobertura é **mundial** e independe da rota do plano. O ciclo atual é lido do
cabeçalho dos arquivos e exibido em Configurações/AIRAC.

### Licença
Os arquivos atuais são fornecidos por Laminar Research/Navigraph (o cabeçalho do
AIRAC instalado indica `Copyright (c) 2026 Navigraph, Datasource Jeppesen
ForeFront`). São dados licenciados para uso com o X-Plane; **não são
redistribuídos por este projeto**. O SimNav apenas lê os arquivos da instalação
do usuário. Versões históricas geradas pela comunidade eram GPL; mesmo assim, o
cabeçalho original deve ser preservado e não há cópia dos `.dat` neste repositório.

### LAN e base importada (modo offline)

A fonte padrão é o servidor na rede: o tablet abre o endereço do PC e usa a base
do simulador instalada nele. O PC continua sendo a única fonte dos dados
licenciados do usuário. Se o servidor for outro computador da rede, a leitura é
a mesma, via LAN.

Quando o dispositivo fica sem o servidor (por exemplo, o tablet na rua), o
usuário pode importar manualmente os arquivos que já possui:

* `earth_nav.dat`, `earth_fix.dat`, `earth_awy.dat` e `apt.dat`;
* a pasta `CIFP/<ICAO>.dat`;
* ou um `.zip` com esses arquivos.

A importação grava em `navdata/imported/`, no dispositivo onde o servidor está
rodando, e não é enviada para nenhum servidor do SimNav. O diretório está no
`.gitignore`. O ciclo é lido do cabeçalho dos `.dat`; sem ciclo identificável, a
validade é contada em 28 dias a partir da importação. O app avisa quando a base
local vence e volta a usar a LAN automaticamente quando o servidor está
disponível.

Resolução da fonte (`config.json → navdata.source`):

| Valor | Comportamento |
| --- | --- |
| `auto` (padrão) | Base do simulador/servidor; sem ela, base importada. |
| `imported` | Força a base importada (modo offline/teste). |

O usuário é responsável por possuir a licença da base importada. O SimNav não
fornece, não vende, não baixa e não redistribui dados licenciados.

## Complementos locais

- **OurAirports** (`cache/ourairports/*.csv`): aeroportos para busca/detalhes;
  dados de domínio público publicados pelo projeto OurAirports.
- **FIR/UIR** (`simnav/static/data/fir-uir.json`): 110 feições, licença MIT,
  derivado de EUROCONTROL ATM Atlas e FAA open data (ver README ao lado).

## Pré-processamento e consulta

`python scripts/build_nav_tiles.py` lê os quatro arquivos uma vez e grava em
`cache/navgrid_<signature>.pkl` um índice em grade de 5° por camada. O backend
carrega esse índice no startup e `/api/navdata/geo` visita apenas as células que
interceptam o bbox atual do mapa; os resultados são mantidos num cache LRU de 64
entradas. Quando os arquivos AIRAC mudam, a assinatura muda e o índice é
reconstruído automaticamente.

Cada segmento de aerovia expõe `airway`, `fix1`, `fix2`, `min_fl`, `max_fl`,
`high`, `direction` e as coordenadas dos extremos. O campo `direction` vem da
coluna 7 do formato XP AWY1101: `N` (no directional restriction) vira
`two-way`; `F` (forward, permitido apenas de `fix1` para `fix2`) vira
`one-way`. O filtro High/Low/All é derivado do identificador/FL mínimo.

Esses mesmos segmentos alimentam a expansão de rotas manuais: ao encontrar
`ESBOD UZ31 UTLOT`, o backend percorre o grafo da aerovia no AIRAC e insere os
fixos intermediários com `via = UZ31` (`ILPAV → OPKIL → UDIGI → ETEGO → ESGAS`
no ciclo 2611). Sentidos `one-way` são respeitados; quando não há caminho, a
rota mantém o trecho direto e informa o fato no campo `note`. Marcadores ATC
`SID`/`STAR` escritos na linha da rota são ignorados — procedimentos reais são
inseridos pela aba Procedimentos. O navlog do SimBrief já vem expandido e não
passa por essa etapa.

> Aviso: dados AIRAC não são certificados para navegação real. Use apenas como
> referência de simulação.
