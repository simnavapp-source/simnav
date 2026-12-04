// Botões de NOTAMs, preview de layout e portal AIS na tela Pesquisar.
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
ok(html.includes("searchres1"), "cache-bust da nova fase Pesquisar ausente");
ok(app.includes('addAction("ap-notam-btn"') && app.includes('addAction("ap-diagram-btn"') &&
  app.includes('addAction("ap-portal-btn"') && app.includes('addAction("ap-show-map"'),
  "os três botões precisam ficar ao lado de 'Mostrar no mapa'");
ok(app.includes('actions.className = "ap-title-actions"') &&
  app.includes("title.appendChild(actions)"),
  "as ações precisam ser agrupadas no cabeçalho do aeroporto");
ok(app.includes("function airportResourcesFor") &&
  app.includes("/resources?include=${encodeURIComponent(include)}"),
  "a interface precisa consultar o endpoint por recurso");
ok(app.includes("function openAirportNotams") && app.includes("Última NOTAM") &&
  app.includes("n.latest") && app.includes("n.source_url"),
  "o painel de NOTAMs precisa destacar a última NOTAM e sua fonte");
ok(app.includes("function airportDiagramSvg") && app.includes("ar-d-label") &&
  app.includes("runwayLabels") && app.includes("_angleDiff"),
  "o preview precisa desenhar pistas e designações das cabeceiras");
ok(app.includes("não é carta AIP/ADC oficial"), "o aviso de preview não oficial é obrigatório");
ok(app.includes("function openAirportPortal") && app.includes("País da consulta") &&
  app.includes("p.country"), "o portal precisa informar o país da consulta");
ok(resources.includes('"BR": {"name": "AISWEB · DECEA"') &&
  resources.includes('"GB": {"name": "NATS UK AIS"'),
  "o backend precisa mapear Brasil e Reino Unido aos portais oficiais");
ok(routes.includes('@router.get("/api/airports/{ident}/resources")'),
  "o endpoint de recursos do aeroporto ausente");
ok(css.includes(".ap-resource-panel.hidden") && css.includes(".arp-diagram .ar-d-runway") &&
  css.includes(".ap-title-actions"),
  "o CSS do painel, do preview e dos botões ausente");

console.log(`${checks} checks OK`);
