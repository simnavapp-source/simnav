# Vetores DECEA pendentes — apanhado para consulta rápida

Este é o bloco de texto "quando der erro, a resposta já está aqui". Ele registra
**onde a carta existe mas o vetor não**, e vice-versa. Atualizado em 06/12/2026.
Nada aqui é inventado: só o que foi conferido no GeoAISWEB oficial
(`https://geoaisweb.decea.mil.br/geoserver/ows`, WMS/WFS) e nos GeoTIFF de
`https://geoaisweb.decea.mil.br/src/geotiffs/<FOLHA>.tif`.

## Regra rápida

- **Carta (WMS/GeoTIFF) ≠ vetor (WFS).** A carta desenha o corredor; o Autoroute
  precisa do WFS `CV_REA_*` / `CV_REH_*` com portões, `rumoa_to_b`, `rumob_to_a`
  e faixas para calcular a sequência.
- Sem WFS publicado, o app **não deduce** rumo por coordenadas, não inventa
  portão e não usa o grafo de outra folha. O waypoint clicado entra na coordenada
  exata como primeiro ponto da rota.
- Snap para navdata AIRAC é só IFR. Em VFR o clique na carta é sempre exato: os
  fixos REA/REH impressos não estão na navdata (foi assim que apareciam COVED /
  BH053 no lugar do portão de Itaúna).

## Terminais sem vetor publicado (carta existe)

| Terminal | Carta oficial disponível | O que falta | Comportamento no app |
|---|---|---|---|
| Belo Horizonte REA (WH) | `ICA:CCV_REA_WH_BELO_HORIZONTE` | WFS `CV_REA_*` não encontrado | Sem detecção por aeroporto; janela avisa escolha manual; clique no mapa entra exato |
| Belo Horizonte REH (WH) | `ICA:CCV_REH_WH_BELO_HORIZONTE` | WFS `CV_REH_*` não encontrado | Igual acima |
| São Paulo XP2 | `ICA:CCV_REA_XP2_SAO_PAULO` | WFS `CV_REA_*` não encontrado | XP2 é folha menor da XP1 (que sim tem vetor); XP2 fica só como carta |

## Vetor existe, mas falta carta/tile local

| Terminal | WFS oficial | O que falta | Comportamento no app |
|---|---|---|---|
| Londrina REA | publicado | WMS CCV e tile local | Catálogo ativo, `layer: null` |
| Ribeirão Preto REA | publicado | WMS CCV e tile local | Catálogo ativo, `layer: null` |
| Vitória REH | — | `ICA:CCV_REH_XR_VITORIA` não existe | `layer: null`; nada é inventado |

## Outros casos conhecidos

- **Tocantins / Palmas:** só publica CAP/CNAV. Não há folha REA/REH nem vetor.
- **WJ2 – Rio de Janeiro (REH):** 111 trechos oficiais **sem** `rumoa_to_b` e
  `rumob_to_a`. O Autoroute não gera caminho nessa folha; nenhum rumo é deduzido
  das coordenadas.
- **Londrina/Ribeirão Preto** têm arestas, mas sem carta local o overlay vetorial
  não aparece sobre o papel — o dado continua no catálogo para a rota.

## Posições visuais de Belo Horizonte (Itaúna / Sinuoso)

A AIC N 81/2024 (HTML oficial em `https://aisweb.decea.mil.br/eaip/.../AIC-pt-BR.html`, item 3.2 NOTA 1) deixa claro que as **referências visuais** dos corredores de BH servem só para identificação visual: o texto HTML **não publica coordenadas** desses pontos. As coordenadas de "Itaúna posição visual" e "Itaúna centro da cidade" só aparecem no **anexo PDF** (`./documents/Root_Wepub/Charts/AIC/AIC-N 81_24.pdf`) ou na carta impressa. Como PDF está fora das fontes permitidas, o app **não inventa** esses rótulos nem essas coordenadas.

Também não há WFS `CV_REA_*` / `CV_REH_*` para BH que exponha esses pontos (só os WMS `ICA:CCV_REA_WH_BELO_HORIZONTE` e `ICA:CCV_REH_WH_BELO_HORIZONTE`). O `GetCapabilities` WFS da DECEA está acessível em 06/12/2026, mas a varredura das 26 folhas publicadas não encontrou camada vetorial para BH.

**O que o card do clique mostra hoje**, com fonte explícita em cada linha:

- coordenadas do clique (rótulo “Coordenadas”), que entram na rota como `DDMM.MMN/DDDMM.MMW` (`coordRouteToken`);
- pontos oficiais de corredor próximos (vetores DECEA já instalados);
- aeroportos, navaids e fixos do AIRAC local (`/api/navdata/geo`), incluindo o fixo `KOVED` (o instalado não é `COVED`);
- aeroportos brasileiros do OurAirports (`static/data/airports-nearby.json`), incluindo `SJXA` — Clube de Aviação de Itaúna.

`SSDK` aparece no AIRAC como "Fazenda Vista Alegre" e no OurAirports como "São Pedro"; as duas linhas são honestas sobre a origem e não foram reconciliadas à mão. Heliportos e aeródromos fechados são filtrados para não poluir a escolha. Nenhuma opção entra na rota sem clique explícito; em VFR não há snap para fixo IFR distante.

Quando a escolha é a coordenada, o **identificador do waypoint na rota é a própria coordenada** — por exemplo `2002.334S04429.250W` — e não `WP001`/`PMAP1`. Isso vale no editor, no texto enviado ao backend, no OFP e no SimBrief. `WP001` sobrevive apenas como `name`/apelido local no mapa; o controle recebe a coordenada. Escolher a mesma coordenada duas vezes avisa “Ponto já está na rota.” e não duplica o ponto.

**Gestos do mapa:** segurar o botão esquerdo (ou o toque, no Android) abre a janela “Escolher ponto da rota”, que é flutuante e arrastável pelo título: o mapa continua movimentável enquanto ela está aberta e ela só fecha em Cancelar, Inserir na rota ou Salvar. Um clique curto continua abrindo só as opções do ponto. O botão direito abre o menu com “Inserir ponto no trecho”, snap, fechar e “Salvar como ponto de usuário”. Pontos de usuário ficam apenas no catálogo local (`simnav.userPoints.v1`) com ident, nome, lat/lon e observação livre; a observação nunca entra na rota e nenhum desses pontos é tratado como dado oficial DECEA.

## Como conferir de novo (fonte obrigatória)

1. `GetCapabilities` em `https://geoaisweb.decea.mil.br/geoserver/ows?service=WFS&version=1.1.0&request=GetCapabilities`
   e procurar `CV_REA_*` / `CV_REH_*` da folha.
2. `GetFeature` com `typeName=<camera:layer>&outputFormat=application/json`.
3. Se aparecer um `typeName` novo, reconstruir o catálogo com **uma feição
   compacta por linha do WFS** (`n,t,g,a,an,b,bn,br,lo,hi,rb,w`), sem criar ponto
   nem portão que não exista no `GetFeature`. A lista `gates` recebe apenas nome
   publicado como portão: tabela oficial da carta (casada por coordenada) ou
   linha `nome = "Portão ..."` do próprio WFS. Validar com
   `node tests/corridor_nacional.test.js`, `node tests/corridor_vfr.test.js` e
   `node tests/corridor_click_card.test.js`. Não usar PDF, chave, proxy no app,
   provedor novo, `/api/wms/` nem `tiles.nexatlas.com`.

## Cobertura instalada hoje

26 catálogos oficiais em `simnav/static/corridor_vectors.js` (23 folhas REA +
3 folhas REH), 793 feições compactas (linhas do WFS, sem portão sintético),
654 pontos, 695 arestas, 123 portões publicados. Hash do
arquivo:
`36179BBF85D060A2087E02A8BE20C07DB760EE3BD3D136F3819C6E67BA615BD6`.

Cada ponto tem `gate: true` somente quando o nome consta em `gates` — a tabela
oficial da carta (XP1/XP2/REH-SP, casada por coordenada) ou as linhas
`nome = "Portão ..."` do próprio WFS. Fixos como Capivari, Atibaia, Través
Americana, Través Jarinu e Perus ficam como **Posição visual** e nunca entram
no seletor como portão. Folhas sem portão publicado (WN-MANAUS, REH WJ2-Rio)
usam as posições visuais como entrada/saída, sem inventar nome de portão.
