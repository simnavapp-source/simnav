# Relatório vivo — cartas AIP da América Central

> **Relatório final da rodada.** Este arquivo é o documento a ser apresentado a quem for usar o SimNav.
>
> **Última atualização:** 2026-12-01 — **CONCLUÍDO**  
> **Escopo:** Belize (BZ/MZ), Guatemala (GT/MG), Honduras (HN/MH), El Salvador (SV/MS), Nicaragua (NI/MN), Costa Rica (CR/MR) e Panamá (PA/MP).  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Aplicar à América Central o mesmo processo usado na América do Sul: validar o que já funciona sem refazer, pesquisar e implementar o que faltar, corrigir classificações desatualizadas e preservar integralmente o que foi aprovado:

- voo contínuo, mira centralizada, centralizador travado no zoom e régua opcional;
- tiles e CSS originais do Leaflet, gerador/cache de tiles, cartas AISWEB, WMS e PNGs locais;
- os 5 perfis de `config.json`;
- o `fuel30` do avião colado na magenta (`ROUTE_AIRCRAFT_SNAP_NM = 25`).

Não houve commit, push, PR nem review. O mapeamento de telemetria MSFS/FS2020 continua guardado para trabalho futuro.

---

## 2. Como ler os estados

| Estado | Significado |
|---|---|
| `available` | Conector público, sem login, com cartas por aeródromo. |
| `partial` | Há fonte oficial e conector, mas com limitação: PDF monolítico, páginas sem carta individual ou aeródromo fora do portal. |
| `unavailable` | Sem fonte oficial pública e operacional integrável. |
| `cataloged` | Fonte pública verificada, mas sem consulta por carta. |

`none` na coluna conector significa que nenhum provider foi implementado.

---

## 3. Resultado consolidado

**7 entradas centro-americanas:** 6 `available` e 1 `partial`. **Nenhum país ficou sem carta integrada.**

| Código | País | Estado | Conector | Evidência de validação |
|---|---|---|---|---|
| BZ | Belize | `available` | `cocesna` | MZBZ 28 cartas; raiz AIPMZ/AIP_2616 (09 JUL 2026). |
| GT | Guatemala | `available` | `cocesna` | MGGT 83 cartas; MGMM 19; raiz regional AIP_2661 (26 NOV 2026). |
| HN | Honduras | `available` | `cocesna` | MHTG 20, MHLM 21, MHLC 12, MHRO 18, MHPR 18; raiz AIPMH/AIP_2632. |
| SV | El Salvador | `available` | `cocesna` | MSLP 59, MSSS 26; raiz AIPMS/AIP_2618. |
| NI | Nicaragua | `available` | `cocesna` | MNMG 40; raiz regional AIP_2661. |
| CR | Costa Rica | `available` | `cocesna` | MROC 52, MRLB 38, MRPV 7; raiz regional AIP_2661. |
| PA | Panamá | `partial` | `pa_aac` | 8 bundles AD 2, 390 páginas no total; MPTO 135, MPMG 45, MPPA 49. Sem cartas avulsas públicas. |

---

## 4. O que mudou nesta rodada

- **Guatemala, Nicarágua e Costa Rica** estavam classificados como `unavailable`, com `auth_required: true` e sem conector. Estavam errados: os três têm páginas AD 2 e PDFs de carta no pacote regional COCESNA, sem login. Passaram a `available`, `connector: cocesna`, `auth_required: false`.
- **`STATE_CFG` do `cocesna.py` foi estendido** com `MG`, `MN` e `MR`, apontando para `https://www.cocesna.org/aipca/history.html`. A descoberta de edição ignora datas futuras: AIP_2661 (26 NOV 2026) é vigente; AIP_2662 (24 DEC 2026) foi ignorado.
- **Foi corrigida uma quebra silenciosa no parser COCESNA.** O classificador genérico descartava 128 de 202 links porque comparava tokens em maiúscula contra texto em minúscula e não reconhecia nomes em espanhol. Em vez de alterar outros países, `cocesna.py` recebeu `classify_cocesna()` e um `parse_ad_page()` próprio. O token do nome do PDF é soberano; nomes como `PLANO DE AERODROMO`, `PLANO DE OBSTACULOS`, `MINIMOS DESCENSOS`, `APC`, `GMC`, `CBF`, `VFR REP`, `VISUAL CORRIDOR`, `RVC` e `ATP` agora são classificados ou mantidos como `OTHER`, sem perder carta.
- **Belize, Honduras e El Salvador** já tinham conector, mas mostravam contagens incompletas. Após a correção: MZBZ 17→28, MHTG 9→20, MHLM 2→21, MHLC 1→12, MHRO 9→18, MHPR 1→18, MSLP 25→59, MSSS 10→26. Notas e datas do catálogo foram revalidadas.
- **Panamá** continua `partial`. O conector `pa_aac` está funcional e o índice `/ais-aip/` responde 200 com 8 PDFs AD 2. Não há páginas por carta nem PDFs avulsos públicos; as pranchas estão incorporadas nos bundles e as cartas avulsas são vendidas pela AIS (GEN 3.2). O catálogo foi corrigido para `auth_required: false`, `chart_types: ["OTHER"]`. MPHO não aparece: o código vigente é MPPA.
- **`config.py` ganhou defaults explícitos** para `cocesna` e `pa_aac` e adicionou `www.cocesna.org` e `www.aeronautica.gob.pa` ao allow-list do proxy. O `config.json` dos 5 perfis não foi alterado.

---

## 5. Países sem cartas integradas

**Nenhum.** Todos os sete países/territórios da América Central têm pelo menos uma forma funcional de consulta:

- seis com cartas classificadas por aeródromo via `cocesna`;
- um (Panamá) com cobertura best-effort por página via `pa_aac`, por limitação da fonte oficial.

---

## 6. Fontes oficiais consultadas

- Belize — Department of Civil Aviation / COCESNA: `https://www.cocesna.org/aipca/AIPMZ/history.html`
- Guatemala — DGAC / COCESNA: `https://www.dgac.gob.gt/home/aip_e` e `https://www.cocesna.org/aipca/history.html`
- Honduras — AHAC / COCESNA: `https://www.cocesna.org/aipca/AIPMH/inicio.html`
- El Salvador — AAC / COCESNA: `https://www.cocesna.org/aipca/AIPMS/history.html`
- Nicaragua — INAC / COCESNA: `https://www.inac.gob.ni/` e `https://www.cocesna.org/aipca/history.html`
- Costa Rica — DGAC / COCESNA: `https://www.dgac.go.cr/` e `https://www.cocesna.org/aipca/history.html`
- Panamá — AAC/AIS: `https://www.aeronautica.gob.pa/ais-aip/`

---

## 7. Estado técnico da entrega

- `tests/test_charts.py`: **183 passed**. Bateria completa: **426 passed, 11 failed, 1 warning, 11 subtests**; as 11 falhas são pré-existentes de ambiente (Node apontando para `E:\Projetos\simnav`, timeout de `map_layers_reload`, magenta/halo e casos antigos de `weather.py`/`test_navdata.py`).
- `config.json` restaurado ao hash dos 5 perfis: `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`.
- `fuel30` preservado: `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0`, `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- `COBERTURA_CARTAS.md` regenerado: 249 entradas, 114 funcionais (93 `available` + 21 `partial` com conector), 127 `unavailable`, 7 `cataloged`, 1 `partial` sem conector.
- Histórico detalhado em `CRONOGRAMA_TERMINAL_SAO_PAULO.md`, etapa 140.
- Snapshot sincronizado em `E:\opencode-temp\simnav-painel-voo-aplicado-20261127\`.

---

## 8. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-01 | Criação do documento. Validação iniciada em três frentes: COCESNA (BZ/HN/SV), fontes de GT/NI/CR e Panamá (PA). |
| 2026-12-01 | Conclusão: GT/NI/CR passaram a `available`; parser COCESNA corrigido e BZ/HN/SV revalidados; PA confirmado como `partial` com metadados corrigidos; defaults de proxy e providers sincronizados em `config.py`. |

---

## 9. Próximas revisões previstas

- Confirmar em 24 DEC 2026 se o pacote COCESNA `AIP_2662` entrou em vigor e se os mesmos 14 aeródromos continuam com cartas.
- Monitorar se a AAC do Panamá passa a publicar cartas avulsas ou um índice AD 2.24 endereçável; se isso acontecer, substituir a lista genérica de páginas por cartas classificadas.
- Ao final de cada revisão, atualizar este arquivo, `catalog/sources.json`, `COBERTURA_CARTAS.md`, o cronograma, os testes e o snapshot.
