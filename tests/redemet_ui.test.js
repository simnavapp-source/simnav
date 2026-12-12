// Integração REDEMET: fonte primária no Brasil, fallback e chave fora do Git.
// Roda sem navegador: `node tests/redemet_ui.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const read = (name) => fs.readFileSync(path.join(root, name), "utf8");
const app = read("simnav/static/app.js");
const weather = read("simnav/weather.py");
const config = read("simnav/config.py");
const html = read("simnav/static/index.html");
const gitignore = read(".gitignore");
const readme = read("README.md");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(weather.includes("REDEMET_BASE = \"https://api-redemet.decea.mil.br\""),
  "a URL base da REDEMET precisa estar definida no backend");
ok(weather.includes("/mensagens/metar/{icao}") && weather.includes("/mensagens/taf/{icao}"),
  "os endpoints de METAR e TAF precisam existir");
ok(weather.includes("\"X-Api-Key\": key") && weather.includes("REDEMET_API_KEY"),
  "a chave precisa ir no header e poder vir de variável de ambiente");
ok(weather.includes("_is_brazil_icao(icao)") && weather.includes("REDEMET_BRAZIL_PREFIXES"),
  "a REDEMET precisa valer somente para ICAOs brasileiros");
ok(weather.includes("result[\"source\"] = \"REDMET\"") &&
  weather.includes("\"source\": metar_data.get(\"source\")"),
  "o backend precisa devolver a fonte usada");
ok(config.includes("\"redemet\": {") &&
  /"redemet":\s*\{[^}]*"enabled": True[^}]*\}/.test(config) &&
  !/"redemet":\s*\{[^}]*api_key/.test(config),
  "o config padrão não pode conter chave de API");
ok(gitignore.includes("/config.local.json"),
  "config.local.json precisa ser ignorado pelo Git");
ok(app.includes("function weatherSourceName(value)") &&
  app.includes("key === \"redemet\"") && app.includes("return \"REDMET\""),
  "a interface precisa converter a fonte para o rótulo REDMET");
ok(app.includes("Fonte: ${escHtml(sourceText)}") &&
  app.includes("weatherSourceName(taf?.source || payload?.source || metar?.source)"),
  "a fonte precisa aparecer no METAR decodificado, inclusive quando TAF usa fallback");
ok(app.includes("weatherSourceName(weather.source || metar.source)") &&
  app.includes("ap-wx-source"),
  "a fonte precisa aparecer também no card da Pesquisar");
ok(html.includes("redemet2") && !html.includes("redemet1"),
  "o cache-bust da integração REDEMET ausente");
ok(readme.includes("REDEMET_API_KEY") && readme.includes("config.local.json"),
  "o README precisa explicar onde guardar a chave sem versioná-la");

console.log(`${checks} checks OK`);
