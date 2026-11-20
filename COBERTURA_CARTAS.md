# Relatório de cobertura — consulta de cartas (SimNav)

Total de entradas no catálogo: **249** (cobertura mundial, ISO 3166-1).

## Resumo

- **Funcionais (consulta de cartas operacional):** 106 — 88 `available` + 18 `partial`
- `unavailable`: 133
- `cataloged` (pacotes monolíticos, sem índice por carta): 9
- `partial` sem conector: 1

## Países/territórios COM consulta de cartas funcional

| Código | Nome | Status | Conector |
|---|---|---|---|
| AF | Afghanistan | partial | af_acaa |
| AL | Albânia | available | al_albcontrol |
| AM | Arménia | available | am_armats |
| AR | Argentina | available | anac_ar |
| AS | Samoa Americana | available | faa |
| AT | Áustria | available | lo_austrocontrol |
| AU | Austrália | available | au_airservices |
| AW | Aruba | available | tn_dcansp |
| BA | Bósnia e Herzegovina | available | ba_bhansa |
| BD | Bangladesh | partial | bd_caab |
| BE | Bélgica e Luxemburgo | available | eb_skeyes |
| BF | Burquina Fasso | available | asecna_aim |
| BH | Bahrain | available | bh_caa |
| BJ | Benim | available | asecna_aim |
| BM | Bermudas | available | bm_baa |
| BN | Brunei | partial | bn_dca |
| BQ | Bonaire, Santo Eustáquio e Saba | available | tn_dcansp |
| BR | Brasil | available | aisweb |
| BS | Bahamas | available | bs_bansa |
| BZ | Belize | available | cocesna |
| CF | República Centro-Africana | available | asecna_aim |
| CG | Congo | available | asecna_aim |
| CI | Costa do Marfim | available | asecna_aim |
| CL | Chile | available | chile_dgac |
| CM | Camarões | available | asecna_aim |
| CO | Colômbia | available | co_aerocivil |
| CU | Cuba | partial | cu_iacc |
| CV | Cabo Verde | partial | cv_asa |
| CW | Curaçao | available | tn_dcansp |
| CZ | Chéquia | available | cz_rlp |
| DE | Alemanha | available | de_dfs |
| DK | Dinamarca | available | dk_naviair |
| DO | República Dominicana | available | do_idac |
| DZ | Argélia | available | dz_sia |
| EE | Estónia | available | ee_eans |
| ES | Espanha | available | es_enaire |
| FA | África do Sul | partial | fa_caa |
| FI | Finlândia | available | ef_ais |
| FK | Ilhas Malvinas/Falkland | partial | fk_cad |
| FO | Ilhas Faroé | available | dk_naviair |
| FR | França | available | fr_sia |
| GA | Gabão | available | asecna_aim |
| GE | Geórgia | available | ge_airnav |
| GL | Gronelândia | available | dk_naviair |
| GQ | Guiné Equatorial | available | asecna_aim |
| GW | Guiné-Bissau | available | asecna_aim |
| HK | Hong Kong | available | hk_cad |
| HN | Honduras | available | cocesna |
| HU | Hungria | available | hu_hc |
| IN | Índia | available | in_aai |
| IS | Islândia | available | is_avians |
| KM | Comores | available | asecna_aim |
| KR | South Korea | available | kr_koca |
| KY | Ilhas Caimão | partial | ky_ciaa |
| KZ | Cazaquistão | available | kz_ans |
| LK | Sri Lanka | available | lk_aims |
| LP | Portugal | available | lp_nav |
| LV | Letónia | available | lv_lgs |
| LY | Líbia | partial | ly_caa |
| ME | Montenegro | available | rs_smatsa |
| MG | Madagáscar | available | asecna_aim |
| ML | Mali | available | asecna_aim |
| MM | Mianmar | partial | mm_dca |
| MN | Mongólia | available | mn_ais |
| MO | Macao | partial | mo_aacm |
| MR | Mauritânia | available | asecna_aim |
| MU | Mauritius | available | mu_caa |
| MV | Maldives | partial | mv_mnats |
| MY | Malaysia | available | my_caam |
| NA | Namibia | partial | na_ncaa |
| NC | New Caledonia | available | fr_sia |
| NE | Níger | available | asecna_aim |
| NO | Noruega | available | en_avinor |
| NP | Nepal | partial | np_caan |
| NZ | Nova Zelândia | available | nz_aip |
| OK | Kuwait | available | kw_dgca |
| OM | Oman | available | om_caa |
| PA | Panama | partial | pa_aac |
| PF | French Polynesia | available | fr_sia |
| PL | Polónia | available | ep_pansa |
| PR | Porto Rico | available | faa |
| QA | Qatar | available | qa_caa |
| RO | Roménia | available | ro_romatsa |
| RS | Sérvia | available | rs_smatsa |
| RW | Ruanda | available | rw_rac |
| SE | Suécia | available | es_lfv |
| SG | Singapura | available | aim_sg |
| SH | Santa Helena, Ascensão e Tristão da Cunha | available | sh_atns |
| SK | Eslováquia | available | sk_lps |
| SN | Senegal | available | asecna_aim |
| SS | Sudão do Sul | partial | ss_scaa |
| SV | El Salvador | available | cocesna |
| SX | São Martinho (Sint Maarten) | available | tn_dcansp |
| SY | Síria | partial | sy_gaca |
| TD | Chade | available | asecna_aim |
| TG | Togo | available | asecna_aim |
| TH | Tailândia | available | aim_th |
| TL | Timor-Leste | partial | tl_aactl |
| TT | Trinidad and Tobago | available | tt_caa |
| TW | Taiwan | available | tw_caa |
| UK | Reino Unido | available | uk_nats |
| US | Estados Unidos | available | faa |
| VI | Ilhas Virgens Americanas | available | faa |
| VN | Vietnã | available | vn_vatm |
| WF | Wallis e Futuna | available | fr_sia |
| XK | Kosovo | available | xk_kans |

## Países/territórios SEM consulta de cartas funcional (`unavailable`)

| Código | Nome | Observação |
|---|---|---|
| AD | Andorra | Verificado (2026-11-07): sem aeródromo ICAO nacional; catalogado unavailable (não aplicáve |
| AE | Emirados Árabes Unidos | Verificado ao vivo (2026-11-10): gcaa.gov.ae/en/ais/uae-aeronautical-information-publicati |
| AG | Antigua and Barbuda | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| AI | Anguilla | Sondado ao vivo (2026-11-10): caa.gov.tt/eastern-caribbean-eaip/ e as páginas printable-ai |
| AO | Angola | Verificado ao vivo (2026-11-07): enna.co.ao/ais acessível com links para aim.enna.co.ao/ca |
| AQ | Antártida | Território sem aviação civil comercial; sem AIP público. |
| AX | Ilhas Åland | Coberta pela Finlândia (prefixo EF); sem entrada separada. |
| AZ | Azerbaijan | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| BB | Barbados | Verificado ao vivo (2026-11-07): bcaa.gov.bb 403. Sem fonte oficial pública viável. |
| BG | Bulgária | Verificado: b-flip.bulatsa.com é uma SPA Angular (sem links <a> para PDFs no HTML; todas a |
| BI | Burundi | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| BO | Bolivia | Verificado ao vivo (2026-11-06): naabol.gob.bo/poais público mas sem cartas AD 2; ais.naab |
| BT | Bhutan | Verificado ao vivo (2026-11-07): bcaa.gov.bt timeout. |
| BV | Ilha Bouvet | Ilha desabitada; sem aviação civil. |
| BW | Botswana | Verificado ao vivo (2026-11-07): caab.co.bw/aip-aip-sup-airac acessível; conteúdo AIP requ |
| BY | Belarus | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| CA | Canadá | AIP Canada acessível sem custo, mas os produtos de cartas (eCAP: aproximação, SID/STAR, VF |
| CC | Ilhas Cocos (Keeling) | Coberta pela Austrália (prefixo YP). |
| CD | Democratic Republic of the Congo | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| CH | Suíça | Verificado ao vivo: www.skybriefing.com/eaip redireciona ao portlet de login Liferay (~214 |
| CK | Cook Islands | Verificado ao vivo (2026-11-07): sondagem sem fonte oficial pública viável de cartas AD 2  |
| CN | China | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| CR | Costa Rica | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| CX | Ilha Christmas | Coberta pela Austrália (prefixo YP). |
| DJ | Djibouti | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| DM | Dominica | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| EC | Ecuador | Verificado ao vivo (2026-11-06): ifis3/aip e ais.aviacioncivil.gob.ec/aip públicos (200).  |
| EG | Egypt | Verificado ao vivo (2026-11-07): civilaviation.gov.eg sem AD2/AIS indexável. |
| EH | Saara Ocidental | Território disputado; sem AIP próprio (coberto pelo Marrocos). |
| EI | Irlanda | Verificado ao vivo: a página www.iaa.ie/commercial-aviation/airspace/aeronautical-charts a |
| ER | Eritrea | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| ET | Ethiopia | Verificado ao vivo (2026-11-07): ecaa.gov.et 502/instável. |
| FJ | Fiji | Verificado ao vivo (2026-11-07): caaf.org.fj acessível; rotas AIM/AIS sem repositório de c |
| FM | Micronesia (Federated States of) | Verificado ao vivo (2026-11-07): sondagem sem fonte oficial pública viável de cartas AD 2  |
| GD | Grenada | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| GG | Guernsey | Coberta pelo Reino Unido (prefixo EG). |
| GH | Ghana | Verificado ao vivo (2026-11-07): gcaa.com.gh acessível; subdomínios AIM/AIS com erro de co |
| GI | Gibraltar | Verificado ao vivo (2026-11-07): gibraltarairport.gi sem cartas AD 2; LXGB retornou 0 char |
| GM | Gambia | Verificado ao vivo (2026-11-07): gcaa.aero acessível com link para eAIP, mas eaip.gcaa.aer |
| GN | Guinea | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| GR | Grécia | Verificado: www.ypa.gr/en/ devolve HTTP 403 ao User-Agent de browser completo. ais.ypa.gr  |
| GS | Geórgia do Sul e Ilhas Sandwich do Sul | Sem aviação civil. |
| GT | Guatemala | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| GU | Guam | Coberta pelos EUA (prefixo PG) via FAA d-TPP. |
| GY | Guyana | Verificado ao vivo (2026-11-07): tentativas de conexão a gcaa-gy.org excederam tempo. Sem  |
| HM | Ilha Heard e Ilhas McDonald | Território sem aviação civil. |
| HR | Croácia | Verificado: aim.crocontrol.hr devolve o shell Angular (título 'AIM Portal - Croatia'); a l |
| HT | Haiti | Sondado ao vivo (2026-11-06): IAIP.php lista AMDTs AIP (mais recente 01-23), ENR charts (h |
| ID | Indonésia | AIS Center (pia.airnavindonesia.co.id) verificado: apenas páginas informativas, sem downlo |
| IL | Israel | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| IM | Ilha de Man | Coberta pelo Reino Unido (prefixo EG). |
| IO | Território Britânico do Oceano Índico | Base militar (Diego Garcia); sem AIP civil público. |
| IQ | Iraq | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| IR | Iran | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| IT | Italy | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| JE | Jersey | Coberta pelo Reino Unido (prefixo EG). |
| JM | Jamaica | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| JO | Jordan | Verificado nesta ronda: portal sem eAIP público viável ou requer autenticação/captcha/DNS. |
| JP | Japão | AIS JAPAN (aisjapan.mlit.go.jp) foi descontinuado em 04/03/2026 e substituído pelo portal  |
| KE | Kenya | Verificado ao vivo (2026-11-07): eaip.kcaa.or.ke acessível mas protegido por login (página |
| KG | Kyrgyzstan | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| KH | Cambodia | Sondado ao vivo (2026-11-12): https://aim.cats.com.kh/eaip/ e https://aim.cats.com.kh/eaip |
| KI | Kiribati | Verificado ao vivo (2026-11-07): sondagem sem fonte oficial pública viável de cartas AD 2  |
| KN | Saint Kitts and Nevis | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| KP | North Korea | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| LA | Laos | Verificado ao vivo (2026-11-07): dcal.gov.la acessível, sem eAIP/AIS público ou cartas AD  |
| LB | Lebanon | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| LC | Saint Lucia | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| LI | Liechtenstein | Sem aeroporto civil próprio; coberto por Suíça/Áustria. |
| LR | Liberia | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| LS | Lesotho | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| LT | Lituânia | Verificado: www.ans.lt/en/ devolve HTTP 403 com o User-Agent de browser completo do DEFAUL |
| MA | Morocco | Verificado ao vivo (2026-11-07): onda.ma 403. |
| MC | Mônaco | Apenas heliponto (LNMC); sem cartas AD 2 públicas. |
| MD | Moldova | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| MH | Marshall Islands | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| MK | North Macedonia | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| MP | Ilhas Marianas do Norte | Coberta pelos EUA (prefixo PG) via FAA d-TPP. |
| MS | Montserrat | Sondado ao vivo (2026-11-10): caa.gov.tt/eastern-caribbean-eaip/ e as páginas printable-ai |
| MT | Malta | Verificado ao vivo (2026-11-07): aim.maltats.com/maltats.com em manutenção; transport.gov. |
| MW | Malawi | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| MX | México | FAA IFIM registra explicitamente que não há AIP de México de acesso livre. Portal oficial  |
| MZ | Mozambique | Verificado ao vivo (2026-11-07): iacm.gov.mz/anac.gov.mz sem AD2 indexável. |
| NF | Ilha Norfolk | Coberta pela Austrália (prefixo YP). |
| NG | Nigeria | Verificado ao vivo (2026-11-07): ncaa.gov.ng acessível; ais.ncaa.gov.ng erro de conexão. |
| NI | Nicaragua | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| NL | Países Baixos | Verificado ao vivo: GET a www.lvnl.nl/en/ais devolve 403 com a página de desafio Cloudflar |
| NR | Nauru | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| NU | Niue | Verificado ao vivo (2026-11-07): sondagem sem fonte oficial pública viável de cartas AD 2  |
| PE | Peru | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| PG | Papua New Guinea | Verificado ao vivo (2026-11-07): nac.com.pg e casapng.gov.pg acessíveis, sem eAIP público  |
| PH | Philippines | Verificado nesta ronda: portal sem eAIP público viável ou requer autenticação/captcha/DNS. |
| PK | Pakistan | Verificado ao vivo (2026-11-07): paa.gov.pk e caapakistan.com.pk acessíveis sem links eAIP |
| PN | Ilhas Pitcairn | Sem aeroporto; sem AIP. |
| PS | Palestina | Sem aviação civil operacional; aeroporto de Gaza fechado. |
| PW | Palau | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| PY | Paraguay | Verificado ao vivo (2026-11-06): dinac.gov.py/v3/index.php/ais/aip-paraguay público, mas a |
| SA | Saudi Arabia | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| SB | Solomon Islands | Verificado ao vivo (2026-11-07): caasi.gov.sb acessível, sem eAIP público ou cartas AD 2 A |
| SC | Seychelles | Verificado ao vivo (2026-11-07): scaa.sc e-AIS acessível (AIP/AIC/NOTAM, FSIA e-TOD); pági |
| SD | Sudan | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| SI | Eslovénia | Verificado: www.sloveniacontrol.si/en é um portal SharePoint que só liga uma página VFR (V |
| SJ | Svalbard e Jan Mayen | Coberta pela Noruega (prefixo EN). |
| SL | Sierra Leone | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| SM | San Marino | Sem aeroporto civil próprio; coberto pela Itália. |
| SO | Somalia | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| SR | Suriname | Verificado ao vivo (2026-11-07): cad-suriname.org não resolveu/conectou. Sem fonte oficial |
| ST | Sao Tome and Principe | Verificado ao vivo (2026-11-07): inac.st (redireciona a /teste/) sem eAIP/AIS público ou c |
| SZ | Eswatini | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| TC | Ilhas Turcas e Caicos | Sondado ao vivo (2026-11-10): tciairports.com/aeronautical-information-publication-aip res |
| TJ | Tajikistan | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| TK | Tokelau | Sem aeroporto; coberto pela Nova Zelândia. |
| TM | Turkmenistan | Verificado ao vivo (2026-11-07): caa.gov.tm acessível com link a caica.ru/aiptkm; portal C |
| TN | Tunisia | Sondado ao vivo (2026-11-11): /fr/web/sia, /fr/web/sia/aip e /fr/web/sia/sup-aip respondem |
| TO | Tonga | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| TR | Turkey | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| TV | Tuvalu | Verificado ao vivo (2026-11-07): sondagem sem fonte oficial pública viável de cartas AD 2  |
| TZ | Tanzania | Verificado ao vivo (2026-11-07): tcaa.go.tz/publications/aip-supplement acessível com SUPs |
| UA | Ucrânia | Verificado ao vivo (2026-11-10): aisukraine.net/titul_en.php indica acesso restrito ao AIP |
| UG | Uganda | Verificado ao vivo (2026-11-07): caa.go.ug acessível (login detectado); aim.caa.go.ug erro |
| UM | Ilhas Menores Distantes dos EUA | Sem aviação civil comercial; coberto pelos EUA. |
| UY | Uruguay | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| UZ | Uzbekistan | Verificado nesta ronda: sem eAIP público viável / bloqueado (auth/captcha/DNS). Registado  |
| VA | Santa Sé (Cidade do Vaticano) | Sem aeroporto civil próprio; coberto pela Itália (LI). |
| VC | Saint Vincent and the Grenadines | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| VE | Venezuela | Verificado nesta ronda: sem eAIP público viável ou bloqueado. Registado como unavailable. |
| VG | Ilhas Virgens Britânicas | Sondado ao vivo (2026-11-10): caa.gov.tt/eastern-caribbean-eaip/ e as páginas printable-ai |
| VU | Vanuatu | Verificado ao vivo (2026-11-07): caav.vu acessível (airports.vu 403), sem eAIP público ou  |
| WS | Samoa | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| YE | Yemen | Verificado ao vivo (2026-11-07): sondagem do portal/rotas AIS-eAIP sem fonte oficial públi |
| ZA | South Africa | Verificado nesta ronda: portal sem eAIP público viável ou requer autenticação/captcha/DNS. |
| ZM | Zambia | Verificado ao vivo (2026-11-07): caa.co.zm e zacl.co.zm sem AD2 indexável. |
| ZW | Zimbabwe | Verificado ao vivo (2026-11-07): caaz.co.zw timeout. |

## `cataloged` (conteúdo oficial via proxy, sem índice por carta)

| Código | Nome |
|---|---|
| BL | São Bartolomeu |
| GF | Guiana Francesa |
| GP | Guadalupe, Martinica, São Bartolomeu e São Martinho (Antilhas Francesas) |
| MF | São Martinho (parte francesa) |
| MQ | Martinica |
| PM | São Pedro e Miquelão |
| RE | Reunião e Mayotte |
| RU | Rússia |
| YT | Mayotte |

## `partial` sem conector

- CY Chipre
