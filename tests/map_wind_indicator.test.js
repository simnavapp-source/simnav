// Indicador visual de vento do Mapa ao Vivo: símbolo acima da seta, seta
// giratória e label laranja com direção °M e velocidade kts.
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
ok(html.includes('id="map-wind-dir"'), "linha de direção ausente");
ok(html.includes('id="map-wind-speed"'), "linha de velocidade ausente");
ok(html.includes("assets/icons/icone-vento.svg"), "SVG original do vento ausente");
ok(html.includes("assets/icons/icone-seta.svg"), "SVG original da seta ausente");
ok(html.includes("windmap3"), "cache-bust do indicador ausente");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-vento.svg")),
  "arquivo icone-vento.svg não encontrado");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "icone-seta.svg")),
  "arquivo icone-seta.svg não encontrado");

const block = css.slice(css.indexOf(".map-wind {"), css.indexOf(".map-wind__label {"));
ok(block.includes("width: 96px") && block.includes("height: 74px"),
  "dimensões do indicador fora da referência");
ok(!block.includes("background") && !block.includes("border") && !block.includes("box-shadow"),
  "indicador não pode ter cartão, borda ou fundo");
ok(css.includes("background: #ffa000"), "fundo laranja do label ausente");
ok(css.includes("left: 51px") && css.includes("top: 35px"),
  "label não está à direita da seta");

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

console.log(`map_wind_indicator: ok (${checks} verificações)`);
