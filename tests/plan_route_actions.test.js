// Ações do Plano de Voo: inverter a rota preservando só os aeroportos e o
// clique direito sobre um aeroporto no mapa para definir origem/destino/
// alternativa (substitui os anticos pinos de escolha no mapa).
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(cond, msg) { assert.ok(cond, msg); checks += 1; }

// Inversão da rota no cabeçalho do plano.
ok(app.includes("const PLAN_ICON_REVERSE"), "ícone de inversão ausente");
ok(app.includes('data-head="reverse"') && app.includes("Inverter rota"),
  "botão de inverter rota ausente no cabeçalho");
ok(app.includes('title="Inverter rota: destino vira origem e origem vira destino; fixos e aerovias são removidos"'),
  "o botão precisa avisar que os pontos intermediários serão removidos");
ok(app.includes('action === "reverse"') && app.includes("reverseActivePlanRoute().catch"),
  "ação do botão não foi ligada");
ok(app.includes("function reverseActivePlanRoute()") &&
  app.includes("function planEndpointAirport(plan, role)"),
  "lógica de inversão ausente");
ok(app.includes("airportFieldState.orig = newOrig") &&
  app.includes("airportFieldState.dest = newDest"),
  "a inversão precisa trocar origem e destino");
ok(app.includes('const emptyRoute = `${newOrig.ident} ${newDest.ident}`') &&
  app.includes('set("route-input", emptyRoute)') && app.includes("clearAlternateRoute()") &&
  app.includes("corridorSelection = null"),
  "a inversão precisa deixar só os dois aeroportos e descartar a rota destino→alternativa da ida");
ok(app.includes("await submitManualPlanFromForm()") &&
  app.includes("Fixos e aerovias removidos; planeje o voo de volta."),
  "a inversão precisa recalcular o OFP e avisar o piloto");
ok(app.includes("const newOrig = planEndpointAirport(plan, \"arr\")") &&
  app.includes("const newDest = planEndpointAirport(plan, \"dep\")"),
  "a nova origem deve ser o destino anterior e vice-versa");

// Menu de contexto do aeroporto no mapa do plano.
ok(app.includes("function bindPlanAirportContextMenu(marker, feature)") &&
  app.includes("bindPlanAirportContextMenu(m, f)"),
  "marcadores de aeroporto do plano não receberam o menu de contexto");
ok(app.includes('kind: "airport", ident') && app.includes('editorContextTarget.kind === "airport"'),
  "o menu precisa reconhecer o alvo aeroporto");
ok(app.includes('["airport-insert", "Inserir na rota"]') &&
  app.includes('["airport-orig", `Definir ${ap.ident} como origem`]') &&
  app.includes('["airport-dest", `Definir ${ap.ident} como destino`]') &&
  app.includes('["airport-alt", `Definir ${ap.ident} como alternativa`]'),
  "o menu do aeroporto precisa oferecer inserir na rota, origem, destino e alternativa");
ok(app.includes('action === "airport-insert"') &&
  app.includes('insertWaypointFromSearch(target.ident, target.lat, target.lon, "airport", target.name)'),
  "Inserir na rota não foi ligado no menu do aeroporto");
ok(app.includes('action === "airport-orig" || action === "airport-dest" || action === "airport-alt"') &&
  app.includes("await setPlanAirportFromMapTarget(key, target)"),
  "as ações de origem/destino/alternativa não foram ligadas");
ok(app.includes("function setPlanAirportFromMapTarget(key, target)") &&
  app.includes("applyAirportSelection(key, ap)") &&
  app.includes("origem, destino e alternativa não podem se repetir"),
  "a escolha precisa validar repetição e preencher o campo");
ok(app.includes("__planEditorHandled = true") &&
  app.includes("ev.originalEvent.stopPropagation()"),
  "o clique direito no marcador não pode abrir também o menu do mapa");

// O antigo modo “pinos” de escolha no mapa foi removido.
ok(!html.includes("data-ap-pick") && !html.includes("Escolher origem no mapa"),
  "os pinos de escolha no mapa deveriam ter sido removidos");
ok(!app.includes("setupAirportMapPick") && !app.includes("Modo escolha no mapa ativado"),
  "o modo antigo de escolha no mapa ainda está ativo");
ok(html.includes("planrev1"), "cache-bust das ações do plano ausente");
ok(html.includes("Clique com o botão direito em um aeroporto no mapa"),
  "a tela precisa explicar o novo gesto, já que os pinos foram removidos");
ok(app.includes('if (editorContextTarget.kind !== "airport")') &&
  app.includes('items.push(["save-point", "Salvar como ponto de usuário"])'),
  "o menu de aeroporto não deve oferecer salvar ponto de usuário");
ok(app.includes("function activePlanPickMap(hint)") &&
  app.includes("if (visibleLeafletMap(routeMap)) return routeMap;") &&
  app.includes("capturePlanPointOnMap(routeMap)"),
  "o botão do corredor deve capturar o clique no mapa visível do Plano");

// Helper de extremidades executado isoladamente: a origem do plano de volta é
// o destino do plano de ida, com códigos canônicos e coordenadas preservadas.
const start = app.indexOf("function planEndpointAirport(plan, role)");
assert.ok(start >= 0, "helper de extremidade não encontrado");
const end = app.indexOf("\n}", start);
assert.ok(end > start, "helper de extremidade não foi fechado");
const ctx = {
  airportFieldState: { orig: null, dest: null },
  normIcaoCode: (v) => String(v == null ? "" : v).trim().toUpperCase().replace(/[^A-Z0-9]/g, ""),
  isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
};
vm.createContext(ctx);
vm.runInContext(app.slice(start, end + 2), ctx);
const destino = ctx.planEndpointAirport({
  dep: "SBGO", arr: "SBSP", dep_icao: "SBGO", arr_icao: "SBSP",
  dep_sim: "SBGO", arr_sim: "SBSP",
  origin_lat: -16.63, origin_lon: -49.22,
  destination_lat: -23.43, destination_lon: -46.47,
  dep_country: "BR", arr_country: "BR",
}, "arr");
ok(destino.ident === "SBSP" && destino.icao === "SBSP" &&
  destino.lat === -23.43 && destino.lon === -46.47,
  "a origem da volta deve ser o destino da ida com coordenadas corretas");
const origem = ctx.planEndpointAirport({
  dep: "SBGO", arr: "SBSP", origin_lat: -16.63, origin_lon: -49.22,
  destination_lat: -23.43, destination_lon: -46.47,
}, "dep");
ok(origem.ident === "SBGO" && origem.lat === -16.63 && origem.lon === -49.22,
  "o destino da volta deve ser a origem da ida");

console.log(`plan_route_actions: ok (${checks} verificações)`);
