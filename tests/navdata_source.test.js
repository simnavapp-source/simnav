// Fonte da base de navegação: LAN/servidor como padrão, importação manual
// para uso offline e aviso de ciclo AIRAC vencido.
//   node tests/navdata_source.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const read = (...parts) => fs.readFileSync(path.join(root, ...parts), "utf8");
const app = read("simnav", "static", "app.js");
const html = read("simnav", "static", "index.html");
const css = read("simnav", "static", "style.css");
const routes = read("simnav", "api", "routes.py");
const main = read("simnav", "main.py");
const config = read("simnav", "config.py");
const imported = read("simnav", "navdata", "imported.py");
const source = read("simnav", "navdata", "source.py");
const gitignore = read(".gitignore");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('id="cfg-card-navsource"') &&
  html.includes('id="cfg-navsrc-import"') &&
  html.includes('id="cfg-navsrc-file"') &&
  html.includes('id="cfg-navsrc-clear"') &&
  html.includes('accept=".dat,.zip"'),
  "cartão de base de navegação/importação ausente nas Configurações");
ok(html.includes("O app usa a base do servidor na rede (PC)") &&
  html.includes("28 dias") &&
  html.includes("não fornece, não vende, não baixa e não redistribui"),
  "texto de LAN, vencimento e responsabilidade do usuário ausente");
ok(app.includes("async function loadNavSource") &&
  app.includes('api("/api/navdata/source")') &&
  app.includes("async function importNavData") &&
  app.includes('api("/api/navdata/import"') &&
  app.includes("async function clearNavData") &&
  app.includes('api("/api/navdata/import/clear"'),
  "ações de verificar/importar/remover a base ausentes");
ok(app.includes("loadNavSource({ notify: true })") &&
  app.includes("loadNavSource({ notify: false })") &&
  app.includes("navSourceState") && app.includes("imported.expired"),
  "aviso automático de base vencida/atualização de fonte ausente");
ok(css.includes(".cfg-navsrc__grid") && css.includes(".cfg-navsrc__warning") &&
  css.includes(".cfg-navsrc.is-expired"),
  "estilos do cartão de base de navegação ausentes");
ok(routes.includes('@router.get("/api/navdata/source")') &&
  routes.includes('@router.post("/api/navdata/import")') &&
  routes.includes('@router.post("/api/navdata/import/clear")'),
  "endpoints da fonte/importação ausentes");
ok(routes.includes("load_effective(navdb, config)") &&
  routes.includes("source_status(") &&
  main.includes("load_effective(navdb, config)"),
  "rotas não usam a resolução LAN × base importada");
ok(imported.includes("def import_navdata") &&
  imported.includes("def imported_state") &&
  imported.includes("def current_cycle") &&
  imported.includes("cycle_end") &&
  imported.includes("MAX_IMPORT_BYTES"),
  "núcleo de importação/ciclo ausente");
ok(source.includes("def load_effective") && source.includes("def source_status") &&
  source.includes("has_simulator_base") && source.includes("imported_active"),
  "resolução da fonte efetiva ausente");
ok(config.includes('"source": "auto"') &&
  config.includes('"import_dir": "navdata/imported"'),
  "configuração padrão da fonte de navegação ausente");
ok(gitignore.includes("navdata/"),
  "a base importada não pode entrar no Git");
ok(fs.existsSync(path.join(root, "tests", "test_navdata_import.py")),
  "testes da importação ausentes");

console.log(`${checks} checks OK · fonte da base de navegação`);
