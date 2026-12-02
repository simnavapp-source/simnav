// Campo "tipo de aeronave" no perfil: asa fixa / asa rotativa.
// Roda sem Playwright: `node tests/profile_aircraft_type.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(app.includes("// { id, nome, icao, tipoAeronave, padrao"),
  "o schema do perfil não documenta tipoAeronave");
ok(app.includes("const tipoRaw = String((p && p.tipoAeronave)") &&
  app.includes('? "asa-rotativa" : "asa-fixa"'),
  "migração de perfis não normaliza o tipo de aeronave");
ok(app.includes('    tipoAeronave,\n    padrao: !!p.padrao,'),
  "migratePerfilShape não preserva tipoAeronave");
ok(app.includes('for="pf-tipo-aeronave"') && app.includes('id="pf-tipo-aeronave"'),
  "seletor de tipo de aeronave ausente no formulário");
ok(app.includes('<option value="asa-fixa"') && app.includes('<option value="asa-rotativa"') &&
  app.includes(">Asa fixa</option>") && app.includes(">Asa rotativa</option>"),
  "o seletor precisa oferecer asa fixa e asa rotativa");
ok(app.indexOf('id="pf-tipo-aeronave"') < app.indexOf('profileField("pf-nome"'),
  "tipo de aeronave precisa ser o primeiro campo da aba Aeronave");
ok(app.includes('tipoAeronave: val("pf-tipo-aeronave") === "asa-rotativa" ? "asa-rotativa" : "asa-fixa"'),
  "readProfileEditor não lê o seletor com padrão asa fixa");
ok(app.includes('/^asa-(fixa|rotativa)$/.test(p.tipoAeronave)'),
  "validação do editor não aceita apenas os tipos conhecidos");
ok(app.includes("Cartas visuais e corredores de helicóptero"),
  "a lista de perfis não distingue asa rotativa");
ok(app.includes('id="pf-combustivel-tipo"') && app.includes('value="jet"') && app.includes('value="avgas"'),
  "tipo de aeronave não pode substituir o tipo de combustível");
ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "build/cache bust deveria ser painel30");

console.log(`profile_aircraft_type.test.js: ${checks} checks OK`);
