// Fluxo VFR do corredor REA/REH: pergunta, portões, card clicável e
// inserção dos pontos na rota. Roda sem Playwright:
// `node tests/corridor_vfr.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const sw = fs.readFileSync(path.join(root, "simnav", "static", "sw-wms.js"), "utf8");
const vectors = fs.readFileSync(path.join(root, "simnav", "static", "corridor_vectors.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "build/cache bust deveria ser painel30");
ok(sw.includes('const CACHE = "simnav-wms-painel30"'),
  "o cache do service worker também deve subir para painel30");
ok(app.includes('#app-dialog-text, .confirm-dialog__text') && html.includes('<div id="app-dialog-text"></div>'),
  "o corpo do diálogo precisa aceitar o card rico do corredor");
ok(app.includes("opts.html != null") && app.includes("typeof opts.collect === \"function\"") &&
  app.includes("typeof opts.onShown === \"function\""),
  "openAppDialog deve aceitar html, collect e onShown sem quebrar os diálogos antigos");

ok(app.includes("const LEGACY_CORRIDOR_POINTS = {") &&
  app.includes("let CORRIDOR_POINTS = FIRST_CORRIDOR_CATALOG ? FIRST_CORRIDOR_CATALOG.points"),
  "o catálogo manual continua disponível e o vetorial passa a ser a origem padrão");
ok(vectors.includes('"key":"ANAPOLIS"') && vectors.includes('"wfs":"ICA:CV_REA_XN_ANAPOLIS"') &&
  vectors.includes('"layer":"ICA:CCV_REA_XN-ANAPOLIS"') &&
  (vectors.match(/"n":/g) || []).length >= 35,
  "as 35 feições oficiais de XN-ANÁPOLIS precisam estar embutidas como dados locais");
ok(vectors.includes('"a":[-15.9241667,-48.8086111]') &&
  vectors.includes('"b":[-16.9666667,-49.2333333]') &&
  html.includes("corridor_vectors.js?v=20261125painel30") &&
  app.includes('window.CORRIDOR_VECTOR_CHARTS\n  ? window.CORRIDOR_VECTOR_CHARTS : []'),
  "as coordenadas dos fixos e portões vêm dos campos do vetor, não de chute");
ok(vectors.includes('{"n":"Portão Abadia","t":"Obrig","g":true,"a":[-16.7572222,-49.4411111]'),
  "Abadia também deve ser opção de entrada/saída, na coordenada publicada no WFS");
ok(app.includes("function buildCorridorVectorCatalog(chart)") &&
  app.includes("function corridorVectorPath(entryKey, exitKey)"),
  "o app precisa converter feições em pontos e calcular a sequência entre portões");
ok(app.includes("function corridorChartGateSet(chart)") &&
  app.includes("const gate = gateNames ? gateNames.has(corridorSlug(name)) : !!f.g;") &&
  app.includes('kind: gate ? "Portão" : "Posição visual"') &&
  app.includes("const gateNames = corridorChartGateSet(chart);"),
  "só o nome publicado como Portão vira Portão; referência visual fica como Posição visual");
ok(app.includes("function corridorEntryKeys()") &&
  app.includes("CORRIDOR_GATE_KEYS.length ? sortedCorridorGateKeys() : sortedCorridorPointKeys()"),
  "folha sem portão publicado continua operável pelas posições visuais, sem inventar portão");
ok(app.includes("gate: !!f.g,") &&
  app.includes("const gateLink = !!e.gate || /^Portão\\b/i.test(String(e.name || \"\"));") &&
  app.includes("if (gateLink || e.bearingAB != null)") &&
  app.includes("if (gateLink || e.bearingBA != null)"),
  "trechos sem rumo publicado no sentido inverso não podem ser percorridos na contramão");
ok(app.includes('id="corridor-source"') && app.includes('value="manual"') &&
  app.includes("setCorridorSource(sourceSel.value)"),
  "o diálogo deve permitir alternar entre vetores DECEA e os pontos manuais legados");
ok(app.includes('id="corridor-map-point"') &&
  app.includes("Apontar no mapa · adicionar waypoint") &&
  app.includes("await capturePlanPointOnMap(routeMap)") &&
  app.includes("{ id: \"apply\", label: \"Tracear corredor\" }"),
  "janela única: origem dos pontos, apontar no mapa e tracear ficam juntos");
ok(!app.includes('{ id: "direct", label: "Rota direta" }') &&
  !app.includes('{ id: "pick", label: "Escolher folha manualmente" }') &&
  app.includes("Não há detecção oficial para esta rota"),
  "sem vetor (ex.: SSDK → SBCF) não pode haver pergunta intermediária: aviso dentro da mesma janela");
ok(app.includes("dlg.classList.add(\"hidden\")") &&
  app.includes("dlg.classList.remove(\"hidden\")") &&
  app.includes("await openMapPointChooser([lat, lon], {") &&
  app.includes('kind: named ? (captured.kind || "Ponto escolhido no mapa") : "Coordenadas"'),
  "o clique no mapa esconde a janela só durante a captura, abre o seletor e devolve a escolha ao rascunho");
ok(app.includes("draggable: true") &&
  app.includes("title: \"Pontos do corredor\"") &&
  app.includes("confirm-dialog--floating") &&
  css.includes(".confirm-dialog--floating") &&
  css.includes("cursor: grab") &&
  app.includes("appDialogDragState"),
  "a janela do corredor é arrastável pelo título, lembra a posição e não bloqueia o mapa");
ok(app.includes("const extra = (selection.points || []).find((item) => (item.key || item) === key);") &&
  app.includes("CORRIDOR_POINTS[key] || extra") &&
  app.includes("(extra && extra.label) || k"),
  "o waypoint apontado no mapa entra na rota traceada, com coordenada e rótulo próprios");
ok(app.includes("mapPicked: true") &&
  app.includes("draft.points.splice(n - 1, 0, {") &&
  app.includes("(selection.points || []).filter((p) => p.mapPicked).forEach((p) => add(p.key || p));"),
  "o ponto apontado no mapa é o primeiro depois da origem, na rota e no plano");
ok(app.includes("corridorDetectedForRoute = suggestedIndex") &&
  app.includes("corridorVectorRouteAllowed = suggestedIndex != null") &&
  app.includes("entry: noDetection && !entryChanged ? \"\" : entrySel"),
  "sem folha detectada não se usa o grafo nem os portões da carta anterior; só os apontados");
ok(app.includes("sourceChanged = true") &&
  app.includes("corridorVectorRouteAllowed = sourceSel.value !== \"manual\""),
  "escolher folha explicitamente na janela habilita o grafo vetorial dessa folha");
ok(app.includes("suggestedIndex == null || index === suggestedIndex") &&
  app.includes("title=\"Folha vetorial usada para tracear"),
  "com folha detectada a lista continua restrita a ela; ao passar o mouse aparece o que é cada origem");
ok(vectors.includes('"key":"SAO_PAULO"') &&
  vectors.includes('"wfs":"ICA:CV_REA_XP1_SAO_PAULO"') &&
  vectors.includes('"layer":"ICA:CCV_REA_XP1_SAO_PAULO"') &&
  vectors.includes('"effective":"2025-08-07"') &&
  (vectors.match(/"n":/g) || []).length >= 230,
  "as feições oficiais de XP1-SÃO PAULO precisam estar embutidas como segundo catálogo");
ok(vectors.includes('{"n":"Portão Dutra","t":"Obrig","g":true') &&
  vectors.includes('"a":[-23.5291667,-46.5908333]'),
  "os portões de São Paulo devem usar as coordenadas publicadas no WFS");
ok(app.includes('value="vector:${index}"') && app.includes("CORRIDOR_VECTOR_INDEX") &&
  app.includes("Vetores DECEA · ${escHtml(catalog.chart.label)}"),
  "o seletor deve alternar entre Anápolis, São Paulo e os pontos manuais");
ok(app.includes("function findCorridorPoint(ident)") &&
  app.includes("CORRIDOR_VECTOR_CATALOGS.map((catalog) => catalog.points)"),
  "metadados de plano salvo devem resolver em qualquer carta do catálogo");
ok(vectors.includes('"key":"SAO_PAULO_REH"') &&
  vectors.includes('"wfs":"ICA:CV_REH_XP_SAO_PAULO"') &&
  vectors.includes('"layer":"ICA:CCV_REH_XP2_SAO_PAULO_1"') &&
  vectors.includes('"effective":"2025-10-02"') &&
  (vectors.match(/"n":/g) || []).length >= 425,
  "as feições oficiais de REH XP-SÃO PAULO precisam estar embutidas como terceiro catálogo");
ok(vectors.includes('{"n":"Portão Mailasqui","t":"Obrig","g":true') &&
  vectors.includes('"a":[-23.5669444,-47.0722222]'),
  "os portões de REH XP-SÃO PAULO devem usar as coordenadas publicadas no WFS");
ok(app.includes("function corridorCatalogIndexForAirports()") &&
  app.includes("function corridorCatalogAllowsProfile(chart)") &&
  app.includes("function corridorBBoxArea(bbox)") &&
  app.includes("function corridorPointScore(bbox, lat, lon)") &&
  app.includes("const visibleCatalogs = profileCatalogs") &&
  app.includes("Terminal detectada pelos aeroportos") &&
  html.includes("app.js?v=20261125painel30&amp;tiles17&amp;dir2&amp;wxgif3&amp;heli1&amp;wind1&amp;nodots1&amp;card1"),
  "aeroportos confirmados devem selecionar e filtrar a terminal DECEA correspondente");
ok(app.includes("corridorCatalogAllowsProfile(catalog.chart)") &&
  app.includes("activeAircraftTypeForBasemap() === \"asa-rotativa\""),
  "REA e REH devem seguir o tipo de aeronave do perfil ativo");
ok(app.includes("function sortedCorridorGateKeys()") &&
  app.includes("function corridorEntryKeys()") &&
  app.includes("corridorEntryKeys().map((key) => gateOption") &&
  app.includes('"pt-BR", { sensitivity: "base" }'),
  "os portões devem aparecer em ordem alfabética sem alterar a ordem oficial dos vetores");
ok(app.includes("Sequência automática do vetor") &&
  app.includes('const path = corridorVectorPath(entrySel, exitSel);') &&
  app.includes("if (corridorVectorRouteAllowed) {"),
  "a rota deve usar o caminho vetorial entre os portões de entrada e saída quando há folha oficial");
ok(app.includes("lat: -23.1255556, lon: -46.1566667, source: \"coordenada informada (230732S 0460924W)\""),
  "Través Norte Igaratá deve usar a coordenada informada (230732S 0460924W)");
ok(app.includes("lat: -23.143722222, lon: -46.154394444") &&
  app.includes("lat: -23.111188889, lon: -46.211900000") &&
  app.includes("lat: -23.097388889, lon: -46.091658333") &&
  app.includes("lat: -23.182361111, lon: -46.073091667"),
  "GR282/EDLUT/GR306/GR281 devem vir do earth_fix.dat local");
ok(app.includes('label: "Igaratá (Portão)"') && app.includes('label: "Penedo/Penteado"') &&
  app.includes('label: "Trevo/Delta"') && app.includes('label: "Pedágio Leroy"'),
  "os portões citados no fluxo precisam estar no seletor");
ok(app.includes('label: "SIXX · Bira Guimarães"') && app.includes('label: "SJUQ · Fazenda São Clemente"') &&
  app.includes('label: "SJ26 · Chácara Messias"') && app.includes('label: "SDQW · Guararema"'),
  "os pontos de referência do Nexatlas precisam aparecer no card");
ok((app.match(/lat: null, lon: null, source: "carta RE/g) || []).length >= 10,
  "pontos sem coordenada estruturada não podem ganhar posição inventada");
ok(app.includes('const CORRIDOR_STORAGE_KEY = "simnav.corridorPoints.v1"') &&
  app.includes("saveCorridorPosition(key, lat, lon)"),
  "a posição capturada na carta precisa sobreviver ao recarregamento");
ok(app.includes('if (!p || p.lat == null || p.lon == null || p.lat === "" || p.lon === "") return false;'),
  "null não pode virar 0,0: ponto sem coordenada precisa ser detectado como sem coordenada");

ok(!app.includes("Você informou VFR. Deseja seguir o corredor REA/REH") &&
  !app.includes('id: "yes", label: "Sim, seguir corredor"') &&
  app.includes("O corredor é opt-in e exclusivo do autoroute VFR"),
  "o plano VFR comum não deve ser interrompido pela pergunta 'seguir corredor?'");
ok(app.includes("Escolha os portões de entrada e saída") &&
  app.includes("Esta folha não publica portões: escolha as posições visuais") &&
  app.includes('id="corridor-entry"') && app.includes('id="corridor-exit"') &&
  app.includes('{ id: "apply", label: "Tracear corredor" }'),
  "o autoroute VFR deve pedir entrada/saída (portão quando publicado, posição visual quando não)");
ok(app.includes("function showCorridorCard(map, latlng, focusKey, hit)") &&
  app.includes("corridor-card__list") && app.includes("data-corridor-key"),
  "o card do clique precisa mostrar só o ponto clicado, com botão");
ok(app.includes("corridorPointHasPosition(p)") &&
  app.includes("Clique na carta REA/REH sobre “${p.label}” para fixar a posição"),
  "ponto sem coordenada deve pedir um clique na carta, não chutar posição");
ok(app.includes("map.on(\"click\", onClick)") && app.includes("ev.key !== \"Escape\"") &&
  app.includes("setBasemap(\"chart_corredores\", false)"),
  "a captura deve usar clique no mapa, Esc para cancelar e mostrar a REA/REH");
ok(app.includes("function captureCorridorPoint(key, mapHint)") &&
  app.includes("const map = activePlanPickMap(mapHint)") &&
  app.includes("for (const map of state.mapRegistry.values()) if (visibleLeafletMap(map)) return map;"),
  "a captura deve preferir o mapa visível do Plano ao mapa principal oculto");
ok(app.includes('? " · sem coordenada"') &&
  app.includes(': (p.gate ? "" : " · posição visual")'),
  "o seletor deve avisar quais pontos precisam de posição e quais são posição visual");
ok(app.includes("function ensureCorridorGatePositions(selection)") &&
  app.includes("if (!(await ensureCorridorGatePositions(selection)))"),
  "os portões escolhidos precisam ser posicionados antes de tracear a rota");
ok(app.includes("if (corridorCapture) return;") &&
  app.includes("basemapCoversLatLng(BASEMAPS.chart_corredores, lat, lon)"),
  "durante a captura o popup comum não pode sequestrar o clique e a carta só abre na cobertura");
ok(app.includes("function buildCorridorOverlay(map)") &&
  app.includes("return L.layerGroup();") &&
  !app.includes('html: `<span class="corridor-map-marker__dot"></span>`'),
  "a carta REA/REH não deve desenhar pontinhos nos pontos do corredor");
ok(app.includes("prev.corridorLayer") && app.includes("key === \"chart_corredores\""),
  "a camada vazia do corredor deve ser removida ao trocar de mapa base");

ok(app.includes('rulesEl.value = "VFR";') &&
  !app.includes('set("route-rules", "VFR");'),
  "o autoroute VFR deve ajustar as regras sem chamar um helper inexistente");
ok(app.includes("await maybeSelectCorridor();") &&
  app.includes("const plan = await buildManualPlanFromForm();"),
  "a pergunta do corredor deve ocorrer antes de montar o plano manual");
ok(app.includes("const selectedCorridor = (document.getElementById(\"route-rules\") || {}).value === \"VFR\"") &&
  app.includes("mergeCorridorIntoPoints(pts, selectedCorridor)"),
  "só VFR pode entrar no corredor; a rota é montada pelos pontos escolhidos");
ok(app.includes("type: \"CORRIDOR\"") && app.includes("name: entry.alias || entry.label") &&
  app.includes("plan.corridor = {") &&
  app.includes("plan.route = [plan.dep, ...corridorPts.map((p) => routeTokenForWaypoint(p)), plan.arr]"),
  "os waypoints do corredor precisam ser distintos de SID/STAR, manter o rótulo e aparecer no texto da rota");
ok(app.includes("entry.corridorLeg = corridorLegForIdent(ident);") &&
  app.includes("insertWaypointFromSearch(p.ident, Number(latP), Number(lonP), \"corridor\", p.label)"),
  "clicar em um ponto do card deve adicioná-lo à rota aberta");
ok(!app.includes("request=GetFeatureInfo"),
  "o card não pode depender do GetFeatureInfo opaco do GeoAISWEB");
ok(app.includes('state.map.on("contextmenu", (ev) =>') &&
  app.includes('{ kind: "main-map", latlng: [lat, lon], hint:'),
  "o clique direito do mapa comum continua oferecendo 'Salvar ponto'");
ok(app.includes('const corridorHit = corridorFeatureAt(lat, lon);') &&
  app.includes('{ kind: "corridor", key: corridorHit.key, point: corridorHit.point, latlng: [lat, lon] }') &&
  app.includes("if (corridorHit) return;"),
  "o clique direito perto do fixo da REA abre o menu do corredor sem consultar navdata");
ok(app.includes('editorContextTarget.kind === "corridor"') &&
  app.includes('["insert-corridor", "Inserir " + name + " na rota"]') &&
  app.includes('insertWaypointFromSearch(point.ident || target.key, point.lat, point.lon,'),
  "o menu deve inserir o fixo vetorial na rota com o rótulo do corredor");
ok(!app.includes("corridor-map-marker__dot") &&
  !app.includes("corridor-map-tip") &&
  !app.includes("corridor-map-marker__label"),
  "nenhum rótulo, ponto ou tooltip do corredor é desenhado no mapa");
ok(css.includes(".corridor-card__list") &&
  !css.includes(".corridor-map-marker__label"),
  "o card do corredor continua disponível, sem rótulo permanente");
ok(app.includes("function routePointLabel(p)") &&
  app.includes('String((p && p.name) || (p && p.ident) || "")') &&
  app.includes("name: w.name || \"\"") &&
  app.includes("ctxPlan.waypoints.forEach") &&
  app.includes("names.set(String(w.ident).toUpperCase(), String(w.name))") &&
  app.includes("legs.set(String(w.ident).toUpperCase(), w.corridorLeg)") &&
  app.includes("if (leg) out.corridorLeg = leg;") &&
  app.includes("n.textContent = routePointLabel(p)") &&
  app.includes("n.textContent = shown") &&
  app.includes("(x.name || waypointNames.get(id) || \"\")"),
  "o waypoint plotado e a tabela de rota devem mostrar 'Portão Trindade', não o ident técnico do vetor");
ok(app.includes('["add-route-here", "Adicionar ponto à rota"]') &&
  app.includes("await chooseAndInsertPoint(target.latlng || null,") &&
  app.includes("waypointIndexForLeg(planStore.value, legIndex)") &&
  app.includes("Abra um plano manual para inserir pontos."),
  "o mapa principal deve abrir o seletor e permitir inserir a coordenada exata do clique");

// painel30: direção, altitudes e largura publicadas no WFS, escolhidas pelo
// sentido do caminho entre o portão de entrada e o de saída.
ok(vectors.includes('"rb":337') && vectors.includes('"rb":75') &&
  vectors.includes('"rb":182') && (vectors.match(/"w":2778/g) || []).length >= 35,
  "rumob_to_a e semi_largura oficiais precisam estar embutidos no dataset vetorial");
ok(app.includes("bearingAB: f.br != null ? Number(f.br) : null") &&
  app.includes("bearingBA: f.rb != null ? Number(f.rb) : null") &&
  app.includes("bearing: e.bearingAB, from: e.from, to: e.to") &&
  app.includes("bearing: e.bearingBA, from: e.to, to: e.from"),
  "cada trecho deve oferecer o rumo correto para a mão e para a contramão");
ok(app.includes("function corridorLegText(leg)") &&
  app.includes('parts.push("R" + pad3(leg.bearing) + "°M")') &&
  app.includes('parts.push("mín " + fmtNumber(e.min) + " ft")') &&
  app.includes('parts.push(fmtNumber(e.width) + " m")'),
  "o resumo da perna deve mostrar rumo°, faixa de altitudes e largura do vetor");
ok(app.includes("function corridorLegData(leg)") &&
  app.includes("function corridorLegForIdent(ident)") &&
  app.includes("entry.corridorLeg = corridorLegForIdent(ident);") &&
  app.includes("corridorLeg: w.corridorLeg || null"),
  "o waypoint inserido deve carregar os dados do trecho, inclusive pelo card");
ok(app.includes("entrySel.onchange = () =>") && app.includes("exitSel.onchange = () =>") &&
  app.includes("draft.entry = entrySel.value") && app.includes("draft.exit = exitSel.value"),
  "trocar entrada ou saída deve recalcular a prévia na hora");
ok(app.includes('if (corridorVectorRouteAllowed) {\n        const path = corridorVectorPath(entrySel, exitSel);') &&
  app.includes("path.keys.forEach((key) => points.push({") &&
  app.includes("rest.filter((p) => !inPath.has(p.key || p)).forEach((p) => points.push(p));"),
  "em modo vetorial a trajetória completa entre os portões é a base da rota");
ok(app.includes("detailParts.push(corridorLegText(corridorLeg))") &&
  app.includes("track_mag: corridorTrack || navTrack,") &&
  app.includes("corridorLegText(p.corridorLeg),") &&
  app.includes('class="pe-leg"') && css.includes(".pe-leg") &&
  app.includes("corridorLeg: p.corridorLeg || null,") &&
  app.includes("corridorLeg: p.corridorLeg || corridorLegForIdent(p.ident),") &&
  app.includes("function manualOfpResultFromPoints(plan, pts)") &&
  app.includes("plan.ofp = buildManualOfp(plan, ofpResult);"),
  "rumo e faixa do trecho aparecem na tabela, no tooltip do mapa e no editor, " +
  "e sobrevivem à criação e à reanálise da rota");

// painel27/28: autoroute IFR intacto + autoroute dedicado ao corredor VFR.
const ifrAutoroute = app.slice(app.indexOf("async function runAutoroute()"),
  app.indexOf("// Autoroute dedicado ao corredor visual"));
ok(ifrAutoroute.includes('rules: "IFR"') &&
  ifrAutoroute.includes('provider: "routefinder"') &&
  !ifrAutoroute.includes("corridorSelection") && !ifrAutoroute.includes("VFR"),
  "o autoroute IFR original não pode ser alterado pelo corredor VFR");
ok(app.includes("function corridorRouteText(selection, origIdent, destIdent)") &&
  app.includes("const path = corridorVectorPath(selection.entry, selection.exit);") &&
  app.includes('points: corridorSelection && corridorSource !== "vector"') &&
  app.includes("async function runCorridorAutoroute()") &&
  app.includes("const selection = await selectCorridorGates();") &&
  app.includes('summary.innerHTML = "<b>Autoroute VFR · corredor REA/REH</b><br>"'),
  "o autoroute VFR deve gerar a rota só com os pontos obrigatórios do corredor");
ok(!html.includes('id="corridor-btn"') && !app.includes("renderCorridorButton") &&
  app.includes('if (rulesValue === "VFR") runCorridorAutoroute();\n      else runAutoroute();') &&
  html.includes('id="plan-btn" class="plan-primary" type="button" title="Gera a rota conforme a regra escolhida'),
  "há um único botão Autoroute: a regra escolhida no topo decide o gerador nos bastidores");
ok(app.includes("let corridorOptIn = null;") &&
  app.includes("if (corridorOptIn !== true || !corridorSelection") &&
  !app.includes('title: "Corredor visual"'),
  "o corredor é opt-in: nenhuma pergunta intercepta o plano VFR manual");
ok(app.includes("if (plan && plan.corridor) {\n      const routeEl = document.getElementById(\"route-input\");") &&
  app.includes("routeEl.value = plan.route || \"\";"),
  "o campo de rota deve ficar igual à trajetória do corredor aplicada");

// painel29: ordem do formulário e fim do ident técnico na rota exibida.
const regrasIdx = html.indexOf("Regras de voo + aeronave");
const aeroIdx = html.indexOf("Origem, destino e alternativa");
const nivelIdx = html.indexOf("Nível, TAS e hora de saída");
const ofpIdx = html.indexOf("Dados do OFP (identidade, pesos e combustível)");
const rotaIdx = html.indexOf("Rota (opcional, sincronizada com o editor)");
ok(regrasIdx > 0 && regrasIdx < aeroIdx && aeroIdx < nivelIdx && nivelIdx < ofpIdx &&
  ofpIdx < rotaIdx && !/^PY$/m.test(html),
  "a ordem deve ser Regra/Aeronave → Aeroportos → Nível/TAS → OFP → Rota → Autoroute, sem PY solto");
ok(app.includes("function corridorLabelForIdent(ident)") &&
  app.includes("function routeTokenForWaypoint(w)") &&
  app.includes("const labels = keys.map((k) => {") &&
  app.includes("return (CORRIDOR_POINTS[k] || {}).label || (extra && extra.label) || k;") &&
  app.includes("[origIdent, ...labels, destIdent].filter(Boolean).join(\" DCT \")"),
  "a rota VFR exibida deve usar 'Portão ...'; o ident VETOR_... fica só interno");
ok(app.includes("function corridorTokensFromText(text)") &&
  app.includes("const re = new RegExp(\"(^|[^A-Za-z0-9_])(\" + corridorLabelPattern(label) + \")(?=$|[^A-Za-z0-9_])\", \"gi\")") &&
  app.includes("const tokens = corridorTokensFromText(raw);") &&
  app.includes("const tokens = corridorTokensFromText(text);") &&
  app.includes("restoreWaypointMeta(restoreCorridorPointMeta(result.points)"),
  "nomes de portão com espaço e acento precisam virar pontos com coordenada antes de ir ao backend");
ok(app.includes("const picked = corridorSelection && Array.isArray(corridorSelection.points)") &&
  app.includes("picked.forEach((p) => {") &&
  app.includes("byLabel.set(label, p);"),
  "o rótulo do waypoint apontado no mapa também precisa virar ponto com coordenada, não PONTO/NO/1");
ok(app.includes("const gatesValid = !!(corridorSelection.entry && corridorSelection.exit &&") &&
  app.includes("const pickedValid = (corridorSelection.points || []).some((p) => p && p.mapPicked &&") &&
  app.includes("if (!gatesValid && !pickedValid) return null;"),
  "sem folha detectada, um waypoint apontado no mapa é seleção válida e não pode cair na rota direta");
ok(app.includes("function corridorAltitudeText(leg)") &&
  app.includes("fmtNumber(e.min) + \"–\" + fmtNumber(e.max) + \" ft\"") &&
  app.includes("corridor_altitude: corridorAltitude,") &&
  app.includes("const altitudeCell = x.corridor_altitude") &&
  app.includes("n.corridor_altitude ? escHtml(n.corridor_altitude)"),
  "a faixa oficial em ft do WFS deve aparecer no navlog da tela e no OFP impresso");

// painel30: nível único válido para todo o corredor e dados do OFP recolhíveis.
ok(html.includes('id="route-level-hint"') &&
  app.includes("function corridorEnvelopeFromLegs(legs)") &&
  app.includes("function suggestedFlightLevel(env)") &&
  app.includes("function applyCorridorLevelSuggestion()") &&
  app.includes("const levelCheck = applyCorridorLevelSuggestion();") &&
  app.includes("if (levelCheck && levelCheck.error) throw new Error(levelCheck.error);"),
  "o nível VFR deve ser sugerido pela faixa comum e bloqueado quando fora dela");
ok(app.includes("Faixa do corredor: ") &&
  app.includes('"nível sugerido: FL"') &&
  app.includes("Use FL\" + String(fl).padStart(3, \"0\")") &&
  app.includes("levelLabelFromFt(value)"),
  "a dica deve mostrar a faixa oficial, o FL sugerido e o nível inválido digitado");
ok(app.includes("function planOfpDataSection(plan)") &&
  app.includes('id="plan-ofp-data"') &&
  app.includes("Dados do OFP (identidade, pesos e combustível)</span>${PLAN_ICON_CHEVRON}") &&
  app.includes("planOfpDataSection(plan) +") &&
  app.includes('content.querySelectorAll("[data-plan-ofp]")'),
  "o plano gerado deve ter um bloco recolhível com os dados do OFP");
ok(app.includes("function updatePlanOfpField(plan, el)") &&
  app.includes("applyProfileFuelToPlan(plan, { total_distance_nm: plan.total_distance_nm })") &&
  app.includes("syncPlanOfpDerived(plan)") &&
  app.includes("persistPlan(plan)"),
  "editar o bloco recolhível precisa recalcular e salvar no plano");
ok(app.includes('cell("Nível informado", planLevelLabel(plan))') &&
  app.includes("Faixas oficiais do corredor") &&
  app.includes("corridorEnvelopeForPlan(plan)"),
  "o OFP impresso deve trazer o nível informado e a faixa comum do corredor");

// A interseção das faixas validadas (Corumbá → Bela Vista) é 4.600–5.000 ft:
// FL045 fica fora; FL048 é o nível sugerido.
const vm = require("vm");
const helperNames = ["corridorEnvelopeFromLegs", "corridorEnvelopeText",
  "suggestedFlightLevel", "levelLabelFromFt", "planLevelLabel"];
const helperSrc = helperNames.map((name) => {
  const from = app.indexOf("function " + name + "(");
  let end = app.indexOf("\nfunction ", from + 1);
  if (end < 0) end = app.length;
  return app.slice(from, end);
}).join("\n");
const ctx = vm.createContext({
  corridorLegData: (leg) => leg && (leg.edge || leg),
  isFinite: Number.isFinite,
  fmtNumber: (n) => Number(n).toLocaleString("pt-BR"),
  console,
});
vm.runInContext(helperSrc, ctx);
const legs = [
  { edge: { min: 4500, max: 6500 } },
  { edge: { min: 4600, max: 5600 } },
  { edge: { min: 4300, max: 6000 } },
  { edge: { min: 3900, max: 5000 } },
  { edge: { min: 4300, max: 5000 } },
  { edge: { min: 4100, max: 5000 } },
];
const env = ctx.corridorEnvelopeFromLegs(legs);
ok(env && env.min === 4600 && env.max === 5000 && env.empty === false &&
  ctx.suggestedFlightLevel(env) === 48 &&
  ctx.corridorEnvelopeText(env) === "4.600–5.000 ft",
  "a faixa comum das seis pernas deve ser 4.600–5.000 ft, com FL048 sugerido");
const flatEnv = ctx.corridorEnvelopeFromLegs(legs.map((l) => l.edge));
ok(flatEnv && flatEnv.min === 4600 && flatEnv.max === 5000 &&
  ctx.suggestedFlightLevel(flatEnv) === 48,
  "pernas achatadas salvas no plano também devem produzir a faixa comum e o FL");
ok(ctx.levelLabelFromFt(4500) === "FL045" &&
  ctx.levelLabelFromFt(4750) === "4.750 ft" &&
  ctx.planLevelLabel({ rules: "VFR", cruise_alt: 4800 }) === "FL048" &&
  ctx.planLevelLabel({ rules: "VFR", cruise_alt: 4750 }) === "4.750 ft",
  "nível em múltiplo de 100 ft deve ser mostrado como FL; altitude intermediária permanece em ft");

// Detecção da terminal a partir dos aeroportos confirmados no formulário.
const detectNames = ["corridorCatalogAllowsProfile", "corridorBBoxContains",
  "corridorPointScore", "corridorBBoxArea", "corridorCatalogIndexForAirports"];
const detectSrc = detectNames.map((name) => {
  const from = app.indexOf("function " + name + "(");
  let end = app.indexOf("\nfunction ", from + 1);
  if (end < 0) end = app.length;
  return app.slice(from, end);
}).join("\n");
function makeDetectContext(orig, dest) {
  return vm.createContext({
    CORRIDOR_VECTOR_CATALOGS: [
      { chart: { key: "ANAPOLIS", bbox: [-49.816666, -17.033305, -48.149939, -15.766593] } },
      { chart: { key: "SAO_PAULO", bbox: [-47.896618, -24.503349, -44.395672, -22.285199] } },
    ],
    airportFieldState: { orig, dest },
    isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
  });
}
const spCtx = makeDetectContext(
  { lat: -23.4356, lon: -46.4731 },  // SBMT — Campo de Marte
  { lat: -23.0217, lon: -46.9386 }); // SBJD — Jundiaí
vm.runInContext(detectSrc, spCtx);
ok(spCtx.corridorCatalogIndexForAirports() === 1,
  "SBMT → SBJD deve detectar automaticamente a terminal XP1-SÃO PAULO");
const anCtx = makeDetectContext({ lat: -16.4306, lon: -49.2208 }, null);
vm.runInContext(detectSrc, anCtx);
ok(anCtx.corridorCatalogIndexForAirports() === 0,
  "com apenas a origem em Anápolis, a terminal XN-ANÁPOLIS ainda é detectada");
const crossCtx = makeDetectContext(
  { lat: -23.4356, lon: -46.4731 },
  { lat: -16.4306, lon: -49.2208 });
vm.runInContext(detectSrc, crossCtx);
ok(crossCtx.corridorCatalogIndexForAirports() === 1,
  "em travessia entre terminais, a carta de saída tem prioridade");
const noAirportCtx = makeDetectContext(null, null);
vm.runInContext(detectSrc, noAirportCtx);
ok(noAirportCtx.corridorCatalogIndexForAirports() === null,
  "sem aeroportos confirmados, nenhuma terminal é imposta");

// Preparação para uma futura XP2: em empate de bboxes, a folha menor ganha.
// Isso evita que uma carta detalhada dentro da XP1 seja ofuscada por ela.
function makeDetailedDetectContext(orig, dest) {
  return vm.createContext({
    CORRIDOR_VECTOR_CATALOGS: [
      { chart: { key: "ANAPOLIS", bbox: [-49.816666, -17.033305, -48.149939, -15.766593] } },
      { chart: { key: "SAO_PAULO", bbox: [-47.896618, -24.503349, -44.395672, -22.285199] } },
      { chart: { key: "SAO_PAULO_2", bbox: [-47.228451, -23.932911, -46.031745, -23.092814] } },
    ],
    airportFieldState: { orig, dest },
    isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
  });
}
const sp1ScopeCtx = makeDetailedDetectContext(
  { lat: -23.4356, lon: -46.4731 },
  { lat: -23.0217, lon: -46.9386 });
vm.runInContext(detectSrc, sp1ScopeCtx);
ok(sp1ScopeCtx.corridorCatalogIndexForAirports() === 1,
  "SBMT → SBJD continua na XP1 porque Jundiaí está fora da folha XP2");
const sp2ScopeCtx = makeDetailedDetectContext(
  { lat: -23.4356, lon: -46.4731 },
  { lat: -23.6261, lon: -46.6565 }); // SBMT → CGH, ambos dentro da XP2
vm.runInContext(detectSrc, sp2ScopeCtx);
ok(sp2ScopeCtx.corridorCatalogIndexForAirports() === 2,
  "quando duas folhas cobrem a mesma rota, a mais específica (XP2) é escolhida");

// REA × REH: o perfil decide qual catálogo pode ser detectado.
function makeProfileDetectContext(profile) {
  return vm.createContext({
    CORRIDOR_VECTOR_CATALOGS: [
      { chart: { key: "SAO_PAULO", wfs: "ICA:CV_REA_XP1_SAO_PAULO",
        bbox: [-47.896618, -24.503349, -44.395672, -22.285199] } },
      { chart: { key: "SAO_PAULO_REH", wfs: "ICA:CV_REH_XP_SAO_PAULO",
        bbox: [-47.5958333, -23.8208333, -45.8386111, -22.7708333] } },
    ],
    airportFieldState: {
      orig: { lat: -23.4356, lon: -46.4731 },
      dest: { lat: -23.0217, lon: -46.9386 },
    },
    isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
    activeAircraftTypeForBasemap: () => profile,
  });
}
const fixedCtx = makeProfileDetectContext("asa-fixa");
vm.runInContext(detectSrc, fixedCtx);
ok(fixedCtx.corridorCatalogIndexForAirports() === 0,
  "com perfil de asa fixa, SBMT → SBJD permanece na REA XP1");
const rotaryCtx = makeProfileDetectContext("asa-rotativa");
vm.runInContext(detectSrc, rotaryCtx);
ok(rotaryCtx.corridorCatalogIndexForAirports() === 1,
  "com perfil de asa rotativa, a mesma rota usa a REH XP-SÃO PAULO");

// Sentido publicado: Romeo só tem rumo A→B; ligação de portão vale nos dois.
const pathFrom = app.indexOf("function corridorVectorPath(");
let pathEnd = app.indexOf("\nfunction ", pathFrom + 1);
if (pathEnd < 0) pathEnd = app.length;
const pathSrc = app.slice(pathFrom, pathEnd);
const dirCtx = vm.createContext({
  CORRIDOR_VECTOR_EDGES: [
    { from: "A", to: "B", bearingAB: 90, bearingBA: null, name: "Romeo", gate: false },
    { from: "C", to: "D", bearingAB: 102, bearingBA: null, name: "Portão Lagoa", gate: true },
  ],
});
vm.runInContext(pathSrc, dirCtx);
ok(dirCtx.corridorVectorPath("A", "B") &&
  dirCtx.corridorVectorPath("A", "B").legs[0].bearing === 90 &&
  dirCtx.corridorVectorPath("B", "A") === null,
  "corredor com rumo só A→B não pode ser percorrido na contramão");
ok(dirCtx.corridorVectorPath("C", "D") && dirCtx.corridorVectorPath("D", "C"),
  "ligação de portão continua acessível nos dois sentidos, como na rota aprovada");

console.log(`corridor_vfr.test.js: ${checks} checks OK`);
