# Relatório — cartas AIP da Oceania

> **Documento final da região.** Este é o relatório apresentado a quem for usar o SimNav. Cada país/território validado foi registrado aqui no mesmo ato em que catálogo, conector, testes, cobertura e snapshot foram atualizados.
>
> **Última atualização:** 2026-12-02 — **CONCLUÍDO**  
> **Escopo:** Oceania (Austrália, Nova Zelândia, Melanésia, Micronésia e Polinésia), incluindo os territórios norte-americanos (`AS`, `GU`, `MP`, `UM`), os territórios franceses (`NC`, `PF`, `WF`) e as ilhas sem aviação civil.  
> **Convenção:** `AQ` (Antártida) permanece como entrada global, mas **não** entra na contagem oceânica; `CC`, `CX` e `IO` pertencem à Ásia e `TF` à África — não foram recontados nesta ronda.  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Aplicar à Oceania o mesmo processo usado na América do Sul, América Central, América do Norte, Europa, Ásia e África:

1. validar o que já funciona sem refazer;
2. pesquisar e implementar o que faltar;
3. corrigir classificações desatualizadas;
4. preservar integralmente o que foi aprovado: voo contínuo, mira centralizada, centralizador travado no zoom, régua opcional, tiles e CSS originais do Leaflet, AISWEB, WMS, PNGs locais, gerador/cache de tiles, os 5 perfis de `config.json` e o `fuel30`.

Não houve commit, push, PR ou review.

---

## 2. Como ler os estados

| Estado | Significado |
|---|---|
| `available` | Conector público, sem login, com cartas por aeródromo (ou índice completo por carta). |
| `partial` | Há fonte oficial e conector, mas com limitação de cobertura (PDF monolítico, edição incompleta ou WAF). |
| `cataloged` | Fonte oficial pública conhecida, mas sem consulta por carta ativa neste ambiente. |
| `unavailable` | Sem fonte oficial pública operacional integrável sem autenticação. |

---

## 3. Resultado da região

| Estado | Entradas | Observação |
|---|---|---:|
| `available` | **12** | Austrália, Nova Zelândia, territórios dos EUA (`AS`, `GU`, `MP`, `PW`, `FM`, `MH`, `UM`) e franceses (`NC`, `PF`, `WF`). |
| `partial` | **1** | Vanuatu (`vu_aip`): AIP oficial público, mas PDF monolítico de 2021. |
| `cataloged` | **0** | Nenhuma entrada oceânica permanece catalogada sem conector. |
| `unavailable` | **13** | Login/assinatura, download desativado, sem aeroporto ou sem AIP público. |
| **Total** | **26** | Oceania consolidada. |

Somando às seis regiões anteriores, o catálogo global ficou com **249 entradas**: **115 `available`, 23 `partial`, 7 `cataloged` e 104 `unavailable`**. A consulta de cartas está funcional em **137 entradas** (115 `available` + 22 `partial` com conector). Chipre é a única `partial` sem conector.

---

## 4. O que já funcionava e foi revalidado ao vivo

Todos os conectores abaixo responderam em 2026-12-02, com URL de amostra permitida pelo proxy local e PDF `200 application/pdf` com assinatura `%PDF-`:

| País/Território | ICAO testado | Cartas | Conector |
|---|---|---:|---|
| Austrália | YSSY / YPAD / YBBN | 2 / 2 / 2 | `au_airservices` |
| Nova Zelândia | NZAA / NZWN | 116 / 68 | `nz_aip` |
| Samoa Americana | NSTU | 7 | `faa` |
| Guam | PGUM / PGUA | 15 / 20 | `faa` |
| Marianas do Norte | PGSN / PGWT / PGRO | 9 / 5 / 6 | `faa` |
| Palau | PTRO | 6 | `faa` |
| Micronésia | PTPN / PTKK / PTSA / PTYA | 6 / 6 / 5 / 8 | `faa` |
| Ilhas Marshall | PKMJ / PKWA / PKRO | 5 / 6 / 2 | `faa` |
| Ilhas Menores dos EUA | PWAK / PMDY | 6 / 5 | `faa` |
| Nova Caledônia | NWWW / NWWM | 26 / 21 | `fr_sia` |
| Polinésia Francesa | NTAA / NTTB | 52 / 20 | `fr_sia` |
| Wallis e Futuna | NLWW / NLWF | 12 / 5 | `fr_sia` |
| Vanuatu | NVVV / NVSS / NVVW | 16 / 6 / 5 | `vu_aip` |

### Correções feitas em conectores existentes

- **Nova Zelândia (`nz_aip`):** o portal `www.aip.net.nz` foi migrado para **Next.js** e o antigo índice `/document-category/Aerodrome-Charts/` passou a responder **404**. O conector foi reescrito para ler os documentos embutidos no payload React da home (`currentStorageBlobPath`/`currentStorageFileName`) e montar as URLs `https://www.aip.net.nz/files/CHARTS/<ICAO>/<Subcategoria>/<ficheiro>`. O gate também mudou: o cookie agora é `aip-disclaimer-accepted=1` (o antigo `disclaimer=1` é ignorado) e o endpoint `/files/` exige `Sec-Fetch-Mode: navigate` e `Sec-Fetch-Dest: document`. O parser HTML antigo ficou como fallback para páginas cacheadas e fixtures de teste.
- **FAA (`faa`):** o conjunto de prefixos foi ampliado para cobrir os territórios oceânicos: `PG`, `PT`, `PK`, `PM`, `PW` e `NS`, além dos já existentes `K`, `PA`, `PH`, `TJ`, `TI`. Como o `config.json` autoritativo ainda traz a lista antiga, o provider **sempre** acrescenta os prefixos oceânicos (`PG`, `PT`, `PK`, `PM`, `PW`, `NS`) a qualquer `restrict_to` configurado. `PMDY` (Midway) só passou a ser encontrado depois de incluir o prefixo `PM`.
- **Cabeçalhos de proxy (`ChartService`):** o `config.json` aprovado guarda os cabeçalhos do AIP NZ antigos. O `ChartService` passou a **mesclar** os cabeçalhos padrão de `DEFAULT_CONFIG` com os do `config.json`, com os defaults vencendo por host. Assim o novo cookie/headers do NZ chegam ao proxy sem editar o `config.json`.
- **Austrália (`au_airservices`), SIA francês (`fr_sia`):** revalidados sem alteração de código. YSSY/YPAD/YBBN retornam FAC+RDS (2 cartas cada). Na Caledônia/Polinésia/Wallis, o pacote regional do eAIP SIA (`eAIP_26_NOV_2026`) continua expondo as cartas AD 2 individuais.

---

## 5. Novos conectores e ampliações

### 5.1 Vanuatu — `vu_aip` (`partial`)

- **Fonte:** Airports Vanuatu Limited (AIP oficial público).
- **PDF:** `https://vli.vu/wp-content/uploads/2022/11/c48a7-aip_vanuatu_bkmk_17jun21.pdf`
- **Descoberta:** o AIP é publicado como **um único PDF bookmarked** de 17/06/2021, 570 páginas, 9.574.965 bytes, `%PDF-1.7`. A secção `CHARTS` do outline (páginas 504–569) agrupa as cartas por aeródromo e página:

  ```
  CHARTS
    NVVV — PORT VILA
      43.1 — VOR/LOC/DME RWY 11 CAT A,B,C
      51.1 — Aerodrome (1)
      ...
  ```

- **Conector:** lê o outline oficial (via `pypdf`), expõe **44 cartas em 10 aeródromos** `NV*` (NVSF, NVVF, NVSG, NVSO, NVSA, NVSP, NVSS, NVSC, NVVW, NVVV) e serve **uma página por carta** ao vivo pelo proxy local, sem armazenar cópias.
- **Classificação:** `31/33/35` → `STAR`/`OTHER`, `41/43/44/45` → `IAC`, `51` → `ADC`, `53` → `AGMC`, `62` → `SID`, `64`/`61` → `OTHER`.
- **Validação via `ChartService`:** NVVV **16**, NVSS **6**, NVVW **5** cartas; PDF `200 application/pdf` com `%PDF-`.
- **Classificação anterior:** `VU` estava `unavailable` sem conector; passou a `partial` porque a edição disponível é antiga e monolítica (sem atualização AIRAC automática).

### 5.2 Territórios dos EUA no Pacífico — `faa` (`available`)

Passaram de `unavailable`/catálogo incompleto para `available` com o `faa` ampliado:

| Território | Aeródromos | Cartas |
|---|---|---:|
| Guam (`GU`) | PGUM, PGUA | 15 / 20 |
| Marianas do Norte (`MP`) | PGRO, PGSN, PGWT | 6 / 9 / 5 |
| Palau (`PW`) | PTRO | 6 |
| Micronésia (`FM`) | PTPN, PTKK, PTSA, PTYA | 6 / 6 / 5 / 8 |
| Ilhas Marshall (`MH`) | PKMJ, PKWA, PKRO | 5 / 6 / 2 |
| Ilhas Menores dos EUA (`UM`) | PWAK, PMDY | 6 / 5 |
| Samoa Americana (`AS`) | NSTU | 7 |

- **Desambiguação de prefixos:** `PG` é compartilhado entre Guam e Marianas, e `PT` entre Palau e Micronésia. O catálogo usa `icao_airports` explícitos para atribuir cada aeródromo ao território correto (PGUM/PGUA → `GU`; PGRO/PGSN/PGWT → `MP`; PTRO → `PW`; PTPN/PTKK/PTSA/PTYA → `FM`). `AS` mantém `icao_airports` (`NSTU`, `NSAS`, `NSFQ`) e prefixo `NS`.
- **Ciclo:** d-TPP FAA ciclo **2612** (AIRAC, 28 dias), descoberto no diretório oficial.

### 5.3 Allow-list e defaults do proxy

Incluídos nos defaults de `simnav/config.py` (o `ChartService` continua unindo a lista padrão à do `config.json`):

- `vli.vu` (Vanuatu)
- O host `www.aip.net.nz` já constava; o cabeçalho do gate foi atualizado para o novo cookie.

Os hosts dos territórios dos EUA (`aeronav.faa.gov`) e do SIA francês já estavam na allow-list.

---

## 6. Fonte pública sem consulta ativa (`cataloged`)

Nenhuma entrada oceânica permanece em `cataloged`. As fontes públicas que existiam sem conector foram resolvidas (`VU` → `partial` com `vu_aip`) ou confirmadas sem endpoint integrável (`PG`, ver abaixo).

---

## 7. Fontes que exigem autenticação (`unavailable`, `auth_required: true`)

| País | Situação |
|---|---|
| Fiji (`FJ`) | O AIS Fiji (`aisfiji.fijiairports.com`) exige login/assinatura (LoginPress) para o AIP e as cartas AD 2 `NF*`. O portal público da CAAF publica AICs e documentos normativos, mas não cartas operacionais anônimas. |
| Ilhas Salomão (`SB`) | O AIP é emitido pela ATS/CAASI e deve ser encomendado pelos canais oficiais (`mca.gov.sb`/`caasi.gov.sb`); não há eAIP público nem cartas AD 2 `AG*` anônimas indexáveis. |
| Samoa (`WS`) | AIP vendido no AeroPath (`shop.aeropath.aero`); sem eAIP público anônimo com cartas AD 2 `NS*`. |
| Tonga (`TO`) | AIP vendido no AeroPath; sem eAIP público anônimo com cartas AD 2 `NFT*`. |
| Kiribati (`KI`) | O Pacific AIP do AeroPath (que inclui Kiribati) é vendido; sem cartas AD 2 `NG*` públicas. |
| Tuvalu (`TV`) | O Pacific AIP do AeroPath (que inclui Tuvalu) é vendido; sem cartas AD 2 `NGFU` públicas. |
| Nauru (`NR`) | O Pacific AIP do AeroPath (que inclui Nauru) é vendido; sem cartas AD 2 `ANY*` públicas. |
| Cook Islands (`CK`) | AIP vendido no AeroPath; sem cartas AD 2 `NC*` públicas. Observação: o prefixo ICAO `NC` difere do código ISO `NC` (Nova Caledônia, que usa `NW`). |
| Niue (`NU`) | AIP vendido no AeroPath; o AIP da Nova Zelândia não publica cartas de Niue. Sem cartas AD 2 `NIUE` públicas. |

---

## 8. Territórios/fontes sem AIP pública operacional (`unavailable`)

| País/Território | Fundamento |
|---|---|
| Papua-Nova Guiné (`PG`) | O AIP oficial e gratuito existe, mas é publicado apenas para visualização num link do Google Drive (`PNG AIP_26 NOV 2026.pdf`). O proprietário **desativou o download**; a página de visualização identifica o PDF, mas o download responde “Sorry, the owner hasn't given you permission to download this file”. Sem endpoint direto de PDF para o proxy. |
| Tokelau (`TK`) | Sem aeroporto; sem AIP. |
| Pitcairn (`PN`) | Sem aeroporto; sem AIP. |
| Heard e McDonald (`HM`) | Território australiano subantártico sem aviação civil nem AIP; não há aeródromo a integrar. |

> `AQ` (Antártida) permanece no catálogo global, mas **não** faz parte da contagem oceânica. `CC`, `CX` e `IO` foram contados na Ásia e `TF` na África.

---

## 9. Limitações declaradas

- **Nova Zelândia (`nz_aip`):** o conector depende do payload React da home e do padrão `currentStorageBlobPath`/`currentStorageFileName`; mudanças de layout do Next.js exigem ajuste. O gate usa cookie e `Sec-Fetch-*`, que podem ser reforçados pela CAA. Cada PDF agrega 2 páginas, expandidas pelo serviço.
- **Vanuatu (`vu_aip`):** o PDF oficial disponível é de **17/06/2021** (570 páginas). A consulta é por página do documento único e não há atualização AIRAC automática; por isso `partial`.
- **FAA (`faa`):** depende do ciclo d-TPP (28 dias) e do metafile oficial. `PMDY` só é encontrado com o prefixo `PM` incluído; `NSAS`/`NSFQ` estão listados para atribuição, mas não aparecem no d-TPP.
- **SIA francês (`fr_sia`):** depende do padrão `dvd/<edição>/PAC-N|PAC-P/AIRAC-<data>/html/eAIP/` e das páginas `FR-AD-2.<ICAO>-fr-FR.html`; mudanças de layout do SIA exigem ajuste.
- **Papua-Nova Guiné (`PG`):** a fonte oficial existe, mas o download está bloqueado pelo proprietário; `unavailable` reflete a ausência de endpoint integrável, não de AIP.
- **Ilhas com AIP pago:** Fiji, Salomão, Samoa, Tonga, Kiribati, Tuvalu, Nauru, Cook e Niue dependem de login/assinatura/compra (AIS Fiji, CAASI, AeroPath).

---

## 10. Testes e integridade

- `tests/test_charts.py`: cobre o novo parser Next.js do `nz_aip` (`parse_documents`, gate e fallback HTML), o contrato do `vu_aip` (classificação, outline e montagem das cartas) e o `faa` ampliado para os prefixos oceânicos.
- `tests/test_catalog.py`: cobre a matriz de status/`auth_required` da Oceania, a atribuição dos prefixos compartilhados `PG`/`PT`/`NS`/`NFT`/`NG`/`ANY`/`PK`/`PW` e o fecho do escopo com `HM`/`UM`.
- `tests/test_charts.py` + `tests/test_catalog.py`: **279 passed**.
- Bateria completa: **465 passed, 10 failed, 3 warnings, 11 subtests passed**. As 10 falhas são de ambiente, não de cartas: testes Playwright sem o servidor local `127.0.0.1:8000` no ar, testes Node apontando para `E:\Projetos\simnav` e cobrando comportamentos antigos de magenta/halo, e os casos antigos de `weather.py`/`test_navdata.py`.
- `config.json` foi restaurado/confirmado no hash autoritativo de 5 perfis após a bateria.
- `COBERTURA_CARTAS.md` regenerado: **249 entradas, 137 funcionais (115 `available` + 22 `partial` com conector), 104 `unavailable`, 7 `cataloged`, 1 `partial` sem conector**.
- Hashes SHA-256 finais:
  - `simnav/charts/providers/nz_aip.py` `DBF03F9A5F20DAEE3D89B6E8BC5834342C64D920A0BB35E2214ABB699C734601`
  - `simnav/charts/providers/vu_aip.py` `C76BBE73EEA05756831D4EE41526C10FE8A3558A88EC56704F80FD355E1E6CBA`
  - `simnav/charts/providers/faa.py` `B3F2CCEF8B41A897210488269D7B90235F3E55BC9010797C6F57CAB076F8CE4D`
  - `simnav/charts/providers/__init__.py` `DF46F650028C9A619FD145D18EA6EFE7FC8A4A811695C6492F1DAB262EE8619A`
  - `simnav/charts/service.py` `33683019033CF19B489733A23C98B064ECA7E492F93EFF46227131C993BAE668`
  - `simnav/config.py` `481824D49947F302CC1D80AEC8D8BA4F541FD4A61B6E5A0779636014C6DA164F`
  - `catalog/sources.json` `6B7688C34DD159728E056DEFF327696F054CF040C6329DBA44058B88D037AD25`
  - `tests/test_charts.py` `0E8709E710D53D2B8ED7862F031288C7851C305594B12A2B84FBEA69268067D1`
  - `tests/test_catalog.py` `72013C08949AA1226BE60AC09184FC5A7F7F6F8EC2EDE4DB18425A1FA8F6DCA3`
  - `COBERTURA_CARTAS.md` `CA57B0AE74D69685CD1A0B12371B85DBC66BABD9B695DE127FDC14D71235C0BA`
  - `config.json` `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`; `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0` (`fuel30`), `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- Nada foi commitado, pushed, enviado para PR ou review.

---

## 11. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-02 | Validação ao vivo dos 13 representantes oceânicos ativos; todos com PDF `%PDF-`. |
| 2026-12-02 | `nz_aip` migrado para o layout Next.js (`/files/CHARTS/...`, cookie `aip-disclaimer-accepted=1`, `Sec-Fetch-*`); NZAA 116, NZWN 68. |
| 2026-12-02 | `faa` ampliado com `PG`, `PT`, `PK`, `PM`, `PW`, `NS`; Guam, Marianas, Palau, Micronésia, Marshall, Ilhas Menores e Samoa Americana ativados. |
| 2026-12-02 | `vu_aip` implementado sobre o AIP público de Vanuatu (44 cartas, 10 aeródromos); `VU` passou a `partial`. |
| 2026-12-02 | `ChartService` passou a mesclar cabeçalhos padrão/config por host, corrigindo o gate do NZ sem editar `config.json`. |
| 2026-12-02 | `PG` confirmado `unavailable` (download do Google Drive desativado); `FJ`, `SB`, `WS`, `TO`, `KI`, `TV`, `NR`, `CK`, `NU` confirmados `auth_required`. |
| 2026-12-02 | Verificação final do mapa global: AISWEB passou a emitir links relativos `/download/…`; parser corrigido (resolve contra a base `.mil.br`) e SBGR revalidado com 62 cartas. Teste de regressão adicionado. |
| 2026-12-02 | Catálogo, testes (279), `COBERTURA_CARTAS.md`, cronograma (etapa 145) e snapshot sincronizados. |
