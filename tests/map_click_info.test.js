// Interação do mapa principal: o clique abre uma lista de candidatos
// (coordenada, corredor, navdata e OurAirports), nunca insere waypoint sozinho.
// Roda sem Playwright: `node tests/map_click_info.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const nearby = path.join(root, "simnav", "static", "data", "airports-nearby.json");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "build/cache bust deveria ser painel30");
ok(html.includes("app.js?v=20261125painel30") && html.includes("&amp;cand8"),
  "cache-bust do card de candidatos ausente");
ok(app.includes("function showMapInfoPopup(map, latlng)") &&
  app.includes("function collectMapCandidates(map, lat, lon)"),
  "helper de informação/candidatos no clique ausente");
ok(app.includes('/api/navdata/geo?bbox=${bbox}&zoom=${zoom}&layers=airports,navaids,fixes'),
  "a info do clique precisa vir do navdata local");
ok(app.includes("_haversineNm(lat, lon, la, lo)") && app.includes("items.sort((a, b) => a.d - b.d)"),
  "as opções próximas precisam ser ordenadas pela distância ao clique");
ok(app.includes('label: "Coordenadas"') && app.includes("exact: true, type: \"USER\""),
  "a coordenada precisa ser sempre a primeira opção");
ok(app.includes("Vetores DECEA · carta REA/REH") && app.includes('source: "AIRAC local"') &&
  app.includes('source: "OurAirports"'),
  "cada opção precisa dizer de onde vem o nome/coordenada");
ok(app.includes("function nearestNavdataAt(map, lat, lon, radiusNm = 7, zoomOverride = null)") &&
  app.includes("Math.max(13, Number(map.getZoom()) || 0)"),
  "fixos AIRAC só aparecem em zoom alto; o seletor precisa pedir isso explicitamente");
ok(app.includes('/heliport|closed/i.test(\n        String(f.type || "") + " " + String(f.name || "")))') &&
  app.includes('/heliport|closed/i.test(type + " " + String(row[1] || "")))'),
  "heliportos e aeródromos fechados não podem poluir a lista de candidatos");
ok(app.includes('fetch("data/airports-nearby.json?v=cand5")') && fs.existsSync(nearby) &&
  JSON.parse(fs.readFileSync(nearby, "utf8")).airports.some((r) => r[0] === "SJXA"),
  "o índice local do OurAirports precisa existir e usar o código SJXA, não o ID interno");
ok(app.includes("function mapCandidateRowHtml(c, index)") &&
  app.includes('data-map-candidate="${Number(index)}"') &&
  css.includes(".map-candidate-row.is-selected"),
  "o card precisa desenhar opções clicáveis e destacar a escolhida");
ok(app.includes("function openMapPointChooser(latlng, opts)") &&
  app.includes("function insertMapCandidate(candidate, index)") &&
  app.includes("if (!picked) return false;"),
  "a escolha precisa passar pelo seletor antes de virar waypoint");
ok(html.includes('id="candidate-dialog"') &&
  app.includes('root: document.getElementById("candidate-dialog") || null') &&
  app.includes('const dlg = opts.root || document.getElementById("app-dialog")'),
  "o seletor precisa usar janela própria para não apagar a janela do corredor");
ok(app.includes("const header = dlg.querySelector(\"h2\")") &&
  app.includes("const text = dlg.querySelector(\"#app-dialog-text, .confirm-dialog__text\")"),
  "as janelas reutilizáveis precisam localizar título/corpo dentro do próprio root");
ok(app.includes("Clique numa opção para inserir na rota. Nenhuma é inserida automaticamente.") &&
  app.includes("bindMapCandidatePickers(popup.getElement()"),
  "o clique no mapa não pode inserir diretamente na rota");
ok(html.includes('id="up-hint"') && app.includes('hint: "Consultando navdata local…"') &&
  app.includes("Navdata próxima:"),
  "o diálogo de salvar ponto precisa explicar o que é ident/nome e mostrar a navdata próxima");
ok(!app.includes("request=GetFeatureInfo"),
  "a info do clique não deve consultar o WMS (CORS bloqueia no browser)");
ok(!app.includes("AIC-N%2081_24.pdf") && !app.includes("nexatlas"),
  "o card não pode usar PDF nem provedor externo como fonte");
ok(app.includes('state.map.on("click", (ev) =>') &&
  app.includes("showMapInfoPopup(state.map, ev.latlng)"),
  "clique esquerdo do mapa principal continua abrindo as opções");
ok(app.includes('target.closest(".leaflet-interactive, .corridor-map-marker")'),
  "clique em marcadores/interações existentes não pode ser sequestrado");
ok(app.includes('state.map.on("contextmenu", (ev) =>') &&
  app.includes('{ kind: "main-map", latlng: [lat, lon], hint:') &&
  app.includes('openUserPointDialog(null, target.latlng || null, target.hint,'),
  "clique direito no mapa abre o menu com as coordenadas reais e preserva 'Salvar como ponto'");
ok(app.includes('["add-route-here", "Adicionar ponto à rota"]') &&
  app.includes("await chooseAndInsertPoint(target.latlng || null,") &&
  app.includes("waypointIndexForLeg(planStore.value, legIndex)"),
  "o menu do mapa principal precisa abrir o seletor antes de inserir");
ok(app.includes("function capturePlanPointOnMap(mapHint)") &&
  app.includes("const map = activePlanPickMap(mapHint);") &&
  app.includes("await openMapPointChooser([lat, lon], {") &&
  app.includes("lat: picked.lat, lon: picked.lon, label: picked.label") &&
  app.includes("Clique no mapa no ponto da rota (coordenada exata). Esc cancela."),
  "apontar no mapa abre o seletor e devolve a escolha para a janela do corredor");
ok(app.includes("corridorCapture = guard") &&
  app.includes("if (corridorCapture === guard) corridorCapture = null;"),
  "durante a captura o clique comum/navdata não pode sequestrar o ponto escolhido");
ok(app.includes("rulesNow !== \"VFR\"") &&
  app.includes("if (editorSnapEnabled && !forceFree && rulesNow !== \"VFR\")"),
  "em VFR o clique na carta não pode ser trocado por fixo IFR distante (COVED/BH053)");
ok(app.includes("L.DomEvent.preventDefault(ev.originalEvent)") &&
  app.includes("ev.originalEvent.__planEditorHandled"),
  "menu de contexto precisa evitar o menu do browser e respeitar o editor");

ok(app.includes("function coordRouteToken(lat, lon)") &&
  app.includes("const total = Math.round(Math.abs(Number(value)) * 3600);") &&
  app.includes('String(deg).padStart(isLat ? 2 : 3, "0")') &&
  app.includes('String(sec).padStart(2, "0") + hemi'),
  "a rota precisa usar coordenada DDMMSSNDDDMMSSE do SimBrief, sem ponto decimal");
ok(app.includes("ident: coordRouteToken(lat, lon),") &&
  app.includes("name: nextCoordinateAlias(planStore.value),"),
  "o ponto livre tem a coordenada como ident e WP### apenas como apelido local");
ok(app.includes("routeToken: picked.exact ? coordRouteToken(picked.lat, picked.lon)") &&
  app.includes("if (extra && extra.routeToken) return extra.routeToken;"),
  "o Autoroute VFR também precisa gerar a coordenada, não PMAP###/WP###");
ok(app.includes('setGlobalStatus("Ponto já está na rota.");\n      return false;\n    }\n    insertPointAt([c.lat, c.lon], index, true);'),
  "escolher a mesma coordenada duas vezes não pode duplicar o ponto");

ok(app.includes("const MAP_LONG_PRESS_MS = 500") &&
  app.includes("function bindMapLongPressChooser(map)") &&
  app.includes("longPressChooser: true") &&
  app.includes("map._simnavLongPressAt = Date.now()") &&
  app.includes('if (Date.now() - (state.map._simnavLongPressAt || 0) < 900) return;'),
  "clique esquerdo segurado (ou toque) abre o seletor sem disparar o card do clique");
ok(app.includes('["save-point", "Salvar como ponto de usuário"]') &&
  html.includes('id="up-desc"') &&
  app.includes('description: String(raw.description || "").trim().slice(0, 240)') &&
  app.includes('"Salvar ponto de usuário"'),
  "o menu salva ponto de usuário com ident, nome, lat/lon e observação");
ok(app.includes("if (options.allowSaveUserPoint) {") &&
  app.includes('{ id: "save-point", label: "Salvar ponto de usuário" }') &&
  app.includes("return { __saveUserPoint: true, lat, lon, candidate: chosen };") &&
  app.includes("openMapPointChooser(pos, { allowSaveUserPoint: true })") &&
  app.includes("if (picked.__saveUserPoint) {"),
  "no Android a pressão longa também salva ponto de usuário pela coordenada do clique");
ok(app.includes("root: document.getElementById(\"candidate-dialog\") || null,") &&
  app.includes("draggable: true,") &&
  app.includes("Arraste esta janela pelo título; o mapa continua livre para consulta."),
  "o seletor aberto pela pressão longa é flutuante e arrastável pelo título");
ok(app.includes("const appDialogDragState = new Map()") &&
  app.includes("function appDialogDragKey(dlg)") &&
  app.includes("cleanupAppDialogDrag(dlg)") &&
  css.includes(".confirm-dialog--floating {") &&
  css.includes("pointer-events: none") &&
  css.includes("#candidate-dialog.confirm-dialog--floating .confirm-dialog__card"),
  "cada janela lembra sua posição e a janela flutuante não bloqueia o mapa");
ok(app.includes("const chooserOpen = document.getElementById(\"candidate-dialog\");") &&
  app.includes("if (chooserOpen && !chooserOpen.classList.contains(\"hidden\")) return;"),
  "com o seletor aberto o arraste do mapa não reapaga a escolha");

console.log(`map_click_info.test.js: ${checks} checks OK`);
