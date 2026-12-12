// Indicador visual de vento do Mapa ao Vivo: símbolo acima da seta, seta
// giratória e label com direção °M e velocidade kts. Layout e ajustes salvos
// em Configurações (tamanho geral e por elemento, posição, deslocamento e cores).
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

let checks = 0;
function ok(cond, msg) { assert.ok(cond, msg); checks += 1; }

ok((html.match(/id="map-wind"/g) || []).length === 1,
  "indicador deve existir apenas no mapa ao vivo");
ok(html.includes('id="map-wind-arrow"'), "seta giratória ausente");
ok(html.includes('data-wind-arrow'), "seta não pode ser recolorida via SVG original");
ok(html.includes('id="map-wind-dir"'), "linha de direção ausente");
ok(html.includes('id="map-wind-speed"'), "linha de velocidade ausente");
ok(html.includes("assets/icons/icone-vento.svg"), "SVG original do vento ausente");
ok(html.includes("assets/icons/icone-seta.svg"), "SVG original da seta ausente");
ok(html.includes("windmap7"), "cache-bust do indicador ausente");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-vento.svg")),
  "arquivo icone-vento.svg não encontrado");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-seta.svg")),
  "arquivo icone-seta.svg não encontrado");

const block = css.slice(css.indexOf(".map-wind {"), css.indexOf(".map-wind__label {"));
ok(block.includes("--wind-scale: .7"), "tamanho geral padrão ausente");
ok(block.includes("--wind-symbol-scale: .8") && block.includes("--wind-arrow-scale: 1") &&
  block.includes("--wind-label-scale: 1"), "tamanhos ajustáveis por elemento ausentes");
ok(css.includes("transform: scale(var(--wind-symbol-scale))") &&
  css.includes("transform: scale(var(--wind-arrow-scale))") &&
  css.includes("font-size: calc(12px * var(--wind-label-scale))"),
  "símbolo, seta e label não usam escalas independentes");
ok(css.includes('.map-wind[data-position="top-center"] { top: calc(10px + var(--wind-offset-y))'),
  "posição central não sobe para a linha dos aeroportos");
ok(block.includes("--wind-offset-x: 0px") && block.includes("--wind-offset-y: 0px"),
  "deslocamentos livres ausentes");
ok(block.includes("width: calc(96px * var(--wind-scale))") &&
  block.includes("height: calc(74px * var(--wind-scale))"),
  "compose original não escala com o ajuste de tamanho");
ok(!block.includes("background") && !block.includes("border") && !block.includes("box-shadow"),
  "indicador não pode ter cartão, borda ou fundo");
ok(css.includes("background: var(--wind-label-bg)") && css.includes("color: var(--wind-label-color)"),
  "label não usa as cores ajustáveis");
ok(css.includes("left: 51px") && css.includes("top: 28px"),
  "label não está alinhado ao centro da seta");
ok([".map-wind[data-position=\"top-center\"]", ".map-wind[data-position=\"top-line\"]",
  ".map-wind[data-position=\"top-left\"]", ".map-wind[data-position=\"top-right\"]",
  ".map-wind[data-position=\"bottom-left\"]", ".map-wind[data-position=\"bottom-right\"]"]
  .every((selector) => css.includes(selector)), "posições ajustáveis ausentes");

// UI de Configurações e persistência.
ok(html.includes('id="cfg-card-wind"'), "cartão de ajustes do vento ausente");
["wind-position-grid", "wind-arrow-palette", "wind-label-bg-palette",
  "wind-label-text-palette", "wind-size", "wind-size-value",
  "wind-symbol-size", "wind-symbol-size-value",
  "wind-arrow-size", "wind-arrow-size-value",
  "wind-label-size", "wind-label-size-value",
  "wind-offset-x", "wind-offset-x-value", "wind-offset-y", "wind-offset-y-value",
  "wind-reset", "wind-preview"].forEach((id) =>
  ok(html.includes(`id="${id}"`), `controle ${id} ausente`));
ok(app.includes("function initWindPicker()") && app.includes("function renderWindPicker()"),
  "controles do indicador não foram inicializados");
ok(html.includes('id="wind-show-symbol"') && html.includes('id="wind-symbol-size-row"') &&
  html.includes("Mostrar simbologia do vento"),
  "opção de mostrar/ocultar a simbologia do vento está ausente");
ok(app.includes("showSymbol: wi.show_symbol === true") &&
  app.includes("box.dataset.symbol = prefs.showSymbol ? \"on\" : \"off\"") &&
  app.includes("windShowSymbol: !!") &&
  app.includes("show_symbol: !!v.windShowSymbol") &&
  app.includes("showSymbol: !!v.windShowSymbol"),
  "a simbologia opcional não é carregada/salva em config.json");
ok(css.includes('.map-wind[data-symbol="off"] .map-wind__symbol { display: none; }'),
  "simbologia desligada precisa sumir do indicador");
ok(app.includes("state.windIndicator = windPrefsFromConfig(cfg)"),
  "ajustes não são restaurados da configuração");
ok(app.includes("wind_indicator: {") && app.includes("arrow_color: v.windArrowColor") &&
  app.includes("offset_x: v.windOffsetX") && app.includes("offset_y: v.windOffsetY") &&
  app.includes("symbol_size: v.windSymbolSize") && app.includes("arrow_size: v.windArrowSize") &&
  app.includes("label_size: v.windLabelSize"),
  "ajustes não são salvos em config.json");

const start = app.indexOf("function updateMapWindIndicator(");
assert.ok(start >= 0, "função updateMapWindIndicator não encontrada");
let end = app.indexOf("\n}", start);
assert.ok(end > start, "função updateMapWindIndicator não foi fechada");
const fn = app.slice(start, end + 2);

function element() {
  return { style: {}, textContent: "", title: "" };
}
const els = {
  "map-wind": element(),
  "map-wind-arrow": element(),
  "map-wind-dir": element(),
  "map-wind-speed": element(),
};
const ctx = {
  MAP_WIND_ARROW_BASE_DEG: 316,
  MAP_WIND_ARROW_VISUAL_FLIP_DEG: 180,
  fmt: (v) => String(Math.round(Number(v))),
  $: (id) => els[id] || null,
};
vm.createContext(ctx);
vm.runInContext(fn, ctx);

ctx.updateMapWindIndicator(323, 9, "M");
ok(els["map-wind-dir"].textContent === "323° M", "direção deve mostrar a referência do simulador");
ok(els["map-wind-speed"].textContent === "9 kts", "velocidade deve usar kts");
// A ponta visível da seta segue a origem do vento (rótulo "° M"): com o SVG
// em ~316° e o desenho lido ao contrário, a rotação efetiva leva +180°.
ok(els["map-wind-arrow"].style.transform === "rotate(-173deg)",
  `seta não aponta para a origem 323°: ${els["map-wind-arrow"].style.transform}`);
ok(els["map-wind"].title === "Vento: 323° M / 9 kts", "tooltip do vento incorreto");

// MSFS: o valor exibido é o mesmo que o simulador informa (verdadeiro).
ctx.updateMapWindIndicator(206, 6, "T");
ok(els["map-wind-dir"].textContent === "206° T", "MSFS deve manter a direção do simulador (T)");
ok(els["map-wind"].title === "Vento: 206° T / 6 kts", "tooltip do MSFS deve indicar T");

ctx.updateMapWindIndicator(null, null);
ok(els["map-wind-dir"].textContent === "--°", "sem telemetria a direção deve ser --°");
ok(els["map-wind-speed"].textContent === "-- kts", "sem telemetria a velocidade deve ser -- kts");
ok(els["map-wind-arrow"].style.transform === "rotate(0deg)",
  "sem telemetria a seta deve voltar à orientação neutra");
ok(app.includes("updateMapWindIndicator(windDir, windSpeed, windRef)"),
  "indicador não é atualizado com a direção do simulador");
ok(app.includes("function windReferenceLabel(s)") &&
  app.includes("const windRef = windReferenceLabel(s)"),
  "referência T/M do vento ausente");
ok(app.includes("function magneticWindFromTelemetry(s)") &&
  app.includes("const windDirMag = magneticWindFromTelemetry(s)"),
  "equivalente magnético deve continuar disponível no tooltip");
ok(app.includes('setText("hud-wind", hudWind(windDir, windSpeed))'),
  "HUD deve mostrar a mesma direção do simulador");
// Regressão: `updateAdvancedHud` precisa definir `windDir` antes de usar.
// Um `windDir` solto ali lançava ReferenceError a cada pacote e travava
// mapa/avião (o HUD atualizava porque roda antes do erro).
const advanced = app.slice(
  app.indexOf("function updateAdvancedHud("),
  app.indexOf("function applyHudAdvanced(")
);
ok(advanced.includes("const windDir = validTelemetryHeading(s.wind_direction_deg)"),
  "updateAdvancedHud deve definir windDir a partir da telemetria");
ok(advanced.includes("windEl.title = `Vento: ${fmt(windDir, 0)}° ${windRef}"),
  "tooltip do vento deve usar a direção do simulador");
ok(advanced.includes("° M)`") || advanced.includes("° M)"),
  "tooltip deve mostrar o equivalente magnético");
ok(!html.includes("map-wind-btn") && !app.includes("toggleMapWind"),
  "indicador não pode ter botão de ativar/desativar");

// Normalização dos ajustes salvos, executada isoladamente.
const normStart = app.indexOf("function normalizeWindColor(value, fallback)");
const normEnd = app.indexOf("function distanceNm(a, b)");
assert.ok(normStart >= 0 && normEnd > normStart, "normalizadores do vento não encontrados");
const ctx2 = {
  WIND_INDICATOR_SIZE_MIN: 40,
  WIND_INDICATOR_SIZE_MAX: 100,
  WIND_INDICATOR_SIZE_DEFAULT: 70,
  WIND_INDICATOR_FINE_MIN: 50,
  WIND_INDICATOR_FINE_MAX: 150,
  WIND_INDICATOR_FINE_DEFAULT: 100,
  WIND_INDICATOR_SYMBOL_DEFAULT: 80,
  WIND_INDICATOR_OFFSET_MIN: -200,
  WIND_INDICATOR_OFFSET_MAX: 200,
  WIND_INDICATOR_POSITIONS: [
    { id: "top-center" }, { id: "top-line" }, { id: "top-left" },
    { id: "top-right" }, { id: "bottom-left" }, { id: "bottom-right" },
  ],
  WIND_INDICATOR_DEFAULTS: {
    size: 70, position: "top-center", offsetX: 0, offsetY: 0,
    symbolSize: 80, arrowSize: 100, labelSize: 100,
    arrowColor: "#ffa000", labelBg: "#ffa000", labelColor: "#000000",
  },
};
vm.createContext(ctx2);
vm.runInContext(app.slice(normStart, normEnd), ctx2);
ok(ctx2.normalizeWindSize(250) === 100 && ctx2.normalizeWindSize(20) === 40,
  "tamanho geral deve ficar entre 40% e 100%");
ok(ctx2.normalizeWindFineSize(999) === 150 && ctx2.normalizeWindFineSize(10) === 50 &&
  ctx2.normalizeWindFineSize(undefined, 80) === 80,
  "tamanhos por elemento devem ficar entre 50% e 150%");
ok(ctx2.normalizeWindOffset(-999) === -200 && ctx2.normalizeWindOffset(999) === 200,
  "deslocamento deve ficar entre -200 e 200 px");
ok(ctx2.normalizeWindPosition("invalida") === "top-center", "posição inválida deve cair no padrão");
ok(ctx2.normalizeWindColor("zzz", "#ffa000") === "#ffa000", "cor inválida deve cair no padrão");
const saved = ctx2.windPrefsFromConfig({ map: { wind_indicator: {
  size: 70, position: "bottom-right", offset_x: -35, offset_y: 120,
  symbol_size: 65, arrow_size: 120, label_size: 90, show_symbol: true,
  arrow_color: "#FF0000", label_bg: "#00FF00", label_color: "#FFFFFF",
} } });
ok(saved.size === 70 && saved.position === "bottom-right" &&
  saved.offsetX === -35 && saved.offsetY === 120 &&
  saved.symbolSize === 65 && saved.arrowSize === 120 && saved.labelSize === 90 &&
  saved.showSymbol === true &&
  saved.arrowColor === "#ff0000" && saved.labelBg === "#00ff00" &&
  saved.labelColor === "#ffffff", "configuração salva não foi normalizada");
const legacyWind = ctx2.windPrefsFromConfig({ map: { wind_indicator: { size: 70 } } });
ok(legacyWind.showSymbol === false,
  "configuração antiga sem show_symbol deve usar só a seta e o rótulo");

console.log(`map_wind_indicator: ok (${checks} verificações)`);
