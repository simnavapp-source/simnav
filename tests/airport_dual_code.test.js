// Códigos duplos (ICAO atual x ident antigo do simulador): SBNV/SWNV.
// Roda sem Playwright: `node tests/airport_dual_code.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}
function slice(startMark, endMark) {
  const start = app.indexOf(startMark);
  const end = app.indexOf(endMark, start + 1);
  ok(start >= 0 && end > start, `trecho não encontrado: ${startMark}`);
  return app.slice(start, end);
}

const source = slice("// Um aeródromo pode ter mais de um código", "function renderAirportList(");
const sandbox = { setAirportState: () => {} };
vm.runInNewContext(
  source + "\n;globalThis.__f = { airportDisplayCodes, airportCodeList, airportCodeMatches, airportAliasLabel, airportSearchCode };",
  sandbox
);
const { airportDisplayCodes, airportCodeList, airportCodeMatches, airportAliasLabel, airportSearchCode } = sandbox.__f;

const goiania = {
  ident: "SWNV", icao: "SBNV", gps_code: "SBNV", local_code: "GO0002",
  name: "Aeródromo Nacional de Aviação", city: "Goiânia",
};
const fazenda = {
  ident: "BR-1505", icao: "SWNV", gps_code: "SWNV", local_code: "MS0507",
  name: "Fazenda Baile Airport", city: "Nova Andradina",
};
const normal = { ident: "SBGR", icao: "SBGR", gps_code: "SBGR", local_code: "" };

ok(airportDisplayCodes(goiania).primary === "SBNV",
  "o código ICAO atual (SBNV) deve ser o principal");
ok(airportDisplayCodes(goiania).aliases.join(",") === "SWNV",
  "o ident antigo do simulador precisa continuar visível como alias");
ok(airportAliasLabel(goiania) === "sim SWNV", "alias do simulador identificado na lista");
ok(airportSearchCode(goiania) === "SBNV",
  "a Pesquisar precisa abrir Goiânia pelo ICAO atual, não pelo ident do simulador");
ok(airportSearchCode(fazenda) === "SWNV",
  "a Fazenda Baile precisa abrir pelo ICAO real SWNV");
ok(airportDisplayCodes(normal).aliases.length === 0,
  "aeroporto com um só código não pode ganhar alias falso");

ok(airportCodeMatches(goiania, "SBNV"), "SBNV precisa encontrar Goiânia pelo ICAO atual");
ok(airportCodeMatches(goiania, "SWNV"), "SWNV precisa encontrar Goiânia pelo código do simulador");
ok(airportCodeMatches(fazenda, "SWNV"), "SWNV também precisa encontrar a Fazenda Baile real");
ok(!airportCodeMatches(goiania, "BR-1505"), "código local de outro aeroporto não pode casar");
ok(airportCodeList(goiania).includes("GO0002"), "código local precisa entrar na lista de aliases");

const swMatches = [goiania, fazenda].filter((ap) => airportCodeMatches(ap, "SWNV"));
ok(swMatches.length === 2, "SWNV é ambíguo: precisa devolver os dois aeródromos");
ok([goiania, fazenda].filter((ap) => airportCodeMatches(ap, "SBNV")).length === 1,
  "SBNV não é ambíguo: só Goiânia");

// Contrato da interface: não pode auto-selecionar o primeiro de um código ambíguo.
const searchFn = slice("async function searchAirportField(", "function applyAirportSelection(");
ok(searchFn.includes("const codeMatches = results.filter((ap) => airportCodeMatches(ap, q));") &&
   searchFn.includes("if (codeMatches.length > 1)") &&
   searchFn.includes("airportChoiceNotice(key, q, codeMatches.length)"),
  "código ambíguo precisa abrir a lista e pedir escolha");
ok(!searchFn.includes("results.find((ap) => String(ap.ident)"),
  "não pode mais escolher silenciosamente o primeiro aeroporto do código");
ok(searchFn.includes("pickedCode: q") && app.includes("pickedCode: typed"),
  "a escolha precisa preservar o código que o piloto digitou");
ok(app.includes("ap.icao || ap.ident") && app.includes("sim_ident"),
  "a seleção precisa guardar ICAO atual e ident do simulador");
ok(app.includes("const preferred = /^[A-Z0-9]{4}$/.test(codes.sim)"),
  "o plano deve usar o código de 4 letras que o simulador conhece");
ok(app.includes("dep_icao: orig.icao || orig.ident") &&
   app.includes("dep_sim: orig.sim_ident || orig.ident"),
  "o plano automático precisa guardar os dois códigos");
ok(app.includes("dep_icao: (airportFieldState.orig") &&
   app.includes("dep_sim: (airportFieldState.orig"),
  "o plano manual precisa guardar os dois códigos");
ok(app.includes('"ADEP " + String(plan.dep_sim || plan.dep') &&
   app.includes('String(plan.dep_sim || plan.dep || "")') &&
   app.includes("plan.dep_icao || plan.dep"),
  "FMS/PLN usam o código do simulador e o FPL usa o ICAO atual");
ok(app.includes("plan.dep_icao, plan.dep_sim") &&
   app.includes("plan.arr_icao, plan.arr_sim"),
  "ao carregar um plano salvo os dois códigos precisam voltar para o formulário");

// A Pesquisar (global) é a tela de vida real: mostra o ICAO atual e usa o
// mesmo código para METAR/TAF. SWNV ambíguo não pode virar Fazenda automaticamente.
const globalBox = slice("function createAirportSearchBox(", "function initChartSearch(");
ok(globalBox.includes("const code = airportSearchCode(item)") &&
   globalBox.includes("airportAliasLabel(item)") &&
   globalBox.includes("ap-item__alias"),
  "a lista global precisa mostrar o ICAO atual e o alias do simulador");
ok(globalBox.includes("airportCodeList(it).includes(q) || airportSearchCode(it) === q") &&
   globalBox.includes("exactMatches.length > 1") &&
   globalBox.includes("onAmbiguous"),
  "código ambíguo na Pesquisar precisa pedir escolha, sem auto-selecionar a fazenda");
ok(globalBox.includes("const code = airportSearchCode(item);") &&
   globalBox.includes("if (input && code) { input.value = code; }"),
  "o clique na lista global precisa preencher o ICAO real");
ok(globalBox.includes("nItems.forEach((it) =>") &&
   globalBox.includes("aItems.some((ap) =>") &&
   globalBox.includes("airportCodeList(ap).includes"),
  "o navdata duplicado de Goiânia (SWNV) não pode virar uma terceira opção");
const chartSearch = slice("function initChartSearch()", "function chartProxyUrl(");
ok(chartSearch.includes("const ident = airportSearchCode(item)") &&
   !chartSearch.includes("item.ident || item.icao"),
  "o card da Pesquisar precisa carregar o ICAO real, não o ident do simulador");
ok(app.includes("const displayIdent = airportDisplayCodes(cardCodes).primary || icaoId") &&
   app.includes("if (displayAlias) metaParts.push(displayAlias)") &&
   app.includes('${escHtml(displayIdent)}'),
  "a ficha precisa mostrar SBNV como principal e SWNV como alias");

console.log(`${checks} checks OK`);
