// Regras oficiais de combustível IFR, A+B+C e dia/noite informativo.
// Roda sem Playwright: `node tests/fuel_rules.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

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
ok(app.includes("regra aproximada") && app.includes("Troque manualmente") &&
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
ok(app.includes("function vfrReserveMinutesFor(") &&
   app.includes('return dayNight === "diurno" ? 30 : 45;') &&
   app.includes("VFR: reserva final mínima de") &&
   app.includes("Mínimos IFR não aplicados."),
  "VFR precisa ter reserva final de 30 min de dia / 45 min de noite, sem aplicar os mínimos IFR");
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
ok(app.includes("function fuelCapacityStatus(") &&
   app.includes("function fuelCapacityWarningText(") &&
   app.includes("function fuelCapacityWarningChip(") &&
   app.includes("function fuelCapacityHint(") &&
   app.includes("Capacidade no perfil:") && app.includes("requerido:") &&
   app.includes("fuelCapacityHint(plan, false)"),
  "a comparação entre capacidade e rampa necessária precisa aparecer no hint e no OFP");
ok(app.includes("plan-fuel-deficit-chip") && css.includes(".plan-fuel-deficit-chip") &&
   css.includes(".fuel-capacity-alert") &&
   app.includes("NÃO é aprovável") &&
   app.includes("o piloto assume a responsabilidade") &&
   app.includes("Plano gerado, mas não aprovável") &&
   app.includes("missing += fuelCapacityWarningChip(plan)"),
  "déficit de combustível precisa gerar alerta visível, sem bloquear a geração");
ok(app.includes("plan.fuelCalculated = Number(plan.fuel_ramp_kg) > 0;") &&
   app.includes('"route-ifr-rule-hint", "ofp-fuel-rule-hint"'),
  "o alerta só pode aparecer depois do cálculo e precisa sumir ao limpar o plano");
ok(app.includes("function unmarkPilotOfpField(") &&
   app.includes("function resetPlanFuelToAuto(") &&
   app.includes('data-action="fuel-auto"') &&
   app.includes("if (autoAgain) unmarkPilotOfpField(key);"),
  "campo de combustível esvaziado precisa voltar ao automático e zerar o déficit antigo");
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

// Perfil incompleto só por faltar razão de subida/descida não pode descartar
// consumo de cruzeiro, TAS e capacidade já cadastrados.
const applyFuelBody = app.slice(app.indexOf("function applyProfileFuelToPlan("),
  app.indexOf("function refreshPlanPerformanceAndFuel("));
ok(applyFuelBody.includes("const hasProfile = !!prof;") &&
   !applyFuelBody.includes("!prof.incompleto"),
  "perfil incompleto não pode zerar o consumo de cruzeiro");
const perfBody = app.slice(app.indexOf("function manualRoutePerf("),
  app.indexOf("function waypointFromPoint("));
ok(perfBody.includes("if (prof) {") && !perfBody.includes("!prof.incompleto"),
  "manualRoutePerf precisa usar os dados de cruzeiro de qualquer perfil existente");

// Trocar motor/regra/perfil/TAS/horário não pode reler a rota e apagar waypoints.
ok(app.includes("const fuelOnlySettings = new Set(") &&
   app.includes('"route-ifr-engine"') && app.includes('"route-profile"') &&
   app.includes("refreshPlanPerformanceAndFuel(plan);"),
  "campos de combustível/desempenho não podem disparar o rebuild da rota");
ok(app.includes("if (parseFailed)") && app.includes("savedMidPoints.length") &&
   app.includes("os pontos atuais foram mantidos"),
  "falha ao reler a rota não pode substituir os waypoints do piloto");

// Comportamento do cálculo: reserva final de verdade em IFR e VFR.
const vm = require("vm");
function computeFuel(plan, ctx) {
  const start = app.indexOf("// @ifr-fuel-rules-start");
  const end = app.indexOf("// @ifr-fuel-rules-end");
  const sandbox = { console };
  vm.createContext(sandbox);
  vm.runInContext(app.slice(start, end), sandbox);
  return sandbox.computeIfrFuelBreakdown(plan, ctx);
}
const fuelCtx = {
  flowKgH: 30, tasKt: 153, tripKg: 100, taxiKg: 5, altDistanceNm: null,
  contingencyPct: 0, profileReserveKg: 0, extraKg: 0,
  engineKind: "pistao", profileKind: "airplane",
};
const ifrFuel = computeFuel({ rules: "IFR", dep: "SBSP", arr: "SBRJ", ifr_rule: "anac" }, fuelCtx);
ok(ifrFuel.reserveMinutes === 45 && Math.abs(ifrFuel.reserveKg - 22.5) < 0.01 &&
   Math.abs(ifrFuel.rampKg - 127.5) < 0.01,
  "IFR ANAC precisa somar 45 min de reserva final à rampa");
const vfrDay = computeFuel({ rules: "VFR", dep: "SBSP", arr: "SBRJ" },
  { ...fuelCtx, vfr: true, dayNight: "diurno" });
ok(vfrDay.reserveMinutes === 30 && Math.abs(vfrDay.reserveKg - 15) < 0.01 &&
   Math.abs(vfrDay.rampKg - 120) < 0.01,
  "VFR de dia precisa somar 30 min de reserva final");
const vfrNight = computeFuel({ rules: "VFR", dep: "SBSP", arr: "SBRJ" },
  { ...fuelCtx, vfr: true, dayNight: "noturno" });
ok(vfrNight.reserveMinutes === 45 && Math.abs(vfrNight.reserveKg - 22.5) < 0.01,
  "VFR de noite precisa somar 45 min de reserva final");
const vfrUnknown = computeFuel({ rules: "VFR", dep: "SBSP", arr: "SBRJ" },
  { ...fuelCtx, vfr: true });
ok(vfrUnknown.reserveMinutes === 45 && Math.abs(vfrUnknown.reserveKg - 22.5) < 0.01,
  "VFR sem horário precisa usar 45 min (conservador), nunca zero");
const profileBigger = computeFuel({ rules: "VFR", dep: "SBSP", arr: "SBRJ" },
  { ...fuelCtx, vfr: true, dayNight: "diurno", profileReserveKg: 40 });
ok(Math.abs(profileBigger.reserveKg - 40) < 0.01,
  "reserva maior informada no perfil precisa ser preservada");
const manualReserve = computeFuel({ rules: "IFR", dep: "SBSP", arr: "SBRJ", ifr_rule: "anac" },
  { ...fuelCtx, manual: { reserve: 10 } });
ok(Math.abs(manualReserve.reserveKg - 10) < 0.01,
  "reserva digitada pelo piloto continua tendo prioridade");

// Déficit real contra a capacidade do tanque.
function extractFunction(source, name) {
  const start = source.indexOf("function " + name + "(");
  if (start < 0) throw new Error("função " + name + " não encontrada");
  let i = source.indexOf("{", start), depth = 0;
  for (; i < source.length; i += 1) {
    if (source[i] === "{") depth += 1;
    else if (source[i] === "}") {
      depth -= 1;
      if (depth === 0) return source.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não fechada");
}
const capacitySandbox = {
  console,
  activeProfileForPlan: () => ({
    unidade: "kg",
    combustivel: { capacidade: 165, capacidadeKg: 165 },
  }),
};
vm.createContext(capacitySandbox);
vm.runInContext([
  extractFunction(app, "fuelCapacityStatus"),
  extractFunction(app, "profileKg"),
].join("\n"), capacitySandbox);
const deficit = capacitySandbox.fuelCapacityStatus({ fuel_ramp_kg: 180, fuelCalculated: true });
ok(deficit && deficit.over && Math.abs(deficit.deficitKg - 15) < 0.01 &&
   Math.abs(deficit.requiredKg - 180) < 0.01 && Math.abs(deficit.capacityKg - 165) < 0.01,
  "rota acima da capacidade precisa calcular o déficit (180 kg - 165 kg = 15 kg)");
const spare = capacitySandbox.fuelCapacityStatus({ fuel_ramp_kg: 120, fuelCalculated: true });
ok(spare && !spare.over && Math.abs(spare.marginKg - 45) < 0.01,
  "rota dentro da capacidade precisa calcular a folga");
ok(capacitySandbox.fuelCapacityStatus({ fuel_ramp_kg: 0, fuelCalculated: true }) === null,
  "sem rampa calculada não pode inventar déficit");
ok(capacitySandbox.fuelCapacityStatus({ fuel_ramp_kg: 180 }) === null,
  "sem cálculo de combustível o alerta não pode aparecer");
ok(capacitySandbox.fuelCapacityStatus({
  fuel_ramp_kg: 180, fuel_trip_kg: 150, total_distance_nm: 548,
  fuelAbc: { aKg: 150, bKg: 0, cKg: 30, extraKg: 0, rampKg: 180 },
})?.over === true,
  "plano antigo com A/B/C e distância continua reconhecido como calculado");

// RV-10: 825 mi = 717 NM a 75%, não 825 NM a 55%. O fluxo antigo (30 kg/h)
// subestimava a rota; o derivado correto fica em ~39 kg/h.
const flowSandbox = { console };
vm.createContext(flowSandbox);
vm.runInContext(extractFunction(app, "vansDerivedFuelFlowKgH"), flowSandbox);
const rv10 = { cruise75Mph: 197, rangeMi: 825, rangeNm: 717, fuelGal: 60 };
const derivedFlow = flowSandbox.vansDerivedFuelFlowKgH(rv10, 164);
ok(derivedFlow > 38.5 && derivedFlow < 39.5,
  "RV-10: 825 mi (717 NM) a 171 kt precisa derivar ~39 kg/h, não 30 kg/h");
ok(548 / 153 * derivedFlow + derivedFlow * 45 / 60 > 165,
  "rota de 548 NM a 153 kt com reserva de 45 min precisa estourar os 165 kg");
ok(app.includes("rangeMi: 825") && app.includes("rangeNm: 717") &&
   app.includes("75% a 8.000 ft") && app.includes("vans_fuel_flow_correction"),
  "a correção do fluxo do RV-10 e a migração do perfil antigo precisam ficar registradas");

// Aplicar nível não pode reler a rota (e apagar waypoints) nem deixar o OFP no
// nível antigo.
ok(app.includes('"route-ifr-rule", "route-ifr-engine", "route-level"') &&
   app.includes('"route-ifr-rule", "route-ifr-engine", "route-level"].forEach'),
  "o nível precisa estar na lista de ajustes que só recalculam desempenho");
ok(app.includes("Nível não muda a geometria") &&
   app.includes("initial_altitude: altitudeFt") &&
   app.includes("row.altitude_feet = altitudeFt"),
  "aplicar nível precisa atualizar o resumo e o navlog sem refazer a rota");
ok(app.includes("!parsedMid.length && currentMid.length") &&
   app.includes("(routeUnchanged || !routeText)") &&
   app.includes("Waypoints preservados"),
  "waypoints existentes precisam sobreviver a uma releitura que só devolve os aeroportos");
ok(app.includes("function refreshMigratedPlanFuel(") &&
   app.includes("cfgState.profileFuelMigrated") &&
   app.includes("refreshMigratedPlanFuel();"),
  "o plano já salvo precisa ser recalculado quando o fluxo do perfil é corrigido");

// Pesos: OEW do perfil, payload pelos componentes e ZFW = OEW + payload.
// Não pode somar carga/bagagem duas vezes (antes o ZFW fazia OEW+payload+cargo+bag).
const weightSandbox = {
  console,
  activeProfileForPlan: () => ({
    unidade: "kg",
    pesos: { oew: 900, paxWgt: 84, bagWgt: 20, maxCargo: 300 },
  }),
};
vm.createContext(weightSandbox);
vm.runInContext([
  extractFunction(app, "profileKg"),
  extractFunction(app, "profilePaxWeightKg"),
  extractFunction(app, "planPayloadComponents"),
  extractFunction(app, "applyPlanWeights"),
].join("\n"), weightSandbox);
const emptyWeights = weightSandbox.applyPlanWeights({ pax_count: null }, { init: true });
ok(emptyWeights.oew_kg === 900 && emptyWeights.payload_kg === 0 && emptyWeights.zfw_kg === 900,
  "plano novo precisa iniciar com OEW do perfil, payload zero e ZFW = OEW");
const loadedWeights = weightSandbox.applyPlanWeights({
  pax_count: 2, bag_kg: 20, cargo_kg: 15,
  fuel_ramp_kg: 120, fuel_taxi_kg: 5, fuel_alternate_kg: 10,
  fuel_reserve_kg: 20, fuel_extra_kg: 5,
}, { init: true, recomputePayload: true });
ok(loadedWeights.payload_kg === 203 && loadedWeights.zfw_kg === 1103,
  "payload = 2×84 + 20 + 15 = 203 kg e ZFW = 900 + 203 = 1103 kg");
ok(loadedWeights.tow_kg === 1218 && loadedWeights.ldw_kg === 1138,
  "TOW = ZFW + rampa - táxi e LDW = ZFW + alternativa + reserva + extra");
const cargoOnly = weightSandbox.applyPlanWeights({ cargo_kg: 15 }, { init: true, recomputePayload: true });
ok(cargoOnly.payload_kg === 15 && cargoOnly.zfw_kg === 915,
  "carga de 15 kg sem PAX precisa virar payload de 15 kg (ZFW = 915 kg)");
const pilotPayload = weightSandbox.applyPlanWeights({
  payload_kg: 250, pax_count: 2, bag_kg: 20, cargo_kg: 15,
  fuelManualKeys: { payload_kg: true },
}, { init: true, recomputePayload: true });
ok(pilotPayload.payload_kg === 250 && pilotPayload.zfw_kg === 1150,
  "payload digitado pelo piloto não pode ser recalculado pelos componentes");
const typedZfw = weightSandbox.applyPlanWeights({
  zfw_kg: 1100, fuelManualKeys: { zfw_kg: true },
}, { derivePayloadFromZfw: true });
ok(typedZfw.zfw_kg === 1100 && typedZfw.payload_kg === 200,
  "ZFW digitado pelo piloto precisa deduzir o payload do OEW");
ok(app.includes("applyPlanWeights(plan, {") &&
   app.includes("init: true, recomputePayload: true") &&
   app.includes("recomputePayload: !!weightKeys[key]") &&
   app.includes("derivePayloadFromZfw: key === \"zfw_kg\" && !autoAgain") &&
   app.includes('set("ofp-oew", plan.oew_kg)') &&
   app.includes('set("ofp-payload", plan.payload_kg)'),
  "montagem do plano e edição de PAX/bagagem/carga/ZFW precisam recalcular os pesos");
ok(!app.includes("+ (isFinite(cargo) ? cargo : 0) + (isFinite(bag) ? bag : 0)"),
  "ZFW não pode somar carga/bagagem de novo depois do payload");

// Alternativa: sem rota publicada, a distância direta destino→alternativa precisa
// alimentar o combustível ANAC/FAA (antes ficava zero).
const altSandbox = { console };
vm.createContext(altSandbox);
vm.runInContext([
  extractFunction(app, "_haversineNm"),
  extractFunction(app, "isFiniteCoord"),
  extractFunction(app, "calcAlternateDistanceNm"),
  extractFunction(app, "alternateDistanceIsDirect"),
].join("\n"), altSandbox);
const directAlt = altSandbox.calcAlternateDistanceNm({
  destination_lat: 0, destination_lon: 0, alternate_lat: 0, alternate_lon: 1,
});
ok(Math.abs(directAlt - 60) < 1.5,
  "alternativa sem rota publicada precisa usar a distância direta (1° ≈ 60 NM)");
ok(altSandbox.alternateDistanceIsDirect({}) === true &&
   altSandbox.alternateDistanceIsDirect({ alternate_route: { fixes: [
     { lat: 0, lon: 0 }, { lat: 0, lon: 1 }] } }) === false,
  "a nota de linha reta só pode aparecer quando não há rota publicada");
ok(app.includes("Alternativa calculada em linha reta destino→alternativa") &&
   app.includes("altDirect: alternateDistanceIsDirect(plan)"),
  "o OFP precisa informar quando a alternativa foi calculada em linha reta");

console.log(`${checks} checks OK`);
