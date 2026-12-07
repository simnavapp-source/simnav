// Testes unitários do cálculo TOC/TOD e da migração de perfis.
// Executa com: node tests/toc_tod.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const appPath = path.join(__dirname, "..", "simnav", "static", "app.js");
const src = fs.readFileSync(appPath, "utf8");

function extractFunction(name) {
  const re = new RegExp("function\\s+" + name + "\\s*\\(");
  const m = re.exec(src);
  if (!m) throw new Error("Função não encontrada: " + name);
  let i = src.indexOf("{", m.index);
  let depth = 0, quote = null, line = false, block = false, template = false;
  for (; i < src.length; i++) {
    const ch = src[i], next = src[i + 1];
    if (line) { if (ch === "\n") line = false; continue; }
    if (block) { if (ch === "*" && next === "/") { block = false; i++; } continue; }
    if (template) {
      if (ch === "\\") { i++; continue; }
      if (ch === "`") template = false;
      continue;
    }
    if (quote) {
      if (ch === "\\") { i++; continue; }
      if (ch === quote) quote = null;
      continue;
    }
    if (ch === "/" && next === "/") { line = true; i++; continue; }
    if (ch === "/" && next === "*") { block = true; i++; continue; }
    if (ch === "'" || ch === '"') { quote = ch; continue; }
    if (ch === "`") { template = true; continue; }
    if (ch === "{") depth++;
    else if (ch === "}") { depth--; if (depth === 0) return src.slice(m.index, i + 1); }
  }
  throw new Error("Fim de arquivo antes de fechar: " + name);
}

const names = [
  "numOrNull", "newProfileId", "migratePerfilShape", "normalizePerfis",
  "fmt1", "descentRuleNmPer1000Ft", "quickProfileLeg", "altitudeLabel", "fmtNumber",
  "_haversineNm", "isFiniteCoord", "shiftLonNear", "greatCircleInterpolate", "pointAlongRoute",
  "projectRoutePositionNm", "routeTargetRemainingNm", "navlogMinutes",
  "tocTodFromSimbrief", "computeTocTod",
];
const code = "(function(){\n" + names.map(extractFunction).join("\n") +
  "\nreturn { numOrNull, newProfileId, normalizePerfis, fmt1, descentRuleNmPer1000Ft," +
  " quickProfileLeg, altitudeLabel, _haversineNm, isFiniteCoord, shiftLonNear, greatCircleInterpolate," +
  " pointAlongRoute, projectRoutePositionNm, routeTargetRemainingNm, navlogMinutes," +
  " tocTodFromSimbrief, computeTocTod };\n})()";

const ctx = {
  cfgState: { perfisCfg: { preferirTocTod: true }, migrationReport: { reservaMinDescartados: 0, perfisIncompletos: 0 } },
  flightCharts: { airports: {} },
  console, Date, Math, Number, String, Array, Object, isFinite, JSON, RegExp, Error,
  routePointsFromPlan: (plan) => {
    const pts = [];
    if (plan.origin_lat != null && plan.origin_lon != null) {
      pts.push({ lat: plan.origin_lat, lon: plan.origin_lon, ident: plan.dep || "" });
    }
    (plan.waypoints || []).forEach((w) => pts.push({ lat: w.lat, lon: w.lon, ident: w.ident || "" }));
    if (plan.destination_lat != null && plan.destination_lon != null) {
      pts.push({ lat: plan.destination_lat, lon: plan.destination_lon, ident: plan.arr || "" });
    }
    return pts;
  },
  tocTodFromSimbrief: () => [],
  window: {},
};
vm.createContext(ctx);
const lib = vm.runInContext(code, ctx);

function makePlan(altFt, elevFt, lonDeg) {
  return {
    dep: "AAAA", arr: "BBBB",
    origin_lat: 0, origin_lon: 0,
    destination_lat: 0, destination_lon: lonDeg,
    waypoints: [0.5, 1, 1.5, 2].map((lon) => ({ ident: "W" + lon, lat: 0, lon })),
    ofp: { summary: { initial_altitude: altFt, avg_wind_comp: 0 } },
    _elevOrigemFt: elevFt, _elevDestinoFt: 0,
  };
}
function near(actual, expected, tol, label) {
  assert.ok(Math.abs(actual - expected) <= tol,
    `${label}: esperado ${expected}, obtido ${actual}`);
}

// (a) Números de referência do Little Navmap: 100 kt / 550 ft/min.
const ref = {
  subida: { ktas: 100, fpm: 550 }, cruzeiro: { ktas: 100 },
  descida: { ktas: 100, fpm: 550 },
};
const calcA = lib.computeTocTod(makePlan(10000, 0, 2.5), ref);
assert.ok(calcA && calcA.points.length === 2, "teste a: cálculo não retornou TOC/TOD");
near(calcA.climbMin, 18.1818, 0.05, "a) tempo de subida");
near(calcA.climbNm, 30.3030, 0.05, "a) distância de subida");
near(calcA.descentMin, 18.1818, 0.05, "a) tempo de descida");
near(calcA.descentNm, 30.3030, 0.05, "a) distância de descida");
near(lib.descentRuleNmPer1000Ft(100, 550), 3.0303, 0.05, "a) regra de descida");
const quick = lib.quickProfileLeg(100, 550, 10000);
near(quick.minutos, 18.1818, 0.05, "a) teste rápido minutos");
near(quick.nm, 30.3030, 0.05, "a) teste rápido NM");

// Distância restante ao TOD medida sobre a rota (aeronave antes, no e depois do alvo).
const straight = [
  { lat: 0, lon: 0 }, { lat: 0, lon: 1 }, { lat: 0, lon: 2 }, { lat: 0, lon: 3 },
];
const todTarget = { lat: 0, lon: 2 };
const before = lib.routeTargetRemainingNm({ lat: 0, lon: 0.5 }, straight, todTarget);
near(before.remainingNm, 90.06, 0.4, "TOD: distância restante antes do alvo");
assert.strictEqual(before.passed, false, "TOD: antes do alvo não está ultrapassado");
const atTarget = lib.routeTargetRemainingNm({ lat: 0, lon: 2 }, straight, todTarget);
near(atTarget.remainingNm, 0, 0.05, "TOD: no alvo a distância restante zera");
const afterTarget = lib.routeTargetRemainingNm({ lat: 0, lon: 2.5 }, straight, todTarget);
assert.strictEqual(afterTarget.remainingNm, 0, "TOD: depois do alvo não fica negativo");
assert.strictEqual(afterTarget.passed, true, "TOD: depois do alvo marca ultrapassado");

// TOC/TOD têm de ficar sobre o arco de círculo máximo desenhado, não sobre a
// corda reta entre os fixos. Em latitudes altas a diferença aparece no zoom.
const gcA = { lat: 60, lon: 0 };
const gcB = { lat: 60, lon: 10 };
const gcMid = lib.greatCircleInterpolate(gcA, gcB, 0.5);
const gcSegNm = lib._haversineNm(gcA.lat, gcA.lon, gcB.lat, gcB.lon);
const gcAlong = lib.pointAlongRoute([gcA, gcB], [0, gcSegNm], gcSegNm / 2);
near(gcAlong.lat, gcMid[0], 1e-6, "TOC/TOD no arco: latitude");
near(gcAlong.lon, gcMid[1], 1e-6, "TOC/TOD no arco: longitude");
assert.ok(gcAlong.lat > 60.05,
  `TOC/TOD deveria subir no arco, mas ficou em ${gcAlong.lat}`);

// Rota que cruza a linha de data (UHMA -> PAOM): a projeção no plano local
// precisa usar o menor arco. Sem isso o ponto no meio da rota cai no fim da
// perna e o TOD aparece como já ultrapassado.
const dlPts = [
  { lat: 64.7349415, lon: 177.741668 },
  { lat: 64.5143062, lon: -165.4420382 },
];
const dlTotal = lib._haversineNm(dlPts[0].lat, dlPts[0].lon, dlPts[1].lat, dlPts[1].lon);
near(dlTotal, 431.62, 1, "linha de data: distância UHMA-PAOM");
const dlEarly = lib.projectRoutePositionNm(64.8291185, -179.5306553, dlPts);
assert.ok(dlEarly && dlEarly.offNm < 20,
  `linha de data: ponto inicial fora da rota (${dlEarly && dlEarly.offNm} NM)`);
near(dlEarly.alongNm, 70, 3, "linha de data: distância percorrida no início");
const dlLate = lib.projectRoutePositionNm(64.6407033, -167.4229648, dlPts);
assert.ok(dlLate && dlLate.offNm < 20,
  `linha de data: ponto final fora da rota (${dlLate && dlLate.offNm} NM)`);
near(dlLate.alongNm, 380, 3, "linha de data: distância percorrida no fim");

const dlPlan = {
  dep: "UHMA", arr: "PAOM",
  origin_lat: 64.7349415, origin_lon: 177.741668,
  destination_lat: 64.5143062, destination_lon: -165.4420382,
  waypoints: [],
  ofp: { summary: { initial_altitude: 32000, avg_wind_comp: 0 } },
  _elevOrigemFt: 0, _elevDestinoFt: 0,
};
const dlPerf = {
  subida: { ktas: 400, fpm: 2000 }, cruzeiro: { ktas: 400 },
  descida: { ktas: 400, fpm: 1500 },
};
const dlCalc = lib.computeTocTod(dlPlan, dlPerf);
assert.ok(dlCalc && dlCalc.points.length === 2,
  "linha de data: TOC/TOD não calculado no cruzamento");
near(dlCalc.total, 431.62, 1, "linha de data: distância total do perfil");
near(dlCalc.climbNm, 106.67, 0.2, "linha de data: distância de subida");
const dlTocLon = ((Number(dlCalc.points[0].lon) + 540) % 360) - 180;
assert.ok(Math.abs(dlTocLon) > 160,
  `linha de data: TOC longe do cruzamento (${dlTocLon}°)`);

// SimBrief: distância acumulada desde a origem e tempo total de cada ponto.
const sbPoints = lib.tocTodFromSimbrief({
  ofp: {
    navlog: [
      { ident: "TOC", pos_lat: "53.6", pos_long: "142.9", distance: "8",
        time_leg: "00:04:28", time_total: "00:04:28" },
      { ident: "TOD", pos_lat: "59.4", pos_long: "150.0", distance: "420",
        time_leg: "02:25:39", time_total: "02:30:07" },
    ],
  },
});
near(sbPoints[0].distanceFromOrigin, 8, 1e-9, "SimBrief: distância do TOC desde a origem");
near(sbPoints[1].distanceFromOrigin, 428, 1e-9, "SimBrief: distância do TOD desde a origem");
near(sbPoints[1].timeFromOrigin, 150 + 7 / 60, 1e-6, "SimBrief: tempo do TOD desde a origem");
assert.strictEqual(sbPoints[0].kind, "simbrief", "SimBrief: origem do ponto marcada");
near(lib.navlogMinutes("02:30:07"), 150 + 7 / 60, 1e-6, "SimBrief: parser de tempo");

// (b) Caso anterior: 400 kt / 2000 ft/min a partir de 159 ft.
const old = {
  subida: { ktas: 400, fpm: 2000 }, cruzeiro: { ktas: 400 },
  descida: { ktas: 400, fpm: 1500 },
};
const calcB = lib.computeTocTod(makePlan(32000, 159, 5), old);
assert.ok(calcB && calcB.points.length === 2, "teste b: cálculo não retornou TOC/TOD");
near(calcB.climbMin, 15.9205, 0.05, "b) tempo de subida");
near(calcB.climbNm, 106.1367, 0.1, "b) distância de subida");

// Perfil incompleto não calcula TOC/TOD.
assert.strictEqual(lib.computeTocTod(makePlan(10000, 0, 2.5), Object.assign({}, ref, { incompleto: true })), null,
  "perfil incompleto não deve calcular");

// Migração: razão negativa vira módulo; reservaMin (minutos) é descartado e contado.
const migrated = lib.normalizePerfis([{
  nome: "Antigo", icao: "cl60", subida: { ktas: 100, consumo: 120 },
  cruzeiro: { ktas: 100, consumo: 200 }, descida: { ktas: 100, fpm: -550, consumo: 90 },
  taxi: 300, reservaMin: 20, contingenciaPct: 5,
}]);
assert.strictEqual(migrated.length, 1);
assert.strictEqual(migrated[0].descida.fpm, 550);
assert.strictEqual(migrated[0].incompleto, true);
assert.strictEqual(migrated[0].combustivel.taxi, 300);
assert.strictEqual(migrated[0].combustivel.contingenciaPct, 5);
assert.strictEqual("reservaMin" in migrated[0], false);
assert.strictEqual(ctx.cfgState.migrationReport.reservaMinDescartados >= 1, true);

// Tipo de aeronave: legado vira asa fixa; asa rotativa é preservada (inclusive aliases).
const tipoPadrao = lib.normalizePerfis([{ nome: "Legado", icao: "LEG" }])[0];
assert.strictEqual(tipoPadrao.tipoAeronave, "asa-fixa");
const tipoRotativa = lib.normalizePerfis([{ nome: "Heli", icao: "HELI", tipoAeronave: "asa-rotativa" }])[0];
assert.strictEqual(tipoRotativa.tipoAeronave, "asa-rotativa");
const tipoAlias = lib.normalizePerfis([{ nome: "Heli", icao: "HELI", tipoAeronave: "rotativa" }])[0];
assert.strictEqual(tipoAlias.tipoAeronave, "asa-rotativa");

console.log("toc_tod.test.js: 21 checks OK");
