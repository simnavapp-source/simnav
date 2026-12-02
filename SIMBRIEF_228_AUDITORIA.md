# Auditoria dos 228 airframes públicos do SimBrief

- Fonte: `https://www.simbrief.com/api/inputs.airframes.json`
- Catálogo local gerado em: `2026-11-30T03:33:47Z`
- Tipos encontrados: **228**
- Regra: nenhuma matrícula, FIN, SELCAL, hexcode ou airframe de usuário entra no cadastro.
- Mach/KIAS e perfis publicados são convertidos por ISA/gradiente de 3°; a ficha registra a derivação.
- **Teto:** o valor publicado em pés inteiros é usado exatamente. Quando a base publica `service ceiling` menor que o teto máximo/operacional (ex.: Global Express: 41.000 ft e 51.000 ft), prevalece o máximo publicado e a diferença fica registrada na ficha. Quando só existe conversão métrica (ex.: OpenAP 16.000 m), o valor é travado para baixo em múltiplo de 1.000 ft; um teto publicado depois substitui essa derivação. GLEX e GLF6 ficam em **51.000 ft**.
- **Carga máxima:** `maxcargo: false`/`0` do SimBrief é tratado como “não publicado”, nunca como peso zero. Sem valor publicado, usa-se `MZFW − OEW` com a origem registrada; o campo não fica em `0`.
- **Alcance do traslado:** a autonomia declarada pelo usuário continua soberana. Quando ela está vazia, o alcance publicado limita o cálculo feito com capacidade/fluxo/TAS. A tabela pública ATR 72 (`https://en.wikipedia.org/wiki/ATR_72#Specifications`, consultada em 2026-11-30, com folhetos oficiais ATR) fornece AT72 862 NM, AT73 791 NM, AT75 **772 NM** e AT76 758 NM. O campo `pf-autonomia` nunca é preenchido pela busca; o alcance público vai para `pf-range`/`combustivel.rangePublicadoNm` e aparece na ficha e no aviso do traslado.

## Cobertura consolidada (somente catálogo local + DOC 8643; sem Wikipédia/OpenAP)

| Campo | Tipos preenchidos | Tipos em branco |
|---|---:|---:|
| TAS cruzeiro | 228 | 0 |
| aproximação | 101 | 127 |
| TAS subida | 228 | 0 |
| fpm subida | 228 | 0 |
| TAS descida | 228 | 0 |
| fpm descida | 228 | 0 |
| alt. cruzeiro | 228 | 0 |
| pista | 218 | 10 |
| OEW | 228 | 0 |
| MZFW | 228 | 0 |
| MTOW | 228 | 0 |
| MLW | 228 | 0 |
| carga | 228 | 0 |
| combustível | 228 | 0 |
| fluxo | 228 | 0 |
| teto | 228 | 0 |
| pax | 228 | 0 |
| pax/kg | 228 | 0 |
| bag/kg | 228 | 0 |
| diversão | 228 | 0 |
| equip | 227 | 1 |
| transponder | 227 | 1 |
| motor | 220 | 8 |

Os campos em branco não foram inventados. Wikipédia, OpenAP, WRAP e aerofly-data continuam
sendo consultados quando há rede e podem completar os casos abaixo.

## Avião por avião

| ICAO | Aeronave | Preenchidos | Ainda em branco | Velocidade publicada | Atualização do tipo |
|---|---|---:|---|---|---|
| A148 | An-148 | 22/23 | aproximação | Mach 0.78 | 2025-12-05T19:26:25Z |
| A20N | A320neo | 22/23 | aproximação | Mach 0.78 | 2025-12-14T04:04:15Z |
| A21N | A321neo | 22/23 | aproximação | Mach 0.78 | 2025-12-14T04:04:15Z |
| A225 | An-225 Mriya | 22/23 | aproximação | Mach 0.74 | 2024-10-23T20:39:50Z |
| A306 | A300-600 | 23/23 | — | Mach 0.78 | 2024-07-14T16:39:26Z |
| A30B | A300B | 23/23 | — | Mach 0.78 | 2023-07-02T17:11:45Z |
| A30F | — | 22/23 | aproximação | Mach 0.78 | 2024-07-14T16:39:26Z |
| A310 | A310 | 23/23 | — | Mach 0.80 | 2024-07-14T16:39:26Z |
| A318 | A318 | 23/23 | — | Mach 0.78 | 2025-10-27T19:31:37Z |
| A319 | A319 | 23/23 | — | Mach 0.78 | 2025-10-27T19:31:37Z |
| A320 | A320 | 23/23 | — | Mach 0.78 | 2024-07-14T16:39:26Z |
| A321 | A321 | 23/23 | — | Mach 0.78 | 2024-07-14T16:39:26Z |
| A332 | A330-200 | 23/23 | — | Mach 0.80 | 2024-07-14T16:39:26Z |
| A333 | A330-300 | 23/23 | — | Mach 0.80 | 2024-07-14T16:39:26Z |
| A338 | A330-800neo | 22/23 | aproximação | Mach 0.80 | 2025-02-12T18:03:56Z |
| A339 | A330-900neo | 22/23 | aproximação | Mach 0.80 | 2025-02-12T18:03:56Z |
| A342 | A340-200 | 23/23 | — | Mach 0.80 | 2024-10-23T20:39:50Z |
| A343 | A340-300 | 23/23 | — | Mach 0.80 | 2024-10-23T20:39:50Z |
| A345 | A340-500 | 23/23 | — | Mach 0.83 | 2026-03-19T00:00:07Z |
| A346 | A340-600 | 23/23 | — | Mach 0.83 | 2026-03-19T00:00:11Z |
| A359 | A350-900 | 23/23 | — | Mach 0.85 | 2025-02-26T20:35:59Z |
| A35K | A350-1000 | 22/23 | aproximação | Mach 0.85 | 2025-02-26T20:35:59Z |
| A388 | A380-800 | 23/23 | — | Mach 0.85 | 2026-09-10T21:03:18Z |
| A3ST | A300-600ST Beluga | 23/23 | — | Mach 0.68 | 2023-07-02T17:11:45Z |
| AC11 | — | 22/23 | aproximação | 130 KIAS | 2026-08-17T02:12:20Z |
| AC1T | — | 22/23 | aproximação | 140 KIAS | 2026-08-17T19:01:45Z |
| AEST | PA-60 Aerostar | 23/23 | — | 160 KIAS | 2025-07-03T22:11:16Z |
| AT43 | 42-300 | 23/23 | — | 240 KIAS | 2024-05-23T23:32:58Z |
| AT45 | 42-500 | 23/23 | — | 240 KIAS | 2024-05-23T23:32:58Z |
| AT46 | 42-600 | 22/23 | aproximação | 240 KIAS | 2024-05-23T23:32:58Z |
| AT72 | 72-200 | 23/23 | — | 240 KIAS | 2026-11-06T20:55:08Z |
| AT73 | 72-210 | 22/23 | aproximação | 240 KIAS | 2026-11-06T20:55:08Z |
| AT75 | 72-500 | 22/23 | aproximação | 240 KIAS | 2026-11-06T20:55:08Z |
| AT76 | 72-600 | 22/23 | aproximação | 240 KIAS | 2026-11-06T20:55:08Z |
| B190 | — | 22/23 | aproximação | 215 KIAS | 2024-04-01T22:52:03Z |
| B350 | — | 22/23 | aproximação | 240 KIAS | 2025-07-14T18:34:51Z |
| B36T | — | 22/23 | aproximação | 180 KIAS | 2025-11-03T18:10:38Z |
| B37M | 737 MAX 7 | 22/23 | aproximação | Mach 0.78 | 2026-10-01T18:19:02Z |
| B38M | 737 MAX 8 | 22/23 | aproximação | Mach 0.78 | 2026-10-01T17:41:50Z |
| B39M | 737 MAX 9 | 22/23 | aproximação | Mach 0.78 | 2026-10-01T17:41:57Z |
| B461 | BAe 146-100 | 23/23 | — | Mach 0.70 | 2025-07-03T17:24:02Z |
| B462 | BAe 146-200 | 23/23 | — | Mach 0.70 | 2025-07-03T17:24:02Z |
| B463 | BAe 146-300 | 23/23 | — | Mach 0.70 | 2025-07-03T17:24:02Z |
| B48F | — | 22/23 | aproximação | Mach 0.85 | 2025-11-02T22:32:43Z |
| B58T | — | 22/23 | aproximação | 180 KIAS | 2026-03-05T19:40:31Z |
| B60T | — | 22/23 | aproximação | 200 KIAS | 2024-05-11T17:32:12Z |
| B703 | 707-300 | 23/23 | — | Mach 0.82 | 2025-04-23T20:01:16Z |
| B712 | 717-200 | 23/23 | — | Mach 0.76 | 2024-05-07T04:43:31Z |
| B721 | 727-100 | 23/23 | — | Mach 0.80 | 2025-09-20T00:32:32Z |
| B722 | 727-200 | 23/23 | — | Mach 0.80 | 2025-09-20T00:32:32Z |
| B732 | 737-200 | 23/23 | — | Mach 0.74 | 2023-07-02T17:11:45Z |
| B733 | 737-300 | 23/23 | — | Mach 0.74 | 2024-07-14T16:39:26Z |
| B734 | 737-400 | 23/23 | — | Mach 0.74 | 2024-07-14T16:39:26Z |
| B735 | 737-500 | 23/23 | — | Mach 0.74 | 2024-07-14T16:39:26Z |
| B736 | 737-600 | 23/23 | — | Mach 0.78 | 2025-11-02T22:32:43Z |
| B737 | 737-700 | 23/23 | — | Mach 0.78 | 2025-11-02T22:32:43Z |
| B738 | 737-800 | 23/23 | — | Mach 0.78 | 2025-11-02T22:32:43Z |
| B739 | 737-900 | 23/23 | — | Mach 0.78 | 2025-11-02T22:32:43Z |
| B741 | 747-100 | 23/23 | — | Mach 0.85 | 2025-10-25T16:13:31Z |
| B742 | 747-200 | 23/23 | — | Mach 0.85 | 2025-10-07T13:29:47Z |
| B744 | 747-400 | 23/23 | — | Mach 0.85 | 2025-11-02T22:32:43Z |
| B748 | 747-8 | 23/23 | — | Mach 0.85 | 2025-11-02T22:32:43Z |
| B74F | — | 22/23 | aproximação | Mach 0.85 | 2025-11-02T22:32:43Z |
| B752 | 757-200 | 23/23 | — | Mach 0.80 | 2026-11-06T20:55:08Z |
| B753 | 757-300 | 23/23 | — | Mach 0.80 | 2026-08-03T21:27:21Z |
| B75F | — | 22/23 | aproximação | Mach 0.80 | 2026-11-06T20:55:08Z |
| B762 | 767-200 | 23/23 | — | Mach 0.80 | 2025-11-02T22:32:43Z |
| B763 | 767-300 | 23/23 | — | Mach 0.80 | 2025-11-02T22:32:43Z |
| B764 | 767-400 | 23/23 | — | Mach 0.80 | 2026-03-10T17:47:40Z |
| B76F | — | 22/23 | aproximação | Mach 0.80 | 2025-11-02T22:32:43Z |
| B772 | 777-200 | 23/23 | — | Mach 0.84 | 2025-11-02T22:32:43Z |
| B77F | — | 22/23 | aproximação | Mach 0.84 | 2025-11-02T22:32:43Z |
| B77L | 777-200LR | 22/23 | aproximação | Mach 0.84 | 2025-11-02T22:32:43Z |
| B77W | 777-300ER | 23/23 | — | Mach 0.84 | 2025-11-02T22:32:43Z |
| B788 | 787-8 Dreamliner | 23/23 | — | Mach 0.85 | 2025-11-02T22:32:43Z |
| B789 | 787-9 Dreamliner | 23/23 | — | Mach 0.85 | 2025-11-02T22:32:43Z |
| B78X | 787-10 Dreamliner | 22/23 | aproximação | Mach 0.85 | 2025-11-02T22:32:43Z |
| BBJ1 | — | 22/23 | aproximação | Mach 0.78 | 2025-11-02T22:32:43Z |
| BBJ2 | — | 22/23 | aproximação | Mach 0.78 | 2025-11-02T22:32:43Z |
| BBJ3 | — | 22/23 | aproximação | Mach 0.78 | 2025-11-02T22:32:43Z |
| BCS1 | A220-100 | 23/23 | — | Mach 0.78 | 2026-07-30T11:28:26Z |
| BCS3 | A220-300 | 23/23 | — | Mach 0.78 | 2026-07-30T11:20:01Z |
| BE20 | Model 200 King Air | 23/23 | — | 230 KIAS | 2024-05-07T04:43:31Z |
| BE24 | Model 24 Sierra | 20/23 | aproximação, equip, transponder | 135 KIAS | 2026-04-23T02:59:56Z |
| BE36 | Model 36 Bonanza | 23/23 | — | 160 KIAS | 2023-07-02T17:11:45Z |
| BE58 | Model 58 Baron | 23/23 | — | 175 KIAS | 2026-03-05T19:46:51Z |
| BE60 | Model 60 Duke | 23/23 | — | 190 KIAS | 2024-05-11T17:32:12Z |
| BE6G | — | 22/23 | aproximação | 200 KIAS | 2024-05-11T17:32:12Z |
| BE9L | Model 90 King Air | 23/23 | — | 180 KIAS | 2025-04-12T01:50:23Z |
| BN2P | — | 22/23 | aproximação | 140 KIAS | 2025-04-12T01:56:13Z |
| BT36 | Model 36 Bonanza (G36) | 22/23 | aproximação | 160 KIAS | 2025-11-03T18:10:38Z |
| C130 | C-130 Hercules | 23/23 | — | 280 KIAS | 2023-11-01T12:35:50Z |
| C160 | — | 22/23 | aproximação | 140 KIAS | 2024-05-28T15:46:56Z |
| C17 | C-17 Globemaster III | 22/23 | aproximação | Mach 0.74 | 2024-03-15T16:27:22Z |
| C172 | 172 Skyhawk | 23/23 | — | 105 KIAS | 2026-04-23T02:30:24Z |
| C182 | 182 Skylane | 22/23 | aproximação | 120 KIAS | 2026-04-23T02:37:37Z |
| C208 | 208 Caravan | 23/23 | — | 150 KIAS | 2025-03-26T23:00:02Z |
| C212 | C212 | 22/23 | pista | 187 KIAS | 2026-08-16T14:17:05Z |
| C25A | 525A CitationJet CJ2 | 23/23 | — | Mach 0.70 | 2025-12-14T19:35:03Z |
| C25B | 525B CitationJet CJ3 | 23/23 | — | Mach 0.72 | 2025-12-14T19:35:03Z |
| C25C | 525C CitationJet CJ4 | 23/23 | — | Mach 0.78 | 2025-12-14T19:35:03Z |
| C30J | C-130J Super Hercules | 22/23 | aproximação | Mach 0.57 | 2026-09-12T02:36:16Z |
| C310 | 310 | 23/23 | — | 165 KIAS | 2023-07-02T17:11:45Z |
| C337 | 337 Super Skymaster | 23/23 | — | 140 KIAS | 2026-04-23T03:23:24Z |
| C404 | 404 Titan | 21/23 | pista, motor | 205 KIAS | 2023-07-02T17:11:45Z |
| C408 | — | 21/23 | aproximação, pista | 187 KIAS | 2025-01-12T05:21:52Z |
| C414 | 414 | 23/23 | — | 140 KIAS | 2023-07-02T17:11:45Z |
| C46 | — | 22/23 | aproximação | 180 KIAS | 2023-09-18T01:54:54Z |
| C510 | 510 Citation Mustang | 23/23 | — | Mach 0.57 | 2024-01-17T22:21:15Z |
| C525 | 525 CitationJet | 23/23 | — | Mach 0.63 | 2026-05-25T17:54:09Z |
| C550 | 550 Citation II | 21/23 | aproximação, pista | Mach 0.64 | 2023-07-02T17:11:45Z |
| C56X | 560XL Citation Excel | 23/23 | — | Mach 0.74 | 2026-10-10T03:19:31Z |
| C680 | 680 Citation Sovereign | 23/23 | — | Mach 0.76 | 2026-03-07T00:36:44Z |
| C68A | 680A Citation Latitude | 22/23 | aproximação | Mach 0.76 | 2026-11-25T16:11:48Z |
| C700 | 700 Citation Longitude | 22/23 | aproximação | Mach 0.82 | 2025-01-25T06:18:32Z |
| C750 | 750 Citation X | 23/23 | — | Mach 0.86 | 2025-03-05T02:01:39Z |
| C919 | — | 22/23 | aproximação | Mach 0.78 | 2025-12-31T16:25:05Z |
| CL30 | Challenger 300 | 23/23 | — | Mach 0.82 | 2024-10-22T19:38:13Z |
| CL35 | Challenger 350 | 22/23 | aproximação | Mach 0.82 | 2024-10-22T19:38:13Z |
| CL60 | Challenger 600 | 23/23 | — | Mach 0.80 | 2025-06-02T23:31:05Z |
| CONI | C-121 Constellation | 22/23 | aproximação | 190 KIAS | 2026-04-23T03:14:59Z |
| CONS | — | 22/23 | aproximação | 187 KIAS | 2026-04-23T03:17:20Z |
| CRJ2 | CRJ-200 | 23/23 | — | Mach 0.72 | 2024-07-14T16:39:26Z |
| CRJ5 | — | 22/23 | aproximação | Mach 0.78 | 2024-07-14T16:39:26Z |
| CRJ7 | CRJ-700 | 23/23 | — | Mach 0.78 | 2024-07-14T16:39:26Z |
| CRJ9 | CRJ-900 | 22/23 | aproximação | Mach 0.78 | 2024-07-14T16:39:26Z |
| CRJX | CRJ-1000 | 22/23 | aproximação | Mach 0.78 | 2024-07-14T16:39:26Z |
| D328 | — | 22/23 | aproximação | 240 KIAS | 2023-05-24T16:52:22Z |
| DA40 | — | 22/23 | aproximação | 120 KIAS | 2026-08-16T22:25:41Z |
| DA42 | — | 22/23 | aproximação | 160 KIAS | 2024-03-13T22:11:00Z |
| DA4N | — | 22/23 | aproximação | 120 KIAS | 2026-08-16T22:20:58Z |
| DA62 | — | 22/23 | aproximação | 150 KIAS | 2024-03-14T02:10:41Z |
| DC10 | DC-10 | 22/23 | motor | Mach 0.82 | 2023-07-02T17:11:45Z |
| DC3 | DC-3 | 23/23 | — | 180 KIAS | 2026-04-23T03:03:36Z |
| DC6 | DC-6 | 22/23 | pista | 230 KIAS | 2026-04-23T03:06:25Z |
| DC85 | DC-8-50 | 23/23 | — | Mach 0.80 | 2025-02-18T19:39:42Z |
| DC86 | DC-8-60 | 22/23 | aproximação | Mach 0.80 | 2025-02-18T19:39:42Z |
| DC91 | DC-9-10 | 23/23 | — | Mach 0.78 | 2026-08-25T15:40:48Z |
| DC93 | DC-9-30 | 23/23 | — | Mach 0.78 | 2026-08-25T15:32:11Z |
| DH8A | — | 22/23 | aproximação | 195 KIAS | 2024-05-10T01:40:10Z |
| DH8B | — | 22/23 | aproximação | 200 KIAS | 2024-05-10T01:40:10Z |
| DH8C | — | 22/23 | aproximação | 200 KIAS | 2024-05-10T01:37:09Z |
| DH8D | — | 22/23 | aproximação | 280 KIAS | 2024-05-24T17:57:52Z |
| DHC2 | — | 20/23 | aproximação, pista, motor | 110 KIAS | 2023-07-02T17:11:45Z |
| DHC6 | — | 20/23 | aproximação, pista, motor | 140 KIAS | 2023-07-02T17:11:45Z |
| DHC7 | — | 22/23 | aproximação | 125 KIAS | 2024-05-24T18:02:11Z |
| E110 | EMB-110 Bandeirante | 23/23 | — | 230 KIAS | 2026-03-03T17:32:49Z |
| E135 | ERJ-135 | 23/23 | — | Mach 0.74 | 2025-01-31T06:24:08Z |
| E13L | — | 22/23 | aproximação | Mach 0.78 | 2026-03-11T13:45:31Z |
| E140 | — | 22/23 | aproximação | Mach 0.74 | 2024-05-07T04:43:31Z |
| E145 | ERJ-145 | 23/23 | — | Mach 0.74 | 2025-01-31T06:24:08Z |
| E170 | E170 | 23/23 | — | Mach 0.78 | 2025-11-03T22:01:55Z |
| E175 | — | 22/23 | aproximação | Mach 0.78 | 2025-11-03T22:01:55Z |
| E190 | E190 | 23/23 | — | Mach 0.78 | 2025-11-03T22:01:55Z |
| E195 | E195 | 22/23 | aproximação | Mach 0.78 | 2025-11-03T22:01:55Z |
| E19L | — | 22/23 | aproximação | Mach 0.78 | 2025-11-03T22:01:55Z |
| E50P | EMB-500 Phenom 100 | 23/23 | — | Mach 0.65 | 2024-05-07T04:43:31Z |
| E55P | EMB-505 Phenom 300 | 23/23 | — | Mach 0.70 | 2026-06-16T18:39:06Z |
| EA50 | — | 22/23 | aproximação | Mach 0.60 | 2023-07-02T17:11:45Z |
| EVAL | — | 22/23 | aproximação | 220 KIAS | 2024-08-24T15:53:14Z |
| F100 | — | 22/23 | aproximação | Mach 0.70 | 2026-06-27T14:35:01Z |
| F28 | — | 22/23 | aproximação | Mach 0.70 | 2025-03-10T11:10:18Z |
| F406 | F406 Caravan II | 22/23 | aproximação | 210 KIAS | 2025-11-07T19:41:30Z |
| F50 | — | 20/23 | aproximação, pista, motor | 210 KIAS | 2023-07-02T17:11:45Z |
| F70 | — | 22/23 | aproximação | Mach 0.70 | 2026-06-27T14:37:28Z |
| FA50 | — | 22/23 | aproximação | Mach 0.80 | 2026-07-22T21:52:01Z |
| FA7X | Falcon 7X | 23/23 | — | Mach 0.85 | 2026-10-09T23:54:16Z |
| FA8X | Falcon 8X | 22/23 | aproximação | Mach 0.85 | 2025-05-08T04:35:24Z |
| GA8C | — | 22/23 | aproximação | Mach 0.87 | 2026-11-06T20:55:08Z |
| GLEX | Global Express | 23/23 | — | Mach 0.85 | 2026-10-13T02:22:46Z |
| GLF4 | — | 22/23 | aproximação | Mach 0.80 | 2024-04-07T16:46:47Z |
| GLF6 | — | 22/23 | aproximação | Mach 0.85 | 2025-11-12T03:04:09Z |
| H25B | — | 22/23 | aproximação | Mach 0.70 | 2026-06-09T04:21:54Z |
| HDJT | — | 22/23 | aproximação | Mach 0.72 | 2024-08-15T15:02:35Z |
| IL18 | — | 22/23 | aproximação | 200 KIAS | 2026-09-10T18:33:55Z |
| IL76 | — | 22/23 | aproximação | Mach 0.80 | 2023-09-08T03:34:09Z |
| JS41 | — | 21/23 | aproximação, motor | 200 KIAS | 2023-07-02T17:11:45Z |
| KODI | — | 22/23 | aproximação | 160 KIAS | 2025-04-24T17:43:02Z |
| L101 | L-1011 TriStar | 23/23 | — | Mach 0.83 | 2026-03-31T17:45:17Z |
| L410 | — | 22/23 | aproximação | 220 KIAS | 2023-08-29T02:13:22Z |
| LJ25 | — | 22/23 | aproximação | Mach 0.77 | 2024-05-07T04:43:31Z |
| LJ35 | — | 22/23 | aproximação | Mach 0.75 | 2024-05-07T04:43:31Z |
| LJ45 | — | 22/23 | aproximação | Mach 0.76 | 2025-07-21T16:17:13Z |
| M600 | M600 | 22/23 | aproximação | 170 KIAS | 2025-03-26T23:00:02Z |
| MD11 | MD-11 | 22/23 | aproximação | Mach 0.82 | 2024-10-23T20:39:50Z |
| MD1F | — | 22/23 | aproximação | Mach 0.82 | 2024-10-23T20:39:50Z |
| MD82 | MD-82 | 23/23 | — | Mach 0.76 | 2025-07-21T16:17:13Z |
| MD83 | MD-83 | 23/23 | — | Mach 0.76 | 2025-07-21T16:17:13Z |
| MD88 | MD-88 | 23/23 | — | Mach 0.77 | 2025-07-21T16:17:13Z |
| MD90 | MD-90 | 22/23 | motor | Mach 0.77 | 2025-07-21T16:17:13Z |
| MU2 | — | 22/23 | aproximação | 190 KIAS | 2024-03-14T02:09:52Z |
| P06T | — | 22/23 | aproximação | 120 KIAS | 2026-04-23T03:24:10Z |
| P180 | — | 22/23 | aproximação | Mach 0.62 | 2026-05-05T03:07:44Z |
| P18E | — | 22/23 | aproximação | Mach 0.62 | 2026-05-05T03:07:38Z |
| P212 | — | 22/23 | aproximação | 165 KIAS | 2026-04-23T03:24:29Z |
| P46T | M500 | 23/23 | — | 170 KIAS | 2025-03-26T23:00:02Z |
| PA24 | PA-24 Comanche | 23/23 | — | 140 KIAS | 2023-08-19T14:35:08Z |
| PA31 | PA-31 Navajo | 23/23 | — | 170 KIAS | 2026-04-16T20:02:53Z |
| PA34 | PA-34 Seneca | 23/23 | — | 150 KIAS | 2024-09-04T03:02:35Z |
| PA44 | PA-44 Seminole | 23/23 | — | 150 KIAS | 2025-01-12T06:44:01Z |
| PAY3 | Cheyenne 3 | 23/23 | — | 230 KIAS | 2026-09-23T18:34:45Z |
| PC12 | — | 22/23 | aproximação | 220 KIAS | 2026-06-16T17:53:01Z |
| PC24 | — | 22/23 | aproximação | Mach 0.74 | 2025-11-12T03:08:11Z |
| PRM1 | — | 22/23 | aproximação | Mach 0.78 | 2026-03-29T21:38:57Z |
| R182 | — | 22/23 | aproximação | 120 KIAS | 2026-04-23T02:39:47Z |
| R722 | — | 22/23 | aproximação | Mach 0.80 | 2025-09-20T00:33:19Z |
| RJ1H | — | 22/23 | aproximação | Mach 0.70 | 2025-07-03T17:24:02Z |
| RJ70 | — | 22/23 | aproximação | Mach 0.70 | 2025-07-03T17:24:02Z |
| RJ85 | — | 22/23 | aproximação | Mach 0.70 | 2025-07-03T17:24:02Z |
| SB20 | — | 22/23 | aproximação | 280 KIAS | 2023-07-29T20:51:56Z |
| SF34 | — | 22/23 | aproximação | 195 KIAS | 2023-07-02T17:11:45Z |
| SF50 | — | 22/23 | aproximação | Mach 0.56 | 2025-03-26T23:00:02Z |
| SH33 | — | 21/23 | aproximação, pista | 187 KIAS | 2023-07-15T15:35:09Z |
| SH36 | — | 21/23 | aproximação, pista | 187 KIAS | 2023-07-15T15:35:09Z |
| SR22 | — | 22/23 | aproximação | 165 KIAS | 2026-04-23T03:24:47Z |
| SR2T | — | 22/23 | aproximação | 165 KIAS | 2024-10-22T19:40:33Z |
| STAR | — | 22/23 | aproximação | 180 KIAS | 2025-06-18T19:16:20Z |
| SU95 | — | 22/23 | aproximação | Mach 0.78 | 2023-04-15T11:53:56Z |
| SW4 | — | 22/23 | aproximação | 190 KIAS | 2023-07-02T17:11:45Z |
| T134 | Tu-134 | 22/23 | aproximação | Mach 0.70 | 2024-02-19T18:16:45Z |
| T154 | Tu-154 | 21/23 | aproximação, motor | Mach 0.80 | 2023-07-02T17:11:45Z |
| T204 | Tu-204 | 22/23 | aproximação | Mach 0.80 | 2023-12-23T03:27:32Z |
| TBM8 | — | 22/23 | aproximação | 210 KIAS | 2025-03-26T23:00:02Z |
| TBM9 | — | 22/23 | aproximação | 210 KIAS | 2025-03-26T23:00:02Z |
| VC10 | — | 22/23 | aproximação | Mach 0.82 | 2023-11-08T23:03:40Z |
| YK40 | Yak-40 | 22/23 | aproximação | Mach 0.70 | 2024-07-03T16:41:35Z |
| YK42 | Yak-42 | 22/23 | aproximação | Mach 0.80 | 2025-12-05T19:32:22Z |
| YS11 | - | 22/23 | aproximação | 190 KIAS | 2025-10-03T16:55:50Z |

## AT75 — reconciliação com a tabela pública ATR 72-500

| Dado | Tabela ATR 72-500 (Wikipédia/folheto oficial) | SimBrief/perfil salvo | Conduta |
|---|---|---|---|
| Cruzeiro | 275 kt (high speed cruise) | 240 KIAS @ 10.000 ft ≈ 279 kt TAS (derivação ISA) | O valor do perfil é mantido; os dois ficam em `wikitable_divergence` e `simbrief_speed_tas` |
| Teto | 25.000 ft | 25.000 ft | Sem divergência |
| OEW | 12.950 kg | 13.600 kg (in-service) | Valores publicados registrados; o perfil salvo não é sobrescrito |
| Carga máxima | 7.000 kg | 6.400 kg = 20.000 − 13.600 | Derivação registrada; campo do perfil preservado |
| Pista | 4.016 ft decolagem / 2.949 ft pouso | 4.300 ft / 2.100 ft | Pista mínima do perfil preservada; divergência registrada |
| Alcance com passageiros | **772 NM** | não publicado pelo SimBrief | Limite do traslado quando `pf-autonomia` está vazio; nunca vira autonomia declarada |

Sem o limite público, `5.000 kg ÷ 635 kg/h × 279 kt` daria cerca de 2.200 NM antes de reservas — um número derivado, não um alcance publicado. Com a correção, o gerador de traslado do AT75 mostra **772 NM** (ou a autonomia declarada, se menor).
