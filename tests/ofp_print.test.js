// OFP impresso estilo SimBrief: seções completas, METAR/TAF, tempos e rota limpa.
// Roda sem Playwright: `node tests/ofp_print.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

const start = app.indexOf("function simnavPrintLogoUrl() {");
const end = app.indexOf("\nfunction renderPlanFooter(plan, hasHtml) {", start + 1);
ok(start >= 0 && end > start, "função printOfp não encontrada");
const fnSrc = app.slice(start, end);

// A impressão não deve conter literalmente SID/STAR e deve usar a rota limpa.
ok(!fnSrc.includes('"SID"') && !fnSrc.includes('"STAR"') && !fnSrc.includes("SID/STAR"),
  "SID/STAR não podem aparecer no OFP impresso");
ok(fnSrc.includes("routeForFlightPlan("), "a rota impressa não passa pela regra VFR/IFR");
ok(fnSrc.includes("weatherRaw(") && fnSrc.includes('"metar"') && fnSrc.includes('"taf"'),
  "METAR/TAF ausentes no OFP impresso");
ok(fnSrc.includes("addIso(") && fnSrc.includes("durMinutes("), "cálculo de ETA/bloco ausente");
ok(fnSrc.includes("Rampa = Block Fuel"), "legenda de Rampa/Block fuel ausente");
ok(fnSrc.includes("@page{size:A4") && fnSrc.includes("break-inside:avoid"), "CSS de impressão A4 ausente");

// Etapa 81: geração local do OFP antes da impressão/download/exportação.
ok(app.includes("function buildLocalOfpHtml(plan)") &&
   app.includes("function generatePlanOfp(plan)"),
  "a geração local do OFP precisa existir no app");
ok(app.includes("const result = await planRoute(points, { silent: true, noDraw: true, perf: manualRoutePerf(p) });") &&
   app.includes("applyProfileFuelToPlan(p, Object.assign({}, result") &&
   app.includes("normalizeFlightPlanShape(p)"),
  "a geração precisa reaproveitar cálculo de rota, perfil e forma canônica");
ok(app.includes('source: "manual"') && app.includes('generator: "simnav-local"') &&
   app.includes("p.ofp.plan_html = buildLocalOfpHtml(p);"),
  "o OFP gerado precisa ficar disponível para download local");
const footerSrc = app.slice(app.indexOf("function renderPlanFooter(plan, hasHtml) {"),
  app.indexOf("function routeColumns()"));
ok(footerSrc.includes('data-foot="generate-ofp"') && footerSrc.includes("Gerar plano de voo") &&
   footerSrc.includes('data-foot="ofp-download"') && footerSrc.includes('data-foot="print-ofp"') &&
   footerSrc.includes('data-foot="export"') && footerSrc.includes('data-foot="simbrief-export"') &&
   footerSrc.includes('data-foot="vatsim-export"') && footerSrc.includes('data-foot="ivao-export"'),
  "o rodapé precisa manter geração + download + impressão + exportação + SimBrief + VATSIM + IVAO");
ok(footerSrc.includes("generateBtn + pdf + htmlDl + printBtn + exportBtn + simbriefBtn + vatsimBtn + ivaoBtn"),
  "a ordem das ações do rodapé mudou");
ok(!footerSrc.includes("plan-foot-distance"),
  "a distância OFP não deve aparecer ao lado do botão de gerar");

// Executa a função com stubs para validar o HTML gerado.
let captured = "";
let cleaned = false;
const plan = {
  origem: "manual", dep: "SBGO", arr: "SBSP", alt: "SBGR",
  flight_number: "NAV123", flight_date: "2026-11-23", rules: "IFR",
  cruise_fl: 330, total_distance_nm: 870,
  etd: "2026-11-23T13:00:00Z", etd_local: "2026-11-23T10:00:00", origin_tz_offset: -3,
  route: "SBGO SID ESBOD UZ31 UTLOT STAR SBSP", block_time: "130 min",
  cruise_alt: 4800,
  waypoints: [
    { ident: "ESBOD", corridorLeg: { min: 4600, max: 5600 } },
    { ident: "UTLOT", corridorLeg: { min: 4300, max: 5000 } },
  ],
  fuel_ramp_kg: 10442, fuel_taxi_kg: 250, fuel_trip_kg: 8200,
  origin_metar: "SBGO 231000Z 09010KT 8000 FEW020 SCT035 26/19 Q1015",
  destination_metar: "SBSP 231000Z 12008KT 9999 FEW030 25/20 Q1013",
  ofp: {
    callsign: "NAV123", airac: "2611",
    times: {
      est_out: "2026-11-23T13:00:00Z", est_off: "2026-11-23T13:20:00Z",
      est_on: "2026-11-23T15:00:00Z", est_in: "2026-11-23T15:10:00Z",
      est_block: "02:10:00", est_time_enroute: "01:50:00",
    },
    fuel: { plan_ramp: 10442, taxi: 250, enroute_burn: 8200 },
    origin: {
      icao_code: "SBGO",
      metar: "SBGO 231000Z 09010KT 8000 FEW020 SCT035 26/19 Q1015",
      taf: "TAF SBGO 230900Z 2310/2410 09010KT 8000 FEW020",
    },
    destination: { icao_code: "SBSP", metar: "SBSP 231000Z 12008KT 9999 FEW030 25/20 Q1013" },
    alternate: { icao_code: "SBGR", metar: "SBGR 231000Z 08006KT 9999 FEW030" },
    summary: { route_distance: "870", avg_wind_dir: "090", avg_wind_spd: 10 },
    navlog: [{ ident: "ESBOD", via_airway: "UZ31", distance: 120, track_mag: 312, time_leg: "00:16", time_total: "00:16", altitude_feet: 33000, corridor_altitude: "4.500–6.500 ft" }],
  },
};

const ctx = {
  plan,
  window: {},
  document: {
    getElementById: () => null,
    createElement: () => {
      const frame = {
        style: {},
        setAttribute: () => {},
        remove: () => {},
        contentDocument: {
          open: () => {},
          write: (h) => { captured = h; },
          close: () => {},
          images: [],
        },
      };
      frame.contentWindow = {
        focus: () => {},
        print: () => {},
        addEventListener: () => {},
      };
      return frame;
    },
    body: { appendChild: () => {} },
  },
  showActionToast: () => {},
  escHtml: (v) => String(v == null ? "" : v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"),
  effectiveManualTas: () => "450",
  fuelCapacityHint: () => "",
  localEtdText: () => "10:00",
  routeForFlightPlan: (p) => {
    cleaned = true;
    return String((p && p.route) || "").replace(/\b(?:SID|STAR)\b/g, "").replace(/\s+/g, " ").trim();
  },
  cleanRouteForSimbrief: (r) => String(r || "").replace(/\s+/g, " ").trim(),
  planToRouteText: () => "",
  planLevelLabel: (p) => (p && p.cruise_alt != null ? "FL" + String(p.cruise_alt / 100).padStart(3, "0") : ""),
  corridorEnvelopeForPlan: (p) => {
    const legs = ((p && p.waypoints) || []).map((w) => w && w.corridorLeg).filter(Boolean);
    let min = null, max = null;
    legs.forEach((l) => {
      if (l.min != null) min = min == null ? l.min : Math.max(min, l.min);
      if (l.max != null) max = max == null ? l.max : Math.min(max, l.max);
    });
    return min != null && max != null ? { min, max, empty: min > max } : null;
  },
  corridorEnvelopeText: (e) => (e ? e.min.toLocaleString("pt-BR") + "–" + e.max.toLocaleString("pt-BR") + " ft" : ""),
  flightCharts: { airports: {} },
  setTimeout: (fn) => { fn(); return 0; },
  console,
};
vm.createContext(ctx);
vm.runInContext(fnSrc + "\nprintOfp(plan);", ctx);

ok(cleaned, "printOfp não chamou cleanRouteForSimbrief");
ok((captured.match(/<h2>/g) || []).length >= 7, "OFP impresso não tem as 7 seções");
ok(captured.includes("13:00Z"), "ETD UTC ausente");
ok(captured.includes("10:00 (UTC-3)"), "ETD local/fuso ausente");
ok(captured.includes("15:10Z"), "ETA de bloco ausente");
ok(captured.includes(">10442<"), "Rampa/Block fuel ausente");
ok(captured.includes("4.500–6.500 ft"), "faixa oficial do corredor não chegou ao navlog impresso");
ok(captured.includes("Nível informado") && captured.includes("FL048"),
  "o nível informado à autoridade deve aparecer no OFP impresso");
ok(captured.includes("Faixas oficiais do corredor") &&
  captured.includes("4.600–5.000 ft") && captured.includes("Faixa comum aos trechos"),
  "a faixa comum do corredor deve acompanhar o nível informado no OFP impresso");
ok(captured.includes("SBGO 231000Z 09010KT"), "METAR da origem ausente");
ok(captured.includes("TAF SBGO 230900Z"), "TAF da origem ausente");
ok(captured.includes("simnav-wm") && captured.includes("simnav-brandmark"),
  "marca d'água/logotipo do SimNav ausente no OFP impresso");
ok(fnSrc.includes("logo-simnav.png") && !fnSrc.includes("grayscale(1)") &&
   fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "logo-simnav.png")),
  "a marca d'água precisa usar o logotipo colorido do SimNav");
ok(captured.includes("SBGO ESBOD UZ31 UTLOT SBSP"), "rota impressa não foi limpa");
ok(!captured.includes("SID") && !captured.includes("STAR"), "SID/STAR apareceram no HTML impresso");
ok(!captured.includes("AIRAC"), "AIRAC apareceu no cabeçalho impresso");
ok(html.includes("?v=20261212cartas1") && app.includes('build: "cartas1"'),
  "cache bust/build não foi atualizado");

console.log(`${checks} checks OK`);
