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
ok(/L\.DomEvent\.on\(btn, "click", \(\) => \{[\s\S]{0,320}?setFollowAircraft\(true\);[\s\S]{0,160}?followAircraft\(shown, true, map\);/.test(app),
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

console.log(`${checks} checks OK`);
