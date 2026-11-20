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
  "normalizeAircraftColorMap, normalizeHeading, shortestArcDeg, interpolateAircraftSample, " +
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
  "executiva e executiva leve não são arquivos distintos do conjunto de 9 ícones");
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
ok(html.includes('id="cfg-sim-track"') && html.includes("Modo de teste"),
  "modo de teste não está em Configurações → Avançado");
ok(!html.includes('id="m-icon"'), "select antigo de ícone ainda presente");
ok(css.includes(".aircraft-model.is-active") && css.includes(".aircraft-swatch.is-active") &&
  css.includes(".aircraft-preview__box--dark"), "estilos de seleção/prévia ausentes");
ok(css.includes("repeat(4, minmax(0, 1fr))"), "seletor não está em grade 4×2");
ok(css.includes("transform-origin: var(--pivot-x"), "rotação não usa o pivot do modelo");
const markerCss = css.slice(css.indexOf(".aircraft-marker {"), css.indexOf(".aircraft-marker img"));
ok(!markerCss.includes("filter:") && !markerCss.includes("box-shadow:"),
  "marcador ainda aplica sombra/filtro");
ok(app.includes("heading_true_deg, s.track_deg, s.heading_mag_deg") &&
  app.includes("sim/flightmodel/position/true_psi") && app.includes("PLANE_HEADING_DEGREES_TRUE"),
  "rotação não usa o heading verdadeiro com fallback para ground track");
ok(app.includes("pane: \"simnavAircraftPane\"") && app.includes("pane.style.zIndex = \"900\""),
  "marcador não está em painel próprio acima das outras camadas");
ok(app.includes("aircraft_size: v.size") && app.includes("simulate_track: v.simTrack") &&
  app.includes("aircraftPrefsFromConfig(cfg)"), "persistência das novas preferências incompleta");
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
ok(css.includes(".aircraft-model__thumb { width: 48px; height: 48px;") &&
  css.includes(".aircraft-model__thumb img") && css.includes(".aircraft-color-hint") &&
  html.includes('class="aircraft-color-hint"') &&
  html.includes('id="aircraft-model-grid"') && !html.includes('id="m-icon"'),
  "miniaturas em 48 px com arte neutra e dica por modelo ausentes");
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

console.log(`${checks} checks OK`);
