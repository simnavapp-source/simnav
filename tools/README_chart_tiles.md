# Cache local de cartas AISWEB

Os PNGs em `simnav/static/chart_tiles/` são gerados uma vez a partir dos
GeoTIFF oficiais da DECEA:

```
https://geoaisweb.decea.mil.br/src/geotiffs/<FOLHA>.tif
```

A georreferência de cada pixel vem das próprias tags GeoTIFF oficiais
(`ModelPixelScale`/`ModelTiepoint` ou `ModelTransformation`, mais a zona UTM
em `ProjectedCSTypeGeoKey`). O bbox do WMS em `app.js` não é usado para
posicionar a carta — ele serve somente ao fallback GetMap ao vivo. As listas
de folhas vêm do `app.js`; a lista de ARC vem do `GetCapabilities` do
GeoAISWEB.

## Gerar / atualizar

```powershell
python tools/build_chart_tiles.py --groups rea,reh,enrcl,enrch,wac,arc
```

- `--work` define onde os `.tif` temporários ficam (fora do projeto).
- `--zoom-min` controla o início da pirâmide (padrão 3). O teto é por grupo,
  igual ao provedor público: REA/REH/ARC até z13; WAC/ENRC até z11.
  `--zoom-max` sobrescreve todos os grupos se precisar.
- O comando grava `manifest.js` e `manifest.json` em `simnav/static/chart_tiles/`.
- Cada grupo é gerado em um diretório temporário e só substitui o anterior
  depois que todas as folhas terminam; se falhar, o grupo anterior permanece.
- Folhas sobrepostas são compostas em ordem de área (maiores primeiro): a folha
  menor tem prioridade, como na carta oficial. A transparência de uma folha
  nunca apaga o que a folha vizinha desenhou.
- Todas as cartas locais (WAC, ENRC, REA/REH e ARC) usam `BORDER_CONSTANT`:
  fora da georreferenciação real da folha o PNG fica transparente, deixando a
  folha vizinha ou o OSM de base aparecer. Isso evita os retângulos opacos que
  apareciam quando a borda era replicada. Nos GeoTIFFs ARC há margens `nodata`
  oficiais dentro da própria folha; elas continuam transparentes, exatamente
  como no NexAtlas. A geração da ARC foi refeita com essa borda; o diretório
  anterior permanece como `.arc.old` até a substituição atômica terminar.
- O remap é feito em um único passe RGBA sobre um recorte pequeno do TIFF e a
  compressão PNG roda em paralelo; isso evita o gargalo de amostrar o TIFF
  inteiro para cada tile.

O seletor de mapa base inclui WAC, ENRC L/H, ARC e Corredores visuais. O
aplicativo carrega `chart_tiles/manifest.js` antes de `app.js`. Para cada
tile, `applyBasemap()` usa o PNG local quando ele existe no manifesto; fora da
cobertura (fora do Brasil, por enquanto) ele monta o `GetMap` WMS oficial com
`256×256` e uma única folha, mantendo o fallback sem novo provedor, sem chave e
sem proxy.

O `GetMap` usa **sempre `EPSG:4326` com bbox em graus**: o GeoAISWEB publica as
folhas somente nessa projeção; bbox em metros com `srs=EPSG:3857` devolve PNG
transparente e era a causa dos quadrados vazios no fallback. A prévia e as
miniaturas seguem a mesma regra.

As URLs dos tiles locais levam `?v=<token>`. Na instalação o token vem do campo
`version` do manifesto (hash do índice do pacote); em desenvolvimento usa o
`AISWEB_TILE_VERSION` do `app.js`. A versão também entra no `<script>` de
`index.html`; sem esse cache-bust o navegador reaproveita os tiles antigos.

## Pacote do instalador

O `simnav/static/chart_tiles` de desenvolvimento guarda os PNGs nativos (mais
de 5 GB). O `tools/build_chart_pack.py` gera a versão embutida com os **mesmos
tetos de zoom** do desenvolvimento (WAC/ENRC z11, REA/REH/ARC z13), converte
para WebP qualidade 95, remove tiles 100% transparentes e concatena tudo em
`tiles.pack` + `tiles.index.json`. O `build_app.py` copia apenas o manifesto, o
`blank.png`, o pacote e o índice: a instalação e a atualização deixam de copiar
centenas de milhares de arquivinhos no Windows.

O pacote é servido por `/chart_tiles/{grupo}/{z}/{x}/{y}.webp`
(`simnav/chart_tiles_pack.py`) com `Cache-Control: immutable`. Sem o pacote
(desenvolvimento), o `StaticFiles` continua servindo os PNGs normalmente.
