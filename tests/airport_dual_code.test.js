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
  source + "\n;globalThis.__f = { airportDisplayCodes, airportCodeList, airportCodeMatches, airportAliasLabel };",
  sandbox
);
const { airportDisplayCodes, airportCodeList, airportCodeMatches, airportAliasLabel } = sandbox.__f;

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

console.log(`${checks} checks OK`);
