// Origem e destino confirmados entram na distância e no navlog mesmo quando o
// campo Rota contém só os pontos intermediários (caso UHWW→UHHH com 5 coordenadas).
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

function extract(name) {
  const start = app.indexOf("function " + name + "(");
  assert.ok(start >= 0, "função " + name + " não encontrada");
  let i = app.indexOf("{", start), depth = 0;
  for (; i < app.length; i += 1) {
    if (app[i] === "{") depth += 1;
    else if (app[i] === "}") {
      depth -= 1;
      if (depth === 0) return app.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não foi fechada");
}

const orig = { ident: "UHWW", name: "Knevichi", lat: 43.397944525, lon: 132.148799575, iso_country: "RU" };
const dest = { ident: "UHHH", name: "Novy", lat: 48.528338, lon: 135.188588, iso_country: "RU" };
const ctx = {
  airportFieldState: { orig, dest, alt: null },
  isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
  normIcaoCode: (v) => String(v || "").toUpperCase().replace(/[^A-Z0-9]/g, ""),
  Number, Math, Array,
};
vm.createContext(ctx);
vm.runInContext([
  "routeEndpointPoint", "sameRoutePoint", "routePointsWithAirportEndpoints",
  "stripRouteEndpoints", "_haversineNm",
].map(extract).join("\n"), ctx);

const coords = [
  [44.966667, 132.383333], [45.698417, 132.953783], [46.521083, 133.589083],
  [47.242033, 134.151150], [47.990000, 134.751267],
];
const mid = coords.map(([lat, lon], i) => ({
  ident: `${(i + 1)}`.padStart(4, "0"), lat, lon, via: "DCT",
}));
const full = ctx.routePointsWithAirportEndpoints(mid);
assert.strictEqual(full.length, 7, "origem e destino não entraram na rota");
assert.strictEqual(full[0].ident, "UHWW");
assert.strictEqual(full[6].ident, "UHHH");

let nm = 0;
for (let i = 1; i < full.length; i += 1) {
  nm += ctx._haversineNm(full[i - 1].lat, full[i - 1].lon, full[i].lat, full[i].lon);
}
assert.ok(nm > 330 && nm < 360, `distância porta a porta inesperada: ${nm}`);
const stripped = ctx.stripRouteEndpoints(full, "UHWW", "UHHH", orig, dest);
assert.strictEqual(stripped.length, 5, "aeroportos não devem virar waypoints duplicados");
assert.deepStrictEqual(stripped.map((p) => p.ident), mid.map((p) => p.ident));

// Rota que já repete origem/destino não pode duplicá-los.
const already = ctx.routePointsWithAirportEndpoints([full[0], ...mid, full[6]]);
assert.strictEqual(already.length, 7, "endpoints duplicados");

let checks = 6;
function ok(cond, msg) { assert.ok(cond, msg); checks += 1; }
ok(app.includes("points = tokens.length ? routePointsWithAirportEndpoints(tokens) : [];"),
  "planRoute não inclui os aeroportos confirmados");
ok(app.includes("waypoints: stripRouteEndpoints(pts,"),
  "o plano não remove os endpoints dos waypoints intermediários");
ok(app.includes("stripRouteEndpoints(parsed.points,") && app.includes("parsedMidPoints"),
  "a autoroute não remove os endpoints ao ler o campo Rota");
ok(app.includes("routeDiag: routeDiagnostics(result)") && app.includes("Rota incompleta:"),
  "fixos não resolvidos precisam aparecer como aviso persistente");

console.log(`${checks} checks OK — distância inclui origem e destino.`);
