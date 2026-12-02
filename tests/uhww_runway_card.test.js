// UHWW: o cartão de pistas precisa respeitar a cabeceira sugerida/OFP (07R),
// não o desempate alfabético que favorecia 07L. Roda sem navegador.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

let checks = 0;
function ok(cond, msg) {
  assert.ok(cond, msg);
  checks += 1;
}

function slice(startMarker, endMarker) {
  const start = app.indexOf(startMarker);
  const end = app.indexOf(endMarker, start + 1);
  ok(start >= 0 && end > start, `trecho ${startMarker} não encontrado`);
  return app.slice(start, end);
}

ok(app.includes("function planPreferredRunway(plan, role, icao)"),
  "helper de preferência de pista ausente");
ok(app.includes("runwayList(icao, planPreferredRunway(plan, role, icao))"),
  "o cartão de pistas não usa a preferência do plano/OFP");
ok(app.includes("inUse:!!sr.in_use") && app.includes("suggested:sr.suggested==null?active:!!sr.suggested"),
  "o renderizador METAR não preserva suggested/in_use do backend");
ok(!app.includes("${f.rwys || 0} pista(s)"),
  "a label do aeroporto ainda mostra a quantidade de pistas");
ok(app.includes("${symbol.label} · ${fmt(f.elev, 0)}"),
  "a label do aeroporto perdeu nome/elevação");

const runwaySrc = slice("function runwayKey(id) {", "function runwayChip(icao, ident) {");
const meteoSrc = slice("function meteoWindFromMetar(metar, raw){", "function meteoRunwaySvg(end, opts){");

const normRwy = (v) => {
  const raw = String(v == null ? "" : v).trim().toUpperCase().replace(/^RW\s*Y?\s*/, "");
  const m = raw.match(/^(\d{2})([LRC]?)$/);
  return m ? m[1] + m[2] : raw;
};

const ctx = {
  console,
  window: { state: { plan: { origin_rwy: "07R" } } },
  flightCharts: {
    airports: {
      UHWW: {
        local: {
          runways: [
            { ident: "07R", lat: 43.398, lon: 132.148 },
            { ident: "25L", lat: 43.392, lon: 132.158 },
            { ident: "07L", lat: 43.396, lon: 132.143 },
            { ident: "25R", lat: 43.390, lon: 132.153 },
          ],
        },
        runways: [
          { le_ident: "07R", he_ident: "25L", length_ft: 11483 },
          { le_ident: "07L", he_ident: "25R", length_ft: 11483 },
        ],
      },
    },
    procedures: {},
  },
  normRwy,
  nmBetween: (a, b, c, d) => Math.hypot(Number(c) - Number(a), Number(d) - Number(b)) * 60,
  bearing: () => 75,
  meteoParseWindVar: () => null,
};
vm.createContext(ctx);
vm.runInContext(
  runwaySrc + "\n" + meteoSrc +
  "\nthis.runwayList = runwayList; this.meteoBuildRunways = meteoBuildRunways;",
  ctx,
);

const list = ctx.runwayList("UHWW", "07R");
ok(list.length >= 2, "a lista de pistas de UHWW ficou vazia");
ok(list[0].ident === "07R" || list[0].aliases.includes("07R"),
  `a preferência 07R não subiu para o início da lista: ${list.map((r) => r.ident).join(",")}`);

const both = (inUse) => [
  { ident: "07L", heading_true: 75, headwind_kt: 10, crosswind_kt: 2, status: "ok", suggested: true, in_use: false },
  { ident: "07R", heading_true: 75, headwind_kt: 10, crosswind_kt: 2, status: "ok", suggested: true, in_use: inUse },
];

let result = ctx.meteoBuildRunways({ runways: [] }, { wind_dir: 70, wind_kt: 12 }, "UHWW 07012KT", both(true));
ok(result.ends[0].ident === "07R" && result.ends[0].inUse,
  `o backend marcou 07R em uso, mas o card mostrou ${result.ends[0].ident}`);

// Sem in_use no payload antigo, a pista do plano ainda vence o desempate.
result = ctx.meteoBuildRunways({ runways: [] }, { wind_dir: 70, wind_kt: 12 }, "UHWW 07012KT", both(false));
ok(result.ends[0].ident === "07R",
  `a pista do plano/OFP não venceu o desempate: ${result.ends[0].ident}`);

console.log(`${checks} checks OK — cartão de pistas UHWW.`);
