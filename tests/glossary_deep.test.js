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

// ---------- a IA só responde quando o piloto escolhe ----------
function slice(startMark, endMark) {
  const start = app.indexOf(startMark);
  const end = app.indexOf(endMark, start + 1);
  assert.ok(start >= 0 && end > start, `trecho não encontrado: ${startMark}`);
  return app.slice(start, end);
}
const openFn = slice("function glossaryOpen(item)", "function glossaryClose()");
ok(!openFn.includes("glossaryExplain("),
  "abrir o card não pode consultar a IA sozinho; o piloto escolhe o caminho");
ok(openFn.includes("els.ai.focus()"), "o foco precisa ir para a escolha da consulta");
ok(app.includes("els.ai.addEventListener('click'") &&
  app.includes("els.web.addEventListener('click'"),
  "as duas opções de consulta precisam continuar ligadas");

// ---------- gírias de hangar ----------
ok(app.includes("giria: 'Gíria de hangar'"), "categoria de gíria ausente");
ok(html.includes('data-gcat="giria"'), "filtro de gíria ausente no HTML");
const girias = (app.match(/cat:'giria'/g) || []).length;
ok(girias >= 22, `esperava ao menos 22 gírias, achei ${girias}`);
for (const term of ["Manicaca", "Taquinha", "Manivela", "Pano preto",
  "Perna-de-pau", "Céu de brigadeiro", "Voar no bagaço", "Quebrar a asa",
  "Colado na raiz do capim", "Catrapo", "Sopa", "Sarcófago", "Badeco",
  "Balão", "Bandeirinha", "BIC (horas na caneta)"]) {
  ok(app.includes(`term:'${term}'`), `gíria ausente: ${term}`);
}
ok(app.includes("abbr:'TACA'") && app.includes("term:'Táxi Aéreo Clandestino'") &&
  app.includes("Resolução 472/2018"),
  "TACA precisa ser Táxi Aéreo Clandestino, com a norma da ANAC");
ok(app.includes("term:'Voar no pau / no braço'") && app.includes("term:'Vaca / dar uma vaca'") &&
  app.includes("term:'Galinha / galinhar'") && app.includes("term:'Bater o ferro / pousar chapado'") &&
  app.includes("term:'Cheque / recheque'"),
  "expressões compostas das gírias ausentes");

// ---------- termos técnicos pedidos depois ----------
for (const [abbr, term] of [["GPS", "Global Positioning System"],
  ["TWY", "Taxiway (pista de táxi)"], ["GALLEY", "Galley (cozinha de bordo)"],
  ["CAVAG", "Curso de Aviação Agrícola (CAVAG)"],
  ["PAGA", "Piloto Agrícola Avião (PAGA)"],
  ["PAGH", "Piloto Agrícola Helicóptero (PAGH)"]]) {
  ok(app.includes(`abbr:'${abbr}'`) && app.includes(`term:'${term}'`),
    `termo técnico ausente: ${abbr}`);
}
ok(app.includes("term:'Bird strike (colisão com ave)'"),
  "bird strike precisa continuar no glossário (já existia)");

// ---------- segunda leva: operação, agrícola, formação e cabine ----------
for (const [abbr, term] of [
  ["BELLY", "Pouso de barriga (belly landing)"],
  ["PANE SECA", "Pane seca (fuel exhaustion)"],
  ["PIRATA", "Táxi aéreo pirata"],
  ["RASANTE", "Rasante (voo rasante)"],
  ["DGPS", "Differential GPS (DGPS)"],
  ["CALDA", "Calda (mistura de aplicação)"],
  ["TROLLEY", "Trolley (carrinho de bordo)"],
  ["FINGER", "Finger (passarela de embarque)"],
  ["DEADHEAD", "Deadhead (voar de extra)"],
  ["PERNOITE", "Pernoite (layover)"],
]) {
  ok(app.includes(`abbr:'${abbr}'`) && app.includes(`term:'${term}'`),
    `termo da segunda leva ausente: ${abbr}`);
}
ok(app.includes("abbr:'JUMPSEAT'") &&
  app.includes("term:'Jump seat (assento de tripulação)'") &&
  !app.includes("abbr:'JUMP SEAT'"),
  "jump seat precisa ser um verbete único, buscável com e sem espaço");
ok(app.includes("term:'Balão'") && app.includes("faixa de aplicação") &&
  app.includes("flutuar no flare"),
  "balão precisa trazer o sentido agrícola e a ressalva do flare");
ok(app.includes("term:'Bandeirinha'") && app.includes("DGPS"),
  "bandeirinha precisa citar o DGPS");
ok(app.includes("term:'Táxi aéreo pirata'") && app.includes("Mesmo sentido de TACA"),
  "pirata precisa apontar para o TACA");

console.log(`glossary_deep: ok (${checks} verificações)`);
