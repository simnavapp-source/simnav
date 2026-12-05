// Envio do plano para VATSIM e IVAO: o FPL ICAO bruto da VATSIM e o objeto
// base64 da IVAO precisam sair dos mesmos dados do plano, sem inventar campos.
// Roda sem Playwright: `node tests/network_flightplan.test.js`.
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

function extract(name) {
  const start = app.indexOf("function " + name + "(");
  assert.ok(start >= 0, "função " + name + " não encontrada");
  let i = app.indexOf("{", start);
  let depth = 0;
  for (; i < app.length; i += 1) {
    if (app[i] === "{") depth += 1;
    else if (app[i] === "}") {
      depth -= 1;
      if (depth === 0) return app.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não foi fechada");
}

const names = [
  "normIcaoCode",
  "isFiniteCoord", "coordRouteToken", "isVfrPlan", "isCoordinatePlanIdent",
  "isLocalPlanWaypoint", "routeTokenForPlanRules", "localRouteCoordMap",
  "routeForFlightPlan", "cleanRouteForSimbrief", "planToRouteText",
  "normalizeFlightPlanShape",
  "networkFlightPlanCallsign", "networkFlightRules", "networkFlightType",
  "networkAircraftType", "networkWakeCategory", "splitIcaoEquipmentCode",
  "networkEquipment", "networkFlightDate", "networkDepartureTime",
  "networkDateOfFlight", "networkDurationMinutes", "networkEetMinutes",
  "networkEnduranceMinutes", "networkSection18Item", "networkSection18", "networkSpeedLevel",
  "networkRouteForFpl", "networkHHMM", "buildNetworkFlightPlan",
  "buildVatsimRawFpl", "vatsimExportUrl", "base64Utf8", "ivaoExportUrl",
  "openNetworkFlightPlan",
];

let profile = {
  icao: "A320",
  unidade: "kg",
  cruzeiro: { ktas: 450, consumoHora: 2400 },
  simbrief: {
    wtc: "M",
    equip: "SDE2E3FGHIRWY",
    transponder: "LB1",
    pbn: "B2",
    per: "C",
    flight_type: "S",
    extrarmk: "TCAS",
  },
};

const ctx = {
  Map,
  console,
  URLSearchParams,
  TextEncoder,
  btoa,
  routeTokenForWaypoint: (w) => String((w && w.ident) || "").trim(),
  activeProfileForPlan: () => profile,
  effectiveManualTas: () => 450,
  showActionToast: () => {},
  window: { open: () => null },
  planStore: { value: null },
  ensureManualOfp: () => {},
  document: { getElementById: () => null },
};
vm.createContext(ctx);
vm.runInContext(names.map(extract).join("\n"), ctx);

const plan = {
  id: "network_test",
  flight_number: "NAV123",
  dep: "SBGR", arr: "SBSP", alt: "SBKP",
  dep_icao: "SBGR", arr_icao: "SBSP", alt_icao: "SBKP",
  rules: "IFR", cruise_fl: 350, cruise_alt: 35000,
  aircraft_reg: "PR-ABC", operator: "NAV",
  etd: "2026-12-03T13:45:00Z",
  route: "SBGR SID ABC UZ31 SBSP STAR",
  waypoints: [
    { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
    { ident: "ABC", lat: -22.5, lon: -46.0, via: "UZ31" },
    { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
  ],
  ofp: {
    aircraft_info: { icaocode: "A320", reg: "PRABC" },
    times: { est_time_enroute: "02:10:00", endurance: "03:25:00" },
    fuel: { plan_ramp: 8000, avg_fuel_flow: 2400 },
    weights: { pax_count: 150 },
    summary: { route_distance: 180 },
  },
};

// VATSIM: FPL ICAO em uma linha, com autonomia HHMM.
const vatsimUrl = ctx.vatsimExportUrl(plan);
const vatsim = new URL(vatsimUrl);
ok(vatsim.origin + vatsim.pathname === "https://my.vatsim.net/pilots/flightplan",
  "URL da VATSIM incorreta: " + vatsimUrl);
ok(vatsim.searchParams.get("fuel_time") === "0325",
  "fuel_time da VATSIM deveria vir da autonomia: " + vatsim.searchParams.get("fuel_time"));
// A tela atual do myVATSIM usa campos próprios de altitude (pés) e TAS.
ok(vatsim.searchParams.get("altitude") === "35000",
  "altitude da VATSIM deveria vir em pés: " + vatsim.searchParams.get("altitude"));
ok(vatsim.searchParams.get("speed") === "450",
  "TAS da VATSIM deveria ser o cruzeiro: " + vatsim.searchParams.get("speed"));
const expectedRaw = "(FPL-NAV123-IS -A320/M-SDE2E3FGHIRWY/LB1 -SBGR1345 " +
  "-N0450F350 ABC UZ31 -SBSP0210 SBKP -PBN/B2 DOF/261203 REG/PRABC OPR/NAV PER/C RMK/TCAS)";
assert.strictEqual(vatsim.searchParams.get("raw"), expectedRaw);
checks += 1;

// IVAO: JSON em base64 no parâmetro flightPlan.
const ivaoUrl = ctx.ivaoExportUrl(plan);
ok(ivaoUrl.startsWith("https://fpl.ivao.aero/flight-plans/create?flightPlan="),
  "URL da IVAO incorreta: " + ivaoUrl);
const encoded = decodeURIComponent(ivaoUrl.split("flightPlan=")[1]);
const ivao = JSON.parse(Buffer.from(encoded, "base64").toString("utf8"));
assert.deepStrictEqual(ivao, {
  callsign: "NAV123",
  flightRules: "I",
  flightType: "S",
  aircraftNumber: 1,
  aircraftId: "A320",
  aircraftWakeTurbulence: "M",
  aircraftEquipments: ["S", "D", "E2", "E3", "F", "G", "H", "I", "R", "W", "Y"],
  aircraftTransponderTypes: ["L", "B1"],
  departureId: "SBGR",
  departureTime: 49500,
  cruisingSpeedType: "N",
  cruisingSpeed: 450,
  altitudeType: "F",
  altitude: 350,
  route: "ABC UZ31",
  arrivalId: "SBSP",
  eet: 7800,
  alternativeId: "SBKP",
  alternative2Id: null,
  remarks: "PBN/B2 DOF/261203 REG/PRABC OPR/NAV PER/C RMK/TCAS",
  endurance: 12300,
  pob: 150,
});
checks += 1;

// Item 10 completo ("M-SDFGIRY/S") não pode duplicar wake/transponder.
const parts = ctx.networkEquipment(plan, {
  simbrief: { equip: "M-SDFGIRY/S", transponder: "" },
});
ok(parts.equip === "SDFGIRY" && parts.transponder === "S",
  "item 10 do SimBrief não foi separado: " + JSON.stringify(parts));
assert.deepStrictEqual(JSON.parse(JSON.stringify(ctx.splitIcaoEquipmentCode("SDE2E3FGHIRWY"))),
  ["S", "D", "E2", "E3", "F", "G", "H", "I", "R", "W", "Y"]);
checks += 1;

// VFR: altitude vira A (centenas de pés), pontos locais viram coordenada e
// origem/destino não aparecem no campo de rota.
const vfr = JSON.parse(JSON.stringify(plan));
vfr.rules = "VFR";
vfr.cruise_fl = null;
vfr.cruise_alt = 3500;
vfr.route = "SBGR DCT 2330.000S04636.000W DCT SBSP";
vfr.waypoints = [
  { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
  { ident: "2330.000S04636.000W", lat: -23.5, lon: -46.6, via: "DCT", type: "USER" },
  { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
];
const vfrData = ctx.buildNetworkFlightPlan(vfr);
ok(vfrData.level === "A035", "nível VFR deveria ser A035: " + vfrData.level);
ok(vfrData.route === "233000S0463600W", "ponto local sumiu da rota: " + vfrData.route);
const vfrRaw = ctx.buildVatsimRawFpl(vfrData);
ok(vfrRaw.includes("-N0450A035 233000S0463600W"),
  "FPL VFR sem altitude/coordenada corretos: " + vfrRaw);

// Sem callsign o envio é bloqueado com motivo; campos opcionais ausentes usam
// default e aparecem em `missing`.
const noCallsign = JSON.parse(JSON.stringify(plan));
delete noCallsign.flight_number;
delete noCallsign.aircraft_reg;
noCallsign.ofp.aircraft_info = {};
const blocked = ctx.buildNetworkFlightPlan(noCallsign);
ok(blocked.critical.some((x) => x.startsWith("callsign")),
  "falta de callsign não foi sinalizada");
ok(ctx.vatsimExportUrl(noCallsign) === "" && ctx.ivaoExportUrl(noCallsign) === "",
  "envio deveria ser bloqueado sem callsign");

profile = { icao: "C172", unidade: "kg", cruzeiro: { ktas: 120 }, simbrief: {} };
const fallback = ctx.buildNetworkFlightPlan(plan);
ok(fallback.wake === "M" && fallback.equip === "S" && fallback.transponder === "S",
  "defaults ICAO não foram aplicados");
ok(fallback.missing.some((x) => x.includes("turbulência")) &&
  fallback.missing.some((x) => x.includes("equipamento")) &&
  fallback.missing.some((x) => x.includes("transponder")),
  "lacunas de item 10 não foram informadas: " + JSON.stringify(fallback.missing));

// Plano importado do SimBrief sem perfil local: o item 10 e o item 18 da
// resposta do SimBrief preenchem wake/equipamento/transponder/PBN/PER/RMK.
profile = { icao: "", simbrief: {} };
const imported = JSON.parse(JSON.stringify(plan));
imported.flight_number = "WIG2784";
imported.aircraft_reg = "N208UH";
imported.operator = "";
imported.ofp.aircraft_info = {
  icaocode: "CL60", reg: "N208UH",
  equip: "M-SADE3FGHIJ3J4J7P2RWXY/HB1D1",
  equip_category: "M",
  equip_navigation: "SADE3FGHIJ3J4J7P2RWXY",
  equip_transponder: "HB1D1",
};
imported.ofp.atc = {
  flight_type: "S", flight_rules: "I",
  section18: "PBN/A1B1C1D1L1O1S2 DOF/261114 REG/N208UH EET/EHAA0008 EGTT0031 OPR/WIG PER/C RMK/TCAS",
};
const importedData = ctx.buildNetworkFlightPlan(imported);
ok(importedData.aircraftId === "CL60" && importedData.wake === "M",
  "tipo/wake do SimBrief não foram usados: " + JSON.stringify({
    type: importedData.aircraftId, wake: importedData.wake,
  }));
ok(importedData.equip === "SADE3FGHIJ3J4J7P2RWXY" &&
  importedData.transponder === "HB1D1",
  "item 10 do SimBrief não foi usado: " + JSON.stringify({
    equip: importedData.equip, transponder: importedData.transponder,
  }));
ok(importedData.remarks.includes("PBN/A1B1C1D1L1O1S2") &&
  importedData.remarks.includes("OPR/WIG") && importedData.remarks.includes("PER/C") &&
  importedData.remarks.includes("RMK/TCAS"),
  "item 18 do SimBrief não foi aproveitado: " + importedData.remarks);
ok(importedData.remarks.includes("DOF/") && importedData.remarks.includes("REG/N208UH"),
  "DOF/REG atuais não foram aplicados sobre o item 18 do SimBrief");

// Importação do SimBrief: as regras VFR do ATC não podem virar IFR no default.
const importedVfr = { origem: "simbrief", ofp: { atc: { flight_rules: "V" } } };
ctx.normalizeFlightPlanShape(importedVfr);
ok(importedVfr.rules === "VFR", "regras VFR do SimBrief foram perdidas: " + importedVfr.rules);
ok(ctx.networkFlightRules(importedVfr) === "V",
  "VFR importado não chegou às redes: " + ctx.networkFlightRules(importedVfr));

// Rodapé e handlers do Plano de Voo.
[
  'data-foot="vatsim-export"', 'data-foot="ivao-export"',
  'openNetworkFlightPlan("vatsim", plan)', 'openNetworkFlightPlan("ivao", plan)',
].forEach((needle) => ok(app.includes(needle), "integração ausente: " + needle));
ok(app.includes("generateBtn + pdf + htmlDl + printBtn + exportBtn + simbriefBtn + vatsimBtn + ivaoBtn"),
  "as novas ações não foram adicionadas ao rodapé");

console.log(`${checks} checks OK — FPL para VATSIM e IVAO.`);
