# Relatório final — cartas AIP da América do Norte (continente + Caribe)

> **Relatório final da rodada.** Este arquivo é o documento a ser apresentado a quem for usar o SimNav.
>
> **Última atualização:** 2026-12-01 — **CONCLUÍDO**  
> **Escopo:** Parte 1 — México, Estados Unidos e Canadá. Parte 2 — Caribe, como capítulo separado dentro da América do Norte.  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo e decisão de escopo

Aplicar à América do Norte o mesmo processo já usado na América do Sul e na América Central:

1. validar o que já funciona sem refazer;
2. pesquisar e implementar o que faltar;
3. corrigir classificações desatualizadas;
4. preservar integralmente o que foi aprovado: voo contínuo, mira centralizada, centralizador travado no zoom, régua opcional, tiles e CSS originais do Leaflet, AISWEB, WMS, PNGs locais, gerador/cache de tiles, os 5 perfis de `config.json` e o `fuel30`.

Não houve commit, push, PR nem review. O mapeamento de telemetria MSFS/FS2020 continua guardado para trabalho futuro.

O piloto decidiu que **o Caribe é tratado dentro da América do Norte**, como Parte 2 / capítulo separado deste relatório. Guyana e Suriname permanecem na América do Sul; os 7 países da América Central permanecem no relatório próprio deles.

---

## 2. Como ler os estados

| Estado | Significado |
|---|---|
| `available` | Conector público, sem login, com cartas por aeródromo. |
| `partial` | Há fonte oficial e conector, mas com limitação: PDF monolítico, páginas sem carta individual ou apenas parte do produto cartográfico. |
| `unavailable` | Sem fonte oficial pública e operacional integrável. |
| `cataloged` | Fonte pública verificada, mas sem consulta por carta. |

---

# Parte 1 — América do Norte continental

## 3. Resultado consolidado

| Código | País | Estado | Conector | Evidência de validação |
|---|---|---|---|---|
| MX | México | `unavailable` | `none` | AIP México exige conta, senha e MFA desde AIC A 08/26 (29-JUN-2026); PIA/AIP é paga. |
| US | Estados Unidos | `available` | `faa` | KJFK 38, KLAX 103, KSFO 52, KORD 97, KATL 117, PHNL 54 cartas. |
| CA | Canadá | `partial` | `ca_cac` | Canadian Airport Charts gratuitos: CYYZ 22, CYVR 17, CYUL 28, CYYC 11, CYEG 2. |

### 3.1 México

O portal oficial `https://aipmexico.seneam.gob.mx/` apresenta campos de usuário e senha, aceite de aviso de privacidade e opção de criação de conta. O AIC A 08/26, com efeito a partir de 29-JUN-2026, passou a exigir usuário/senha e MFA. A PIA/AIP é distribuída por assinatura paga (~3.170 MXN de adesão e ~1.586 MXN/ano de emendas), também revendida por terceiros. Não há espelho público autorizado e atualizado; o espelho encontrado em `edgardos.com.mx` está congelado em AIRAC 10-11/2016 e foi descartado. **Mantido `unavailable`, `auth_required: true`.**

### 3.2 Estados Unidos

O conector `faa` foi revalidado ao vivo e permanece `available`. Contagens Confirmadas: KJFK 38, KLAX 103, KSFO 52, KORD 97, KATL 117 e PHNL 54. O mesmo conector cobre Porto Rico e Ilhas Virgens Americanas na Parte 2 (TJSJ 30, TIST 7). URLs de amostra permitidas pelo proxy local.

### 3.3 Canadá

A AIP Canadá é gratuita, mas os produtos CAP/IFR e cartas de aproximação são pagos. A NAV CANADA publica, gratuitamente, os **Canadian Airport Charts** atuais em `https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx`. A edição vigente em 01/12/2026 é `cac20261029.pdf`, com 753 páginas e validade até 24-DEC-2026.

Foi implementado o provider `ca_cac`: ele descobre a edição atual na página oficial, lê o PDF sob demanda, classifica as pranchas por aeródromo CY (`AD`→ADC, `GM`→AGMC, `APD`→PDC) e expõe uma entrada por página. O proxy local extrai a página solicitada do mesmo PDF oficial, sem gravar cópias locais. Validação ao vivo:

| Aeródromo | Cartas | Composição |
|---|---:|---|
| CYYZ | 22 | 3 ADC, 11 AGMC, 8 PDC |
| CYVR | 17 | 13 AGMC, 4 PDC |
| CYUL | 28 | 4 ADC, 16 AGMC, 8 PDC |
| CYYC | 11 | 3 ADC, 8 AGMC |
| CYEG | 2 | 2 AGMC |
| CYZZ | 0 | aeródromo inexistente, comportamento negativo correto |

O proxy local devolveu `200 application/pdf` com `%PDF-` para a página CYYZ 442. Canadá passou de `unavailable` para **`partial`**, porque a solução cobre cartas de aeródromo e movimento em terra, mas não CAP/IFR, SID/STAR ou aproximações.

---

# Parte 2 — Caribe

## 4. Resultado consolidado

**27 territórios caribenhos:** 13 `available`, 2 `partial` e 12 `unavailable`. A entrada adicional `BL` (São Bartolomeu) também foi corrigida no catálogo, mas não faz parte da tabela de escopo abaixo.

| Código | Território | Estado | Conector | Evidência / motivo |
|---|---|---|---|---|
| AG | Antigua e Barbuda | `unavailable` | `none` | AIP Eastern Caribbean da TTCAA: senha e assinatura US$ 100/ano. |
| AI | Anguilla | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| AW | Aruba | `available` | `tn_dcansp` | TNCA 18 cartas. |
| BB | Barbados | `unavailable` | `none` | AIP própria da BCAA, BB$ 100 + BB$ 80/ano de amendamentos. |
| BM | Bermudas | `available` | `bm_baa` | TXKF 20 cartas. |
| BQ | Bonaire, Saba e Santo Eustáquio | `available` | `tn_dcansp` | TNCB 20 cartas. |
| BS | Bahamas | `available` | `bs_bansa` | MYNN 21 cartas. |
| CU | Cuba | `partial` | `cu_iacc` | MUHA 80 cartas. |
| CW | Curaçao | `available` | `tn_dcansp` | TNCC 19 cartas. |
| DM | Dominica | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| DO | República Dominicana | `available` | `do_idac` | MDSD 23 cartas. |
| GD | Granada | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| GP | Guadalupe | `available` | `fr_sia` | TFFR 24 cartas; antes `cataloged`. |
| HT | Haiti | `unavailable` | `none` | IAIP gratuito, mas só emendas/ENR de 2023, sem AD 2 completo. |
| JM | Jamaica | `unavailable` | `none` | E-PUBs da JCAA exige assinatura e login. |
| KY | Ilhas Cayman | `partial` | `ky_ciaa` | MWCR 92 cartas. |
| KN | Saint Kitts e Nevis | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| LC | Saint Lucia | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| MF | São Martinho francês | `available` | `fr_sia` | TFFG 3 cartas; antes `cataloged`. |
| MQ | Martinica | `available` | `fr_sia` | TFFF 25 cartas; antes `cataloged`. |
| MS | Montserrat | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| PR | Porto Rico | `available` | `faa` | TJSJ 30 cartas. |
| SX | Sint Maarten | `available` | `tn_dcansp` | TNCM 13 cartas. |
| TC | Ilhas Turcas e Caicos | `unavailable` | `none` | AIP da TCIAA protegida por senha; assinatura US$ 350 + US$ 20. |
| TT | Trinidad e Tobago | `available` | `tt_caa` | TTPP 6 cartas. |
| VG | Ilhas Virgens Britânicas | `unavailable` | `none` | AIP Eastern Caribbean: assinatura e login. |
| VI | Ilhas Virgens Americanas | `available` | `faa` | TIST 7 cartas. |

### 4.1 Antilhas Francesas — correção principal

A avaliação anterior dizia que GP/MQ/MF/BL só tinham um PDF regional monolítico, sem índice por carta. Isso estava desatualizado: o eAIP **CAR-SAM-NAM** do SIA publica páginas AD 2 e PDFs individuais em `Cartes/<ICAO>/`, exatamente como já era feito para Guiana Francesa (`SO`).

O provider `fr_sia` foi estendido com o prefixo `TF` apontando para `CAR-SAM-NAM`. O catálogo foi corrigido:

- GP: `TFFR` 24 cartas (6 IAC, 4 SID, 2 STAR, 3 APDC, 1 ADC, 1 AOC, 7 OTHER) e `TFFG` em BL;
- MQ: `TFFF` 25 cartas (8 IAC, 4 SID, 3 STAR, 2 APDC, 1 ADC, 1 AOC, 1 AGMC, 5 OTHER);
- MF: `TFFG` 3 cartas (1 AOC, 1 APDC, 1 OTHER);
- BL: `TFFJ` 6 cartas (2 AOC, 1 AGMC, 3 OTHER).

Amostras de PDF retornaram `200 application/pdf` com `%PDF-`. Os quatro territórios passaram de `cataloged` para `available`, com `connector: fr_sia`.

### 4.2 Conectores caribenhos já ativos

Todos foram revalidados ao vivo em 01/12/2026 e permanecem com os mesmos conectores:

| Território | Aeródromo | Cartas | Conector |
|---|---|---:|---|
| Cuba | MUHA | 80 | `cu_iacc` |
| República Dominicana | MDSD | 23 | `do_idac` |
| Trinidad e Tobago | TTPP | 6 | `tt_caa` |
| Bahamas | MYNN | 21 | `bs_bansa` |
| Aruba | TNCA | 18 | `tn_dcansp` |
| Curaçao | TNCC | 19 | `tn_dcansp` |
| Bonaire | TNCB | 20 | `tn_dcansp` |
| Sint Maarten | TNCM | 13 | `tn_dcansp` |
| Bermudas | TXKF | 20 | `bm_baa` |
| Ilhas Cayman | MWCR | 92 | `ky_ciaa` |
| Porto Rico | TJSJ | 30 | `faa` |
| Ilhas Virgens Americanas | TIST | 7 | `faa` |

Cuba e Ilhas Cayman seguem `partial` por limitações da fonte oficial (índice em PDF/estrutura não totalmente endereçável), mas com conector operacional.

### 4.3 Territórios sem carta integrada

Os 12 territórios `unavailable` não têm fonte pública operacional integrável:

- **Eastern Caribbean AIP (TTCAA):** AG, AI, DM, GD, KN, LC, MS e VG. A AIP é por assinatura (US$ 100/ano), com aviso de que emendamentos estão suspensos desde a AMD 33 (08-AUG-2024). SUPs públicos trazem apenas mudanças isoladas e não formam índice de cartas.
- **Barbados:** AIP paga na BCAA (BB$ 100 + BB$ 80/ano de amendamentos), fora do AIP Eastern Caribbean.
- **Jamaica:** portal E-PUBs da JCAA com registro/assinatura; sem PDFs públicos de cartas AD.
- **Haiti:** IAIP gratuito, mas apenas emendas AIP/ENR desatualizadas (AMDT 01/23 e cartas ENR 01-21), sem AIP AD 2 vigente por aeródromo.
- **Turks e Caicos:** AIP da TCIAA protegida por senha; AIC 02/2023 estabelece US$ 350/ano + US$ 20 de encargos.

Os metadados do catálogo foram corrigidos para refletir `auth_required: true` e o motivo técnico exato onde aplicável.

---

## 5. O que mudou nesta rodada

- **Canadá:** novo provider `ca_cac`, registro em `providers/__init__.py` e `service.py`, defaults em `config.py`, allow-list do proxy e catálogo atualizado de `unavailable` para `partial`.
- **Antilhas Francesas:** `fr_sia` ganhou `TF` em `DEFAULT_PACKAGES` e nos defaults; GP/MQ/MF/BL passaram a `available`. A lógica do provider também passou a unir os prefixos padrão aos `restrict_to` do `config.json`, porque o arquivo dos 5 perfis é protegido e contém uma lista antiga — isso mantém também `SO` (Guiana Francesa) funcional em runtime.
- **Runtime do proxy:** `ChartService` agora mescla o allow-list padrão com o allow-list de `config.json`, sem alterar o arquivo protegido. Isso preserva o funcionamento de `cocesna`, `pa_aac` e `ca_cac` mesmo se o `config.json` for regenerado.
- **México:** metadados corrigidos para login/MFA e custo, mantendo `unavailable`.
- **Estados Unidos e Caribe ativo:** contagens revalidadas e datas atualizadas no catálogo.
- **Caribe sem fonte:** classificações mantidas como `unavailable`, com justificativas e `auth_required` corrigidos.
- **`tests/test_catalog.py`:** o mínimo de entradas `cataloged` foi ajustado de 5 para 3, porque quatro territórios franceses saíram corretamente de `cataloged` para `available`.

---

## 6. Estado técnico da entrega

- `tests/test_charts.py`: **189 passed**. `tests/test_catalog.py` + `tests/test_charts.py`: **246 passed**.
- Bateria completa: **432 passed, 11 failed, 1 warning, 11 subtests passed**. As 11 falhas continuam sendo pré-existentes de ambiente: Node apontando para `E:\Projetos\simnav`, timeout de `map_layers_reload`, magenta/halo e os casos antigos de `weather.py`/`test_navdata.py`.
- `config.json` restaurado ao hash autoritativo dos 5 perfis: `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`.
- `fuel30` preservado: `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0`, `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- `COBERTURA_CARTAS.md` regenerado: **249 entradas, 119 funcionais (97 `available` + 22 `partial` com conector), 126 `unavailable`, 3 `cataloged`, 1 `partial` sem conector**.
- Hashes finais: `ca_cac.py` `86E0E4323D85568CC2D6F5291AC380BDDFB838A0D402D7F174D26F5596C8CB4B`; `fr_sia.py` `C9E4094019614C1C74130153E0F12D8251F87AE6299F0F66AE55B524896EF72A`; `config.py` `5938A9C4023183091E88CE2F6229A939A163BEC7912B5B60E3F56CAEBE5F1DB7`; `catalog/sources.json` `96CF52CFD0E7E7CC3FC655BA05DDD8C66FAACD5CEDB75241382898D0FD81541D`; `tests/test_charts.py` `58363BF281432FD130C135414B4EE379624F019FE511D9F86348484074DFE5DD`; `tests/test_catalog.py` `A3CA8013E478DC657B36E70646E8A2DB3CD1A9DA2FED88CAE8C773538E6623A5`; `COBERTURA_CARTAS.md` `2932B2253825D4CB331076EBD317338964CAACDC7BA81E89D37212905B7957B7`.
- Histórico detalhado em `CRONOGRAMA_TERMINAL_SAO_PAULO.md` (etapa 141).
- Snapshot sincronizado em `E:\opencode-temp\simnav-painel-voo-aplicado-20261127\`.
- Nada foi commitado, pushed, enviado a PR ou review.

---

## 7. Fontes oficiais consultadas

- México — SENEAM/AFAC: `https://aipmexico.seneam.gob.mx/`
- Estados Unidos — FAA Aeronautical Navigation Products: `https://www.faa.gov/air_traffic/flight_info/aeronav`
- Canadá — NAV CANADA: `https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx`
- Antilhas francesas — SIA/DGAC: `https://www.sia.aviation-civile.gouv.fr/`
- Eastern Caribbean — TTCAA: `https://caa.gov.tt/eastern-caribbean-eaip/`
- Barbados — BCAA: `https://www.bcaa.gov.bb/faqs/`
- Jamaica — JCAA E-PUBs: `https://aim.jcaa.aero/client/login`
- Haiti — OFNAC IAIP: `https://ofnac.gouv.ht/IAIP.php?lang=fr`
- Turks e Caicos — TCIAA: `https://tciairports.com/aeronautical-information-publication-aip`
- Demais conectores ativos — portais oficiais já registrados em `catalog/sources.json` e revalidados nesta rodada.

---

## 8. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-01 | Criação do documento. Validação iniciada em três frentes: continente (MX/US/CA), Caribe com conector e Caribe sem conector/catalogado. |
| 2026-12-01 | Parte 1 concluída: MX mantido `unavailable` com evidência de login/MFA; US revalidado; CA passou a `partial` com provider `ca_cac` para Canadian Airport Charts. |
| 2026-12-01 | Parte 2 concluída: GP/MQ/MF/BL passaram a `available` via `fr_sia`; conectores caribenhos ativos revalidados; territórios sem fonte tiveram metadados e motivos técnicos corrigidos. |

---

## 9. Próximas revisões previstas

- Confirmar em 24-DEC-2026 se a próxima edição dos Canadian Airport Charts entrou em vigor e se os mesmos aeródromos CY continuam com cartas.
- Monitorar se a NAV CANADA passa a publicar cartas CAP/IFR gratuitas endereçáveis; nesse caso, avaliar a migração de `partial` para `available`.
- Monitorar se a AAC do Panamá e a AIS de Cuba/Cayman passam a publicar índices por carta; se isso acontecer, substituir as listas genéricas por cartas classificadas.
- Ao final de cada revisão, atualizar este arquivo, `catalog/sources.json`, `COBERTURA_CARTAS.md`, o cronograma, os testes e o snapshot.
