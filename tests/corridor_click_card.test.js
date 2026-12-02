// Clique no mapa da REA/REH: o fixo clicado vem da terminal correta e o card
// mostra só ele. Roda sem Playwright: `node tests/corridor_click_card.test.js`.
const fs = require("fs");
const vm = require("vm");

const app = fs.readFileSync("simnav/static/app.js", "utf8");
const css = fs.readFileSync("simnav/static/style.css", "utf8");
const html = fs.readFileSync("simnav/static/index.html", "utf8");

let checks = 0;
function ok(name, cond, got, exp) {
  console.log((cond ? "PASSOU" : "FALHOU") + " - " + name);
  checks++;
  if (!cond) {
    console.log("  got:", got);
    console.log("  exp:", exp);
    process.exitCode = 1;
  }
}

function extract(name) {
  const m = app.match(new RegExp("function " + name + "\\s*\\("));
  if (!m) throw new Error("função não encontrada: " + name);
  let i = app.indexOf(m[0]);
  let j = app.indexOf("{", i), d = 0;
  for (; j < app.length; j++) {
    if (app[j] === "{") d++;
    else if (app[j] === "}") { d--; if (d === 0) { j++; break; } }
  }
  return app.slice(i, j);
}

// ---- runtime: detecção da terminal pelo local do clique ----
const catalogs = [
  { chart: { key: "ANAPOLIS", bbox: [-49.82, -17.2, -47.9, -15.5] } },
  { chart: { key: "SAO_PAULO", bbox: [-47.9, -24.6, -44.3, -22.2] } },
  { chart: { key: "SAO_PAULO_REH", bbox: [-47.1, -24.0, -46.3, -23.3] } },
];
let allowed = () => true;
const sandbox = {
  CORRIDOR_VECTOR_CATALOGS: catalogs,
  isFiniteCoord: (a, b) => Number.isFinite(Number(a)) && Number.isFinite(Number(b)),
  corridorCatalogAllowsProfile: (chart) => allowed(chart),
  corridorBBoxContains: (bbox, lat, lon) =>
    Number(lon) >= bbox[0] && Number(lon) <= bbox[2] &&
    Number(lat) >= bbox[1] && Number(lat) <= bbox[3],
  corridorBBoxArea: (bbox) => Math.max(0, bbox[2] - bbox[0]) * Math.max(0, bbox[3] - bbox[1]),
  CORRIDOR_POINTS: {},
  corridorSource: "vector",
  corridorPointHasPosition: (p) => !!(p && p.lat != null && p.lon != null),
  Math, Number, Object, String,
};
vm.createContext(sandbox);
vm.runInContext(extract("corridorCatalogIndexForPoint"), sandbox);
vm.runInContext(extract("corridorFeatureAt"), sandbox);

ok("Anápolis detectada pelo bbox", sandbox.corridorCatalogIndexForPoint(-16.6, -48.9) === 0,
  sandbox.corridorCatalogIndexForPoint(-16.6, -48.9), 0);
allowed = (chart) => chart.key !== "SAO_PAULO_REH";
ok("São Paulo detectada pelo bbox", sandbox.corridorCatalogIndexForPoint(-23.4, -46.6) === 1,
  sandbox.corridorCatalogIndexForPoint(-23.4, -46.6), 1);
ok("fora de qualquer bbox", sandbox.corridorCatalogIndexForPoint(0, 0) === null,
  sandbox.corridorCatalogIndexForPoint(0, 0), null);

allowed = (chart) => chart.key !== "SAO_PAULO_REH";
catalogs[2].points = { VETOR_REH: { ident: "VETOR_REH", label: "REH fix", lat: -23.5, lon: -46.7 } };
catalogs[1].points = { VETOR_SP: { ident: "VETOR_SP", label: "Travessa da Redenção", lat: -23.4, lon: -46.6 } };
catalogs[0].points = { VETOR_AN: { ident: "VETOR_AN", label: "Portão Corumbá", lat: -16.6, lon: -48.9 } };
ok("perfil asa fixa ignora a folha REH", sandbox.corridorCatalogIndexForPoint(-23.5, -46.7) === 1,
  sandbox.corridorCatalogIndexForPoint(-23.5, -46.7), 1);

const hitSP = sandbox.corridorFeatureAt(-23.4, -46.6);
ok("clique em SP devolve o ponto de SP", !!hitSP && hitSP.key === "VETOR_SP" && hitSP.point.label === "Travessa da Redenção",
  hitSP && { key: hitSP.key, label: hitSP.point.label }, { key: "VETOR_SP", label: "Travessa da Redenção" });
const hitAN = sandbox.corridorFeatureAt(-16.6, -48.9);
ok("clique em Anápolis devolve o ponto de Anápolis", !!hitAN && hitAN.key === "VETOR_AN",
  hitAN && hitAN.key, "VETOR_AN");

// Catálogo global continua sendo o de Anápolis: o clique não pode depender dele.
sandbox.CORRIDOR_POINTS = { VETOR_AN: catalogs[0].points.VETOR_AN };
const hitSP2 = sandbox.corridorFeatureAt(-23.4, -46.6);
ok("clique em SP não cai no catálogo ativo de Anápolis", !!hitSP2 && hitSP2.key === "VETOR_SP",
  hitSP2 && hitSP2.key, "VETOR_SP");

// ---- card do clique: só o ponto, sem lista completa e sem fonte do vetor ----
ok("showCorridorCard usa linha única", app.includes("function corridorPointCardHtml(key, p, draft)") &&
  app.includes("listHtml ? `<div class=\"corridor-card__list\">${listHtml}</div>` : \"\""),
  app.includes("corridorPointCardHtml"), true);
ok("showCorridorCard não renderiza a lista inteira", !/showCorridorCard[\s\S]{0,1400}corridorRowsHtml\(draft/.test(app),
  "showCorridorCard ainda chama corridorRowsHtml", false);
ok("linha única mostra só nome e coordenada", app.includes("<strong>${escHtml(p.label || key)}</strong>") &&
  app.includes("<span>${escHtml(fmtCoord(p.lat, p.lon))}</span>") &&
  !/function corridorPointCardHtml[\s\S]{0,900}corridorPointCoord/.test(app),
  "linha ainda traz tipo/fonte", false);
ok("botão carrega ident e coordenada do ponto clicado",
  app.includes('data-corridor-ident="${escHtml(p.ident || key)}"') &&
  app.includes('data-corridor-lat="${Number(p.lat)}"') &&
  app.includes('const p = CORRIDOR_POINTS[keyBtn] || {'),
  "botão depende só do catálogo ativo", true);
ok("showMapInfoPopup passa o hit para o card",
  app.includes("showCorridorCard(map, [lat, lon], corridorHit && corridorHit.key, corridorHit)"),
  "chamada sem o hit", true);
ok("menu de contexto usa o ponto do clique", app.includes("point: corridorHit.point") &&
  app.includes("const point = target.point || CORRIDOR_POINTS[target.key];") &&
  app.includes("{ key: target.key, point }"),
  "menu ainda depende só do catálogo ativo", true);
ok("rótulo do menu vem do ponto clicado",
  app.includes("const point = editorContextTarget.point || CORRIDOR_POINTS[editorContextTarget.key];"),
  "menu ainda lê só o catálogo ativo", true);

// ---- miniaturas: fundo de papel sem alterar as cartas ----
ok("miniaturas ARC/corredores com fundo de papel",
  app.includes('const paper = key === "chart_arc" || key === "chart_corredores"') &&
  app.includes('class="basemap-item__img${thumbClass}"') &&
  css.includes(".basemap-item__thumb img.basemap-item__img--paper { background: #f1efe9; }"),
  css.includes("basemap-item__img--paper"), true);
ok("cache-bust atualizado", html.includes("&amp;card1"), html.includes("card1"), true);

console.log(`${checks} verificações OK`);
