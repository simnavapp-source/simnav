// Regras oficiais de combustível IFR, A+B+C e dia/noite informativo.
// Roda sem Playwright: `node tests/fuel_rules.test.js`.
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

// Seletor visível no planejamento e persistência no plano.
ok(html.includes('id="route-ifr-rule"') && html.includes('id="route-ifr-engine"') &&
   html.includes('id="route-ifr-rule-hint"'),
  "seletor da regra IFR/motor não está no formulário manual");
ok(html.includes('<option value="anac">') && html.includes('<option value="faa">') &&
   html.includes('<option value="easa">') && html.includes('<option value="auto" selected>'),
  "as três regras oficiais e a detecção automática precisam estar disponíveis");
ok(app.includes("ifr_rule: ruleEl && ruleEl.value") &&
   app.includes("ifr_engine: engineEl && engineEl.value") &&
   app.includes('set("route-ifr-rule", plan.ifr_rule') &&
   app.includes('set("route-ifr-engine", plan.ifr_engine'),
  "a escolha da regra precisa sobreviver ao plano e voltar ao formulário");

// Regras oficiais com fonte e data.
ok(app.includes("ANAC RBAC nº 91, Emenda 08, §91.167") &&
   app.includes("RBAC91EMD08.pdf") && app.includes("02/10/2026"),
  "a fonte/date da ANAC não está registrada");
ok(app.includes("14 CFR 91.167(a)") && app.includes("ecfr.gov/current/title-14/part-91/section-91.167") &&
   app.includes("25/11/2026"),
  "a fonte/date da FAA não está registrada");
ok(app.includes("EASA Easy Access Rules Air OPS, Rev. 24") &&
   app.includes("CAT.OP.MPA.181(c)") && app.includes("27/03/2026"),
  "a fonte/date da EASA não está registrada");
ok(app.includes("function detectIfrFuelRuleForEndpoints(") &&
   app.includes('if (iso === "CA" || /^C[A-Z]/.test(code))') &&
   app.includes('if (iso === "MX" || /^M[MX]/.test(code))') &&
   app.includes('if (iso === "GB" || /^EG/.test(code))') &&
   app.includes('if (iso === "CH" || /^LS/.test(code))'),
  "detecção por região ou aviso de aproximação ausente");
ok(app.includes("Regra aproximada") && app.includes("Troque manualmente") &&
   app.includes("Região sem mapeamento exato:"),
  "a aproximação de região precisa avisar e permitir troca manual");
ok(app.includes("notice: dep.notice || arr.notice") &&
   app.includes("Operação internacional: adotada a regra do destino"),
  "a escolha automática internacional precisa registrar o motivo");

// Reserva final e contingência por regra.
ok(app.includes("function ifrReserveMinutesFor(") &&
   app.includes('engineKind === "pistao" ? 45 : 30') &&
   app.includes("return isHelicopter ? 30 : 45"),
  "a reserva final precisa seguir motor/regra, não dia/noite");
ok(app.includes("function ifrContingencyKg(") && app.includes("flow * 5 / 60"),
  "a contingência EASA (maior entre 5% do trip e 5 min) não está implementada");
ok(app.includes("A RBAC 91 §91.167 não prevê percentual de contingência") &&
   app.includes("A 14 CFR 91.167 não fixa percentual de contingência"),
  "as regras ANAC/FAA não podem inventar percentual de contingência");
ok(app.includes("vfr: plan.rules === \"VFR\"") &&
   app.includes("VFR: reserva informada no perfil/piloto; mínimos IFR não aplicados."),
  "os mínimos IFR não podem ser aplicados a um plano VFR");
ok(app.includes("flow * 15 / 60") && app.includes("CAT.OP.MPA.181(c)(4)(ii)"),
  "o mínimo de 15 min sem alternativa da EASA não está implementado");
ok(app.includes("Reserva informada no perfil é maior que o mínimo oficial e foi mantida"),
  "reserva maior informada no perfil precisa ser preservada");

// A+B+C e sincronização com o OFP.
ok(html.includes("A = táxi + trip") && html.includes("B = contingência") &&
   html.includes("C = alternativa + reserva final"),
  "o painel precisa explicar A+B+C");
ok(app.includes("plan.fuelAbc = {") && app.includes("aKg:") &&
   app.includes("bKg:") && app.includes("cKg:"),
  "o plano precisa guardar o detalhamento A+B+C");
ok(app.includes("syncPlanOfpDerived(plan);") &&
   app.includes("plan_ramp: plan.fuel_ramp_kg"),
  "a rampa canônica precisa sincronizar ofp.fuel.plan_ramp");
ok(app.includes('set("ofp-fuel-reserve", plan.fuel_reserve_kg)') &&
   html.includes(">Reserva final</label>"),
  "o campo de reserva precisa ser identificado como reserva final");
ok(app.includes("Number(plan.fuel_alternate_kg || 0)") &&
   app.includes("Number(plan.fuel_reserve_kg || 0) + Number(plan.fuel_extra_kg || 0)"),
  "LDW precisa incluir alternativa, reserva final e extra");

// Dia/noite é só informação; nunca altera a reserva.
ok(app.includes("function ifrDayNightFromTimes(") && app.includes("function ifrDayNightInfo(") &&
   app.includes("sem efeito na reserva IFR"),
  "a informação diurno/noturno não está implementada");
const dayNightBody = app.slice(app.indexOf("function ifrDayNightInfo("), app.indexOf("function renderIfrRuleHint("));
ok(dayNightBody.includes("plan.etd já é instante UTC") &&
   !dayNightBody.includes("origin_tz_offset * 3600000"),
  "ETD em UTC não pode ter o fuso subtraído outra vez");
ok(app.includes("ANAC §91.151 (VFR) cita 30 min de dia e 45 min de noite") &&
   app.includes("§91.167 (IFR) não distingue dia/noite"),
  "os 30/45 min dia/noite precisam ficar claramente ligados ao VFR da ANAC");
ok(app.includes("A reserva final EASA depende do motor") &&
   !app.includes("reserva noturna"),
  "não pode haver reserva por dia/noite inventada no IFR");

// Distância de porta a porta e capacidade: o trecho do meio não pode virar a
// rota inteira, e o necessário precisa ser confrontado com o tanque cadastrado.
ok(app.includes("function routePointsWithAirportEndpoints(") &&
   app.includes("points = tokens.length ? routePointsWithAirportEndpoints(tokens) : [];") &&
   app.includes("function stripRouteEndpoints(") &&
   app.includes("waypoints: stripRouteEndpoints(pts,"),
  "origem e destino confirmados precisam entrar na distância e no navlog");
ok(app.includes("function routeDiagnostics(") && app.includes("routeDiag: routeDiagnostics(result)") &&
   app.includes("Rota incompleta:"),
  "fixos não resolvidos/aerovias não expandidas precisam ficar visíveis no plano");
ok(app.includes("function fuelCapacityHint(") &&
   app.includes("Capacidade no perfil:") && app.includes("requerido:") &&
   app.includes("fuelCapacityHint(plan, false)"),
  "a comparação entre capacidade e rampa necessária precisa aparecer no hint e no OFP");
ok(app.includes("Nível do perfil atípico:") &&
   app.includes("Não use ponto milhar.") &&
   app.includes("15000 para FL150"),
  "altitude atípica salva no perfil precisa ser sinalizada sem sobrescrever o valor");

// Prioridade do piloto e payload zero do traslado.
ok(app.includes("pilotOfpKeysByPlan") && app.includes("function markPilotOfpField(") &&
   app.includes("manualKeys[key]"),
  "edição explícita do piloto precisa ser marcada e preservada");
ok(app.includes("function ferryPayloadForPlan(") && app.includes("payload zero") &&
   app.includes("ferryPayloadForPlan(profile"),
  "payload do traslado precisa ser calculado à parte do perfil salvo");

console.log(`${checks} checks OK`);
