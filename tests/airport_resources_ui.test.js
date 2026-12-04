// Botões de NOTAMs e portal AIS na tela Pesquisar.
// Roda sem navegador: `node tests/airport_resources_ui.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const read = (name) => fs.readFileSync(path.join(root, name), "utf8");
const app = read("simnav/static/app.js");
const html = read("simnav/static/index.html");
const css = read("simnav/static/style.css");
const routes = read("simnav/api/routes.py");
const resources = read("simnav/airport_resources.py");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('id="ap-resource-panel"') && html.includes("ap-resource-panel hidden"),
  "o painel retrátil dos recursos precisa existir e começar oculto");
ok(html.includes("searchres3") && !html.includes("searchres2"),
  "cache-bust da data das demais NOTAMs ausente");
ok(app.includes('addAction("ap-notam-btn"') && app.includes('addAction("ap-portal-btn"') &&
  app.includes('addAction("ap-show-map"'),
  "os botões precisam ficar ao lado de 'Mostrar no mapa'");
ok(app.includes('actions.className = "ap-title-actions"') &&
  app.includes("title.appendChild(actions)"),
  "as ações precisam ser agrupadas no cabeçalho do aeroporto");
ok(app.includes("function airportResourcesFor") &&
  app.includes("/resources?include=${encodeURIComponent(include)}"),
  "a interface precisa consultar o endpoint por recurso");
ok(app.includes("function openAirportNotams") && app.includes("Última NOTAM") &&
  app.includes("n.latest") && app.includes("n.source_url"),
  "o painel de NOTAMs precisa destacar a última NOTAM e sua fonte");
ok(app.includes("function notamDateHtml") &&
  app.includes('Publicada em ${escHtml(issued)}') &&
  app.includes('Vigência ${escHtml(validity)}') &&
  app.includes("notamDateHtml(latest)") && app.includes("notamDateHtml(it)") &&
  app.includes('class="ap-notam-row__head"'),
  "a data precisa vir antes do número na última NOTAM e nas demais");
ok(app.includes("function openAirportPortal") && app.includes("País da consulta") &&
  app.includes("p.country"), "o portal precisa informar o país da consulta");
ok(!app.includes("ap-diagram-btn") && !app.includes("function airportDiagramSvg") &&
  !app.includes("openAirportDiagram") && !css.includes("arp-diagram") &&
  !resources.includes("fetch_diagram") && !html.includes("searchres1") && !html.includes("searchres2"),
  "o diagrama da Pesquisar precisa ter sido eliminado por completo");
ok(resources.includes('"BR": {"name": "AISWEB · DECEA"') &&
  resources.includes('"GB": {"name": "NATS UK AIS"'),
  "o backend precisa mapear Brasil e Reino Unido aos portais oficiais");
ok(routes.includes('@router.get("/api/airports/{ident}/resources")'),
  "o endpoint de recursos do aeroporto ausente");
ok(css.includes(".ap-resource-panel.hidden") && css.includes(".ap-notam-date") &&
  css.includes(".ap-notam-row__head") && css.includes(".ap-title-actions"),
  "o CSS do painel, da data e dos botões ausente");

console.log(`${checks} checks OK`);
