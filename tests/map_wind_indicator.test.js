// Indicador visual de vento no mapa ao vivo: mesma leitura do HUD e seta girada.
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
ok(html.includes('id="map-wind"'), "indicador de vento ausente no mapa ao vivo");
ok(html.includes('id="map-wind-arrow"'), "seta giratória ausente");
ok(html.includes('id="map-wind-label"'), "label do vento ausente");
ok(html.includes("assets/icons/wind-map.svg"), "ícone fixo de vento ausente");
ok(html.includes("assets/icons/wind-arrow-map.svg"), "ícone da seta ausente");
ok(html.includes("windmap2"), "cache-bust do indicador ausente");
ok(css.includes(".map-wind__arrow { transform-origin"), "rotação da seta ausente no CSS");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "wind-map.svg")),
  "arquivo wind-map.svg não encontrado");
ok(fs.existsSync(path.join(root, "simnav", "static", "assets", "icons", "wind-arrow-map.svg")),
  "arquivo wind-arrow-map.svg não encontrado");

const start = app.indexOf("function updateMapWindIndicator(");
assert.ok(start >= 0, "função updateMapWindIndicator não encontrada");
let end = app.indexOf("\n}", start);
assert.ok(end > start, "função updateMapWindIndicator não foi fechada");
const fn = app.slice(start, end + 2);

const classes = {};
function element() {
  return { classList: { toggle: (n, on) => { classes[n] = !!on; } }, style: {}, textContent: "", title: "" };
}
const els = { "map-wind": element(), "map-wind-arrow": element(), "map-wind-label": element() };
const ctx = {
  MAP_WIND_ARROW_BASE_DEG: 316,
  fmt: (v) => String(Math.round(Number(v))),
  hudWind: (d, s) => (d === null || s === null ? "--" : `${d}/${s}`),
  $: (id) => els[id] || null,
};
vm.createContext(ctx);
vm.runInContext(fn, ctx);

ctx.updateMapWindIndicator(312, 15);
ok(els["map-wind-label"].textContent === "312/15", "label não usa o valor do HUD");
ok(els["map-wind-arrow"].style.transform === "rotate(-4deg)",
  `seta não aponta para 312°: ${els["map-wind-arrow"].style.transform}`);
ok(classes["no-data"] === false, "indicador marcado sem dados com vento válido");
ok(els["map-wind"].title === "Vento: 312° / 15 kt", "tooltip do vento incorreto");

ctx.updateMapWindIndicator(null, null);
ok(els["map-wind-label"].textContent === "--", "sem telemetria o label deve ser --");
ok(classes["no-data"] === true, "sem telemetria o indicador deve ficar atenuado");
ok(app.includes("updateMapWindIndicator(windDir, windSpeed)"),
  "indicador não é atualizado junto com o HUD");

console.log(`map_wind_indicator: ok (${checks} verificações)`);
