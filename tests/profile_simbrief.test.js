// Cadastro próprio do SimNav: um único campo de ICAO no topo, busca em bases
// públicas, pré-preenchimento editável e conferência antes de salvar.
// Uso: SIMNAV_CHANNELS=chrome node tests/profile_simbrief.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const ROOT = path.resolve(__dirname, "..");
const startUrl = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=profile-ficha-publica-test";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

async function step(channel, name, fn) {
  const started = Date.now();
  try {
    await fn();
    results.push({ channel, name, ok: true, ms: Date.now() - started });
    console.log(`OK  [${channel}] ${name} (${Date.now() - started} ms)`);
  } catch (err) {
    results.push({ channel, name, ok: false, ms: Date.now() - started, error: String(err) });
    console.error(`FAIL [${channel}] ${name}: ${err && err.stack ? err.stack : err}`);
    throw err;
  }
}

const CSV = [
  "icao_code,iata_code,manufacturer,name,description,wtc,service_ceiling,absolute_ceiling,approach_speed,cruise_speed,maximum_speed,fuel_capacity,operating_range,mlw,mrw,mtow,mzfw,type_certificate",
  "B738,738,Boeing,737-800,L2J,M,,41000,142,453,,26024,,66360,79333,79015,62731,https://example.test/b738",
  "A20N,32N,Airbus,A320neo,L2J,M,,39100,,,,,,66300,73900,73500,62800,https://example.test/a20n",
  "",
].join("\n");

const B738_WIKITEXT = `{{Infobox aircraft
|name=Boeing 737 Next Generation
|manufacturer=Boeing
|capacity=160 passengers in two classes or 175 in one class
|empty weight kg=41413
|gross weight kg=79016
|fuel capacity={{convert|6875|USgal|impgal L}}
|eng1 number=2
|eng1 name=[[CFM International CFM56|CFM56-7B26]]
|eng1 type=turbofan
|cruise speed kts=452
|range nmi=2927
|ceiling ft=41000
}}
|more performance=*'''Takeoff distance:''' {{cvt|2316|m|ft|order=flip}}`;

const A20N_WIKITEXT = `==Specifications==
{| class="wikitable sortable sticky-header"
|+ Airbus family figures
|-
! Variant
! A319neo
! A320neo
! A321neo
|-
! 2-class seats
| 140
| 165
| 206
|-
! 1-class maximum
| 160
| 195
| 244
|-
! Max. [[payload]]
| {{cvt|17.7|t|lb|-2}}
| {{cvt|20|t|lb|-2}}
| {{cvt|25.5|t|lb|-2}}
|-
! Operating empty <!-- MZFW - max payload-->
| {{cvt|{{#expr:60.3-17.7}}|t|lb|-2}}
| {{cvt|{{#expr:64.3-20}}|t|lb|-2}}
| {{cvt|{{#expr:75.6-25.5}}|t|lb|-2}}
|-
! [[jet fuel|Fuel]] capacity
| colspan="2" | 29,659 L (7,835 US gal)
| 32,853 L (8,679 US gal)
|-
! Speed
| colspan="3" | Cruise: {{cvt|0.78|Mach|altitude_ft=35,000|mph knots km/h|0}}
|-
! Ceiling
| colspan=3 | {{cvt|39,100|-|39,800|ft}}
|-
! Typical range
| 6,950 km (3,750 nmi)
| 6,500 km (3,500 nmi)
| 7,400 km (4,000 nmi)
|-
! Takeoff
| 1,829 m (6,000 ft)
| 1,951&nbsp;m (6,400&nbsp;ft)
| {{cvt|1988|m}}
|-
! ICAO type
| A19N
| A20N
| A21N
|}`;

const RV10_WIKITEXT = `{{Infobox aircraft
|name=RV-10
|manufacturer=Van's Aircraft
|capacity=four passengers
|empty weight kg=
|empty weight lb=1630
|gross weight kg=
|gross weight lb=2700
|fuel capacity={{convert|60|u.s.gal}}
|eng1 number=1
|eng1 name=[[Lycoming O-540]]
|eng1 type=six-cylinder, air-cooled aircraft engine
|eng1 hp=260
|cruise speed kmh=
|cruise speed mph=197
|cruise speed kts=
|range km=
|range miles=825
|range nmi=
|ceiling ft=20000
|climb rate ftmin=1450
|stall speed mph=63
}}`;

const B738_YAML = `aircraft: Boeing 737-800
mtow: 79000
mlw: 66300
oew: 41400
mfc: 26000
ceiling: 12500
pax:
  max: 189
  low: 162
  high: 189
cruise:
  height: 11000
  mach: 0.789
  range: 3700
engine:
  type: turbofan
  number: 2
  default: CFM56-7B26
`;
const A20N_YAML = `aircraft: Airbus A320neo
mtow: 79000
mlw: 66000
oew: 44300
mfc: 29700
ceiling: 12500
pax:
  max: 194
  low: 150
  high: 180
cruise:
  height: 11000
  mach: 0.78
  range: 6300
engine:
  type: turbofan
  number: 2
  default: PW1127G-JM
`;
const B738_WRAP = `variable              flight phase    name                                   opt    min     max    model    parameters
to_d_tof              takeoff         Takeoff distance                       1.64   1.13    2.63   gamma    9.42|0.37|0.15
cl_v_cas_const        climb           Constant CAS                           151    140     161    norm     151.22|6.33
cl_vs_avg_cas_const   climb           Mean climb rate, constant-CAS          10.24  7.7     12.8   norm     10.25|1.55
cr_h_mean             cruise          Mean cruise altitude                   11.23  10.35   12.12  norm     11.24|0.54
de_v_cas_const        descent         Constant CAS                           145    132     159    norm     145.77|8.27
de_vs_avg_cas_const   descent         Mean descent rate, constant-CAS        -9.95  -14.39  -5.48  norm     -9.94|2.71
`;
const A320_WRAP = `variable              flight phase    name                                   opt    min     max    model    parameters
to_d_tof              takeoff         Takeoff distance                       1.65   1.06    2.24   norm     1.65|0.36
cl_v_cas_const        climb           Constant CAS                           151    140     161    norm     151.04|6.27
cl_vs_avg_cas_const   climb           Mean climb rate, constant-CAS          8.43   6.28    10.6   norm     8.44|1.31
cr_h_mean             cruise          Mean cruise altitude                   10.92  10      11.84  norm     10.92|0.56
de_v_cas_const        descent         Constant CAS                           144    135     163    gamma    7.43|124.57|3.15
de_vs_avg_cas_const   descent         Mean descent rate, constant-CAS        -10.03  -14.68  -5.35  norm     -10.02|2.84
`;
const AEROFLY = `| Aircraft | ICAO | Folder | Approach Speed (kts) | Cruise Altitude (ft) | Cruise Speed (kts) | Maximum Range (nm) | Wingspan |
| Airbus A320neo | \`A20N\` | \`a320_neo\` | 136 | 32,000 | 453 | 3,400 | 59 |
| Boeing 737-800 | \`B738\` | \`b737_800\` | 147 | 37,000 | 453 | 3,000 | 69 |
| Cessna 172 SP Skyhawk | \`C172\` | \`c172\` | 62 | 8,000 | 130 | 696 | 5 |
`;
// Catálogo público do SimBrief reduzido ao que o editor usa: só a airframe padrão.
const SB_AIRFRAMES = {
  B738: { aircraft_name: "B737-800", aircraft_engines: "CFM56-7B26", aircraft_passengers: 184,
    aircraft_fuelflow_kgs: 2413, aircraft_fuelflow_lbs: 5320,
    airframes: [{ airframe_id: false, airframe_options: { equip: "SDE2E3FGHIRWXY", transponder: "LB1",
      pbn: "A1B1C1D1S1S2", cat: "M", per: "C", wgtunits: "LBS", oew: 91894, mzfw: 138300,
      mtow: 174200, mlw: 146300, maxfuel: 46100, ceiling: 41000 } }] },
  A320: { aircraft_name: "A320", aircraft_engines: "CFM56-5B4", aircraft_passengers: 180,
    aircraft_fuelflow_kgs: 2517,
    airframes: [{ airframe_id: false, airframe_options: { equip: "SDE3FGHIRWY", transponder: "LB1",
      pbn: "A1B1C1D1O1S1", cat: "M", per: "C", wgtunits: "LBS", oew: 96518, mzfw: 137400,
      mtow: 171961, mlw: 145500, maxfuel: 42600, ceiling: 39000 } }] },
  A20N: { aircraft_name: "A320neo", aircraft_engines: "PW1127G-JM", aircraft_passengers: 180,
    aircraft_fuelflow_kgs: 2018,
    airframes: [{ airframe_id: false, airframe_options: { equip: "SDE2E3FGHIJ1RWXY", transponder: "LB1",
      pbn: "A1B1C1D1O1S2", cat: "M", per: "C", wgtunits: "LBS", oew: 97751, mzfw: 138600,
      mtow: 174165, mlw: 146300, maxfuel: 42145, ceiling: 39100 } }] },
  DC3: { aircraft_name: "Douglas DC-3", aircraft_engines: "P&W R-1830", aircraft_passengers: 26,
    airframes: [{ airframe_id: false, airframe_options: { equip: "SDF", transponder: "S",
      pbn: "", cat: "M", per: "B", wgtunits: "LBS", oew: 17555, mzfw: 26000,
      mtow: 28000, mlw: 28000, maxfuel: 4932, ceiling: 20000 } }] },
};

function json(body) {
  return { status: 200, contentType: "application/json", body: JSON.stringify(body) };
}
function text(body) {
  return { status: 200, contentType: "text/plain; charset=utf-8", body };
}
function notFound() {
  return { status: 404, contentType: "text/plain", body: "Not Found" };
}

function checkSource() {
  const app = fs.readFileSync(path.join(ROOT, "simnav/static/app.js"), "utf8");
  const html = fs.readFileSync(path.join(ROOT, "simnav/static/index.html"), "utf8");
  const css = fs.readFileSync(path.join(ROOT, "simnav/static/style.css"), "utf8");

  assert(app.includes("https://raw.githubusercontent.com/laegsgaardTroels/whatisflying-db/master/data/aircraft_types.csv") &&
    app.includes("https://en.wikipedia.org/w/api.php") &&
    app.includes("https://raw.githubusercontent.com/TUDelft-CNS-ATM/openap/master/openap/data/") &&
    app.includes("https://raw.githubusercontent.com/fboes/aerofly-data/main/data/aircraft.md") &&
    app.includes("https://vansaircraft.com/wp-content/uploads/2019/01/10FLY-2-19-Screen.pdf"),
  "as fontes públicas da ficha técnica por ICAO não estão implementadas");
  assert(app.includes("async function loadAircraftSpecCatalog()") &&
    app.includes("function searchAircraftByIcao(query)") &&
    app.includes("async function loadOpenapSpec(code)") &&
    app.includes("async function loadWrapSpec(code)") &&
    app.includes("function mergeWikiVariant(spec, variant)") &&
    app.includes("function mergeVansSpec(spec, icao)") &&
    app.includes("function applyAircraftSpec(entry, draft)"),
  "a busca por ICAO com OpenAP/WRAP/tabela da Wikipédia não está implementada");
  assert(app.includes("https://www.simbrief.com/api/inputs.airframes.json") &&
    app.includes("async function loadSimbriefCatalog()") &&
    app.includes("function mergeSimbriefSpec(spec, rec, offline)"),
  "o catálogo público do SimBrief para equipamento/transponder ausente");
  assert(!app.includes("SIMBRIEF_SHARED_AIRFRAMES") &&
    !app.includes('"pf-sb-id"') && !app.includes("ID interno SimBrief") &&
    !app.includes("airframe_registration") && !app.includes("opt.reg") &&
    !app.includes("opt.fin") && !app.includes("opt.selcal"),
  "dados pessoais/airframes de usuário do SimBrief não podem entrar no cadastro");
  assert(!app.includes("suggestAvionics") && !app.includes("RNAV,PBN,ADS-B") &&
    !app.includes('"MODE S"') && !app.includes("avionicsNote"),
  "equipamento e transponder não podem ser inventados quando a fonte não traz");

  assert.strictEqual(app.split('profileField("pf-icao"').length - 1, 1,
    "deve existir um único campo de ICAO no editor");
  assert(app.indexOf('profileField("pf-icao"') < app.indexOf('id="pf-tipo-aeronave"'),
    "o campo de ICAO precisa ser o primeiro da tela de novo perfil");
  assert(!app.includes('"pf-sb-search"') && !app.includes("BUSCAR FICHA TÉCNICA PELO ICAO") &&
    !css.includes(".pf-sb-search-group"),
  "o fieldset/botão redundante de busca pelo ICAO foi removido");

  assert(app.includes('data-pf-tab="pesos"') && app.includes('data-pf-tab="operacao"') &&
    app.includes("PESOS DA AERONAVE") && app.includes("MZFW — zero fuel weight") &&
    app.includes("IDENTIFICAÇÃO E EQUIPAMENTOS"),
  "o editor precisa agrupar pesos, equipamentos e operação por tema");
  assert(['"pf-oew"', '"pf-mzfw"', '"pf-mtow"', '"pf-mlw"', '"pf-maxcargo"',
    '"pf-paxwgt"', '"pf-bagwgt"', '"pf-maxpax"', '"pf-equip"', '"pf-transponder"',
    '"pf-pbn"', '"pf-hexcode"', '"pf-base-type"', '"pf-maxdiv"', '"pf-cargomode"',
    '"pf-etopsauto"', '"pf-climbprofile"', '"pf-cruiseprofile"', '"pf-descentprofile"',
    '"pf-blockfuel"', '"pf-tankerfuel"', '"pf-dispatchnotes"'].every((id) => app.includes(id)),
  "campos da ficha técnica necessários ao cálculo de combustível faltam no perfil");
  assert(app.includes("mzfw: numPeso(\"mzfw\", \"mzfw\")") &&
    app.includes("mzfw: numOrNull(val(\"pf-mzfw\"))") &&
    app.includes("simbrief: sbNorm"),
  "MZFW e a ficha bruta precisam sobreviver à migração e ao salvamento");
  assert(app.includes('["maxpax", p.pesos.maxPax]') &&
    app.includes('["paxwgt", p.pesos.paxWgt]'),
  "máximo de passageiros e peso por passageiro são obrigatórios");
  assert(['setValue("pf-maxcargo", toUnit(entry.maxCargoKg))',
    'setNum("pf-maxpax", entry.capacity)',
    'setNum("pf-sub-ktas", entry.climbKt)', 'setNum("pf-sub-fpm", entry.climbFpm)',
    'setNum("pf-des-ktas", entry.descentKt)', 'setNum("pf-des-fpm", entry.descentFpm)',
    'setNum("pf-alt-crz", entry.cruiseAltFt)', 'setNum("pf-min-rw", entry.takeoffFt)',
    'setValue("pf-equip", sbCleanText(entry.equip) || sbCleanText(raw.equip))',
    'setValue("pf-transponder", sbCleanText(entry.transponder) || sbCleanText(raw.transponder))',
    'setValue("pf-pbn", sbCleanText(raw.pbn))'].every((needle) => app.includes(needle)),
  "o preenchimento automático não cobre equipamento, lotação, desempenho e operação");
  assert(css.includes(".pf-sb-result") && css.includes(".pf-sb-table") &&
    css.includes(".prof-editor .cfg-switch input { width: 12px; height: 12px; }"),
  "CSS da busca/agrupamento ou a redução das checkboxes ausente");
  assert(app.includes('id="pf-print"') && app.includes("function printProfileEditor(draft)") &&
    app.includes("function profilePrintReadGroups()") && app.includes("PROFILE_ICONS.print") &&
    app.includes("data-pf-print-page=\"1\"") && app.includes("data-pf-print-page=\"4\""),
  "o botão de impressão paginada por seções ausente");
  assert(app.includes('size: "icao", inputClass: "pf-icao-input", autocomplete: false') &&
    app.includes("pf-integer") && css.includes(".pf-size-icao input { width: 96px") &&
    css.includes(".pf-suffix { flex: none") && css.includes(".pf-columns { display: grid"),
  "o layout compacto em duas colunas e os campos inteiros sem vírgula ausentes");
  assert(app.includes("function aircraftSourceMatches(spec, label)") &&
    app.includes("openap_rejected_source") && app.includes("wrap_rejected_source") &&
    app.includes("if (!(n > 0)) return false;") &&
    app.includes("if (v === false || v === true) return null;"),
  "sinônimos proxy e carga false/0 precisam ser rejeitados com origem registrada");
  assert(app.includes("function specSetCeiling(spec, value, source, derived)") &&
    app.includes("const CEILING_LOCK_FT = 1000;") &&
    app.includes('spec.raw.ceiling_kind === "derivado"') &&
    app.includes("simbrief_ceiling_ft") && app.includes("service_ceiling_note"),
  "o teto publicado precisa prevalecer sobre conversão métrica e o máximo publicado");
  assert(app.includes('const AIRCRAFT_LOOKUP_STORAGE_KEY = "simnav.aircraftLookup.v5"') &&
    app.includes('const SIMBRIEF_AIRCRAFT_STORAGE_KEY = "simnav.aircraftSimbrief.v3"') &&
    app.includes("put(\"lookup_date\", new Date().toLocaleString(\"pt-BR\"))"),
  "cache local e data da consulta na ficha pública ausentes");
  assert(app.includes("if (nowIcao.length === 4) scheduleSearch(220)") &&
    app.includes('icao.addEventListener("keydown", (ev) =>') &&
    app.includes('ev.key === "Enter" || ev.keyCode === 13') &&
    app.includes('setAircraftLookupStatus("Buscando " + query + "…", "busy")') &&
    app.includes('"Tipo não encontrado: " + query'),
  "a busca por Enter (2/3 caracteres) e os avisos de busca ausentes");
  assert(app.includes('const semPesos = !["oew", "mzfw", "mtow", "mlw"].some((k) => Number(pesosIniciais[k]) > 0);') &&
    app.includes("if (icaoInicial.length >= 2 && semPesos) scheduleSearch(180);"),
  "o cadastro precisa consultar a ficha pública ao abrir com ICAO já preenchido");
  assert(app.includes('setPeso("mzfwKg", rec.mzfwKg, "MZFW")') &&
    app.includes('setPeso("mtowKg", rec.mtowKg != null ? rec.mtowKg : rec.mtowOptKg, "MTOW")') &&
    app.includes("simbrief_pesos_substituidos"),
  "os pesos do SimBrief precisam prevalecer sobre CSV/Wikipédia/OpenAP");
  assert(!app.includes('setNum("pf-autonomia", entry.rangeNm)') &&
    app.includes("A autonomia declarada (pf-autonomia) continua decisão do usuário") &&
    app.includes('setNum("pf-range", entry.rangeNm)') &&
    app.includes('put("range_nm", spec && spec.rangeNm == null ? "" : Math.round(spec.rangeNm))'),
  "o alcance publicado vai para campo próprio, nunca para a autonomia declarada");
  assert(['const WIKITABLE_PUBLIC_SPECS = {', 'AT75: {', 'rangeNm: 772',
    'source: "Wikipédia ATR 72#Specifications — ATR 72-500 Data Summary"',
    'function mergeWikitableSpec(spec, icao)', 'function noteWikitableDivergences(spec)',
    'function wikiVariantCellMatches(cell, wanted)',
    '/^!\\s*ICAO type\\b/i', '/^!\\s*/'].every((needle) => app.includes(needle)),
  "a tabela pública ATR 72-500 (772 NM) e a coluna por modelo precisam entrar na ficha");
  assert(['fuelFlowKgH: flowKg == null ? null : Math.round(flowKg)',
    'setValue("pf-crz-cons", toUnit(entry.fuelFlowKgH))',
    'put("fuel_flow_kg_h", spec && spec.fuelFlowKgH == null ? "" : Math.round(spec.fuelFlowKgH))',
    'if (!(ferryAutonomyForProfile(perfil) > 0))'].every((needle) => app.includes(needle)),
  "o fluxo de cruzeiro publicado deve alimentar o cálculo e o status do traslado");
  assert(['const VANS_PUBLIC_SPECS = {', 'spec.rangeNm = v.rangeNm',
    'put("vans_payload_kg", payloadKg', 'put("vans_min_runway_ft", minRunway)',
    'put("vans_fuel_flow_derived", Math.round(flow)'].every((needle) => app.includes(needle)),
  "o folheto oficial do RV-10 precisa completar pista, carga e fluxo derivado com origem registrada");
  assert(['VANS_RV10_CLIMB_SOURCE_URL', 'const climbKt = kt(v.cruise75Mph * 0.7)',
    'specFill(spec, "climbKt", climbKt)', 'put("vans_climb_source"',
    'Math.tan(3 * Math.PI / 180)', 'specFill(spec, "descentKt", cruise55)',
    'specFill(spec, "descentFpm", descentFpm)', 'put("vans_descent_source"'].every((needle) => app.includes(needle)),
  "subida/descida do RV-10 precisam vir de fonte pública com a derivação registrada");
  assert(app.includes("function clearProfileAutoFill(draft)") &&
    app.includes("function releaseProfileAutoField(el)") &&
    app.includes("if (current && current !== pfOriginalValues[id] && !pfAutoFields.has(id))") &&
    app.includes("function captureProfileOriginals()") &&
    css.includes(".pf-autofilled input") && css.includes(".pf-autofilled .cfg-field::after"),
  "preservação/destaque do preenchimento automático ausente");
  assert(!app.includes("Digite apenas o ICAO (4 caracteres)") &&
    !app.includes("Somente 2 a 4 letras/números."),
  "os textos de instrução sobre o ICAO ainda estão na tela");
  assert(html.includes("&amp;pesq50&amp;ficha14") && !html.includes("&amp;ficha13") &&
    !html.includes("&amp;ficha12") && !html.includes("&amp;ficha11") && !html.includes("&amp;ficha10") && !html.includes("&amp;ficha8") &&
    !html.includes("&amp;ficha5") && !html.includes("&amp;perfil2"),
  "o cache-bust da nova busca ausente");
  assert(!app.includes("Importar do Little Navmap") && !app.includes("parseLnmPerf") &&
    !app.includes("lnmImportDraft") && !app.includes("data-lnm-action") &&
    !html.includes("profile-lnm-import-file") && !css.includes(".lnm-preview"),
  "a importação do Little Navmap ainda está no cadastro de perfis");
  assert(app.includes('data-pf-action="import"') && app.includes("Importar JSON") &&
    app.includes('data-pf-action="export"') && app.includes("Exportar"),
  "a importação/exportação JSON própria do SimNav precisa continuar");
  assert(app.includes("navigate = function(route) {\n  const nextHash = String(route || \"\").toLowerCase();") &&
    app.includes("if (ofpSheetNavPending) ofpSheetNavPending = false;\n  else closeOfpSheet();"),
  "a navegação precisa fechar a folha do perfil sem salvar o rascunho");
  assert(app.includes('if (ofpSheetMode === "ofp" || !ofpSheetMode) body.innerHTML = ofpSheetHtml;') &&
    app.includes('if (ofpSheetMode === "perfis") renderPerfisSheet();'),
  "uma atualização do OFP/config não pode sobrescrever o editor de perfil aberto");
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1296, height: 886 } });
    const errors = [];
    page.on("pageerror", (err) => errors.push(String(err)));
    // OpenAP/WRAP não têm RV10; o app trata esses 404 como "fonte ausente" e
    // continua com a Wikipédia. São esperados e não indicam erro da interface.
    const optionalMissingSource = /openap\/data\/(?:aircraft\/rv10\.yml|wrap\/rv10\.txt)/;
    page.on("console", (msg) => {
      if (msg.type() !== "error") return;
      const url = (msg.location() || {}).url || "";
      if (optionalMissingSource.test(url)) return;
      errors.push(msg.text() + " @ " + JSON.stringify(msg.location()));
    });

    await page.route("**/aircraft_types.csv", (route) => route.fulfill(text(CSV)));
    await page.route("**/w/api.php**", (route) => {
      const url = new URL(route.request().url());
      if (url.searchParams.get("list") === "search") {
        const term = String(url.searchParams.get("srsearch") || "");
        const titles = term.indexOf("RV10") === 0
          ? ["Van's Aircraft RV-10"]
          : (term.indexOf("A320neo") === 0 ? ["Airbus A320neo family"]
            : ["Boeing 737 Next Generation"]);
        return route.fulfill(json({ query: { search: titles.map((title) => ({ title })) } }));
      }
      const title = String(url.searchParams.get("page") || "");
      const wikitext = title === "Van's Aircraft RV-10" ? RV10_WIKITEXT
        : (title === "Airbus A320neo family" ? A20N_WIKITEXT : B738_WIKITEXT);
      return route.fulfill(json({ parse: { title, wikitext } }));
    });
    await page.route("**/aircraft/_synonym.csv", (route) => route.fulfill(text("orig,new\na20n,a20n\n")));
    await page.route("**/wrap/_synonym.csv", (route) => route.fulfill(text("orig,new\na20n,a320\n")));
    await page.route("**/aircraft/b738.yml", (route) => route.fulfill(text(B738_YAML)));
    await page.route("**/aircraft/a20n.yml", (route) => route.fulfill(text(A20N_YAML)));
    await page.route("**/aircraft/a320.yml", (route) => route.fulfill(text(A20N_YAML)));
    await page.route("**/aircraft/rv10.yml", (route) => route.fulfill(notFound()));
    await page.route("**/wrap/b738.txt", (route) => route.fulfill(text(B738_WRAP)));
    await page.route("**/wrap/a320.txt", (route) => route.fulfill(text(A320_WRAP)));
    await page.route("**/wrap/rv10.txt", (route) => route.fulfill(notFound()));
    await page.route("**/data/aircraft.md", (route) => route.fulfill(text(AEROFLY)));
    await page.route("**/inputs.airframes.json", (route) => route.fulfill(json(SB_AIRFRAMES)));

    await page.goto(startUrl, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof openProfileEditor === "function", null, { timeout: 15000 });
    await page.waitForFunction(() => typeof cfgState !== "undefined" && cfgState.loaded === true, null, { timeout: 15000 });

    await step(channel, "Editor abre com um único ICAO no topo e grupos por tema", async () => {
      await page.evaluate(() => openProfileEditor(null));
      const tabs = await page.locator("#ofp-sheet .pf-tab").allTextContents();
      assert.deepStrictEqual(tabs.map((s) => s.trim()),
        ["Aeronave", "Pesos", "Desempenho", "Operação", "Observações"]);
      const labels = await page.locator("#ofp-sheet fieldset.pf-group legend").allTextContents();
      assert(labels.some((s) => /PESOS DA AERONAVE/.test(s)));
      assert(labels.some((s) => /COMBUSTÍVEL/.test(s)));
      assert(labels.some((s) => /SUBIDA/.test(s)));
      assert(labels.some((s) => /TRASLADO/.test(s)));
      assert(!labels.some((s) => /BUSCAR FICHA TÉCNICA PELO ICAO/.test(s)));
      assert.strictEqual(await page.locator("#pf-sb-search").count(), 0);
      const firstId = await page.locator('#ofp-sheet [data-pf-panel="aeronave"] .pf-field input').first()
        .getAttribute("id");
      assert.strictEqual(firstId, "pf-icao", "o primeiro campo da tela deve ser o ICAO");
      assert.strictEqual(await page.locator("#ofp-sheet #pf-icao").count(), 1);
      const sheetText = await page.locator("#ofp-sheet").innerText();
      assert(!/Somente 2 a 4 letras|Digite apenas o ICAO/.test(sheetText),
        "as instruções sobre o ICAO foram removidas da tela");
      assert.strictEqual(await page.locator("#pf-print").count(), 1, "a impressora do perfil ausente");
      const icao = await page.locator("#pf-icao").evaluate((el) => {
        const r = el.getBoundingClientRect();
        return { width: Math.round(r.width), maxLength: el.maxLength, type: el.type };
      });
      assert(icao.maxLength === 4 && icao.type === "text" && icao.width <= 120,
        `ICAO precisa ser curto: ${JSON.stringify(icao)}`);
      const teto = await page.locator("#pf-teto").evaluate((el) => {
        const suffix = el.parentElement.querySelector(".pf-suffix");
        const s = suffix.getBoundingClientRect(), r = el.getBoundingClientRect();
        return { width: Math.round(r.width), type: el.type, unit: suffix.textContent.trim(), gap: Math.round(s.left - r.right) };
      });
      assert(teto.type === "text" && teto.width <= 140 && teto.unit === "ft" &&
        teto.gap >= 0 && teto.gap <= 10, `teto/unidade desalinhados: ${JSON.stringify(teto)}`);
      const cols = await page.locator('[data-pf-panel="aeronave"] .pf-columns')
        .evaluate((el) => getComputedStyle(el).gridTemplateColumns.split(" ").length);
      assert(cols >= 2, "a aba Aeronave precisa estar em duas colunas");
      const box = await page.locator(".pf-surface input").first().evaluate((el) => {
        const r = el.getBoundingClientRect();
        return { width: Math.round(r.width), height: Math.round(r.height) };
      });
      assert(box.width <= 12 && box.height <= 12, `checkbox grande demais: ${JSON.stringify(box)}`);
      assert.strictEqual(await page.locator("#pf-save").isDisabled(), true,
        "o Save deve começar desabilitado");
      await page.evaluate(() => renderPerfisSheet());
      const acoes = await page.locator("#ofp-sheet .prof-toolbar").innerText();
      assert(!/Little Navmap/i.test(acoes), `ação removida ainda aparece: ${acoes}`);
      assert.strictEqual(await page.locator('#ofp-sheet [data-pf-action="lnm-import"]').count(), 0);
      assert.strictEqual(await page.locator("#profile-lnm-import-file").count(), 0);
      assert.strictEqual(await page.locator('#ofp-sheet [data-pf-action="import"]').count(), 1);
      assert.strictEqual(await page.locator('#ofp-sheet [data-pf-action="export"]').count(), 1);
      await page.evaluate(() => openProfileEditor(null));
    });

    await step(channel, "B738 preenche equipamento, lotação, carga,WRAP e pista sem inventar peso por passageiro", async () => {
      await page.fill("#pf-icao", "B738");
      await page.waitForFunction(() => /B738 preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 15000 });
      const out = await page.evaluate(() => {
        const v = (id) => document.getElementById(id).value;
        return {
          status: (document.getElementById("pf-sb-status") || {}).textContent || "",
          unidade: v("pf-unidade"), nome: v("pf-nome"), teto: v("pf-teto"),
          oew: v("pf-oew"), mzfw: v("pf-mzfw"), mtow: v("pf-mtow"), mlw: v("pf-mlw"),
          maxcargo: v("pf-maxcargo"), maxpax: v("pf-maxpax"), paxwgt: v("pf-paxwgt"),
          capacidade: v("pf-capacidade"), tipo: v("pf-combustivel-tipo"),
          crzKtas: v("pf-crz-ktas"), crzCons: v("pf-crz-cons"),
          subKtas: v("pf-sub-ktas"), subFpm: v("pf-sub-fpm"),
          desKtas: v("pf-des-ktas"), desFpm: v("pf-des-fpm"), altCrz: v("pf-alt-crz"),
          autonomia: v("pf-autonomia"), minrwy: v("pf-min-rw"),
          equip: v("pf-equip"), transponder: v("pf-transponder"),
          linhas: document.querySelectorAll("#pf-sb-data .pf-sb-table tr").length,
          tabela: document.getElementById("pf-sb-data").innerText,
          resultados: document.querySelectorAll(".pf-sb-result").length,
          saveDisabled: document.getElementById("pf-save").disabled,
        };
      });
      assert(/Confira e salve embaixo/.test(out.status), out.status);
      assert.strictEqual(out.unidade, "kg");
      assert.strictEqual(out.nome, "737-800");
      assert.strictEqual(out.teto, "41000");
      assert.strictEqual(out.oew, "41682");
      assert.strictEqual(out.mzfw, "62732");
      assert.strictEqual(out.mtow, "79016");
      assert.strictEqual(out.mlw, "66361");
      assert.strictEqual(out.maxcargo, "21050");
      assert.strictEqual(out.maxpax, "189");
      assert.strictEqual(out.paxwgt, "", "peso por passageiro é informado pelo usuário");
      assert.strictEqual(out.capacidade, "20911");
      assert.strictEqual(out.tipo, "jet");
      assert.strictEqual(out.crzKtas, "453");
      assert.strictEqual(out.crzCons, "2413", "fluxo de cruzeiro do catálogo público");
      assert.strictEqual(out.subKtas, "151");
      assert.strictEqual(out.subFpm, "2016");
      assert.strictEqual(out.desKtas, "145");
      assert.strictEqual(out.desFpm, "1959");
      assert(Number(out.altCrz) > 36000 && Number(out.altCrz) < 38000, out.altCrz);
      assert.strictEqual(out.autonomia, "", "alcance comercial não é teto do traslado");
      assert(Number(out.minrwy) > 7400 && Number(out.minrwy) < 7800, out.minrwy);
      assert.strictEqual(out.equip, "SDE2E3FGHIRWXY");
      assert.strictEqual(out.transponder, "LB1");
      assert.strictEqual(out.saveDisabled, true, "Save exige o peso por passageiro");
      assert(out.linhas > 15, "a tabela da ficha pública consultada não foi preenchida");
      assert(/Alcance declarado \(NM\)/.test(out.tabela) && /2927/.test(out.tabela),
        "o alcance publicado deve continuar visível na ficha consultada");
      assert.strictEqual(out.resultados, 1);
    });

    await step(channel, "A impressora gera uma ficha paginada por seções", async () => {
      await page.evaluate(() => {
        window.__printOriginal = window.open;
        window.__printHtml = "";
        window.__printCalled = false;
        window.open = () => ({
          document: {
            open() {},
            write(html) { window.__printHtml = html; },
            close() {},
          },
          focus() {},
          print() { window.__printCalled = true; },
        });
      });
      await page.click("#pf-print");
      const out = await page.evaluate(() => {
        const html = window.__printHtml;
        window.open = window.__printOriginal;
        return {
          called: window.__printCalled,
          sections: (html.match(/<section class="page">/g) || []).length,
          breaks: /page-break-after:\s*always/.test(html),
          html,
        };
      });
      assert.strictEqual(out.called, true, "a janela de impressão não foi acionada");
      assert.strictEqual(out.sections, 4, "a ficha impressa precisa de 4 páginas");
      assert.strictEqual(out.breaks, true, "as páginas impressas não estão separadas");
      for (const needle of ["AERONAVE", "PESOS E COMBUSTÍVEL", "DESEMPENHO", "OPERAÇÃO E OBSERVAÇÕES",
        "B738", "41682", "189", "FICHA PÚBLICA CONSULTADA", "Teto de serviço", "41000 ft"]) {
        assert(out.html.includes(needle), `seção/valor ausente na impressão: ${needle}`);
      }
    });

    await step(channel, "A20N usa tabela de variantes da Wikipédia, OpenAP e WRAP", async () => {
      await page.evaluate(() => openProfileEditor(null));
      await page.fill("#pf-icao", "A20N");
      await page.waitForFunction(() => /A20N preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 15000 });
      const out = await page.evaluate(() => {
        const v = (id) => document.getElementById(id).value;
        return {
          status: (document.getElementById("pf-sb-status") || {}).textContent || "",
          nome: v("pf-nome"), teto: v("pf-teto"), oew: v("pf-oew"), mzfw: v("pf-mzfw"),
          mtow: v("pf-mtow"), mlw: v("pf-mlw"), maxcargo: v("pf-maxcargo"),
          maxpax: v("pf-maxpax"), paxwgt: v("pf-paxwgt"), capacidade: v("pf-capacidade"),
          tipo: v("pf-combustivel-tipo"), crzKtas: v("pf-crz-ktas"),
          crzCons: v("pf-crz-cons"), subKtas: v("pf-sub-ktas"), subFpm: v("pf-sub-fpm"),
          desKtas: v("pf-des-ktas"),
          desFpm: v("pf-des-fpm"), altCrz: v("pf-alt-crz"), autonomia: v("pf-autonomia"),
          minrwy: v("pf-min-rw"), equip: v("pf-equip"), transponder: v("pf-transponder"),
          engines: v("pf-engines"), comments: v("pf-comments"),
          saveDisabled: document.getElementById("pf-save").disabled,
        };
      });
      assert(/A20N preenchido/.test(out.status), out.status);
      assert.strictEqual(out.nome, "A320neo");
      assert.strictEqual(out.teto, "39100");
      assert.strictEqual(out.oew, "44339");
      assert.strictEqual(out.mzfw, "62868");
      assert.strictEqual(out.mtow, "79000");
      assert.strictEqual(out.mlw, "66361");
      assert.strictEqual(out.maxcargo, "18529");
      assert.strictEqual(out.maxpax, "180");
      assert.strictEqual(out.paxwgt, "");
      assert.strictEqual(out.capacidade, "19117");
      assert.strictEqual(out.tipo, "jet");
      assert.strictEqual(out.crzKtas, "453");
      assert.strictEqual(out.crzCons, "2018", "fluxo de cruzeiro do catálogo público");
      assert.strictEqual(out.subKtas, "151");
      assert(Number(out.subFpm) > 1600 && Number(out.subFpm) < 1700, out.subFpm);
      assert.strictEqual(out.desKtas, "144");
      assert(Number(out.desFpm) > 1900 && Number(out.desFpm) < 2050, out.desFpm);
      assert.strictEqual(out.altCrz, "35000");
      assert.strictEqual(out.autonomia, "", "alcance comercial não é teto do traslado");
      assert.strictEqual(out.minrwy, "6400");
      assert.strictEqual(out.equip, "SDE2E3FGHIJ1RWXY");
      assert.strictEqual(out.transponder, "LB1");
      assert(/PW1127G-JM/.test(out.engines), out.engines);
      assert(/whatisflying-db/.test(out.comments), out.comments);
      assert.strictEqual(out.saveDisabled, true);
    });

    await step(channel, "Perfil criado com ICAO já preenchido consulta a ficha sozinho", async () => {
      await page.evaluate(() => openProfileEditor(null, { icao: "A20N", nome: "A320neo" }));
      await page.waitForFunction(() => /A20N preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 15000 });
      const out = await page.evaluate(() => ({
        status: (document.getElementById("pf-sb-status") || {}).textContent || "",
        mzfw: document.getElementById("pf-mzfw").value,
        mtow: document.getElementById("pf-mtow").value,
        raw: document.getElementById("pf-sb-data").innerText,
      }));
      assert(/A20N preenchido/.test(out.status), out.status);
      assert.strictEqual(out.mzfw, "62868");
      assert.strictEqual(out.mtow, "79000");
      assert(/Pesos do SimBrief adotados/.test(out.raw), out.raw);
    });

    await step(channel, "A320 busca sozinha e traz equipamento real do catálogo público", async () => {
      await page.evaluate(() => openProfileEditor(null));
      await page.fill("#pf-icao", "A320");
      await page.waitForFunction(() => /A320 preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 15000 });
      const out = await page.evaluate(() => {
        const v = (id) => document.getElementById(id).value;
        return {
          status: (document.getElementById("pf-sb-status") || {}).textContent || "",
          equip: v("pf-equip"), transponder: v("pf-transponder"), pbn: v("pf-pbn"),
          crzCons: v("pf-crz-cons"), table: document.getElementById("pf-sb-data").innerText,
          highlighted: document.querySelectorAll(".pf-autofilled").length,
        };
      });
      assert(/A320 preenchido/.test(out.status), out.status);
      assert.strictEqual(out.equip, "SDE3FGHIRWY");
      assert.strictEqual(out.transponder, "LB1");
      assert.strictEqual(out.pbn, "A1B1C1D1O1S1");
      assert.strictEqual(out.crzCons, "2517", "fluxo de cruzeiro do catálogo público");
      assert(/Fluxo de combustível em cruzeiro \(kg\/h\)/.test(out.table),
        "o fluxo publicado precisa constar na ficha consultada");
      assert(/Data da consulta/.test(out.table), "a data da consulta falta na ficha pública");
      assert(out.highlighted > 5, "os campos preenchidos automaticamente não foram destacados");
    });

    await step(channel, "RV10 consulta a Wikipédia e preenche sem inventar dados do usuário", async () => {
      await page.evaluate(() => openProfileEditor(null));
      await page.fill("#pf-icao", "RV10");
      await page.waitForFunction(() => /RV10 preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 15000 });
      const out = await page.evaluate(() => {
        const v = (id) => document.getElementById(id).value;
        return {
          status: (document.getElementById("pf-sb-status") || {}).textContent || "", nome: v("pf-nome"),
          icao: v("pf-icao"), teto: v("pf-teto"), oew: v("pf-oew"), mzfw: v("pf-mzfw"),
          mtow: v("pf-mtow"), mlw: v("pf-mlw"), capacidade: v("pf-capacidade"),
          tipo: v("pf-combustivel-tipo"), pax: v("pf-maxpax"), engines: v("pf-engines"),
          crzKtas: v("pf-crz-ktas"), crzCons: v("pf-crz-cons"),
          subKtas: v("pf-sub-ktas"), subFpm: v("pf-sub-fpm"),
          desKtas: v("pf-des-ktas"), desFpm: v("pf-des-fpm"),
          maxcargo: v("pf-maxcargo"), bagwgt: v("pf-bagwgt"), altCrz: v("pf-alt-crz"),
          minrwy: v("pf-min-rw"), autonomia: v("pf-autonomia"),
          equip: v("pf-equip"), transponder: v("pf-transponder"),
          reg: v("pf-reg"), fin: v("pf-fin"), selcal: v("pf-selcal"),
          saveDisabled: document.getElementById("pf-save").disabled,
          source: v("pf-comments"), table: document.getElementById("pf-sb-data").innerText,
        };
      });
      assert(/RV10 preenchido/.test(out.status), out.status);
      assert.strictEqual(out.icao, "RV10");
      assert.strictEqual(out.nome, "Van's Aircraft RV-10");
      assert.strictEqual(out.teto, "20000");
      assert(Number(out.oew) > 700 && Number(out.oew) < 780, out.oew);
      assert.strictEqual(out.mzfw, "");
      assert.strictEqual(out.mtow, "1225");
      assert.strictEqual(out.mlw, "");
      assert(Number(out.capacidade) > 150 && Number(out.capacidade) < 180, out.capacidade);
      assert.strictEqual(out.tipo, "avgas");
      assert.strictEqual(out.pax, "4");
      assert(/Lycoming O-540/.test(out.engines), out.engines);
      assert.strictEqual(out.crzKtas, "153", "cruzeiro econômico de 55% fica no perfil");
      assert.strictEqual(out.crzCons, "39", "fluxo derivado do alcance a 75% (825 mi = 717 NM)");
      assert.strictEqual(out.subKtas, "120", "70% do cruzeiro 75% publicado pela Van's");
      assert.strictEqual(out.subFpm, "1450");
      assert.strictEqual(out.desKtas, "153", "cruzeiro 55% publicado, usado no planejamento de descida");
      assert.strictEqual(out.desFpm, "812", "153 kt × 101,27 × tan(3°)");
      assert(/Velocidade de subida média \(kt TAS/.test(out.table), out.table);
      assert(/Razão vertical média de descida/.test(out.table), out.table);
      assert(/Não publicado pelo fabricante/.test(out.table), out.table);
      assert.strictEqual(out.maxcargo, "313", "carga útil publicada menos tanque cheio");
      assert.strictEqual(out.bagwgt, "", "limite de bagagem não é peso por bagagem");
      assert.strictEqual(out.altCrz, "8000");
      assert.strictEqual(out.minrwy, "650", "pista mínima cobre pouso e decolagem");
      assert.strictEqual(out.autonomia, "", "alcance comercial não é teto do traslado");
      assert(/Fonte dos dados do fabricante \(Van's\)/.test(out.table), out.table);
      assert(/Fluxo derivado do alcance publicado/.test(out.table), out.table);
      assert.strictEqual(out.equip, "", "sem fonte, equipamento fica em branco");
      assert.strictEqual(out.transponder, "", "sem fonte, transponder fica em branco");
      // Dados específicos da aeronave do usuário não são inventados pela busca.
      assert.strictEqual(out.reg, "");
      assert.strictEqual(out.fin, "");
      assert.strictEqual(out.selcal, "");
      assert(/Wikipédia/.test(out.source), out.source);
      assert.strictEqual(out.saveDisabled, true);
    });

    await step(channel, "Literais viram texto e o Save habilita após peso/TAS informados", async () => {
      // Vários campos estão em abas ocultas: preencher via DOM dispara a validação.
      await page.evaluate(() => {
        const put = (id, value) => {
          const el = document.getElementById(id);
          if (!el) return;
          el.value = value;
          el.dispatchEvent(new Event("input", { bubbles: true }));
          el.dispatchEvent(new Event("change", { bubbles: true }));
        };
        put("pf-fuelfactor", "P00");
        put("pf-taxi-mode", "AUTO");
        put("pf-paxwgt", "79");
        put("pf-sub-ktas", "120");
        put("pf-des-ktas", "110");
        put("pf-des-fpm", "500");
      });
      const out = await page.evaluate(() => {
        const p = readProfileEditor({ id: "tmp", simbrief: {} });
        return {
          fuelfactor: p.simbrief.fuelfactor,
          taxi: p.simbrief.taxi,
          mzfw: p.pesos.mzfw,
          mtow: p.pesos.mtow,
          maxpax: p.pesos.maxPax,
          paxwgt: p.pesos.paxWgt,
          capacidade: p.combustivel.capacidade,
          saveDisabled: document.getElementById("pf-save").disabled,
          tableText: document.getElementById("pf-sb-data").innerText,
        };
      });
      assert.strictEqual(out.fuelfactor, "P00");
      assert.strictEqual(out.taxi, "AUTO");
      assert.strictEqual(out.mzfw, null);
      assert.strictEqual(out.mtow, 1225);
      assert.strictEqual(out.maxpax, 4);
      assert.strictEqual(out.paxwgt, 79);
      assert(out.capacidade > 150 && out.capacidade < 180);
      assert.strictEqual(out.saveDisabled, false, "Save habilita com os obrigatórios preenchidos");
      assert(/ICAO consultado/.test(out.tableText));
      assert(!/SimBrief/.test(out.tableText));
    });

    await step(channel, "Busca por Enter em 2/3 caracteres, resposta antiga ignorada e dados digitados preservados", async () => {
      await page.evaluate(() => {
        openProfileEditor(null);
        window.__origLookup = window.searchAircraftByIcao;
        window.__calls = [];
        window.searchAircraftByIcao = (q) => {
          window.__calls.push(q);
          return new Promise((resolve) => {
            const rec = (code, equip) => ({ icao: code, name: "Aeronave " + code,
              source: "Teste local", equip, transponder: "T" + code,
              ceilingFt: 40000, emptyKg: 1000, capacity: 2 });
            if (q === "F16") setTimeout(() => resolve([rec("F16", "AAA")]), 350);
            else if (q === "DC3") resolve([rec("DC3", "CCC")]);
            else setTimeout(() => resolve([]), 350);
          });
        };
      });
      await page.fill("#pf-icao", "F16");
      await page.waitForTimeout(600);
      let out = await page.evaluate(() => ({
        calls: window.__calls.slice(), status: document.getElementById("pf-sb-status").textContent,
      }));
      assert.deepStrictEqual(out.calls, [], "F16 (3 caracteres) não pode buscar sozinho");
      assert.strictEqual(out.status, "");
      await page.press("#pf-icao", "Enter");
      await page.waitForFunction(() => /F16 preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 5000 });
      out = await page.evaluate(() => ({
        calls: window.__calls.slice(), equip: document.getElementById("pf-equip").value,
        highlighted: document.querySelectorAll(".pf-autofilled").length,
      }));
      assert.deepStrictEqual(out.calls, ["F16"], "Enter deve disparar a busca de 3 caracteres");
      assert.strictEqual(out.equip, "AAA");
      assert(out.highlighted > 3, "campos preenchidos automaticamente devem ficar destacados");

      await page.evaluate(() => {
        const el = document.getElementById("pf-oew");
        el.value = "777";
        el.dispatchEvent(new Event("input", { bubbles: true }));
      });
      await page.fill("#pf-icao", "DC3");
      await page.press("#pf-icao", "Enter");
      await page.waitForFunction(() => /DC3 preenchido/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 5000 });
      out = await page.evaluate(() => ({
        oew: document.getElementById("pf-oew").value, equip: document.getElementById("pf-equip").value,
        icao: document.getElementById("pf-icao").value,
      }));
      assert.strictEqual(out.oew, "777", "o valor digitado não pode ser apagado ao trocar o ICAO");
      assert.strictEqual(out.equip, "CCC");
      assert.strictEqual(out.icao, "DC3");

      await page.fill("#pf-icao", "F16");
      await page.press("#pf-icao", "Enter");
      await page.fill("#pf-icao", "DC3");
      await page.press("#pf-icao", "Enter");
      await page.waitForTimeout(600);
      out = await page.evaluate(() => ({
        status: document.getElementById("pf-sb-status").textContent,
        equip: document.getElementById("pf-equip").value,
      }));
      assert(!/F16 preenchido/.test(out.status), "resposta antiga não pode sobrescrever a busca atual");
      assert.strictEqual(out.equip, "CCC");

      await page.fill("#pf-icao", "ZZZZ");
      await page.waitForFunction(() => /Tipo não encontrado: ZZZZ/.test((document.getElementById("pf-sb-status") || {}).textContent || ""),
        null, { timeout: 5000 });
      await page.evaluate(() => { window.searchAircraftByIcao = window.__origLookup; });
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: ICAO sem instrução, SimBrief público, folheto Van's, tabela ATR, subida/descida derivadas, Enter, destaque, navegação fecha a folha, sem LNM, teto travado e cache ficha14.");
  for (const channel of channels) await runChannel(channel);
  const failed = results.filter((r) => !r.ok);
  const out = path.join(ROOT, "tests", "profile_simbrief.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2) + "\n");
  console.log(`OK: ${results.length - failed.length}/${results.length} verificações. Resultado salvo em ${out}`);
  if (failed.length) process.exitCode = 1;
})().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(1);
});
