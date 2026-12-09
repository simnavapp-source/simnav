// Glossário com pesquisa avançada: card clicável, definição completa,
// explicação pela IA (Marina) e pesquisa na web como alternativa.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(app.includes('data-glossary-index="'), "card do glossário não é clicável");
ok(app.includes('role="button" tabindex="0"'), "card do glossário sem acessibilidade de botão");
ok(app.includes("function glossaryOpen(item)") &&
  app.includes("function glossaryExplain(item)"),
  "pesquisa avançada do glossário ausente");
ok(app.includes("/api/glossary/explain"), "endpoint de explicação do glossário ausente");
ok(app.includes("function glossaryWebUrl(item)") &&
  app.includes("https://www.google.com/search?q="),
  "pesquisa na web do glossário ausente");
ok(app.includes("window.open(glossaryWebUrl(glossaryCurrentItem), '_blank', 'noopener')"),
  "pesquisa na web precisa abrir em nova aba");
ok(app.includes("Consultando a IA") && app.includes("Pesquisa com IA indisponível agora"),
  "estado de carregamento/erro da IA ausente");
ok(app.includes("item.abbr") && app.includes("item.def") && app.includes("category:"),
  "contexto do termo não é enviado à IA");
ok(css.includes(".glossary-modal") && css.includes(".glossary-item__more") &&
  css.includes(".glossary-item:hover"),
  "estilo da pesquisa avançada do glossário ausente");
ok(html.includes("glossary-list"), "lista do glossário ausente");

console.log(`glossary_deep: ok (${checks} verificações)`);
