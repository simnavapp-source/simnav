# Relatório — cartas AIP da Europa

> **Documento final da região.** Este é o relatório apresentado a quem for usar o SimNav. Cada país/território validado foi registrado aqui no mesmo ato em que catálogo, conector, testes e snapshot foram atualizados.
>
> **Última atualização:** 2026-12-01 — **CONCLUÍDO**  
> **Escopo:** Europa continental, ilhas, microterritórios e territórios europeus presentes no catálogo, incluindo transcontinentais e dependências da Coroa.  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Aplicar à Europa o mesmo processo usado na América do Sul, América Central e América do Norte:

1. validar o que já funciona sem refazer;
2. pesquisar e implementar o que faltar;
3. corrigir classificações desatualizadas;
4. preservar integralmente o que foi aprovado: voo contínuo, mira centralizada, centralizador travado no zoom, régua opcional, tiles e CSS originais do Leaflet, AISWEB, WMS, PNGs locais, gerador/cache de tiles, os 5 perfis de `config.json` e o `fuel30`.

Não houve commit, push, PR ou review. O mapeamento de telemetria MSFS/FS2020 continua guardado para trabalho futuro.

---

## 2. Como ler os estados

| Estado | Significado |
|---|---|
| `available` | Conector público, sem login, com cartas por aeródromo. |
| `partial` | Há fonte oficial e conector, mas com limitação de cobertura. |
| `cataloged` | Fonte pública verificada, mas sem consulta por carta (bloqueio técnico ou PDF monolítico). |
| `unavailable` | Sem fonte oficial pública e operacional integrável sem autenticação. |

---

## 3. Resultado da região

| Estado | Entradas | Observação |
|---|---:|---|
| `available` | **36** | Cartas por aeródromo, servidas ao vivo pelo proxy local. |
| `partial` | **2** | Rússia (cobertura limitada do OpenNav) e Chipre (só VFR público). |
| `cataloged` | **5** | Países Baixos, Grécia, Lituânia, Gibraltar e Malta. |
| `unavailable` | **13** | Exigem login/assinatura ou não têm AIP própria. |
| **Total** | **56** | Europa + transcontinentais + dependências da Coroa. |

Somando à América do Sul, América Central e América do Norte, o catálogo global ficou com **249 entradas**: 104 `available`, 23 `partial`, 8 `cataloged` e 114 `unavailable`.

---

## 4. O que já funcionava e foi revalidado ao vivo

Todos os conectores abaixo responderam em 2026-12-01, com URL de amostra permitida pelo proxy local:

| País | ICAO testado | Cartas | Conector |
|---|---|---:|---|
| Albânia | LATI | 18 | `al_albcontrol` |
| Arménia | UDYE | 12 | `am_armats` |
| Áustria | LOWW | 36 | `lo_austrocontrol` |
| Bósnia e Herzegovina | LQSA | 29 | `ba_bhansa` |
| Bélgica e Luxemburgo | EBBR | 60 | `eb_skeyes` |
| Chéquia | LKPR | 31 | `cz_rlp` |
| Alemanha | EDDF | 138 | `de_dfs` |
| Dinamarca | EKCH | 93 | `dk_naviair` |
| Estónia | EETN | 17 | `ee_eans` |
| Espanha | LEMD | 49 | `es_enaire` |
| Finlândia | EFHK | 48 | `ef_ais` |
| Ilhas Faroé | EKVG | 45 | `dk_naviair` |
| França | LFPG | 137 | `fr_sia` |
| Geórgia | UGTB | 22 | `ge_airnav` |
| Gronelândia | BGGH | 38 | `dk_naviair` |
| Hungria | LHBP | 33 | `hu_hc` |
| Islândia | BIKF | 52 | `is_avians` |
| Cazaquistão | UAAA | 58 | `kz_ans` |
| Portugal | LPPT | 29 | `lp_nav` |
| Letónia | EVRA | 10 | `lv_lgs` |
| Montenegro | LYPG | 19 | `rs_smatsa` |
| Noruega | ENGM | 118 | `en_avinor` |
| Polónia | EPWA | 38 | `ep_pansa` |
| Roménia | LROP | 28 | `ro_romatsa` |
| Sérvia | LYBE | 30 | `rs_smatsa` |
| Suécia | ESSA | 48 | `es_lfv` |
| Eslováquia | LZIB | 32 | `sk_lps` |
| Reino Unido | EGLL | 62 | `uk_nats` |
| Kosovo | BKPR | 29 | `xk_kans` |
| Rússia | UUEE | 60 | `opennav` (arquivos locais) |

### Correções feitas em conectores existentes

- **Noruega (`en_avinor`):** a Avinor aposentou o índice `Index/155`; o endereço atual é `Index/156`. O provider passou a usar o novo índice e, se o `config.json` ainda apontar para o antigo, cai automaticamente no endereço público atual. Sem isso, a Noruega devolvia 0 cartas com HTTP 403.
- **Alemanha (`de_dfs`):** o provider já retornava 138 cartas para EDDF, mas o host `aip.dfs.de` não estava no allow-list padrão do proxy. O host foi incluído nos defaults de `config.py`; `ChartService` continua unindo a lista padrão à do `config.json`.
- **Arménia (`am_armats`):** UDZZ e UDGS não têm página AD 2 no portal; o aeródromo de teste correto é UDYE, com 12 cartas.
- **Roménia (`ro_romatsa`):** LROP retornava 28 cartas públicas, mas o catálogo tinha `auth_required: true`. Corrigido para `false`.

---

## 5. Novos conectores implementados

Quatro países que constavam como `unavailable` tinham fonte pública real e passaram a `available`.

### 5.1 Irlanda — `ei_airnav` (`available`)

- **Fonte:** AirNav Ireland / IAA AIS, eAIP público.
- **Portal:** `https://www.airnav.ie/air-traffic-management/aeronautical-information-management`
- **Edição vigente:** descoberta pelo primeiro link AIRAC da página de AIM; em 2026-12-01 era `2026-11-26-AIRAC`.
- **Páginas:** `eAIP/EI-AD-2.<ICAO>-en-IE.html`, com PDFs em `graphics/eAIP/`.
- **Validação:** EIDW **43 cartas**, EICK **30**, EINN **14**; amostra de PDF servida pelo proxy local.
- **Classificação anterior:** `unavailable` por login. Estava errada: o eAIP é público, sem conta.

### 5.2 Bielorrússia — `by_ban` (`available`)

- **Fonte:** BAN — Belarus AIS, eAIP público.
- **Portal:** `https://www.ban.by/en/aeronautical-information-aip/amdt`
- **Edição vigente:** `Belarus261001`; páginas `UM-AD-2.<ICAO>-en-GB.html` e PDFs em `graphics/eAIP/`.
- **Validação:** UMMS **26 cartas** (12 IAC, 4 SID, 4 STAR, ADC, AOC, AGMC, PDC, VAC, OTHER).
- **Classificação anterior:** `unavailable`, `auth_required: true`. Estava errada: consulta HTML/PDF é pública.
- **Ressalva:** o próprio portal declara que a cópia HTML é informativa; a consulta operacional deve usar o pacote oficial. O SimNav apenas indexa as cartas publicadas.

### 5.3 Eslovénia — `si_aim` (`available`)

- **Fonte:** Slovenia Control — AIM, eAIP público.
- **Portal:** `https://aim.sloveniacontrol.si/aim/eAIP/`
- **Edição configurada:** `Operations/2026-11-04`, com páginas `LJ-AD-2.<ICAO>-en-GB.html` e PDFs em `graphics/eAIP/`.
- **Validação:** LJLJ **28 cartas** (8 SID, 7 STAR, 7 IAC, 2 AOC, 2 PDC, ADC, VAC).
- **Classificação anterior:** `unavailable` por falha TLS/403 no índice. Estava errada: as páginas e PDFs são públicos; a falha era de cadeia de certificados no cliente, não de autenticação.
- **Manutenção:** a raiz da edição fica em `config.py` e deve ser avançada a cada AIRAC.

### 5.4 Macedónia do Norte — `mk_mnav` (`available`)

- **Fonte:** M-NAV, eAIP público.
- **Portal:** `https://ais.m-nav.info/eAIP/Start.htm`
- **Índice:** `https://ais.m-nav.info/eAIP/current/en/tree_items.js` (menu JavaScript com um par descrição/PDF por carta).
- **Validação:** LWSK **11 cartas** (4 IAC, 2 SID, 2 AOC, ADC, STAR, PDC).
- **Classificação anterior:** `unavailable` porque o catálogo apontava para o portal corporativo `m-nav.mk`, não para o eAIP operacional.

### 5.5 Dependências da Coroa — `uk_nats` (`available`)

Guernsey, Jersey e Ilha de Man não têm AIS própria: a publicação é feita pela NATS no eAIP do Reino Unido. As três entradas passaram de `unavailable` para `available`, com prefixos ICAO próprios:

| Território | ICAO | Cartas | Entrada |
|---|---|---:|---|
| Guernsey | EGJB | 25 | `GG` — `EGJB` |
| Jersey | EGJJ | 47 | `JE` — `EGJJ` |
| Ilha de Man | EGNS | 13 | `IM` — `EGNS` |

O Reino Unido continua atendendo `EGLL` com 62 cartas. Os prefixos exatos evitam que o catálogo devolva a entrada genérica do Reino Unido para esses três aeródromos.

### 5.6 Parser partilhado

Os eAIPs de Irlanda, Bielorrússia, Eslovénia e Macedónia usam tabelas em que a descrição e o link PDF podem estar em linhas separadas. O novo `simnav/charts/providers/eu_table.py` classifica a carta pela descrição (ADC, PDC, AGMC, AOC, SID, STAR, IAC, VAC, MIN), ignora emendas AIP e resolve o URL relativo. Os quatro providers novos reutilizam esse parser.

---

## 6. Fontes públicas verificadas, mas sem consulta por carta (`cataloged`)

| País | Fonte | Por que não há conector |
|---|---|---|
| Países Baixos | `https://eaip.lvnl.nl/` | eAIP público e completo, mas o host aplica desafio Cloudflare (`cf-mitigated: challenge`) a clientes não interativos. O proxy recebe 403. |
| Grécia | `https://aisgr.hasp.gov.gr/` | PDFs AD 2 públicos por aeródromo, mas a raiz do portal devolve 403 Access Denied e não há índice de cartas separadas. |
| Lituânia | `https://www.oronavigacija.lt/a1/aip/` | eAIP e PDFs indexados publicamente, mas o host aplica desafio Cloudflare a clientes não interativos. |
| Gibraltar | `https://www.gibraltar.gov.gi/civil-aviation/gibraltar-aeronautical-information-publication` | AIP e carta combinada `LXGB-Gibraltar-Combined.pdf` públicas, mas sem índice de cartas por tipo. |
| Malta | `https://www.transport.gov.mt/aviation/air-navigation-services-aerodromes/aeronautical-information-publication-3764` | Emendas AIP em PDF contêm ADC/APDC/IAC de LMML, mas não há URLs avulsas por carta. |

Nenhum desses países recebeu conector sobre fonte não operacional. A classificação `cataloged` registra a fonte oficial sem prometer cartas por aeródromo.

---

## 7. Fontes que exigem autenticação (`unavailable`)

| País | Situação |
|---|---|
| Bulgária | AIP no portal B-FLIP (`https://b-flip.bulatsa.com/publications/aip/home`) exige login/registo; a API de publicações responde 403 a pedidos anónimos. |
| Suíça | AIP/cartas AD no Skybriefing (`https://www.skybriefing.com/en/aip`) exigem Login/Register; páginas públicas de ENR/AIC não substituem as cartas AD. |
| Croácia | AIM Portal (`https://aim.crocontrol.hr/`) exige registo/encomenda e API autenticada; os links antigos de eAIP/VFR foram retirados em 31-DEC-2025. |
| Itália | eAIP da ENAV exige registo/login gratuito; não há URLs anónimas de cartas AD. |
| Moldova | Portal AIM (`https://aim.moldatsa.md/`) com registo/login; não foi confirmado índice público de cartas. |
| Turquia | DHMI exige assinatura para as seções ENR/AD, AIP AMDT/SUP e download; só o AISPR_TR.pdf é público. |
| Ucrânia | eAIP redireciona para autenticação; as tarifas públicas indicam assinatura anual. Emendas PDF públicas não formam índice AD 2 completo. |
| Azerbaijão | Não foi confirmado endpoint público oficial com índice AD 2; rotas antigas retornam 404 e serviços de terceiros exigem registo. |

## 8. Territórios sem AIP própria (`unavailable`)

| Território | Fundamento |
|---|---|
| Andorra | Não tem AIS nacional nem aeródromo civil com código ICAO; a operação usa aeroportos de França/Espanha. |
| Liechtenstein | Não tem aeroporto civil nacional nem AIP própria; o domínio antigo `lba.li` redireciona para `liemobil.li`. |
| Mónaco | Não tem AIP nacional; o heliporto LNMC está sob autoridade francesa, mas não foi confirmada página AD 2 no eAIP vigente. |
| San Marino | Não tem AIP nacional; a cobertura prática é italiana (LIPR — Rimini). |
| Santa Sé (Vaticano) | Não tem AIP civil nacional nem aeroporto civil próprio; referências práticas são LIRF/LIRC. |

## 9. Limitações declaradas

- **Rússia (`partial`, `opennav`):** as cartas são servidas por arquivos locais do OpenNav, não por um portal oficial russo. A cobertura é limitada e não representa todos os aeródromos do país. UUEE devolve 60 cartas.
- **Chipre (`partial`, sem conector):** há cartas VFR públicas para LCLK/LCPH/LCCC e emendas AIP em PDF, mas não foi localizado um eAIP AD 2 com cartas instrumentais indexáveis.
- **Países Baixos, Grécia e Lituânia:** a fonte é pública no navegador, mas o acesso automatizado é bloqueado por WAF/Cloudflare. Não foi usado navegador headless nem contorno de proteção.
- **Eslovénia:** a raiz da edição é fixa em `config.py` e precisa ser avançada a cada AIRAC.
- **Bielorrússia:** o portal declara a versão HTML como informativa; o SimNav não substitui a consulta operacional oficial.

---

## 10. Testes e integridade

- `tests/test_charts.py`: **199 passed**, incluindo contratos novos para `eu_table`, `by_ban`, `si_aim`, `mk_mnav` e `ei_airnav`.
- `tests/test_catalog.py` + `tests/test_charts.py`: **257 passed**.
- Amostras PDF dos quatro conectores novos: EIDW 799.316 bytes, UMMS 2.860.207, LJLJ 1.071.061 e LWSK 209.971, todas `200 application/pdf` com assinatura `%PDF-`.
- Bateria completa: **425 passed, 29 failed, 1 warning, 11 subtests passed**. Todas as falhas são de ambiente, não de cartas: testes Playwright não tinham o servidor local `127.0.0.1:8000` no ar; os testes Node apontam para `E:\Projetos\simnav` e cobram comportamentos antigos de magenta/halo; e permanecem os casos antigos de `weather.py` e `test_navdata.py`. A suíte de cartas/catálogo passou integralmente (257/257).
- `config.json` foi restaurado ao hash autoritativo de 5 perfis após os testes.
- `COBERTURA_CARTAS.md` regenerado: **249 entradas, 126 funcionais (104 `available` + 22 `partial` com conector), 114 `unavailable`, 8 `cataloged`, 1 `partial` sem conector**.
- Nada foi commitado, pushed, em PR ou enviado para review.

---

## 11. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-01 | Validação ao vivo dos 30 conectores europeus já ativos. |
| 2026-12-01 | Correção do índice da Noruega (155 → 156) e do allow-list da Alemanha. |
| 2026-12-01 | Implementação de `ei_airnav`, `by_ban`, `si_aim` e `mk_mnav`. |
| 2026-12-01 | Guernsey, Jersey e Ilha de Man passaram a `available` via `uk_nats`, com prefixos próprios. |
| 2026-12-01 | Países Baixos, Grécia, Lituânia, Gibraltar e Malta classificados como `cataloged`. |
| 2026-12-01 | Catálogo, testes, `COBERTURA_CARTAS.md`, cronograma e snapshot sincronizados. |
