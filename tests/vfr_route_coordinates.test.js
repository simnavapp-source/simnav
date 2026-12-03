// Rotas VFR: pontos criados pelo usuário precisam virar coordenadas no campo
// de rota, no OFP impresso, no FPL e no Dispatch Redirect do SimBrief.
// IFR continua usando identificadores publicados (fixos e aerovias).
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

function extract(name) {
  const start = app.indexOf("function " + name + "(");
  assert.ok(start >= 0, "função " + name + " não encontrada");
  let i = app.indexOf("{", start);
  let depth = 0;
  for (; i < app.length; i += 1) {
    if (app[i] === "{") depth += 1;
    else if (app[i] === "}") {
      depth -= 1;
      if (depth === 0) return app.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não foi fechada");
}

const names = [
  "isFiniteCoord", "coordRouteToken", "isVfrPlan", "isCoordinatePlanIdent",
  "isLocalPlanWaypoint", "routeTokenForPlanRules", "localRouteCoordMap",
  "routeForFlightPlan", "cleanRouteForSimbrief", "planToRouteText",
];
const ctx = {
  Map,
  routeTokenForWaypoint: (w) => String((w && w.ident) || "").trim(),
  console,
};
vm.createContext(ctx);
vm.runInContext(names.map(extract).join("\n"), ctx);

const vfr = {
  rules: "VFR",
  dep: "SBGR", arr: "SBSP",
  route: "SBGR DCT MEUPO DCT SBSP",
  waypoints: [
    { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
    { ident: "MEUPO", name: "Ponto do piloto", lat: -23.5, lon: -46.6, via: "DCT", type: "USER" },
    { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
  ],
};
const expected = "SBGR DCT 233000S0463600W DCT SBSP";
assert.strictEqual(ctx.routeForFlightPlan(vfr), expected);
checks += 1;

// SimBrief aceita DDMMSSNDDDMMSSE e trata o ponto decimal como separador de
// fixos. Este é o par de coordenadas que aparecia quebrado no plano do usuário.
assert.strictEqual(ctx.coordRouteToken(51 + 6.625 / 60, 137 + 59.297 / 60), "510638N1375918E");
checks += 1;

const ifr = JSON.parse(JSON.stringify(vfr));
ifr.rules = "IFR";
ifr.route = "SBGR SID MEUPO UZ31 SBSP STAR";
assert.strictEqual(ctx.routeForFlightPlan(ifr), "SBGR MEUPO UZ31 SBSP");
checks += 1;

const generated = JSON.parse(JSON.stringify(vfr));
generated.route = "";
assert.strictEqual(ctx.planToRouteText(generated), expected);
checks += 1;
assert.strictEqual(ctx.routeForFlightPlan(generated), expected);
checks += 1;

const alias = JSON.parse(JSON.stringify(vfr));
alias.route = "SBGR DCT WP001 DCT SBSP";
alias.waypoints[1].name = "WP001";
assert.strictEqual(ctx.routeForFlightPlan(alias), expected);
checks += 1;

const published = {
  rules: "VFR",
  dep: "SBGR", arr: "SBSP",
  route: "SBGR DCT ESBOD UZ31 SBSP",
  waypoints: [
    { ident: "ESBOD", lat: -17.0, lon: -48.0, via: "UZ31", type: "NAV" },
  ],
};
assert.strictEqual(ctx.routeForFlightPlan(published), "SBGR DCT ESBOD UZ31 SBSP");
checks += 1;

// Um clique no mapa já cria o ident como coordenada; não pode duplicar.
// O formato antigo com ponto continua sendo reconhecido e migrado.
const mapPoint = JSON.parse(JSON.stringify(vfr));
mapPoint.route = "SBGR DCT 2330.000S04636.000W DCT SBSP";
mapPoint.waypoints[1].ident = "2330.000S04636.000W";
assert.strictEqual(ctx.routeForFlightPlan(mapPoint), expected);
checks += 1;

// Em IFR, um ponto que já é coordenada também precisa ser convertido; um
// ponto de usuário com nome (MEUPO) continua como está para não quebrar fixos.
const ifrCoord = JSON.parse(JSON.stringify(vfr));
ifrCoord.rules = "IFR";
ifrCoord.route = "SBGR DCT 2330.000S04636.000W DCT SBSP STAR";
ifrCoord.waypoints[1].ident = "2330.000S04636.000W";
assert.strictEqual(ctx.routeForFlightPlan(ifrCoord), "SBGR DCT 233000S0463600W DCT SBSP");
checks += 1;

// Consumidores precisam usar a rota canônica.
[
  ['put("route", routeForFlightPlan(p));', "Dispatch Redirect"],
  ["const route = routeForFlightPlan(plan);", "FPL e OFP local"],
  ["const cleanRoute = routeForFlightPlan(plan);", "OFP impresso"],
  ["let routeText = routeForFlightPlan(plan);", "campo de rota ao aplicar plano"],
].forEach(([needle, label]) => {
  ok(app.includes(needle), label + " não usa routeForFlightPlan");
});
ok(app.includes("const tokenFor = (w) => routeTokenForPlanRules(w, plan);"),
  "planToRouteText não aplica a regra VFR/IFR");
ok(app.includes("indexedDB.open(\"simnav\", 3)") && app.includes('createObjectStore("export_dirs"'),
  "o armazenamento das pastas de exportação não foi preparado");

console.log(`${checks} checks OK — coordenadas VFR e pastas de exportação.`);
