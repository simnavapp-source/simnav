const assert = require('assert');
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const app = fs.readFileSync(path.join(root, 'simnav', 'static', 'app.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'simnav', 'static', 'index.html'), 'utf8');
const launcher = fs.readFileSync(path.join(root, 'launcher.py'), 'utf8');

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(app.includes('function applyDefaultFlightDate(') &&
  app.includes('function localIsoDate(') &&
  app.includes('applyDefaultFlightDate();'),
  'a data do voo precisa ser preenchida com o dia local ao abrir o formulário');

ok(app.includes('function focusNextPlanField(') &&
  app.includes('function bindPlanFormNavigation(') &&
  app.includes('ev.key !== "Enter"') &&
  app.includes('bindPlanFormNavigation();'),
  'Enter precisa avançar o foco para o próximo campo do plano');

ok(app.includes('el.id === "route-etd" || el.id === "ofp-flight-date"') &&
  app.includes('focusNextPlanField(el)'),
  'hora de saída e data devem avançar ao serem preenchidas');

ok(app.includes('function appendUserPointToRoute(') &&
  app.includes('isFiniteCoord(latN, lonN) && appendUserPointToRoute(latN, lonN)') &&
  app.includes('coordRouteToken(Number(lat), Number(lon))'),
  'ponto salvo precisa entrar na rota antes de gerar o plano');

ok(html.includes('id="route-user-point-select"') &&
  html.includes('id="route-user-point-add"') &&
  app.includes('function populateRouteUserPointSelect(') &&
  app.includes('function bindRouteUserPoints(') &&
  app.includes('bindRouteUserPoints();'),
  'a tela de criação do plano precisa listar os pontos salvos para inserir na rota');

ok(app.includes('upper[at - 1] === "STAR"') &&
  app.includes('tokens.splice(at, 0, "DCT", token)'),
  'o ponto novo entra antes do STAR/destino, sem quebrar o procedimento');

ok(html.includes('id="conv-value"') && !html.includes('id="conv-value" type="text" inputmode="decimal" autocomplete="off" value="10"'),
  'conversões não devem abrir com o valor 10 preenchido');

ok(app.includes("abbr:'RVSM'") && app.includes('Reduced Vertical Separation Minimum') &&
  app.includes('1.000 ft'),
  'o glossário precisa do verbete RVSM');

ok(launcher.includes('INTRO_HTML') && launcher.includes('SimNav') &&
  !launcher.includes('Carregando aeroportos') &&
  !launcher.includes('Preparando a base'),
  'a abertura deve tocar a vinheta sem texto de carregamento');

ok(app.includes('fromField') && app.includes('focusNextPlanField(fieldEls.input)'),
  'confirmar um aeroporto deve levar o foco ao próximo campo');

const sliceFn = (start, end) => {
  const a = app.indexOf(start);
  return a < 0 ? "" : app.slice(a, app.indexOf(end, a));
};
const insertFns = [
  sliceFn("function insertMapCandidate(candidate, index)", "async function chooseAndInsertPoint"),
  sliceFn("async function insertPointAt(latlng", "function movePoint(index, latlng)"),
  sliceFn("function insertWaypointFromSearch(ident", "function insertGlobalResult(index)"),
];
ok(insertFns.every((fn) => fn.length > 0 && !fn.includes('origem !== "manual"')),
  'adicionar ponto pelo mapa deve funcionar em plano manual, SimBrief ou rota importada');

const applyPlanFn = app.slice(app.indexOf("async function applyPlan(plan)"),
  app.indexOf("async function saveCurrentPlan()"));
ok(applyPlanFn.length > 0 &&
  applyPlanFn.indexOf("planStore.set(plan);") < applyPlanFn.indexOf("ensurePlanFlightData(plan)") &&
  !applyPlanFn.includes("await preparePlanFlightInfo(plan);"),
  'a importação do SimBrief precisa mostrar o plano antes de buscar cartas externas');

console.log(`${checks} checks OK — data, Enter, pontos salvos, conversões, RVSM e abertura.`);
