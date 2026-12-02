# Relatório — cartas AIP da Ásia

> **Documento final da região.** Este é o relatório apresentado a quem for usar o SimNav. Cada país/território validado foi registrado aqui no mesmo ato em que catálogo, conector, testes e snapshot foram atualizados.
>
> **Última atualização:** 2026-12-02 — **CONCLUÍDO**  
> **Escopo:** Ásia (Oriente Médio, Sul da Ásia, Sudeste Asiático, Leste Asiático e Ásia Central), com os territórios CX, CC e IO e o Kuwait representado pelo código `OK` do catálogo.  
> **Convenção transcontinental:** AM, AZ, GE, KZ, RU, TR e CY continuam contabilizados no relatório da Europa. O Cazaquistão foi revalidado nesta ronda (UAAA, 58 cartas), mas não entra nas contagens asiáticas.  
> **Catálogo autoritativo:** `catalog/sources.json`.

---

## 1. Objetivo

Aplicar à Ásia o mesmo processo usado na América do Sul, América Central, América do Norte e Europa:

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
| `partial` | Há fonte oficial e conector, mas com limitação de cobertura (PDF monolítico, edição incompleta ou WAF). |
| `cataloged` | Fonte oficial pública conhecida, mas sem consulta por carta ativa neste ambiente. |
| `unavailable` | Sem fonte oficial pública operacional integrável sem autenticação. |

---

## 3. Resultado da região

| Estado | Entradas | Observação |
|---|---:|---|
| `available` | **16** | Cartas por aeródromo, servidas ao vivo pelo proxy local. |
| `partial` | **9** | Afeganistão, Bangladesh, Butão, Brunei, Macau, Maldivas, Nepal, Síria e Timor-Leste. |
| `cataloged` | **1** | Omã: fonte pública viva globalmente, mas inacessível desta rede. |
| `unavailable` | **22** | Exigem login/assinatura, impõem WAF ou não têm AIP pública. |
| **Total** | **48** | Ásia + CX/CC/IO + Kuwait (`OK`). |

Somando às quatro regiões anteriores, o catálogo global ficou com **249 entradas**: **106 `available`, 23 `partial`, 9 `cataloged` e 111 `unavailable`**. A consulta de cartas está funcional em **128 entradas** (106 `available` + 22 `partial` com conector). Chipre é a única `partial` sem conector.

---

## 4. O que já funcionava e foi revalidado ao vivo

Todos os conectores abaixo responderam em 2026-12-01/02, com URL de amostra permitida pelo proxy local:

| País | ICAO testado | Cartas | Conector |
|---|---|---:|---|
| Afeganistão | OAKB | 17 | `af_acaa` |
| Bahrein | OBBI | 41 | `bh_caa` |
| Bangladesh | VGHS | 34 | `bd_caab` |
| Brunei | WBSB | 23 | `bn_dca` |
| Hong Kong | VHHH | 43 | `hk_cad` |
| Índia | VIDP | 160 | `in_aai` |
| Coreia do Sul | RKSI | 15 | `kr_koca` |
| Kuwait | OKBK | 31 | `kw_dgca` |
| Macau | VMMC | 134 | `mo_aacm` |
| Maldivas | VRMM | 101 | `mv_mnats` |
| Malásia | WMKK | 197 | `my_caam` |
| Mongólia | ZMUB | 13 | `mn_ais` |
| Nepal | VNKT | 81 | `np_caan` |
| Catar | OTHH | 45 | `qa_caa` |
| Singapura | WSSS | 108 | `aim_sg` |
| Sri Lanka | VCBI | 43 | `lk_aims` |
| Síria | OSDI | 25 | `sy_gaca` |
| Taiwan | RCTP | 62 | `tw_caa` |
| Tailândia | VTBS | 174 | `aim_th` |
| Timor-Leste | WPDL | 12 | `tl_aactl` |
| Vietnã | VVNB | 142 | `vn_vatm` |
| Cazaquistão¹ | UAAA | 58 | `kz_ans` |

¹ Transcontinental, contabilizado no relatório da Europa.

### Correções feitas em conectores existentes

- **Índia (`in_aai`):** a home `aim-india.aai.aero` passou a redirecionar para uma SPA em `aim-india.aai.aero.in`, cujo `/eaip/` devolve 403 e cujos downloads exigem login. Os pacotes mensais continuam públicos em `https://aim-india.aai.aero/eaip/eaip-v2-MM-AAAA/`. O provider passou a descobrir a edição pela pasta mensal e pelo `Cover-body-en-GB.html` (campo *Currently Effective Issue*), usando como fallback o índice antigo quando disponível. Em 2026-12-01 a edição vigente era `eaip-v2-11-2026` (AIP AMDT 11/2026, efetiva 26 NOV 2026); `eaip-v2-12-2026` retorna 404. VIDP devolve **160 cartas**.
- **Bangladesh (`bd_caab`):** o diretório `new.caab.gov.bd/aip/aerodromes/` lista apenas parte dos PDFs. O provider passou a usar fallback direto para `<icao>.pdf` quando o ICAO não está no índice. VGHS 34, VGJR 11 e VGSY 16 páginas; VGEG retorna 0 porque o PDF existe (2,1 MB) mas `page_count` = 0 (arquivo malformado) e VGBR retorna 404.
- **Allow-list do proxy:** incluídos `new.caab.gov.bd`, `aip.caam.gov.my`, `e-aip.caanepal.gov.np`, `www.aimibsrilanka.lk`, `aim-india.aai.aero.in`, `www.doat.gov.bt`, `aimss.sans.com.sa`, `ais.ansp.kg` e `www.caica.ru` nos defaults de `config.py`. O `ChartService` continua unindo a lista padrão à do `config.json`.
- **Singapura (`aim_sg`):** a validação ao vivo encontrou o pacote `02-DEC-2026/AIP-1/2026-10-29-000000/`; WSSS devolveu 108 cartas. Nenhuma alteração de código foi necessária.
- **Tailândia (`aim_th`):** edição vigente `2026-11-26-AIRAC`; VTBS devolveu 174 cartas.
- **Malásia (`my_caam`):** edição vigente `2026-11-03` (não-AIRAC); WMKK 197 e WBKK 69.
- **Vietnã (`vn_vatm`):** edição vigente `2026-10-29-AIRAC`; VVNB 142 cartas.
- **Sri Lanka (`lk_aims`):** pacote `AIP_2602/Eurocontrol/SRI LANKA/2026-11-26-AIRAC`; VCBI 43 e VCCC 5.
- **Nepal (`np_caan`):** VNKT 81 e VNPK 15 páginas explodidas a partir do PDF AD 2 monolítico.

---

## 5. Novos conectores implementados

Quatro países que constavam como `unavailable` tinham fonte pública real. Três passaram a `available` e um a `partial`.

### 5.1 Arábia Saudita — `sa_sans` (`available`)

- **Fonte:** Saudi Air Navigation Services (SANS AIM / GACA), eAIP público.
- **Portal:** `https://aimss.sans.com.sa/`
- **Descoberta:** `https://aimss.sans.com.sa/assets/FileManagerFiles/History-en-SA.html` lista as emendas como `AIRAC AIP AMDT 12_26_2026_11_26/index.html` (a data efetiva é o sufixo). O provider escolhe a emenda em vigor, não a futura.
- **Edição vigente em 2026-12-01:** `AIRAC AIP AMDT 12/26`, efetiva 26 NOV 2026; próxima em 24 DEZ 2026.
- **Páginas:** `eAIP/menu.html` (62 aeródromos AD 2) e `eAIP/AD 2 <ICAO> ...-en-US.html`; PDFs oficiais em `documents/Root_WePub/...`.
- **Validação:** OEJN **120 cartas**, OERK **96**, OEMA **69** (ADC/PDC/AGMC/AOC/SID/STAR/IAC/VAC/OTHER). Amostra OEJN com 8.308.452 bytes, `200 application/pdf`, `%PDF-`.
- **Classificação anterior:** `unavailable`, `auth_required: true`. Estava errada: o eAIP é público, sem login.

### 5.2 Quirguistão — `kg_ansp` (`available`)

- **Fonte:** Kyrgyzaeronavigatsia (ANSP), eAIP público.
- **Portal:** `https://ais.ansp.kg/eaip/`
- **Descoberta:** a raiz `https://ais.ansp.kg/` lista as edições como `/eaip/<AAAA-MM-DD>-AIRAC/html`; o provider escolhe a mais recente já em vigor.
- **Edição vigente:** `2026-11-26-AIRAC` (issue 009/2026).
- **Páginas:** `eAIP/UC-AD-2.<ICAO>-en-GB.html`; PDFs em `graphics/eAIP/`, com 11 aeródromos UC*.
- **Validação:** UCFM **18 cartas** (ADC 1, AGMC 2, SID 4, STAR 1, IAC 4, AOC 2, VAC 1, OTHER 3) e UCFB **13**. Amostra UCFM com 272.992 bytes, `200 application/pdf`, `%PDF-`.
- **Classificação anterior:** `unavailable`. Estava errada.

### 5.3 Turcomenistão — `tm_caica` (`available`)

- **Fonte:** CAA Turkmenistan / CAICA, AIP público em host externo.
- **Portal:** `http://www.caica.ru/aiptkm/validaip/`
- **Descoberta:** `html/eng.htm` é um frameset cujo menu `html/menueng.htm` contém entradas `ItemLink("<pdf>","<título>")`. O provider filtra `ad/ad2/<ICAO>/`, ignora o PDF de texto (`-txt.pdf`) e classifica pelo título.
- **Edição:** pacote `validaip` vigente (AIRAC AIP AMDT 13/26, efetiva 24 DEZ 2026 no momento da verificação).
- **Cobertura:** 7 aeródromos AD 2 (UTAA, UTAN, UTAT, UTAE, UTAM, UTAV, UTAK).
- **Validação:** UTAA **25 cartas** (ADC 1, AGMC 1, SID 2, STAR 2, IAC 10, AOC 2, VAC 1, MIN 1, OTHER 5) e UTAK **15**. Amostra UTAA com 358.441 bytes, `200 application/pdf`, `%PDF-`.
- **Classificação anterior:** `unavailable`. Estava errada.

### 5.4 Butão — `bt_doat` (`partial`)

- **Fonte:** Department of Air Transport (DoAT), AIP público.
- **Portal:** `https://www.doat.gov.bt/aip/`
- **Descoberta:** a página lista um PDF AD 2 monolítico por aeródromo, `AD2_1-Aerodromes-<ICAO>.pdf`, com query string `?ver=...`; o regex aceita a query.
- **Validação:** VQPR **20 páginas**, VQBT **14**, VQGP **9**, VQTY **12**; PDFs `200 application/pdf` com `%PDF-`.
- **Classificação:** `partial`, porque é um PDF AD 2 monolítico por aeródromo (texto e cartas), sem um arquivo por carta.

---

## 6. Fonte pública sem consulta ativa (`cataloged`)

| País | Fonte | Situação |
|---|---|---|
| Omã | `https://aim.caa.gov.om/eAIP_Oman/` | eAIP IDS público, sem login, com pacote `final/2026-11-26/` e 12 aeródromos AD 2. A fonte está viva globalmente (confirmada por fetch independente), mas o handshake TLS falha a partir desta rede (`ReadTimeout`, mesmo com `verify=False`). O `om_caa` foi retirado do registo ativo e o status passou a `cataloged`; o código permanece no repositório para reativação quando a rede permitir. |

---

## 7. Fontes que exigem autenticação (`unavailable`)

| País | Situação |
|---|---|
| China | `eaipchina.cn` exige registo gratuito com organização e captcha; o endpoint público de publicações devolve lista vazia sem sessão. Sem índice anónimo por aeródromo. |
| Japão | O AIS JAPAN foi descontinuado em 10 MAR 2026 e substituído pelo portal SWIM; *AIP Browsing* e *AIP File Download* exigem conta SWIM e pedido de utilização do serviço. |
| Indonésia | O portal PIA é uma SPA com Sign In/Sign Up; a distribuição do AIP é pelo iWISH, com login. Sem eAIP HTML público nem PDFs por carta. |
| Filipinas | `ais.caap.gov.ph` é um eAIP por assinatura, atrás de Incapsula (403 a clientes automatizados). |
| Camboja | `aim.cats.com.kh/eaip` redireciona para Keycloak; credenciais fornecidas pelo administrador do AIM Portal. |
| Israel | `files.iaa.gov.il/AIS/` publica página de manutenção e o AIP em `gov.il` está protegido por Cloudflare/captcha. |
| Emirados Árabes Unidos | A página pública da GCAA leva a *AIP View/Subscribe* e `login.aspx`; as bibliotecas AIP redirecionam para autenticação. |
| Líbano | O novo portal `caa.gov.lb` não tem secção AIP/AIS e não existe subdomínio `aip/eaip`. |
| Uzbequistão | `uzca.uz` é uma SPA sem rotas/API de AIP; `caa.uz` tem certificado inválido. |

## 8. Territórios/fontes sem AIP pública operacional (`unavailable`)

| País/Território | Fundamento |
|---|---|
| Irã | Portal CAO.IRI responde 403 e `aim.airport.ir` dá timeout; sem eAIP público com cartas OI* indexáveis. |
| Iraque | `icaa.gov.iq` mantém desafio Cloudflare 403; sem subdomínio `aip/eaip/aim` público. |
| Jordânia | A página AIS da CARC declara um IAIP em PDF por secções, mas `carc.gov.jo` está offline (timeout na origem; proxies independentes devolvem 424/522) e não há cartas por aeródromo confirmadas. |
| Coreia do Norte | Não foi encontrado portal AIS/eAIP oficial público; `airkoryo.com.kp` devolve 404. |
| Laos | `dcal.gov.la/en/ans` declara explicitamente *“No airspace data published yet”*; não publica AIP, AIRAC nem cartas VL*. |
| Mianmar | O portal mudou de eAIP Eurocontrol para WordPress (`/aip-amdts`), com PDFs AD 2 monolíticos, mas devolve 401 *Security Verification* e dá timeout nesta rede. O `mm_dca` foi retirado do registo ativo. |
| Paquistão | `paa.gov.pk` e `caapakistan.com.pk` não expõem eAIP/AD 2 públicos; `ais.caapakistan.com.pk` está inacessível. |
| Palestina | Sem aviação civil operacional; aeroporto de Gaza fechado. |
| Tajiquistão | `caa.tj` resolve mas dá timeout; sem subdomínio `aip/eaip` público. |
| Iêmen | `cama.gov.ye` não menciona AIP/AIS e não existe `aip/eaip.cama.gov.ye`. |
| Ilha Christmas / Ilhas Cocos | Cobertas pela Austrália (prefixo YP). |
| Território Britânico do Oceano Índico | Base militar (Diego Garcia); sem AIP civil público. |

---

## 9. Limitações declaradas

- **Omã:** a fonte é pública e operacional fora desta rede; o bloqueio é de TLS/egress local, não de autenticação. O status `cataloged` evita prometer cobertura que o ambiente atual não entrega.
- **Mianmar:** o conteúdo é público em navegador, mas o host impõe desafio anti-bot e não conecta de forma estável. Não foi usado navegador headless nem contorno de proteção.
- **Índia:** a home oficial exige login para downloads; o conector usa apenas as pastas mensais públicas. Se a AAI passar a fechar essas pastas, a cobertura cai para 0.
- **Bangladesh:** VGEG tem PDF presente mas malformado (`page_count` = 0); VGBR não existe no diretório. A cobertura é best-effort.
- **Butão, Brunei, Macau, Maldivas, Nepal, Afeganistão, Síria e Timor-Leste:** a fonte é um PDF AD 2 monolítico (ou conjunto muito reduzido), sem um arquivo por carta; a consulta é por página e o status é `partial`.
- **Arábia Saudita, Quirguistão e Turcomenistão:** a descoberta depende do padrão de datas do portal (SANS/KG) ou do menu JavaScript da CAICA (TM); mudanças de layout exigem ajuste do provider.
- **Cazaquistão:** revalidado (UAAA 58 cartas), mas contabilizado no relatório da Europa por ser transcontinental.

---

## 10. Testes e integridade

- `tests/test_charts.py`: **205 passed**, incluindo contratos novos para `sa_sans`, `kg_ansp`, `tm_caica`, `bt_doat`, o fallback de `bd_caab` e a descoberta mensal de `in_aai`.
- `tests/test_catalog.py`: **59 passed**, incluindo a matriz de status/`auth_required` da Ásia e a reclassificação de Mianmar e Omã.
- `tests/test_charts.py` + `tests/test_catalog.py`: **264 passed**.
- Amostras PDF dos três conectores novos: OEJN 8.308.452 bytes, UCFM 272.992 e UTAA 358.441, todas `200 application/pdf` com assinatura `%PDF-`.
- Bateria completa: **432 passed, 29 failed, 3 warnings, 11 subtests passed**. As 29 falhas são de ambiente, não de cartas: testes Playwright sem o servidor local `127.0.0.1:8000` no ar, testes Node apontando para `E:\Projetos\simnav` e cobrando comportamentos antigos de magenta/halo, e os casos antigos de `weather.py` e `test_navdata.py`. A suíte de cartas/catálogo passou integralmente (264/264).
- `config.json` foi restaurado ao hash autoritativo de 5 perfis após os testes.
- Hashes SHA-256 finais:
  - `sa_sans.py` `E0F02337EAACE0700D93D4AE8037DDE4FE6F88CAC1778F56502C4739471C7598`
  - `kg_ansp.py` `8260DE5C7C41A18A68C78134D9F27028104A5890E3B25BD92E529EB8D15A6452`
  - `tm_caica.py` `587C66C3BACB7C3F8E6B46EF044D2CAF6C429359A785EA9E97473F4910CDBF3C`
  - `bt_doat.py` `BFA47139B811F8ACC2C3E4B92EB3EE26902539541A1DAA240DBA87219535551B`
  - `bd_caab.py` `3CD8D3B7519E4AB900BB91B1088D9CE4BDBEB264AA0B02F2AB504F04836E536F`
  - `in_aai.py` `2F7838D41F3AD675949D14EBE75DE6C12B4681CE1E4CA2EE011001DD95C557A9`
  - `providers/__init__.py` `FEE35E498F9F83BB569253B713CD03E0C7AE21C32662630772A9A38807B82C4C`
  - `service.py` `824EA7B494AA7910154CA3A7C8363FCEA1ACD72088FCD1596E973F94C271A00C`
  - `config.py` `A7111F7CC34747F7AE8391FFCEC032B3929447D8A41FEBBA7DC45E72DB40260E`
  - `catalog/sources.json` `96411607154B399018B39E67C3A731B3A84B9439B67AA02DD7D4AD6EC11D40FD`
  - `tests/test_charts.py` `2977981B9F96CDF25AD1F38BB4C0F1A3AC88AAE825B8E4A11EB9E24FCDAE78B9`
  - `tests/test_catalog.py` `8CD078107C08F3242ED9E0AD4AB94A3157597495CCF2C8C74B78DFD770324A65`
  - `COBERTURA_CARTAS.md` `245D303417ACDB1F7AD03C7E52CEB5FD019830527132FB34CC6388F77E6C859D`
- `config.json` `7AF78E672758440F355E6D8B312B0760BA0BDEFC9194C3CBF7ED8103783EFCB2`; `app.js` `F40DA90B31BD453D0189CEEDFCFFB8771BEEBBDF597372EA95E1110FAF6DCEC0` (`fuel30`), `style.css` `B33415E5B0BB979369778DA9A657C00EA8D420969943BE72FB48A1D9D673A9B6`, `index.html` `2E77A9F95D9CD45B147B0157B438756A83AE88AFAF1882E317D89EED25F97419`.
- `COBERTURA_CARTAS.md` regenerado: **249 entradas, 128 funcionais (106 `available` + 22 `partial` com conector), 111 `unavailable`, 9 `cataloged`, 1 `partial` sem conector**.
- Nada foi commitado, pushed, em PR ou enviado para review.

---

## 11. Registro de atualizações

| Data | Atualização |
|---|---|
| 2026-12-01 | Validação ao vivo dos 25 conectores asiáticos ativos; correção da allow-list para 9 hosts. |
| 2026-12-01 | Índia: descoberta do pacote mensal público e retorno de VIDP 160. |
| 2026-12-01 | Bangladesh: fallback direto `<icao>.pdf`; VGHS 34, VGJR 11, VGSY 16. |
| 2026-12-01 | Implementação de `bt_doat` (VQPR 20, VQBT 14, VQGP 9, VQTY 12). |
| 2026-12-01 | Implementação de `sa_sans` (OEJN 120, OERK 96, OEMA 69). |
| 2026-12-01 | Implementação de `kg_ansp` (UCFM 18, UCFB 13). |
| 2026-12-01 | Implementação de `tm_caica` (UTAA 25, UTAK 15). |
| 2026-12-01 | Mianmar reclassificado para `unavailable`; `mm_dca` retirado do registo ativo. |
| 2026-12-01 | Omã reclassificado para `cataloged`; `om_caa` retirado do registo ativo por bloqueio TLS local. |
| 2026-12-02 | Catálogo, testes, `COBERTURA_CARTAS.md`, cronograma e snapshot sincronizados. |
