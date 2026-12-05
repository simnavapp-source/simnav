// Replay do FDR: mapa com linha do tempo, cores por altitude e tabela enxuta.
// Roda sem navegador: `node tests/recorder_playback.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

function extract(name) {
  const start = app.indexOf("function " + name + "(");
  assert.ok(start >= 0, "função " + name + " não encontrada");
  let i = app.indexOf("{", start);
  let depth = 0;
  for (; i < app.length; i += 1) {
    if (app[i] === "{") depth += 1;
    else if (app[i] === "}") {
      depth -= 1;
      if (depth === 0) return app.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não foi fechada");
}

// Trechos do app.js que não dependem do DOM: faixas de altitude e redução da
// tabela. O replay em si foi validado no navegador; aqui garantimos o contrato.
const bandsStart = app.indexOf("const RECORDER_ALT_BANDS = [");
const bandsEnd = app.indexOf("];", bandsStart);
ok(bandsStart >= 0 && bandsEnd > bandsStart, "faixas de altitude do replay ausentes");
const source = [
  app.slice(bandsStart, bandsEnd + 2),
  extract("recorderAltitudeColor"),
  extract("recorderTableSamples"),
  "this.altitudeColor = recorderAltitudeColor;",
  "this.tableSamples = recorderTableSamples;",
].join("\n");
const sandbox = {};
vm.runInNewContext(source, sandbox);

ok(sandbox.altitudeColor(0) === "#6ee7b7", "cor de solo incorreta");
ok(sandbox.altitudeColor(3500) === "#4ade80", "cor de baixa altitude incorreta");
ok(sandbox.altitudeColor(8000) === "#facc15", "cor de subida incorreta");
ok(sandbox.altitudeColor(35000) === "#e879f9", "cor de cruzeiro alto incorreta");
ok(sandbox.altitudeColor(null) === "#6ee7b7", "altitude ausente deveria cair na faixa do solo");

const list = Array.from({ length: 1200 }, (_value, index) => ({ index }));
const reduced = sandbox.tableSamples(list, 500);
ok(reduced.length === 500, "tabela deveria ser reduzida para 500 linhas");
ok(reduced[0].index === 0 && reduced[reduced.length - 1].index === 1199,
  "redução da tabela deve manter o primeiro e o último ponto");
ok(sandbox.tableSamples(list.slice(0, 20), 500).length === 20,
  "tabela pequena não deve perder amostras");

ok(app.includes("id=\"rec-play-map\"") && app.includes("id=\"rec-play-range\""),
  "controles do replay ausentes");
ok(app.includes("function initRecorderPlayback(") && app.includes("function recorderPlaybackTick("),
  "motor do replay ausente");
ok(app.includes("max_samples=2000"), "detalhe do FDR deveria pedir pontos suficientes para o replay");
ok(app.includes("recorderDestroyPlayback") &&
  app.indexOf("recorderDestroyPlayback") < app.indexOf("function closeOfpSheet("),
  "replay deveria ser encerrado ao fechar a folha");
ok(html.includes("fdrplay1"), "cache-bust do replay ausente no index.html");
ok(css.includes(".rec-play__map") && css.includes(".rec-play__legend"),
  "estilos do replay ausentes");

console.log(checks + " checks OK — replay do FDR.");
