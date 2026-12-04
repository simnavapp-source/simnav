// Sugestão de nível: rumo (par/ímpar), piso de relevo e referência publicada.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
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

const ctx = {
  Math, Number, String, Array, isFinite,
  isFiniteCoord: (a, b) => Number.isFinite(Number(a)) && Number.isFinite(Number(b)),
  _bearingDeg: (la1, lo1, la2, lo2) => {
    const r = Math.PI / 180, dLon = (lo2 - lo1) * r;
    const y = Math.sin(dLon) * Math.cos(la2 * r);
    const x = Math.cos(la1 * r) * Math.sin(la2 * r) - Math.sin(la1 * r) * Math.cos(la2 * r) * Math.cos(dLon);
    return (Math.atan2(y, x) / r + 360) % 360;
  },
  normAircraftCode: (v) => String(v || "").toUpperCase().replace(/[^A-Z0-9]/g, ""),
  activeProfileForPlan: () => ({ icao: "RV10", cruzeiro: { altitudeFt: 15000 } }),
  VANS_PUBLIC_SPECS: { RV10: { cruiseAltFt: 8000 } },
  state: { terrain: { result: { available: true, suggested_fl: 40 } } },
};
vm.createContext(ctx);
vm.runInContext(["routeTrueBearing", "referenceCruiseFt", "profileCeilingFt",
  "levelAtOrAboveFt", "levelAtOrBelowFt", "suggestedCruiseLevel"].map(extract).join("\n"), ctx);

const plan = {
  origem: "manual", rules: "IFR",
  origin_lat: 43.3979, origin_lon: 132.1488,
  destination_lat: 48.5283, destination_lon: 135.1886,
};
const brg = ctx.routeTrueBearing(plan);
assert.ok(brg > 0 && brg < 180, `rumo inesperado: ${brg}`);
assert.strictEqual(ctx.referenceCruiseFt(plan), 15000);
const east = ctx.suggestedCruiseLevel(plan);
assert.strictEqual(east.odd, true);
assert.strictEqual(east.fl, 150);
assert.strictEqual(east.altitudeFt, 15000);

const west = ctx.suggestedCruiseLevel(Object.assign({}, plan, {
  origin_lat: plan.destination_lat, origin_lon: plan.destination_lon,
  destination_lat: plan.origin_lat, destination_lon: plan.origin_lon,
}));
assert.strictEqual(west.odd, false);
assert.strictEqual(west.fl, 160);

// Relevo mais alto que a referência empurra o nível para cima, mantendo a paridade.
ctx.state.terrain.result.suggested_fl = 155;
const high = ctx.suggestedCruiseLevel(plan);
assert.strictEqual(high.fl, 170);

// Sem nível salvo, usa a referência pública do folheto (RV-10: 8.000 ft).
ctx.activeProfileForPlan = () => ({ icao: "RV10", cruzeiro: { altitudeFt: 15 } });
assert.strictEqual(ctx.referenceCruiseFt(plan), 8000);

// O nível já aplicado não pode realimentar a sugestão (1.500 → 2.500 → 3.500).
ctx.state.terrain.result.suggested_fl = 40;
ctx.activeProfileForPlan = () => ({ icao: "RV10", cruzeiro: { altitudeFt: 15000 } });
const stable = ctx.suggestedCruiseLevel(Object.assign({}, plan, {
  cruise_alt: east.altitudeFt, cruise_fl: east.fl,
}));
assert.strictEqual(stable.fl, 150);
assert.strictEqual(stable.altitudeFt, 15000);

// O teto do perfil limita a sugestão, inclusive em VFR (par/ímpar +500).
ctx.activeProfileForPlan = () => ({ icao: "RV10", tetoServicoFt: 13000, cruzeiro: { altitudeFt: 15000 } });
const capped = ctx.suggestedCruiseLevel(plan);
assert.strictEqual(capped.fl, 130);
assert.strictEqual(capped.capped, true);

// Pico 7.500 ft + cruzeiro 8.000 ft em rumo ímpar: 9.500 ft, não 7.000/7.500.
ctx.activeProfileForPlan = () => ({ icao: "RV10", cruzeiro: { altitudeFt: 8000 } });
ctx.state.terrain.result.suggested_fl = 75;
const vfrEast = ctx.suggestedCruiseLevel(Object.assign({}, plan, { rules: "VFR" }));
assert.strictEqual(vfrEast.altitudeFt, 9500);
assert.strictEqual(vfrEast.fl, 90);
const vfrAgain = ctx.suggestedCruiseLevel(Object.assign({}, plan, {
  rules: "VFR", cruise_alt: 9500,
}));
assert.strictEqual(vfrAgain.altitudeFt, 9500);

let checks = 8;
function ok(cond, msg) { assert.ok(cond, msg); checks += 1; }
ok(app.includes("function suggestedCruiseLevel(") &&
  app.includes("function levelAtOrAboveFt(") && app.includes("(thousand % 2 === 1) !== odd"),
  "paridade precisa ser por milhar (FL150 é ímpar)");
ok(app.includes("renderLevelSuggestion(plan)") && app.includes("data-level-apply="),
  "a sugestão precisa aparecer no hint sem sobrescrever o campo");
ok(app.includes("level-suggestion__apply") && app.includes("Aplicar sugestão") &&
  app.includes("level-suggestion__meta") && app.includes("level-suggestion__note"),
  "a dica precisa ser um cartão compacto com botão de aplicar em destaque");
ok(!app.includes("const base = String(hint.textContent") &&
  app.includes("hint.innerHTML = `<div class=\"level-suggestion\">`"),
  "a dica não pode se acumular a cada renderização");
ok(app.includes("ap-chart-btn") && app.includes("data-chart-open=") &&
  app.includes("openChartSheet(code)") && css.includes(".ap-chart-btn"),
  "origem, destino e alternativa precisam de atalho direto para as cartas");
ok(app.includes("function openChartSheet(") && app.includes('openSheet("cartas"') &&
  app.includes("chart-section--sheet") && app.includes("CategoryPills(groups") &&
  app.includes("ChartList(charts") && css.includes(".chart-section--sheet"),
  "o atalho precisa abrir a folha de cartas, não a tela completa de pesquisa");
ok(app.includes('data-fc-action="open-charts"') && app.includes("ap-chart-btn--card") &&
  app.includes('action === "open-charts"') && css.includes(".ap-chart-btn--card"),
  "os cartões AEROPORTOS precisam de botão Cartas ao lado do nome");
ok(app.includes('<button class="ap-accordion__chev" type="button" data-fc-action="airport-toggle"') &&
  css.includes(".ap-accordion__chev:hover") && css.includes("z-index: 1500"),
  "a seta precisa expandir/recolher o cartão e a folha precisa cobrir os controles do mapa");
ok(app.includes("Regra semicircular ICAO") && app.includes("variação magnética"),
  "a regra e a ressalva do rumo verdadeiro precisam ser explícitas");
ok(app.includes("+500)") && app.includes("sug.isVfr"),
  "VFR precisa sugerir par/ímpar com +500 ft");
ok(app.includes("function autoFillCruiseLevelFromAirports(") &&
  app.includes("autoFillCruiseLevelFromAirports();") &&
  app.includes("{ terrain: false }"),
  "com o nível em branco, gerar o plano precisa preencher a sugestão antes do cálculo");
ok(app.includes("function refineAutoLevelFromTerrain(") &&
  app.includes("refineAutoLevelFromTerrain(plan)") &&
  app.includes('input.dataset.auto !== "1"'),
  "a análise de relevo só pode refinar o nível que foi preenchido automaticamente");
ok(app.includes("levelAtOrBelowFt(") && app.includes("profileCeilingFt(plan)"),
  "a sugestão precisa respeitar o teto do perfil");
ok(app.includes("geoRenderSignature") && app.includes("state.follow && state.aircraftDisplay ? 1200 : 250"),
  "geo durante o seguimento não pode limpar camadas a cada 250 ms");

console.log(`${checks} checks OK — nível por rumo, relevo e referência.`);
