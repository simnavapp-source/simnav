# Relatório — cartas AIP da África

> **Documento final da região.** Este é o relatório apresentado a quem for usar o SimNav. Cada país/território validado foi registrado aqui no mesmo ato em que catálogo, conector, testes, cobertura e snapshot foram atualizados.
>
> **Última atualização:** 2026-12-02 — **CONCLUÍDO**  
> **Escopo:** África (Norte, Oeste, Centro, Leste, Sul e ilhas), com `FA` como registro autoritativo da África do Sul, `RE`/`YT` para Reunião e Mayotte e `TF` para as Terras Austrais e Antárticas Francesas.  
> **Convenção:** o catálogo usa `FA` para a África do Sul (prefixo ICAO e código já usado pelo conector/testes). A entrada duplicada `ZA`, sem conector, foi consolidada em `FA`. `TF` não reutiliza o prefixo ICAO `TF` (Antilhas Francesas).  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Aplicar à África o mesmo processo usado na América do Sul, América Central, América do Norte, Europa e Ásia:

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
|---|---:|---|
| `available` | **24** | Cartas por aeródromo/por carta, servidas ao vivo pelo proxy local. |
| `partial` | **4** | Cabo Verde, Líbia, Namíbia e Sudão do Sul (PDF monolítico ou pacote incompleto). |
| `cataloged` | **0** | Nenhuma entrada africana permanece catalogada sem conector. |
| `unavailable` | **31** | Login/assinatura, WAF, portal offline ou ausência de AIP público. |
| **Total** | **59** | África consolidada, incluindo `FA` e `TF`. |

Somando às cinco regiões anteriores, o catálogo global ficou com **249 entradas**: **109 `available`, 22 `partial`, 7 `cataloged` e 111 `unavailable`**. A consulta de cartas está funcional em **130 entradas** (109 `available` + 21 `partial` com conector). Chipre é a única `partial` sem conector.

---

## 4. O que já funcionava e foi revalidado ao vivo

Todos os conectores abaixo responderam em 2026-12-02, com URL de amostra permitida pelo proxy local e PDF `200 application/pdf` com assinatura `%PDF-`:

| País | ICAO testado | Cartas | Conector |
|---|---|---:|---|
| Argélia | DAAG | 22 | `dz_sia` |
| Benim | DBBB | 18 | `asecna_aim` |
| Burquina Fasso | DFFD | 26 | `asecna_aim` |
| Camarões | FKYS | 20 | `asecna_aim` |
| República Centro-Africana | FEFF | 31 | `asecna_aim` |
| Chade | FTTA | 6 | `asecna_aim` |
| Comores | FMCH | 20 | `asecna_aim` |
| Congo | FCBB | 22 | `asecna_aim` |
| Costa do Marfim | DIAP | 20 | `asecna_aim` |
| Guiné Equatorial | FGSL | 18 | `asecna_aim` |
| Gabão | FOOL | 22 | `asecna_aim` |
| Guiné-Bissau | GGOV | 26 | `asecna_aim` |
| Madagáscar | FMMI | 26 | `asecna_aim` |
| Mali | GABS | 28 | `asecna_aim` |
| Mauritânia | GQPP | 18 | `asecna_aim` |
| Níger | DRRN | 25 | `asecna_aim` |
| Senegal | GOOY | 8 | `asecna_aim` |
| Togo | DXNG | 14 | `asecna_aim` |
| Santa Helena | FHSH | 8 | `sh_atns` |
| Cabo Verde | GVNP | 12 | `cv_asa` |
| Líbia | HLLT | 44 | `ly_caa` |
| Maurícia | FIMP | 42 | `mu_caa` |
| Namíbia | FYWH | 310 | `na_ncaa` |
| Ruanda | HRYR | 19 | `rw_rac` |
| Sudão do Sul | HSSJ | 105 | `ss_scaa` |

### Correções feitas em conectores existentes

- **Cabo Verde (`cv_asa`):** o pacote `eaip.asa.cv` já respondia e o conector devolvia GVNP 12 cartas, mas o host **não estava na allow-list padrão** do proxy. Incluído em `config.py`; a URL passou de bloqueada para `allowed=True` e o PDF respondeu `200 application/pdf` (2.324.068 bytes).
- **Namíbia (`na_ncaa`):** mesma situação: o volume AD oficial (`www.ncaa.com.na/.../Aerodrome.pdf`, 310 páginas) funcionava, mas o host não estava na allow-list. Incluído em `config.py`; FYWH 310 páginas e PDF `200 application/pdf` (22.591.256 bytes).
- **Líbia (`ly_caa`) e Sudão do Sul (`ss_scaa`):** revalidados sem alteração de código; HLLT 44 páginas (12.228.107 bytes) e HSSJ 105 páginas (6.390.667 bytes), ambos `%PDF-`.

---

## 5. Novos conectores e ampliações

### 5.1 África do Sul — `fa_caa` (`available`)

- **Fonte:** SACAA — South African Civil Aviation Authority.
- **Portal:** `https://www.caa.co.za/`
- **Índice completo:** `https://www.caa.co.za/industry-information/aeronautical-information-aeronautical-charts/`
- **Descoberta:** a página publica uma tabela com **343 PDFs individuais em 43 aeródromos `FA*`**. Cada linha traz aeródromo + ICAO, tipo de carta, título, código e data; o link fica na última célula. Exemplo:

  ```
  O.R Tambo INTL- FAOR | Standard Departure Chart — Instrument (SID) |
  RNAV (GNSS) RWY 21R GEROX 1C | DEP_23 | 26 November 2026 | Download
  ```

- **Correção:** o parser anterior só aproveitava nomes de arquivo que já continham o ICAO e, por isso, perdia links genéricos como `ARR-01A.pdf`. O `fa_caa` passou a ler as linhas da tabela e a usar o ICAO da primeira célula; as páginas `/aip/` e `aip-amendments` continuam como fallback. Tabelas de dados (`Aeronautical Data Tabulation`) são omitidas, como nos demais conectores.
- **Classificação:** ADC/APDC/AGMC/AOC/SID/STAR/IAC/VAC/MIN/OTHER a partir do tipo + título + código; a pista só é reconhecida pelo token explícito `RWY xx` (`derive_runway=False`), evitando confundir números de sequência (`DEP_23`, `ILS-01`).
- **Validação via `ChartService`:** FAOR **75**, FACT **29**, FALE **43**, FAKM **16**, FAPE **17**, FAEL **16**. Amostra FAOR `200 application/pdf` (1.336.980 bytes), `%PDF-`.
- **Proxy:** `www.caa.co.za` e `caasanwebsitestorage.blob.core.windows.net` já estavam na allow-list; nenhuma alteração adicional necessária.
- **Classificação anterior:** `FA` estava `partial`; `ZA` era uma duplicata `unavailable` sem conector. A duplicata foi removida e `FA` passou a `available`.

### 5.2 Reunião e Mayotte — `fr_sia` + pacote `RUN` (`available`)

- **Fonte:** SIA (DGAC/DSNA, França), pacote regional `RUN` do eAIP.
- **Portal:** `https://www.sia.aviation-civile.gouv.fr/`
- **Descoberta:** o provider `fr_sia` já descobria a edição vigente pelo `plandesite` e lia páginas `FR-AD-2.<ICAO>-fr-FR.html`. Faltava apenas mapear o prefixo `FM` para o pacote `RUN`.
- **Edição vigente em 2026-12-02:** `eAIP_26_NOV_2026`, `RUN/AIRAC-2026-11-26`.
- **Validação:** FMEE **47 cartas** (62 links `Cartes/`, tabelas `DATA` omitidas), FMEP **20**, FMCZ **12**. Amostras FMEE e FMCZ `200 application/pdf` com `%PDF-`.
- **Proxy:** `www.sia.aviation-civile.gouv.fr` já constava na allow-list.
- **Classificação anterior:** `RE` e `YT` estavam `cataloged`; o PDF regional monolítico `?region=RUN` (565 páginas) continua disponível como consulta, mas o conector usa as cartas individuais do pacote HTML.
- **Configuração:** `fr_sia.packages` e `restrict_to` passaram a incluir `FM: RUN`. O provider também mescla os defaults com o `packages` do `config.json`, de modo que uma configuração antiga (sem `FM`) não desativa a fonte.

### 5.3 Atribuição de prefixos compartilhados (`FM` e `HS`)

O catálogo usa `icao_airports` para desambiguar estados que compartilham prefixo. A busca `for_icao` passou a preferir, em empate de prefixo mais longo, a entrada **sem** lista `icao_airports` (a entrada “catch-all”). Resultado:

| ICAO | Entrada | Motivo |
|---|---|---|
| FMEE / FMEP | `RE` | `icao_airports` explícito de Reunião |
| FMCZ | `YT` | `icao_airports` explícito de Mayotte |
| FMCH / FMCI / FMCV | `KM` | Comores (`icao_airports` explícito) |
| FMMI / FMMT / FMSF | `MG` | Madagáscar (catch-all `FM` do ASECNA) |
| HSSJ | `SS` | `icao_airports` explícito do Sudão do Sul |
| HSSS / HSFS | `SD` | Sudão (catch-all `HS` sem lista) |

Sem essa correção, `FMMI` poderia cair em Comores e `HSSS` no Sudão do Sul.

### 5.4 Allow-list do proxy

Incluídos nos defaults de `config.py` (o `ChartService` continua unindo a lista padrão à do `config.json`):

- `eaip.asa.cv` (Cabo Verde)
- `www.ncaa.com.na` (Namíbia)

Os demais hosts africanos já estavam presentes.

---

## 6. Fonte pública sem consulta ativa (`cataloged`)

Nenhuma entrada africana permanece em `cataloged`. Reunião e Mayotte saíram desse estado ao serem ligadas ao `fr_sia`; não há fonte pública africana conhecida, sem conector, pendente de ativação.

---

## 7. Fontes que exigem autenticação (`unavailable`, `auth_required: true`)

| País | Situação |
|---|---|
| Botswana | `caab.co.bw/aip-aip-sup-airac` responde 200, mas o AIP/AIP SUP exige login/registro (`aip-login`); sem PDFs públicos de cartas `FB*`. |
| Egito | `civilaviation.gov.eg` responde 200 sem seção AIP/AIS; `caa.gov.eg` e `ais/eaip.caa.gov.eg` deram timeout. Sem cartas `HE*` públicas. |
| Quénia | `eaip.kcaa.or.ke` é portal de login; `aim.kcaa.or.ke` redireciona para `cronos-portal`. Sem AIP público `HK*`. |
| Marrocos | `onda.ma` devolve 403 (Cloudflare); `aim/eaip.onda.ma` deram timeout. Sem eAIP/AIS público `GM*`. |
| Nigéria | `ncaa.gov.ng` e `nama.gov.ng` respondem 200, mas charting/download não publicam PDFs de cartas `DN*`; `ais.ncaa.gov.ng` deu timeout. |
| Seicheles | `scaa.sc` reiniciou a conexão e `scaa.gov.sc` deu timeout; sem eAIP/AIS público `FS*`. |
| Tanzânia | `tcaa.go.tz` mantém AIM Publications/AIP Supplements, mas a página AIP não expõe cartas AD 2 por aeródromo; `aim.tcaa.go.tz` é placeholder. |
| Uganda | `aim.caa.co.ug/eAIP` exige HTTP 401 (Basic auth); `charts.pdf` é apenas um índice de cartas, não as cartas `HU*`. |

---

## 8. Territórios/fontes sem AIP pública operacional (`unavailable`)

| País/Território | Fundamento |
|---|---|
| Angola | `enna.co.ao` e `enana.co.ao` deram timeout nesta rede; o portal CADAS/AIM existente exige login Keycloak. Sem cartas `FN*` públicas. |
| Burundi | `aacb.bi` resolve para um domínio de cassino; não há portal AIS/eAIP oficial com cartas `HB*`. |
| República Democrática do Congo | `aacrdc.org` e `www.rva.cd` acessíveis, mas o link “eAIP” aponta para o portal da Eslovênia (placeholder). Sem cartas `FZ*`. |
| Djibuti | `anac.dj` deu timeout; sem eAIP/AIS público `HD*` confirmado. |
| Eritreia | `eaa.gov.er` deu timeout; sem eAIP/AIS público `HH*` confirmado. |
| Essuatíni | `swacaa.co.sz` deu timeout; sem eAIP/AIS público `FD*` confirmado. |
| Etiópia | `ecaa.gov.et` e `eca.gov.et` respondem 200, mas não publicam AIP/eAIP nem cartas AD 2 por aeródromo (`HA*`). |
| Gâmbia | `gcaa.gm` deu timeout; sem eAIP/AIS público `GB*` confirmado. |
| Gana | `gcaa.com.gh` publica documentos de aeródromo/segurança, sem AIP/eAIP nem cartas AD 2 (`DG*`). |
| Guiné | `anacguinee.org` e variantes deram timeout; sem eAIP/AIS público `GU*` confirmado. |
| Lesoto | `lcaa.org.ls` e `gov.ls` sem seção AIP/AIS pública com cartas `FX*`; hosts testados deram timeout. |
| Libéria | `lcaa.gov.lr` publica documentos gerais; o departamento AIM não expõe PDFs de cartas AD 2 (`GL*`). |
| Malawi | `malawicaa.mw` e variantes deram timeout; sem eAIP/AIS público `FW*` confirmado. |
| Moçambique | `iacm.gov.mz/servicos` lista 476 PDFs de normas/regulamentos, mas nenhum AIP ou carta AD 2 (`FQ*`). |
| São Tomé e Príncipe | `anac.st` e variantes deram timeout; sem eAIP/AIS público `FP*` confirmado. |
| Serra Leoa | `scaa.gov.sl` e variantes deram timeout; sem eAIP/AIS público `GF*` confirmado. |
| Somália | `scaa.gov.so` devolve 403 (Cloudflare); sem eAIP/AIS público `HC*` confirmado. |
| Sudão | `scaa.gov.sd` responde 200 com documentos legais/estratégicos, sem AIP/eAIP nem cartas AD 2 (`HS*`). |
| Tunísia | `oaca.nat.tn` responde 200, mas o AIP tunisiano é distribuído em CD-ROM por assinatura; o site não publica cartas `DT*`. |
| Zâmbia | `zacl.co.zm` e `aim.zacl.co.zm` publicam o AIP por encomenda (formulário/Google Drive), sem cartas `FL*` públicas. |
| Zimbábue | `caaz.co.zw` e variantes deram timeout; sem eAIP/AIS público `FV*` confirmado. |
| Saara Ocidental | Território sem autoridade/AIP próprio; não há cartas AIP separadas. |
| Terras Austrais e Antárticas Francesas (`TF`) | Sem aeródromos civis com AIP próprio; estações de investigação não publicam cartas AD 2. |

---

## 9. Limitações declaradas

- **Cabo Verde (`cv_asa`):** o pacote eAIP publicado está defasado (último AIRAC verificado: 2024-04-18). O conector usa o pacote mais recente publicado e expõe apenas PDFs em `graphics/`, porque links `html/pdf` retornam 404. Continua `partial`.
- **Líbia (`ly_caa`) e Sudão do Sul (`ss_scaa`):** a fonte é um PDF AD 2 monolítico por aeródromo (Líbia) ou um volume AD 2 único (Sudão do Sul), sem índice por carta. A consulta é por página; ambos continuam `partial`.
- **Namíbia (`na_ncaa`):** volume AD combinado de todos os aeródromos `FY*`, sem separação por carta; `partial`.
- **África do Sul (`fa_caa`):** a tabela pública é completa para os 43 aeródromos listados, mas duplicatas históricas entre `/aip/`, `aip-amendments` e a página de cartas podem aparecer com URLs distintas (o `ChartService` deduplica por URL). A fonte depende do layout WordPress da SACAA.
- **Reunião/Mayotte (`fr_sia`):** o conector depende do padrão `dvd/<edição>/RUN/AIRAC-<data>/html/eAIP/` e das páginas `FR-AD-2.<ICAO>-fr-FR.html`; mudanças de layout do SIA exigem ajuste.
- **Países com timeout:** Angola, Djibuti, Eritreia, Essuatíni, Gâmbia, Guiné, Lesoto, Malawi, São Tomé, Serra Leoa e Zimbábue não conectaram a partir desta rede. O status `unavailable` reflete a ausência de fonte pública confirmada, não necessariamente a inexistência global de um portal.
- **Egito, Marrocos, Quénia, Nigéria, Seicheles, Tanzânia, Uganda e Botswana:** portais ativos, mas com login, WAF ou ausência de cartas AD 2 públicas endereçáveis.

---

## 10. Testes e integridade

- `tests/test_charts.py`: **207 passed**, incluindo o novo contrato da tabela rica da SACAA (`fa_caa`) e o mapeamento `FM → RUN` do `fr_sia`.
- `tests/test_catalog.py`: **62 passed**, incluindo a matriz de status/`auth_required` da África, a atribuição de prefixos compartilhados `FM`/`HS` e a consolidação `FA`/`TF`.
- `tests/test_charts.py` + `tests/test_catalog.py`: **269 passed**.
- Bateria completa: **437 passed, 29 failed, 3 warnings, 11 subtests passed**. As 29 falhas são de ambiente, não de cartas: testes Playwright sem o servidor local `127.0.0.1:8000` no ar, testes Node apontando para `E:\Projetos\simnav` e cobrando comportamentos antigos de magenta/halo, e os casos antigos de `weather.py` e `test_navdata.py`.
- `config.json` foi restaurado/confirmado no hash autoritativo de 5 perfis após a bateria.
- `COBERTURA_CARTAS.md` regenerado: **249 entradas, 130 funcionais (109 `available` + 21 `partial` com conector), 111 `unavailable`, 7 `cataloged`, 1 `partial` sem conector**.
- Hashes SHA-256 finais:
  - `simnav/charts/providers/fa_caa.py` `0223A69ECF77795E8369D5EFFDE448ADB73DFDA7CB01FA540CA42E4E13E1C53B`
  - `simnav/charts/providers/fr_sia.py` `E39398462FA832EB34E17D67F3BD612BB1674547418E39B9B7CB862A4973E1C8`
  - `simnav/charts/catalog.py` `52190F26E043F53AFB0CF9FD8C2CC3DEF1F54773AA19672B32FA117334E31D6A`
  - `simnav/config.py` `BA16DB82B425757527BEC9BE6DCB39E1E16625D80D6FC28EAD97AAB1620E05FA`
  - `catalog/sources.json` `6A8D4476996084AAE1F289884836D6C292C65593420B561789494EA6EBD154E3`
  - `tests/test_charts.py` `2609D9FB26473890C363585E1EC80F85F8C64C5224245F6F48F202A798E2AF14`
  - `tests/test_catalog.py` `3854DDC710E44FC17BDC100699559140974711DE65C741AAB07FFA1D5645B72D`
  - `COBERTURA_CARTAS.md` `C98735EACCCC72888874222884C0774F2A1EEF4F08FEB2BCAEC4D5C575140C76`
  - `config.json` `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`; `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0` (`fuel30`), `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- Nada foi commitado, pushed, enviado para PR ou review.

---

## 11. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-02 | Validação ao vivo dos 28 conectores/representantes africanos ativos; todos com PDF `%PDF-`. |
| 2026-12-02 | `fa_caa` ampliado para o índice Aeronautical Charts: FAOR 75, FACT 29, FALE 43, FAKM 16, FAPE 17, FAEL 16; status `available`. |
| 2026-12-02 | `fr_sia` passou a mapear `FM → RUN`; Reunião (FMEE 47, FMEP 20) e Mayotte (FMCZ 12) ativadas como `available`. |
| 2026-12-02 | Allow-list corrigida para `eaip.asa.cv` (Cabo Verde) e `www.ncaa.com.na` (Namíbia). |
| 2026-12-02 | Duplicata `ZA` consolidada em `FA`; entrada `TF` adicionada para fechar o escopo. |
| 2026-12-02 | Atribuição de prefixos compartilhados `FM`/`HS` corrigida (`icao_airports` + catch-all). |
| 2026-12-02 | Catálogo, testes (269), `COBERTURA_CARTAS.md`, cronograma (etapa 144) e snapshot sincronizados. |
