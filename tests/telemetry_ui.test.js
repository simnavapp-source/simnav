// Interface de telemetria: indicador global, validação, follow e WS sem duplicatas.
//   node tests/telemetry_ui.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('id="conn-indicator"') && html.includes('id="conn-dot"') &&
  html.includes('id="conn-text"') && html.includes('id="conn-details"'),
  "indicador global de conexão ausente no HTML");
ok(html.includes("Procurando simulador…") && !html.includes('id="follow-aircraft"') &&
  app.includes("data-follow-crosshair") && app.includes("Aeronave não conectada") &&
  app.includes("Centralizar na aeronave"), "botão grande de seguir não foi substituído pela mira");
ok(html.includes('value="xplane_web"'), "fonte Web API não aparece nas Configurações");
ok(html.includes('id="cfg-card-simulador"') && html.includes(">Simulador de voo</h2>") &&
  html.includes('for="source-select">Conexão</label>') &&
  /#source-select\s*\{[^}]*max-width:\s*220px/.test(css),
  "bloco Simulador de voo ausente ou seletor ainda ocupa a largura do cartão");
const reguaCard = html.slice(html.indexOf('id="cfg-card-regua"'), html.indexOf('id="cfg-card-monitor"'));
const interfaceCard = html.slice(html.indexOf('id="cfg-card-interface"'), html.indexOf('id="cfg-card-regua"'));
ok(html.includes('class="cfg-cat">Geral') && html.includes('class="cfg-cat">Mapa e dados') &&
  html.includes('class="cfg-cat">Aeronave e gravação') &&
  css.includes(".cfg-body") && css.includes("grid-template-columns: repeat(4, minmax(0, 1fr))"),
  "configurações não estão agrupadas em cartões compactos por categoria");
ok(reguaCard.includes('id="cfg-zoom-readout"') && !interfaceCard.includes('id="cfg-zoom-readout"'),
  "a régua de zoom precisa de um cartão próprio");
ok(html.includes("Editar layout") && html.includes("Abrir em tela cheia") &&
  html.includes("Layout do painel") && html.includes("O perfil <b>Padrão</b> vem pronto"),
  "cartão do Painel de Voo precisa explicar perfil, edição e tela cheia");
ok(!/\.cfg-body\s*\{[^}]*max-width/.test(css),
  "a área de configurações não pode ficar centralizada com margem extra à esquerda");
ok(html.includes('id="sb-id" type="hidden"') && html.includes('id="cfg-simbrief-id-btn"') &&
  app.includes("async function openSimbriefIdDialog()") &&
  app.includes('state.textContent = id ? "Configurado" : "Não definido"'),
  "Pilot ID exposto ou janela de edição ausente");
ok(html.includes('data-route="#/mapa"') && html.includes('aria-label="Mapa"') &&
  html.includes('assets/icons/mapa.svg'),
  "botão Mapa não existe na tela inicial/barra lateral");
ok(css.includes(".conn-dot.searching") && css.includes(".conn-dot.on") &&
  css.includes(".conn-dot.offline") && css.includes(".pm-crosshair-btn.on") &&
  css.includes(".pm-crosshair-btn:disabled") && css.includes(".basemap-popover"),
  "estilos do indicador/mira/seletor ausentes");

ok(app.includes("function validTelemetryPosition(") &&
  app.includes("Math.abs(lat) < 1e-4 && Math.abs(lon) < 1e-4"),
  "validação de posição (0,0/NaN/absurdos) ausente");
ok(app.includes("function validTelemetryHeading(") &&
  app.includes("n > 360.5"), "validação de rumo ausente");
ok(app.includes('setText("i-alt"') && app.includes('setText("i-phase"') &&
  app.includes('setText("hud-alt"') && !app.includes('$("i-alt").textContent'),
  "telemetria ainda assume que elementos DOM existem");
ok(app.includes("function stopTelemetryWS(") &&
  app.includes("state.ws && (state.ws.readyState === WebSocket.CONNECTING || state.ws.readyState === WebSocket.OPEN)"),
  "reconexão WebSocket pode duplicar sockets/timers");
ok(app.includes("panFollowMap(state.map, sample, 250)") &&
  app.includes("map._rawPanBy(delta)") && app.includes("state.map.getZoom()") &&
  app.includes("state.map.on(\"dragstart\", () => setFollowAircraft(false))"),
  "modo seguir não preserva zoom/solta ao arrastar");
ok(app.includes("if (state.aircraftDisplay) applyAircraftDisplay();"),
  "marcador criado após a telemetria não é posicionado imediatamente");
ok(/L\.DomEvent\.on\(btn, "click", \(\) => \{[\s\S]{0,1200}?setFollowAircraft\(true\);[\s\S]{0,160}?followAircraft\(shown, true, map\);/.test(app),
  "mira não reativa o seguimento após arrastar");
ok(!/map\.on\("zoom(end)?",\s*\(\)\s*=>\s*setFollowAircraft\(false\)\)/.test(app),
  "zoom desliga o follow (só drag deve desligar)");
ok(html.includes('data-basemap-anchor="map"') && html.includes('data-basemap-anchor="plan"'),
  "seletor de mapa base não existe nas telas Mapa e Plano de Voo");
ok(css.includes("#view-launcher { position: relative; inset: auto;") &&
  !css.includes(".view { position: relative; inset: auto; }"),
  "regra do launcher está reduzindo a altura das outras views");
ok(app.includes("updateConnectionIndicator(s)") &&
  app.includes('phase === "sem sinal"') && app.includes("connectionTooltip"),
  "máquina de estados do indicador incompleta");
ok(app.includes("function refreshTelemetryDebug(") &&
  html.includes('id="cfg-telemetry-debug"') && html.includes('id="telemetry-debug-log"'),
  "log de depuração em Configurações → Avançado ausente");
ok(html.includes('id="telemetry-debug-vectors"') &&
  html.includes('id="dbg-measure-add"') && html.includes('id="dbg-measure-rows"') &&
  app.includes("function renderVectorBlock(") && app.includes("function addDebugMeasurement(") &&
  app.includes("distância lateral"),
  "painel sem vetores A/B/C/D ou registro entre aeroportos");
ok(css.includes(".telemetry-debug-vectors") && css.includes(".telemetry-measure-grid"),
  "estilos dos vetores/registro de diagnóstico ausentes");
const wsSection = app.slice(app.indexOf("function connectWS("), app.indexOf("async function api("));
ok(wsSection.length > 0 && !wsSection.includes("catch (e) { /* ignore */ }") &&
  wsSection.includes("telemetryDebug("),
  "erro de telemetria ainda é engolido silenciosamente");

// Layout da tela Mapa: mesma fábrica do Plano de Voo, sem girar o contêiner.
ok(app.includes("mountRouteMap(el, {") && app.includes('zoomPosition: "topleft"'),
  "mapa principal não reaproveita mountRouteMap()");
const rotationSection = app.slice(app.indexOf("function applyMapRotation("), app.indexOf("function setMapMode("));
ok(!rotationSection.includes("style.transform") && !rotationSection.includes("classList.toggle(\"rotated\""),
  "mapa ainda gira o contêiner do Leaflet (causa da distorção diagonal)");
const modeSection = app.slice(app.indexOf("function setMapMode("), app.indexOf("function cycleMapMode("));
ok(!modeSection.includes(".dragging.disable()") && !modeSection.includes(".scrollWheelZoom.disable()"),
  "mudança de modo ainda desliga drag/zoom");
ok(css.includes("#view-map { padding: 0; overflow: hidden; }") &&
  /@keyframes fade \{ from \{ opacity: 0; \} to \{ opacity: 1; \} \}/.test(css),
  "animação/overflow da view ainda gera scroll na tela Mapa");
ok(html.includes('id="hud-agl"') && app.includes('setText("hud-agl"') &&
  app.includes("function fmtVerticalSpeed(") && app.includes('setText("hud-vs", fmtVerticalSpeed('),
  "HUD sem AGL ou VS ainda mostra -0");
ok(css.includes("#map-hud, #map-layers") && css.includes("pointer-events: none") &&
  css.includes("#map-hud button, #map-layers .chip"),
  "overlays da tela podem interceptar pan/zoom");

// HUD avançado opcional na tela do mapa.
const hudIds = [
  "hud-ias", "hud-tas", "hud-trk", "hud-bank", "hud-dist", "hud-desc",
  "hud-ete", "hud-eta", "hud-ff", "hud-fuel", "hud-endur", "hud-time",
  "hud-rpm", "hud-map", "hud-oil", "hud-cht", "hud-egt", "hud-n1",
  "hud-oat", "hud-wind", "hud-qnh", "hud-hdg-true", "hud-wca",
  "hud-toc", "hud-toc-ete", "hud-tod", "hud-tod-ete",
  "hud-toggle", "hud-extra", "hud-scroll",
];
ok(hudIds.every((id) => html.includes(`id="${id}"`)),
  "HUD avançado sem um dos campos de telemetria");
ok(app.includes("function updateAdvancedHud(") &&
  app.includes("updateAdvancedHud(s, connected)") &&
  app.includes("function initHudTelemetry(") &&
  app.includes('const HUD_ADV_KEY = "simnav.hud.advanced.v1"') &&
  app.includes("hud--expanded") &&
  app.includes("gps_distance_nm") && app.includes("gps_ete_s") &&
  app.includes("engine_rpm") && app.includes("engine_oil_temp_c") &&
  app.includes("function hudDuration(") && app.includes("function updateFlightClock(") &&
  app.includes("function hudTrackFallback(") &&
  app.includes("hudTrackFallback(s, connected, validTelemetryHeading(s.track_deg))") &&
  app.includes("function updateHudUnits(") && app.includes("function hudSignedAngle(") &&
  app.includes("function fitHudStrip(") && app.includes("HUD_FIT_MIN") &&
  app.includes("function hudDurationFromMinutes(") &&
  app.includes('const HUD_FILTER_KEY = "simnav.hud.filter.v1"') &&
  app.includes("function applyHudFilter(") && app.includes("function setHudFilter(") &&
  app.includes("measureHudNaturalWidth") && app.includes("HUD_FIT_MAX") &&
  app.includes("function routeTargetRemainingNm(") &&
  app.includes("function tocTodRouteContext(") &&
  app.includes("function tocTodPointInfo(") &&
  app.includes("function tocTodRemainingInfo(") &&
  app.includes("function todRouteContext(") && app.includes("function todRemainingInfo(") &&
  app.includes("function refreshTocTodMapLabels(") &&
  app.includes("function setHudCardShown(") &&
  app.includes("function setHudCardPassed(") &&
  app.includes('tocPassed ? "passou"') &&
  app.includes('todPassed ? "passou"') &&
  app.includes("state._tocTodPassed") &&
  app.includes("data-toc-tod-time") &&
  app.includes("greatCircleInterpolate(pts[i - 1], pts[i], t)") &&
  app.includes('"simnav-toc-tod"') &&
  app.includes("drawRouteOnMainMap(planStore.get(), { forceFit: !state.mapFitted })") &&
  app.includes("currentCrabDeg()"),
  "cálculo/toggle do HUD avançado ausente");
ok(html.includes('id="hud-filters"') &&
  ["all", "nav", "engine", "fuel", "env"].every((cat) =>
    html.includes(`data-hud-filter="${cat}"`)) &&
  !html.includes('data-hud-filter="time"') &&
  html.includes('id="hud-empty"') &&
  app.includes("const HUD_CATEGORIES =") &&
  app.includes("function toggleHudFilter(") &&
  app.includes("function hudSelectionValue(") &&
  app.includes("hudSelectionValue(ids)") &&
  css.includes(".hud-toolbar") && css.includes(".hud-filter") &&
  css.includes('.hud:not([data-hud-filter~="engine"])') &&
  css.includes(".hud-group--engine") &&
  css.includes(".hud.is-empty-filter") &&
  css.includes(".hud-empty") &&
  css.includes(".hud.hud-measuring") &&
  css.includes(".hud-filters") && css.includes("hud--filters-dismissed") &&
  css.includes(".hud:hover .hud-filters") &&
  /\.hud-filters\s*\{[^}]*inset:\s*0/.test(css) &&
  !css.includes("bottom: calc(100% + 8px)") &&
  /\.hud-toolbar\s*\{[^}]*z-index:\s*3/.test(css),
  "filtro por categoria da fita ausente ou fora da fita");
ok(app.includes('"motor": { id: "motor"') &&
  app.includes('{id:"motor", titulo:"Motor"') &&
  app.includes('case "motor": return monitorRenderMotorWidget(inst);') &&
  app.includes("function monitorRenderMotorWidget(") &&
  app.includes("engine_map_inhg") && app.includes("engine_oil_temp_c") &&
  app.includes("engine_cht_c") && app.includes("engine_egt_c") &&
  app.includes("engine_n1_pct"),
  "widget Motor do Painel de Voo não usa os dados do HUD");
ok(html.includes('id="hud-scrollbar"') && html.includes('id="hud-scrollbar-thumb"') &&
  html.includes('role="scrollbar"') && html.includes('aria-controls="hud-scroll"') &&
  app.includes("function updateHudScrollbar(") &&
  app.includes("function initHudScrollbar(") &&
  app.includes("const target = Math.max(1, available - 6)") &&
  (app.match(/hudFitPending = true/g) || []).length >= 3 &&
  /if \(hudFitPending\) \{\s*hudFitPending = false;\s*scheduleHudFit\(\);\s*\}\s*updateHudScrollbar\(\);/.test(app) &&
  css.includes(".hud-scrollbar") &&
  css.includes(".hud.hud--expanded .hud-scrollbar") &&
  css.includes("scrollbar-width: none") &&
  css.includes(".hud-scroll::-webkit-scrollbar { display: none; }") &&
  css.includes("hud-scrollbar.is-dragging") &&
  css.includes("hud-scrollbar.is-idle"),
  "fita estática ou barra de rolagem própria ausente");
ok(app.includes('const HUD_VISIBLE_KEY = "simnav.hud.visible.v1"') &&
  app.includes("function applyHudVisibility(") &&
  app.includes("function setHudVisible(") &&
  app.includes('$("map-hud-btn")') &&
  html.includes('id="map-hud-btn"') &&
  html.includes("hud--hidden") &&
  app.includes("hud--filters-dismissed") &&
  app.includes('setHudFilter("all", { dismiss: false })') &&
  css.includes(".hud.hud--hidden") &&
  html.includes(">MOTOR<") && html.includes(">COMBUSTÍVEL<") &&
  html.includes(">AMBIENTE<") && !html.includes(">TEMPO<"),
  "fita opcional/oculta por padrão ou filtros por hover ausentes");
ok(css.includes(".toc-tod-label") && css.includes(".toc-tod-dist") &&
  css.includes(".toc-tod-time") && css.includes(".toc-tod-meta") &&
  css.includes(".toc-tod-label--tod") && css.includes(".hud-card span.hud-sub"),
  "rótulos TOC/TOD sem estilo no mapa");
ok(css.includes(".hud-scroll") && css.includes("overflow-x: auto") &&
  css.includes("flex-wrap: nowrap") && css.includes("display: contents") &&
  css.includes("flex: 1 1 auto") && css.includes("--hud-fit") &&
  css.includes(".hud-unit") &&
  css.includes(".hud-group--nav") && css.includes(".hud-group--engine") &&
  css.includes(".hud-group--fuel") && css.includes(".hud-group--env") &&
  css.includes(".hud-group--time") &&
  css.includes(".hud-extra-group") &&
  css.includes(".hud.hud--expanded .hud-extra-group") &&
  /\.hud-extra-group \{[^}]*display: none/.test(css),
  "HUD não está em linha única, sem categorias ou sem grupo avançado oculto");
const headingOrder = [
  "<label>HDG MAG</label>", "<label>TRK</label>", "<label>HDG TRUE</label>", "<label>WCA</label>",
];
const headingOrderOk = headingOrder.every((needle, i, arr) =>
  i === 0 || html.indexOf(arr[i - 1]) < html.indexOf(needle));
ok(html.includes("<label>HDG MAG</label>") &&
  html.includes("<label>HDG TRUE</label>") &&
  html.includes("<label>WCA</label>") &&
  html.includes("<label>TRK</label>") &&
  headingOrderOk &&
  html.indexOf("<label>WCA</label>") < html.indexOf("<label>VS ") &&
  html.includes("<label>RPM</label>") &&
  html.includes("AUTONOMIA") &&
  html.includes("<label>TOC ") && html.includes("<label>TOD ") &&
  html.indexOf("<label>TOC ") < html.indexOf("<label>TOD ") &&
  html.includes("<label>DESCER ") &&
  !html.includes("<label>DESC ") &&
  html.includes('data-hud-unit="fuel_flow"') &&
  html.includes('data-hud-unit="temperature"') &&
  html.includes("TEMPO ROTA") &&
  html.includes("H/M"),
  "rótulos/unidades do HUD não seguem o padrão de aviação");

ok(html.includes('class="misc-tile"') &&
  html.includes("navigate('#/conversoes')") && html.includes("navigate('#/glossario')") &&
  html.includes('id="view-conversoes"') && html.includes('id="view-glossario"') &&
  !html.includes('id="open-glossary"') &&
  html.indexOf('id="view-miscelaneos"') < html.indexOf('id="view-conversoes"') &&
  html.indexOf('id="view-conversoes"') < html.indexOf('id="view-glossario"') &&
  !html.slice(html.indexOf('id="view-miscelaneos"'), html.indexOf('id="view-conversoes"')).includes('id="conv-results"') &&
  !html.slice(html.indexOf('id="view-miscelaneos"'), html.indexOf('id="view-glossario"')).includes('id="glossary-list"') &&
  app.includes('"#/conversoes": "conversoes"') && app.includes('"#/glossario": "glossario"') &&
  app.includes("document.getElementById('view-conversoes')") &&
  app.includes("document.getElementById('view-glossario')"),
  "Miscelâneos deve ser um hub com conversor e glossário em telas separadas");

console.log(`${checks} checks OK`);
