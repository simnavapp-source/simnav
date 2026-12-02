# Relatório vivo — cartas AIP da América do Sul

> **Documento de trabalho.** Este arquivo é o relatório que será apresentado a quem for usar o SimNav. Atualize-o a cada país revisado, conector criado ou fonte revalidada.
>
> **Última atualização:** 2026-12-01  
> **Escopo:** cobertura de consulta de cartas AIP por aeródromo na América do Sul, incluindo territórios cobertos pelo catálogo global (FK e GF).  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Validar e completar o mapeamento global de fontes de cartas, fechando toda a América do Sul **sem refazer o que já funciona** e **sem alterar o que foi aprovado**:

- voo contínuo, mira centralizada, centralizador travado no zoom e régua opcional;
- tiles e CSS originais do Leaflet, gerador/cache de tiles, cartas AISWEB, WMS e PNGs locais;
- os 5 perfis de `config.json`;
- o `fuel30` do avião colado na magenta (`ROUTE_AIRCRAFT_SNAP_NM = 25`).

Não houve commit, push, PR nem review. O mapeamento de telemetria MSFS/FS2020 ficou guardado para trabalho futuro e não faz parte deste relatório.

---

## 2. Como ler os estados

| Estado | Significado |
|---|---|
| `available` | Há conector público, sem login, que devolve cartas por aeródromo. |
| `partial` | Há fonte oficial e conector, mas com limitação: páginas sem imagem pública, PDF único por aeródromo ou aeródromo fora do portal. |
| `unavailable` | Não há fonte oficial pública e operacional que possa ser integrada. Não significa necessariamente que o país não tenha AIP — pode haver AIP pago, specimen ou desatualizado. |
| `cataloged` | Fonte pública verificada, mas sem consulta por carta. Não há mais entradas desse tipo na América do Sul após a inclusão de GF. |

`none` na coluna conector significa que nenhum provider foi implementado.

---

## 3. Resultado consolidado

**14 entradas sul-americanas:** 6 `available`, 3 `partial`, 5 `unavailable`.

| Código | País / território | Estado | Conector | Evidência de validação |
|---|---|---|---|---|
| AR | Argentina | `available` | `anac_ar` | SAEZ 84 cartas; SABE 55; `/aip/ad` 200 com 51 aeródromos e PDFs `application/pdf`. |
| BO | Bolívia | `unavailable` | `none` | AIP da NAABOL exige login/credencial paga; sem índice AD 2 público. |
| BR | Brasil | `available` | `aisweb` | AISWEB fechado de ponta a ponta; nada alterado nesta rodada. |
| CL | Chile | `available` | `chile_dgac` | SCEL 59 cartas (59/59 PDFs 200); SCAR 13. |
| CO | Colômbia | `available` | `co_aerocivil` | Corrigido para o AIRAC vigente A73; SKBO 105, SKCL 39, SKUC 10. |
| EC | Equador | `partial` | `ec_dgac_ifis3` | SEQM 57 PDFs locais; SEGU 30. Algumas páginas AD 2.24 não têm JPEG público. |
| FK | Ilhas Falkland/Malvinas | `partial` | `fk_cad` | SFAL 5 PDFs oficiais 200; EGYP não está no portal público (AIDU do Reino Unido). |
| GF | Guiana Francesa | `available` | `fr_sia` | eAIP `CAR-SAM-NAM`: SOCA 14, SOOC 1, SOGS 1, SOOA 2. |
| GY | Guiana | `unavailable` | `none` | GCAA só publica IAIP completo desatualizado; sem eAIP/índice por aeródromo. |
| PY | Paraguai | `available` | `py_dinac` | RAR AIP 02/2026 indexado: SGAS 38, SGES 15, SGME 4, SGPJ 6, SGEN 10, SGCO 4, SGIB 5, SGPI 2. |
| PE | Peru | `unavailable` | `none` | Operacional por SSO pago da CORPAC; eAIP público é `Specimen (NOT FOR OPERATIONAL USE)`. |
| SR | Suriname | `unavailable` | `none` | CADSUR publica apenas SUP/AIC/PIB; sem AIP/eAIP vigente com cartas AD 2. |
| UY | Uruguai | `partial` | `uy_dinacia` | PDF AD 2 por aeródromo: SUMU 21, SULS 15, SUAG 3. Sem URL individual por carta. |
| VE | Venezuela | `unavailable` | `none` | eAIP do INAC é histórico/specimen; cartas oficiais pagas; espelhos IVAO não são oficiais. |

---

## 4. Países que ficaram sem cartas integradas

São **5**:

| País | Prefixo | Por que ficou sem cartas |
|---|---|---|
| **Bolívia** | `SL` | `ais.naabol.gob.bo` e `sare.naabol.gob.bo/aipserv` exigem usuário/senha; o registro depende de pagamento e entrega de credenciais pela NAABOL. O IFIS público só traz METAR, TAF, NOTAM e PIB. |
| **Peru** | `SP` | A AIP operacional é distribuída por `extranet.corpac.gob.pe/sso` com credencial paga. O servidor público `eaip-peru.corpac.gob.pe` é explicitamente `Specimen`, de 16 OCT 2024, e não pode ser usado para navegação. |
| **Venezuela** | `SV` | `inac.gob.ve/eaip` é acervo histórico/specimen (AMDT de 2019/2020). As cartas oficiais são comercializadas; o espelho da comunidade IVAO, embora com datas recentes, não é fonte oficial. |
| **Guiana** | `SY` | `gcaa-gy.org` responde, mas os PDFs “latest” são de 2020/2022 e trazem material GEN de 2016. Não há eAIP vigente, índice por aeródromo nem PDFs individuais de carta. |
| **Suriname** | `SM` | O portal correto é `cadsur.sr/ais`. Publica SUP/AIC/PIB — inclusive um SUP de 2026 que revisa cartas de SMEG —, mas não publica AIP/eAIP vigente nem índice AD 2 por aeródromo. |

**Importante:** `unavailable` aqui é um achado técnico, não uma pendência de implementação. Não foi criado nenhum conector sobre material pago, specimen, obsoleto ou comunitário.

---

## 5. Países parciais — o que limita a cobertura

- **Equador (`SE`)**: o IFIS3 expõe a AD 2.24 por aeródromo, mas as cartas são **JPEG**, não PDF. O provider converte cada imagem em PDF de uma página e guarda no cache local. SEQM tem 83 entradas no índice, das quais 57 têm imagem pública; SEGU tem 41 entradas e 30 imagens. Páginas como 27.x/31.x/33.x retornam 404 e ficam fora da lista.
- **Uruguai (`SU`)**: a DINACIA publica um PDF AD 2 por aeródromo e idioma, com as cartas incorporadas. O provider cached o PDF e associa cada item do índice `AD 2.9-24` à página física correspondente. Não há URL por carta e a página AIP avisa que a reprodução exige autorização expressa; o uso é local/offline e o catálogo registra a restrição.
- **Falklands (`SFAL`)**: Stanley tem 5 cartas públicas válidas. Mount Pleasant (`EGYP`) é aeródromo militar cujas cartas dependem do AIDU britânico, fora do portal do CAD.

---

## 6. Fontes oficiais consultadas

- Argentina — ANAC: `https://ais.anac.gob.ar/aip/ad`
- Bolívia — NAABOL: `http://ais.naabol.gob.bo/`, `http://sare.naabol.gob.bo/aipserv`
- Brasil — DECEA/AISWEB: `https://aisweb.decea.mil.br`
- Chile — DGAC/IFIS: `https://aipchile.dgac.gob.cl/aip/vol2/seccion/proc`
- Colômbia — Aerocivil: `https://eaip-colombia.atnaerocivil.gov.co/eaip/`
- Equador — DGAC/IFIS3: `https://www.ais.aviacioncivil.gob.ec/ifis3/aip/`
- Falklands — CAD: `https://www.gov.fk/civilaviation/aip/information/`
- Guiana Francesa — SIA: `https://www.sia.aviation-civile.gouv.fr/documents/download/eaip?region=CAR-SAM-NAM`
- Guiana — GCAA: `https://www.gcaa-gy.org/guyana-aip.html`
- Paraguai — DINAC: `https://rapy.dinac.gov.py/v3/index.php/ais/aip-paraguay`
- Peru — CORPAC: `https://www.gob.pe/31713-acceder-a-la-publicacion-de-informacion-aeronautica-de-corpac`
- Suriname — CADSUR/AIS: `https://cadsur.sr/ais/`
- Uruguai — DINACIA/AIS: `https://www.dinacia.gub.uy/ais/aip-uruguay`
- Venezuela — INAC: `https://inac.gob.ve/eaip/history-body-en-GB.html`

---

## 7. Estado técnico da entrega

- `tests/test_charts.py`: **178 passed**. Bateria completa: **421 passed, 11 failed, 1 warning, 11 subtests**; as 11 falhas são pré-existentes de ambiente (Node apontando para `E:\Projetos\simnav`, timeout de `map_layers_reload`, magenta/halo e casos antigos de `weather.py`/`test_navdata.py`).
- `config.json` restaurado ao hash dos 5 perfis: `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`.
- `fuel30` preservado: `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0`, `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- Relatório global regenerado em `COBERTURA_CARTAS.md`: 249 entradas, 111 funcionais, 130 `unavailable`, 7 `cataloged`, 1 `partial` sem conector.
- Histórico detalhado em `CRONOGRAMA_TERMINAL_SAO_PAULO.md`, etapas 135–139.
- Snapshot sincronizado em `E:\opencode-temp\simnav-painel-voo-aplicado-20261127\`.

---

## 8. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-01 | Criação deste documento com o fechamento da América do Sul: GF e EC implementados, UY implementado, CO corrigido, AR/CL/FK revalidados e BO/GY/PE/SR/VE classificados como `unavailable`. |

---

## 9. Próximas revisões previstas

- Monitorar se NAABOL, CORPAC, INAC, GCAA ou CADSUR passam a publicar AIP/eAIP vigente de acesso público; se isso ocorrer, atualizar o catálogo e implementar conector.
- Revisar o AIRAC da Colômbia quando A74 entrar em vigor, confirmando que os links antes 404 foram preenchidos.
- Melhorar a cobertura do Equador quando as páginas AD 2.24 hoje sem JPEG passarem a ter imagem pública.
- Avaliar autorização formal da DINACIA para reprodução das cartas uruguaias antes de qualquer distribuição fora do uso local.
- Ao final de cada revisão, atualizar este arquivo, `catalog/sources.json`, `COBERTURA_CARTAS.md`, o cronograma e o snapshot.
