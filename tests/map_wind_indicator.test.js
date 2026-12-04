// Indicador visual de vento do Mapa ao Vivo: símbolo acima da seta, seta
// giratória e label com direção °M e velocidade kts. Layout e ajustes salvos
// em Configurações (tamanho, posição e cores).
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
ok(html.includes("windmap4"), "cache-bust do indicador ausente");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-vento.svg")),
  "arquivo icone-vento.svg não encontrado");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-seta.svg")),
  "arquivo icone-seta.svg não encontrado");

const block = css.slice(css.indexOf(".map-wind {"), css.indexOf(".map-wind__label {"));
ok(block.includes("--wind-scale: .7"), "tamanho padrão reduzido ausente");
ok(block.includes("width: calc(96px * var(--wind-scale))") &&
  block.includes("height: calc(74px * var(--wind-scale))"),
  "compose original não escala com o ajuste de tamanho");
ok(!block.includes("background") && !block.includes("border") && !block.includes("box-shadow"),
  "indicador não pode ter cartão, borda ou fundo");
ok(css.includes("background: var(--wind-label-bg)") && css.includes("color: var(--wind-label-color)"),
  "label não usa as cores ajustáveis");
ok(css.includes("left: 51px") && css.includes("top: 35px"),
  "label não está à direita da seta");
ok([".map-wind[data-position=\"top-center\"]", ".map-wind[data-position=\"top-line\"]",
  ".map-wind[data-position=\"top-left\"]", ".map-wind[data-position=\"top-right\"]",
  ".map-wind[data-position=\"bottom-left\"]", ".map-wind[data-position=\"bottom-right\"]"]
  .every((selector) => css.includes(selector)), "posições ajustáveis ausentes");

// UI de Configurações e persistência.
ok(html.includes('id="cfg-card-wind"'), "cartão de ajustes do vento ausente");
["wind-position-grid", "wind-arrow-palette", "wind-label-bg-palette",
  "wind-label-text-palette", "wind-size", "wind-size-value", "wind-reset",
  "wind-preview"].forEach((id) => ok(html.includes(`id="${id}"`), `controle ${id} ausente`));
ok(app.includes("function initWindPicker()") && app.includes("function renderWindPicker()"),
  "controles do indicador não foram inicializados");
ok(app.includes("state.windIndicator = windPrefsFromConfig(cfg)"),
  "ajustes não são restaurados da configuração");
ok(app.includes("wind_indicator: {") && app.includes("arrow_color: v.windArrowColor"),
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
  fmt: (v) => String(Math.round(Number(v))),
  $: (id) => els[id] || null,
};
vm.createContext(ctx);
vm.runInContext(fn, ctx);

ctx.updateMapWindIndicator(323, 9);
ok(els["map-wind-dir"].textContent === "323° M", "direção deve usar °M");
ok(els["map-wind-speed"].textContent === "9 kts", "velocidade deve usar kts");
ok(els["map-wind-arrow"].style.transform === "rotate(7deg)",
  `seta não aponta para 323°: ${els["map-wind-arrow"].style.transform}`);
ok(els["map-wind"].title === "Vento: 323° M / 9 kts", "tooltip do vento incorreto");

ctx.updateMapWindIndicator(null, null);
ok(els["map-wind-dir"].textContent === "--° M", "sem telemetria a direção deve ser --° M");
ok(els["map-wind-speed"].textContent === "-- kts", "sem telemetria a velocidade deve ser -- kts");
ok(els["map-wind-arrow"].style.transform === "rotate(0deg)",
  "sem telemetria a seta deve voltar à orientação neutra");
ok(app.includes("updateMapWindIndicator(windDirMag, windSpeed)"),
  "indicador não é atualizado junto com o HUD");
ok(app.includes("function magneticWindFromTelemetry(s)") &&
  app.includes("const windDirMag = magneticWindFromTelemetry(s)"),
  "direção do indicador não é convertida para magnética");
ok(!html.includes("map-wind-btn") && !app.includes("toggleMapWind"),
  "indicador não pode ter botão de ativar/desativar");

// Normalização dos ajustes salvos, executada isoladamente.
const normStart = app.indexOf("function normalizeWindColor(value, fallback)");
const normEnd = app.indexOf("function distanceNm(a, b)");
assert.ok(normStart >= 0 && normEnd > normStart, "normalizadores do vento não encontrados");
const ctx2 = {
  WIND_INDICATOR_SIZE_MIN: 45,
  WIND_INDICATOR_SIZE_MAX: 100,
  WIND_INDICATOR_SIZE_DEFAULT: 70,
  WIND_INDICATOR_POSITIONS: [
    { id: "top-center" }, { id: "top-line" }, { id: "top-left" },
    { id: "top-right" }, { id: "bottom-left" }, { id: "bottom-right" },
  ],
  WIND_INDICATOR_DEFAULTS: {
    size: 70, position: "top-center", arrowColor: "#ffa000",
    labelBg: "#ffa000", labelColor: "#000000",
  },
};
vm.createContext(ctx2);
vm.runInContext(app.slice(normStart, normEnd), ctx2);
ok(ctx2.normalizeWindSize(250) === 100 && ctx2.normalizeWindSize(20) === 45,
  "tamanho deve ficar entre 45% e 100%");
ok(ctx2.normalizeWindPosition("invalida") === "top-center", "posição inválida deve cair no padrão");
ok(ctx2.normalizeWindColor("zzz", "#ffa000") === "#ffa000", "cor inválida deve cair no padrão");
const saved = ctx2.windPrefsFromConfig({ map: { wind_indicator: {
  size: 55, position: "bottom-right", arrow_color: "#FF0000",
  label_bg: "#00FF00", label_color: "#FFFFFF",
} } });
ok(saved.size === 55 && saved.position === "bottom-right" &&
  saved.arrowColor === "#ff0000" && saved.labelBg === "#00ff00" &&
  saved.labelColor === "#ffffff", "configuração salva não foi normalizada");

console.log(`map_wind_indicator: ok (${checks} verificações)`);
