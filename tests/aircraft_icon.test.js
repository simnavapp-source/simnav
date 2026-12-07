// Ícone de aeronave: registro dos 9 modelos, silhueta chata pré-colorida em
// cache, pivot, rotação pelo menor arco, interpolação e persistência.
// Roda sem navegador:
//   node tests/aircraft_icon.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const configPy = fs.readFileSync(path.join(root, "simnav", "config.py"), "utf8");
const iconDir = path.join(root, "simnav", "static", "assets", "aircraft-icons");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

function snippetBetween(startMark, endMark) {
  const start = app.indexOf(startMark);
  const end = app.indexOf(endMark, start);
  ok(start > 0 && end > start, `trecho não encontrado: ${startMark}`);
  return app.slice(start, end);
}

const registry = snippetBetween("const AIRCRAFT_MODELS = [", "const state = {");
const context = {
  bearing: () => 90,
  console: { warn() {} },
};
vm.runInNewContext(
  registry + "\n;globalThis.__api = { AIRCRAFT_MODELS, AIRCRAFT_COLORS, " +
  "normalizeAircraftModel, aircraftModel, normalizeAircraftColor, normalizeAircraftSize, " +
  "normalizeSimTrackSpeedKt, normalizeAircraftColorMap, normalizeHeading, shortestArcDeg, " +
  "interpolateAircraftSample, " +
  "firstFinite, aircraftPrefsFromConfig, trackCumulative, pointOnTrack };",
  context
);
const api = context.__api;

// Catálogo único, pivôs e compatibilidade com os ids antigos do config.json.
ok(api.AIRCRAFT_MODELS.length === 9, "devem existir exatamente 9 modelos");
ok(new Set(api.AIRCRAFT_MODELS.map((m) => m.id)).size === 9, "ids de modelos duplicados");
ok(api.AIRCRAFT_MODELS.every((m) => m.name && m.path.endsWith(".png") && m.baseSize >= 24),
  "registro de modelo incompleto");
ok(api.AIRCRAFT_MODELS.every((m) => !("tintDarkAccents" in m)),
  "silhueta chata não pode ter acentos escuros");
ok(api.AIRCRAFT_MODELS.every((m) => Number.isFinite(m.pivotX) && Number.isFinite(m.pivotY) &&
  m.pivotX > 0 && m.pivotX < 1 && m.pivotY > 0 && m.pivotY < 1),
  "pivotX/pivotY devem ser frações do canvas");
["mono", "twin", "jet", "heli"].forEach((old) => {
  ok(api.normalizeAircraftModel(old) !== old, `id antigo ${old} não foi migrado`);
});
ok(api.normalizeAircraftModel("comercial") === "regional", "id antigo 'comercial' não migrou");
ok(api.AIRCRAFT_MODELS.every((m) => m.id !== "treno"),
  "o trenó natalino foi removido do catálogo");
ok(api.normalizeAircraftModel("treno") === "monomotor" &&
  api.normalizeAircraftModel("trenó") === "monomotor",
  "configuração antiga com trenó precisa migrar para o modelo padrão");
ok(api.normalizeAircraftModel("executivo") === "executiva", "id antigo 'executivo' não migrou");
ok(api.normalizeAircraftModel("jato exec 2") === "executiva2", "novo jato executivo leve ausente");
ok(api.normalizeAircraftModel("exec2") === "executiva2", "alias do executivo leve falhou");
ok(api.normalizeAircraftModel("turboélice") === "regional", "alias de jato regional falhou");
ok(api.AIRCRAFT_MODELS.find((m) => m.id === "regional").name === "Regional (turboélice)",
  "modelo regional não foi renomeado para turboélice");
const executiva = api.AIRCRAFT_MODELS.find((m) => m.id === "executiva");
const executiva2 = api.AIRCRAFT_MODELS.find((m) => m.id === "executiva2");
ok(executiva.file === "JATO EXEC 1" && executiva2.file === "JATO EXEC 2" &&
  executiva2.path.endsWith("/executiva2.png"),
  "executiva e executiva leve não são arquivos distintos do conjunto de ícones");
// JATO EXEC 1 é o jato leve (E55P) e JATO EXEC 2 é o executivo maior (E145/GLF6).
ok(executiva.name === "Jato leve", "o ícone de jato leve está com o nome errado");
ok(executiva2.name === "Jato executivo", "o ícone de jato executivo maior está com o nome errado");
ok(api.normalizeAircraftModel("jato leve") === "executiva", "alias do jato leve falhou");
ok(api.normalizeAircraftModel("jato executivo") === "executiva2", "alias do jato executivo maior falhou");
ok(api.normalizeAircraftModel("inexistente") === "monomotor", "fallback de modelo ausente");
ok(api.normalizeAircraftModel("BIMOTOR") === "bimotor", "modelo por nome de arquivo falhou");
ok(api.normalizeAircraftColor("#ff0000") === "#ff0000", "cor válida rejeitada");
ok(api.normalizeAircraftColor("vermelho") === "#35e0c0", "cor inválida sem fallback");
ok(api.normalizeAircraftSize(999) === 96 && api.normalizeAircraftSize(1) === 24, "slider sem clamp");

// Rotação pelo menor arco e interpolação de posição/rumo.
ok(api.shortestArcDeg(359, 1) === 2, "359° → 1° deve girar +2°");
ok(api.shortestArcDeg(1, 359) === -2, "1° → 359° deve girar -2°");
ok(api.shortestArcDeg(350, 10) === 20, "arco de 350° → 10° incorreto");
ok(api.shortestArcDeg(90, 270) === 180, "arco de 180° incorreto");
const mid = api.interpolateAircraftSample(
  { lat: -23, lon: -46, heading: 359 }, { lat: -22, lon: -45, heading: 1 }, 0.5
);
ok(Math.abs(mid.lat - (-22.5)) < 1e-9 && Math.abs(mid.lon - (-45.5)) < 1e-9,
  "interpolação de posição incorreta");
ok(mid.heading === 0, "interpolação de rumo não usou o menor arco");
ok(api.interpolateAircraftSample({ lat: 0, lon: 0, heading: 10 }, { lat: 1, lon: 1, heading: 350 }, 1).heading === 350,
  "interpolação no fim não alcançou o alvo");
ok(api.normalizeHeading(-5) === 355, "normalização de rumo negativo falhou");
ok(api.firstFinite(null, undefined, "", 42) === 42, "fallback de telemetria falhou");
ok(api.firstFinite("", "  ", null, undefined) === null, "telemetria vazia não pode virar 0°");

// Preferências: padrões, compatibilidade e persistência pelo /api/config.
const prefs = api.aircraftPrefsFromConfig({});
ok(prefs.icon === "monomotor" && prefs.color === "#35e0c0" && prefs.size === 48,
  "preferências padrão incorretas");
const migrated = api.aircraftPrefsFromConfig({ map: { aircraft_icon: "jet", aircraft_color: "#ff0000", aircraft_size: 72, simulate_track: true } });
ok(migrated.icon === "regional" && migrated.color === "#ff0000" && migrated.size === 72 && migrated.simulateTrack,
  "preferências salvas não foram lidas");
ok(migrated.colorByModel.regional === "#ff0000",
  "cor global antiga não migrou para o modelo ativo");
const perModel = api.aircraftPrefsFromConfig({ map: {
  aircraft_icon: "heavy", aircraft_color: "#111111",
  aircraft_colors: { heavy: "#dc2626", bimotor: "#16a34a", invalido: "#123456" },
} });
ok(perModel.colorByModel.heavy === "#dc2626" && perModel.colorByModel.bimotor === "#16a34a" &&
  perModel.color === "#dc2626" && perModel.colorByModel.invalido === undefined &&
  perModel.colorByModel.heavy !== "#111111",
  "mapa de cores por modelo não foi lido ou cor global sobrescreveu cor explícita");
const normalizedMap = api.normalizeAircraftColorMap({ monomotor: " #FF0000 ", nope: "#00ff00", heavy: "vermelho" });
ok(normalizedMap.monomotor === "#ff0000" && Object.keys(normalizedMap).length === 1,
  "normalização do mapa de cores aceitou modelo/cor inválidos");
const defaultsMap = api.aircraftPrefsFromConfig({ map: { aircraft_icon: "helicoptero" } }).colorByModel;
ok(Object.keys(defaultsMap).length === 0, "modelos nunca personalizados não podem ganhar cor");
ok(api.aircraftPrefsFromConfig({ map: { aircraft_icon: "heavy", aircraft_size: 500 } }).size === 96,
  "tamanho persistido fora da faixa não foi corrigido");
ok(api.normalizeSimTrackSpeedKt(undefined) === 480 &&
   api.normalizeSimTrackSpeedKt("700") === 700 &&
   api.normalizeSimTrackSpeedKt(5000) === 5000 &&
   api.normalizeSimTrackSpeedKt(50000) === 12000 &&
   api.normalizeSimTrackSpeedKt(-3) === 60,
  "velocidade do modo de teste precisa ter padrão ágil e faixa segura");
ok(api.aircraftPrefsFromConfig({ map: { simulate_track_speed_kt: 900 } }).simTrackSpeedKt === 900,
  "velocidade persistida do modo de teste não foi lida");

// Silhuetas chatas: fallback, colorização em cache e âncora no pivot.
const imageSnippet = snippetBetween("const AIRCRAFT_FALLBACK_URL =", "function ensureAircraftPane(map)");
ok(imageSnippet.includes("fallback.png") && fs.existsSync(path.join(iconDir, "fallback.png")),
  "fallback PNG ausente");
ok(imageSnippet.includes("willReadFrequently") && imageSnippet.includes("getImageData") &&
  imageSnippet.includes("putImageData") && imageSnippet.includes("toDataURL"),
  "colorização em canvas não implementada");
ok(imageSnippet.includes("aircraftTintCache.get(key)") && imageSnippet.includes("aircraftTintPending.has(key)"),
  "cache por (modelo, cor) ausente");
ok(imageSnippet.includes("data[i] = rgb[0]") && imageSnippet.includes("data[i + 2] = rgb[2]"),
  "a cor não está sendo aplicada diretamente ao alfa da silhueta");
ok(!imageSnippet.includes("aircraft-icons/map/") && !imageSnippet.includes("aircraft-icons/mask/") &&
  !imageSnippet.includes("accentWeight") && !imageSnippet.includes("tintDarkAccents"),
  "pipeline antigo de mapa/acentos ainda está no app");
ok(imageSnippet.includes("--pivot-x") && imageSnippet.includes("--pivot-y") && imageSnippet.includes("<img"),
  "HTML do marcador não usa o pivot do modelo");
ok(app.includes("iconAnchor: [size * (Number(model.pivotX)"),
  "âncora do marcador não usa o pivot");
api.AIRCRAFT_MODELS.forEach((m) => {
  ["base", "base512"].forEach((folder) => {
    ok(fs.existsSync(path.join(iconDir, folder, `${m.id}.png`)), `${folder}/${m.id}.png ausente`);
  });
});
ok(!fs.existsSync(path.join(iconDir, "map")) && !fs.existsSync(path.join(iconDir, "mask")),
  "pastas de tint/máscara da versão antiga não foram removidas");
ok(fs.existsSync(path.join(iconDir, "preview.png")), "folha de prévia ausente");
ok(fs.existsSync(path.join(iconDir, "manifest.json")), "manifest de saída ausente");
const outManifest = JSON.parse(fs.readFileSync(path.join(iconDir, "manifest.json"), "utf8"));
ok(outManifest.style === "flat-silhouette", "manifest não declara silhueta chata");
ok(outManifest.models.length === 9, "manifest de saída não tem 9 modelos");
ok(outManifest.models.every((m) => Number.isFinite(m.pivotX) && Number.isFinite(m.pivotY) &&
  m.pivotX > 0.3 && m.pivotX < 0.7 && m.pivotY > 0.2 && m.pivotY < 0.8),
  "pivôs do manifest fora da faixa esperada");

// Modo de teste: amostragem ao longo da rota, com rumo por trecho.
const track = api.trackCumulative([{ lat: 0, lon: 0 }, { lat: 0, lon: 1 }, { lat: 0, lon: 2 }]);
ok(track.length === 3 && track[2] > track[1] && track[1] > 0, "distância acumulada da rota inválida");
const trackPoints = [{ lat: 0, lon: 0 }, { lat: 0, lon: 1 }, { lat: 0, lon: 2 }];
const endSample = api.pointOnTrack(trackPoints, track, track[2]);
ok(Math.abs(endSample.lon) < 1e-6, "amostragem no fim da rota não voltou ao início");
const wrapSample = api.pointOnTrack(trackPoints, track, track[2] + 0.5);
ok(Math.abs(wrapSample.lon) < 0.02, "modo de teste não reiniciou a rota ao fim");

// Ligação com a interface e com a telemetria real.
ok(html.includes('id="aircraft-model-grid"') && html.includes('id="aircraft-palette"') &&
  html.includes('id="m-size"') && html.includes('id="aircraft-preview-light"') &&
  html.includes('id="aircraft-preview-dark"') && html.includes('id="aircraft-spin"'),
  "controles do seletor visual ausentes no HTML");
ok(html.includes('id="aircraft-model-toggle"') && html.includes('id="aircraft-model-current-name"') &&
  /id="aircraft-model-grid"[^>]*\shidden/.test(html) &&
  css.includes(".aircraft-model-current") && css.includes(".aircraft-model-grid[hidden] { display: none; }") &&
  app.includes('grid.hidden = true;') && app.includes('const open = grid.hidden;'),
  "seletor de aeronave deve começar recolhido e expandir a lista ao clicar");
ok(/class="cfg-card cfg-aircraft" id="cfg-card-aeronave"/.test(html) &&
  css.includes(".cfg-tools { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));"),
  "aeronave, vento e FDR devem dividir a mesma linha em três colunas");
ok(html.includes('id="cfg-sim-track"') && html.includes("Modo de teste"),
  "modo de teste não está em Configurações → Avançado");
ok(html.includes('id="cfg-sim-speed"') && html.includes('id="cfg-sim-speed-out"') &&
   html.includes('data-error="simSpeed"') && html.includes("Velocidade do teste") &&
   /min="60" max="12000" step="10" value="480"/.test(html),
  "controle de velocidade do modo de teste ausente em Configurações → Avançado");
ok(!html.includes('id="m-icon"'), "select antigo de ícone ainda presente");
ok(css.includes(".aircraft-model.is-active") && css.includes(".aircraft-swatch.is-active") &&
  css.includes(".aircraft-preview__box--dark"), "estilos de seleção/prévia ausentes");
ok(css.includes("repeat(5, minmax(0, 1fr))"), "seletor não está em grade de 5 colunas só com ícones");
ok(css.includes("transform-origin: var(--pivot-x"), "rotação não usa o pivot do modelo");
const markerCss = css.slice(css.indexOf(".aircraft-marker {"), css.indexOf(".aircraft-marker img"));
ok(!markerCss.includes("filter:") && !markerCss.includes("box-shadow:"),
  "marcador ainda aplica sombra/filtro");
ok((app.includes("heading_true_deg, s.heading_mag_deg, s.track_deg") || (app.includes("heading_true_deg") && app.includes("s.track_deg"))) &&
  app.includes("sim/flightmodel/position/true_psi") && app.includes("PLANE_HEADING_DEGREES_TRUE"),
  "rotação não usa o heading verdadeiro com fallback para ground track");
ok(app.includes("pane: \"simnavAircraftPane\"") && app.includes("pane.style.zIndex = \"900\""),
  "marcador não está em painel próprio acima das outras camadas");
ok(app.includes("aircraft_size: v.size") && app.includes("simulate_track: v.simTrack") &&
  app.includes("simulate_track_speed_kt: v.simSpeed") &&
  app.includes("aircraftPrefsFromConfig(cfg)"), "persistência das novas preferências incompleta");
ok(app.includes("function setSimTrackSpeed(value)") &&
   app.includes("simSpeed) simSpeed.oninput = (e) => setSimTrackSpeed(e.target.value)") &&
   app.includes("const speed = normalizeSimTrackSpeedKt(state.simTrack.speedKt)"),
  "velocidade da aeronave virtual não pode ser ajustada ao vivo");
ok(app.includes("simulate_track_speed_kt: normalizeSimTrackSpeedKt(state.simTrack.speedKt)") &&
   configPy.includes('"simulate_track_speed_kt": 480'),
  "persistMapConfig e o default do backend precisam preservar a velocidade do modo de teste");
ok(app.includes("function setSimTrack(") && app.includes("requestAnimationFrame(simTrackTick)") &&
  app.includes("pointOnTrack(pts, state.simTrack.cumulative"), "simulação da aeronave ausente");
ok(app.includes("function renderAircraftPicker()") && app.includes("applyAircraftIcon();") &&
  app.includes("initAircraftPicker();"), "atualização imediata do ícone ausente");
ok(app.includes("ensureAircraftIcons()") &&
  app.includes("AIRCRAFT_MODELS.map((m) => neutralAircraftUrl(m.id))"),
  "miniaturas neutras dos 9 modelos não são pré-carregadas");

// Cor por modelo: miniaturas fixas, paleta/prévia/marcador só no modelo ativo.
const pickerSnippet = snippetBetween("function renderAircraftPicker()", "function setAircraftPref(");
ok(!pickerSnippet.includes("aircraftIconHtml(id") && !pickerSnippet.includes("thumb.innerHTML") &&
  !pickerSnippet.includes(".aircraft-model__thumb"),
  "renderAircraftPicker ainda recoloriza as miniaturas do seletor");
ok(app.includes("function neutralAircraftUrl(id)") && app.includes("aircraftNeutralCache") &&
  app.includes("data-aircraft-thumb") && app.includes("function refreshAircraftThumbs()"),
  "arte neutra das miniaturas não está implementada");
ok(app.includes("setAircraftColorFor(state.aircraftIcon, partial.color)") &&
  app.includes("function setAircraftColorFor(id, color)") && app.includes("function aircraftColorFor(id)"),
  "paleta não está gravando a cor no modelo ativo");
ok(pickerSnippet.includes("activeColor") && pickerSnippet.includes("aircraftColorFor(state.aircraftIcon)") &&
  app.includes("html: aircraftIconHtml(state.aircraftIcon, aircraftColorFor(state.aircraftIcon), size)"),
  "prévia e marcador não usam a cor do modelo ativo");
ok(app.includes("const url = await tintedAircraftUrl(id, aircraftColorFor(id));"),
  "modelos inativos estão sendo coloridos com a cor do modelo ativo");
ok(app.includes("colorByModel: JSON.stringify(normalizeAircraftColorMap(state.aircraftColorByModel))") &&
  app.includes("aircraft_colors: JSON.parse(v.colorByModel)") &&
  app.includes("aircraft_colors: normalizeAircraftColorMap(state.aircraftColorByModel)"),
  "cor por modelo não é persistida pelo Salvar/persistMapConfig");
ok(css.includes(".aircraft-model__thumb { width: 42px; height: 42px;") &&
  css.includes(".aircraft-model__thumb img") && css.includes(".aircraft-color-hint") &&
  html.includes('class="aircraft-color-hint"') &&
  html.includes('id="aircraft-model-grid"') && !html.includes('id="m-icon"'),
  "miniaturas em 42 px com arte neutra e dica por modelo ausentes");
ok(css.includes(".simnav-aircraft-icon.is-hidden") && css.includes(".simnav-aircraft-icon.is-stale") &&
  app.includes('classList.toggle("is-hidden"') && app.includes('classList.toggle("is-stale"'),
  "estado sem telemetria não tratado");
ok(app.includes("setMarkerRotation(state.aircraft, heading);") &&
  !app.includes("heading - modeAngle()"), "rotação do ícone não pode somar a rotação do mapa");
ok(app.includes("state.simTrack.enabled || lat === null") &&
  app.includes("state.headingDeg = heading;"),
  "telemetria real não pode sobrescrever a aeronave virtual");
ok(app.includes("shortestArcDeg(previous.heading, sample.heading) * 0.25"),
  "virada entre trechos do modo de teste não usa o menor arco");
ok(app.includes("simulate_track: state.simTrack.enabled") &&
  app.includes("aircraft_size: normalizeAircraftSize(state.aircraftSize)"),
  "persistMapConfig não preserva tamanho/modo de teste");

// O ícone só é ancorado na magenta quando está em voo, perto da linha e com
// proa compatível com o trecho. Em solo, no circuito de tráfego ou em desvio
// manual a posição real prevalece; a animação continua suave.
ok(app.includes("const ROUTE_AIRCRAFT_SNAP_NM = 2.5") &&
  app.includes("const ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF = 55") &&
  app.includes("if (s.on_ground) return out;") &&
  app.includes("offNm > ROUTE_AIRCRAFT_SNAP_NM") &&
  app.includes("diff > ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF") &&
  app.includes("state.aircraftCorrectionTarget = {") &&
  app.includes("const AIRCRAFT_CORRECTION_S = 1.5") &&
  app.includes("const AIRCRAFT_CORRECTION_TAU_S = 0.8") &&
  app.includes("Math.exp(-dt / AIRCRAFT_CORRECTION_S)") &&
  app.includes("cv.lat += ((target ? target.lat : 0) - cv.lat) * k") &&
  app.includes("p.lat += (v.lat + cv.lat) * dt") &&
  !app.includes("state.aircraftCorrection = { lat: dLat, lon: dLon }") &&
  !app.includes("t * t * (3 - 2 * t)"),
  "a aeronave precisa ficar na magenta e animar sem reiniciar a correção no pacote");
ok(app.includes("function aircraftRouteAlignment(map, d)") &&
  app.includes("Array.isArray(p) ? p[0]") &&
  app.includes("firstFinite(s.track_deg, s.heading_true_deg, s.heading_mag_deg,") &&
  app.includes("function routeAlignmentForRotation()") &&
  app.includes("alignment.aligned && typeof crabHeadingForRoute === \"function\"") &&
  app.includes("const realHeading = simMode ? fallback") &&
  app.includes("firstFinite(s.track_deg, s.heading_true_deg, s.heading_mag_deg, fallback)") &&
  !app.includes("const crab = typeof crabHeadingForRoute === \"function\" ? crabHeadingForRoute() : null;"),
  "rotação e snap só podem usar a correção de deriva quando a aeronave está na rota");
ok(app.includes("v.lat += (AIRCRAFT_BETA * dLat) / dt") &&
  app.includes("v.lon += (AIRCRAFT_BETA * dLon) / dt") &&
  app.includes("Math.min(5, (now - measAt) / 1000)") &&
  app.includes("const AIRCRAFT_VEL_ALPHA = 1") &&
  app.includes("v.lat += (target.lat - v.lat) * AIRCRAFT_VEL_ALPHA"),
  "GS/track reais guiam a velocidade; β é só fallback e usa o intervalo real");
ok(app.includes("stationary && Number.isFinite(Number(gsKt)) && Number(gsKt) > 1") &&
  app.includes("// Pacote repetido pelo simulador") &&
  app.includes("state.aircraftMeasAt = now;"),
  "pacote repetido com GS positivo não pode zerar a velocidade e parar o ícone");
ok(app.includes("const AIRCRAFT_ANIM_GRACE_MS = 8000") &&
  app.includes("(Date.now() - seen) < AIRCRAFT_ANIM_GRACE_MS"),
  "oscilação curta de conexão não pode congelar a animação");
ok(app.includes("setAircraftSample(lat, lon, chosen, interval, groundSpeed, firstFinite(track, computedTrack))"),
  "GS/track da telemetria não chegam ao interpolador");
ok(app.includes("offNm > AIRCRAFT_TELEPORT_NM"),
  "reposição brusca no simulador não foi tratada como teleporte");
ok(app.includes("map._rawPanBy(delta)") &&
  app.includes('map.fire("moveend")') &&
  app.includes("now - map._simnavFollowSyncAt >= (syncMs || 250)") &&
  !app.includes("state.map.panTo(center, { animate: false })"),
  "seguimento deve deslizar o pane sem viewreset/tiles por quadro");
ok(app.includes("state.map.setView(center, state.map.getZoom(), { animate: true, duration: 0.4 })") &&
  app.includes("panFollowMap(state.map, sample, 250)") &&
  app.includes("now - state.followLastPanAt >= 220"),
  "primeiro enquadramento e mapas extras precisam manter zoom/ritmo");
ok(app.includes("map._simnavFollowCenter") &&
  !app.includes("map._lastCenter = L.latLng(sample.lat, sample.lon)") &&
  app.includes("map._rawPanBy(delta)"),
  "o centro do follow não pode vir do _lastCenter congelado do Leaflet, " +
  "e o pane volta ao deslocamento subpixel contínuo (sem grade de tiles)");
ok(app.includes("state.followCenteredOnce = false") &&
  app.includes("m._simnavFollowCenter = null"),
  "desligar o follow precisa limpar o centro de todos os mapas");
ok(app.includes("Math.abs(delta.x) < 0.02 && Math.abs(delta.y) < 0.02") &&
  app.includes("state.map._simnavFollowCenter = [sample.lat, sample.lon]"),
  "o pane volta ao deslocamento subpixel contínuo; a grade de 1 px é neutralizada por CSS");
ok(app.includes("function recenterFollowAfterZoom(map)") &&
  app.includes("if (!map || !state.follow || !map._loaded || !map._simnavFollowCenter) return;") &&
  app.includes('map.on("zoomend", () => recenterFollowAfterZoom(map));') &&
  !app.includes('map.on("zoomend", () => setFollowAircraft(false))'),
  "zoom não pode destravar o centralizador: só arrastar solta o follow");
ok(app.includes("const shown = aircraftMarkerLatLng(map, d) || d;") &&
  app.includes("followAircraft(shown, true, map);"),
  "o botão de centralizar usa o ícone já ancorado na magenta");
ok(app.includes("state.follow) { hideAiswebPreview(map); return; }"),
  "a prévia WMS da viewport não pode piscar durante o seguimento");
ok(app.includes("keepBuffer: 4,") && !app.includes("FLIGHT_TILE_BUFFER"),
  "buffer de tiles de volta ao padrão da etapa 114 (sem catalogar requisições extras)");
ok(app.includes("const FLIGHT_TILE_PREFETCH_MS = 180") &&
  app.includes("const FLIGHT_TILE_PREFETCH_LEAD_S = 2") &&
  app.includes("const FLIGHT_TILE_PREFETCH_MAX_PX = 2048") &&
  app.includes("function installFlightTilePrefetch(layer)") &&
  app.includes("function prefetchFlightTiles(map, sample)") &&
  app.includes("function scheduleFlightTilePrefetch(map, sample)") &&
  app.includes("scheduleFlightTilePrefetch(map, sample);") &&
  app.includes("setTimeout(() => { if (map._loaded) map.fire(\"moveend\"); }, 0);"),
  "antecipação e moveend precisam sair do quadro do pane para não microtravar o voo");
ok(app.includes("tile._simnavPrefetchUntil > now) tile.current = true") &&
  app.includes("=> layer && layer._simnavFlightPrefetch"),
  "tiles antecipados precisam sobreviver ao moveend no centro real");
ok(app.includes("if (!def.wms && !def.wmsOverlay) {\n    installFlightTilePrefetch(layer);") &&
  !app.includes("underlayLayer"),
  "somente tiles raster recebem antecipação; WMS/sobreposições ficam de fora");
ok(app.includes("state.crabCache") && app.includes("cached.tel === tel") &&
  app.includes("computeCrabHeading()"),
  "heading com correção de deriva precisa ser cacheado por pacote");

// Simulação determinística: 4 s de voo, pacotes a ~400 ms com jitter e ruído.
const abState = {
  aircraftDisplay: null,
  aircraftFrom: null,
  aircraftTarget: null,
  aircraftAnim: null,
  aircraftVelocity: { lat: 0, lon: 0 },
  aircraftCorrectionTarget: null,
  aircraftCorrectionVel: { lat: 0, lon: 0 },
  aircraftFrameAt: 0,
  aircraftMeasAt: 0,
  aircraftPrevMeas: null,
  aircraftRaf: 0,
  aircraftStale: false,
  telemetrySeenAt: 0,
  headingDeg: 0,
  simTrack: { enabled: false },
};
let abNow = 0;
const abCtx = {
  state: abState,
  performance: { now: () => abNow },
  requestAnimationFrame: () => 1,
  applyAircraftDisplay: () => {},
  _haversineNm: (a, b, c, d) =>
    Math.hypot((c - a) * 60, (d - b) * 60 * Math.cos(a * Math.PI / 180)),
  validTelemetryHeading: (v) => v,
  normalizeHeading: api.normalizeHeading,
  shortestArcDeg: api.shortestArcDeg,
  interpolateAircraftSample: api.interpolateAircraftSample,
  firstFinite: api.firstFinite,
};
const abSnippet = snippetBetween("const AIRCRAFT_CORRECTION_S =", "function setAircraftStale(");
vm.runInNewContext(
  abSnippet + "\n;globalThis.__ab = { setAircraftSample, animateAircraft };",
  abCtx
);
const ab = abCtx.__ab;

const TRUE_VEL = (250 * 0.514444) / 111132; // deg/s para 250 kt
let trueLat = 0;
let nextPacket = 400;
let lastPacketAt = 0;
let lastFrame = null;
const steps = [];
ab.setAircraftSample(0, 0, 0, 400, 250, 0);
for (let frame = 16; frame <= 4000; frame += 16) {
  trueLat += TRUE_VEL * 0.016;
  if (frame >= nextPacket) {
    abNow = frame;
    const ruido = (2 / 111132) * Math.sin(frame * 0.137);
    // O app passa o intervalo real entre pacotes; o jitter não pode deixar
    // a animação terminar antes do próximo pacote e parar o ícone.
    const interval = frame - lastPacketAt || 400;
    lastPacketAt = frame;
    ab.setAircraftSample(trueLat + ruido, 0, 0, interval, 250, 0);
    nextPacket = frame + 400 + 50 * Math.sin(frame * 0.031);
    // No teste pacote e quadro caem no mesmo instante; animar com t=0 não
    // move o ícone e contaminaria a contagem de quadros parados.
    continue;
  }
  ab.animateAircraft(frame);
  // O primeiro pacote ainda não chegou: não há interpolação em curso.
  if (frame >= 400) {
    if (lastFrame !== null) steps.push((abState.aircraftDisplay.lat - lastFrame) * 110574);
    lastFrame = abState.aircraftDisplay.lat;
  }
}
const recuos = steps.filter((v) => v < -0.05).length;
const parados = steps.filter((v) => v <= 0.01).length;
const medio = steps.reduce((s, v) => s + v, 0) / steps.length;
const esperado = TRUE_VEL * 110574 * 0.016;
ok(recuos === 0, `aeronave recuou em ${recuos} quadros`);
// Com amostras exatas pode haver um quadro de espera na fronteira do pacote;
// o que não pode é ficar parada por vários quadros seguidos.
ok(parados <= 5, `aeronave parou em ${parados} quadros`);
ok(Math.abs(medio / esperado - 1) < 0.08,
  `velocidade média ${medio.toFixed(2)} m/frame divergiu de ${esperado.toFixed(2)}`);

// Sim pausado: medições iguais não podem fazer o ícone derivar da posição exata.
let pkt = abNow + 400;
for (let i = 0; i < 8; i += 1) {
  abNow = pkt;
  ab.setAircraftSample(trueLat, 0, 0, 400, 0, 0);
  for (let f = 16; f <= 400; f += 16) ab.animateAircraft(pkt + f);
  pkt += 400;
}
ok(Math.abs(abState.aircraftDisplay.lat - trueLat) < 1e-9,
  "sim pausado não ficou na posição exata da telemetria");

console.log(`${checks} checks OK`);
