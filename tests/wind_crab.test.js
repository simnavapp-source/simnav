// Correção de deriva (WCA): o avião é girado para o heading que mantém a rota,
// usando o vento do simulador (MSFS = verdadeiro, X-Plane = magnético).
// Roda sem Playwright: `node tests/wind_crab.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}
function slice(startMark, endMark) {
  const start = app.indexOf(startMark);
  const end = app.indexOf(endMark, start + 1);
  ok(start >= 0 && end > start, `trecho não encontrado: ${startMark}`);
  return app.slice(start, end);
}

const headingFn = slice("function validTelemetryHeading(value)", "// ---------- Correção de deriva");
const wcaFns = slice("// ---------- Correção de deriva", "function telemetryDebug(message)");
const context = {
  state: {
    lastTelemetry: {}, trackDeg: NaN, currentPlan: null,
    wind: { source: "sim", dirDeg: null, speedKt: null },
  },
  planStore: { value: null },
  firstFinite(...values) {
    for (const value of values) {
      if (value !== null && value !== undefined && Number.isFinite(Number(value))) return Number(value);
    }
    return null;
  },
  normalizeHeading(deg) { return ((Number(deg) % 360) + 360) % 360; },
  validTelemetryPosition(s) {
    const lat = Number(s && s.latitude), lon = Number(s && s.longitude);
    return Number.isFinite(lat) && Number.isFinite(lon) && (Math.abs(lat) + Math.abs(lon) > 1e-4);
  },
  routePointsFromPlan() { return []; },
  distanceNm() { return 0; },
  bearing() { return 0; },
};
vm.runInNewContext(
  headingFn + "\n" + wcaFns + "\n;globalThis.__f = { trueWindFromTelemetry, crabHeadingForRoute, currentCrabDeg };",
  context
);
const { trueWindFromTelemetry, crabHeadingForRoute, currentCrabDeg } = context.__f;

function setup({ source = "msfs", windFrom, windSpeed, headingTrue = 0, track = 0 }) {
  context.state.wind.source = "sim";
  context.state.lastTelemetry = {
    source, latitude: 10, longitude: 20,
    wind_direction_deg: windFrom,
    wind_speed_kt: windSpeed,
    heading_true_deg: headingTrue,
    heading_mag_deg: headingTrue,
    track_deg: track,
    true_airspeed_kt: 170,
  };
}

// Vento de Oeste (vem da esquerda da rota norte): nariz deve virar à esquerda.
setup({ windFrom: 270, windSpeed: 50 });
ok(Math.abs(crabHeadingForRoute() - 342.92) < 0.1,
  `crab com vento de oeste incorreto: ${crabHeadingForRoute()}`);
ok(Math.abs(currentCrabDeg() + 17.08) < 0.1, "WCA assinado incorreto");

// Vento de Leste: nariz vira à direita.
setup({ windFrom: 90, windSpeed: 50 });
ok(Math.abs(crabHeadingForRoute() - 17.08) < 0.1,
  `crab com vento de leste incorreto: ${crabHeadingForRoute()}`);

// Vento de proa: sem correção lateral.
setup({ windFrom: 180, windSpeed: 50 });
ok(Math.abs(crabHeadingForRoute() - 0) < 0.1, "vento de proa não deve gerar crab");

// X-Plane (plugin e web): vento magnético convertido para verdadeiro pela declinação.
for (const source of ["xplane", "xplane_web"]) {
  setup({ source, windFrom: 250, windSpeed: 50, headingTrue: 350 });
  context.state.lastTelemetry.heading_mag_deg = 0;  // declinação = -10°
  ok(Math.abs(trueWindFromTelemetry(context.state.lastTelemetry).dir - 240) < 1e-6,
    `vento magnético de ${source} não foi convertido para verdadeiro`);
}

// Fonte desligada: sem correção.
setup({ windFrom: 270, windSpeed: 50 });
context.state.wind.source = "off";
ok(crabHeadingForRoute() === null, "fonte desligada ainda gera crab");

// ---------- integração com o marcador e a interface ----------
ok(app.includes("crabHeadingForRoute()") &&
  app.includes("const heading = crab === null ? realHeading : crab"),
  "ícone da aeronave não usa o heading com correção de deriva");
ok(!app.includes("aircraft-track__needle") && !app.includes("setTrackNeedleRotation") &&
  !css.includes("has-track-needle"), "seta de ground track ainda presente");
ok(app.includes("function trueWindFromTelemetry(") && app.includes('s.source.startsWith("xplane")'),
  "conversão do vento do X-Plane ausente");
ok(app.includes("function desiredTrackForCrab(") && app.includes("routePointsFromPlan(plan)"),
  "cálculo da perna ativa da rota ausente");
ok(app.includes("state.wind.source = v.windSource || \"sim\""),
  "opção 'Fonte do vento' não controla a correção");
ok(app.includes("· Δ\" + fmt(Math.abs(drift), 0)"), "leitura da correção ausente no HUD");
ok(html.includes('id="cfg-wind-source"') && html.includes("correção de deriva (WCA)"),
  "controle/texto de ajuda da fonte do vento desatualizado");
ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "cache bust/build não foi atualizado");

console.log(`${checks} checks OK`);
