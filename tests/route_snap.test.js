// Ícone da aeronave x magenta: o snap é só para quem está seguindo a rota.
// Em solo, fora do trecho ou com proa incompatível, a posição real prevalece.
//   node tests/route_snap.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const app = fs.readFileSync(
  path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8"
);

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

const haversineFn = slice("function _haversineNm(", "function _bearingDeg(");
const bearingFn = slice("function _bearingDeg(", "const ROUTE_GC_STEP_NM");
const snapFns = slice(
  "const ROUTE_AIRCRAFT_SNAP_NM =", "function positionAircraftMarkers("
);

const context = {
  state: { lastTelemetry: { on_ground: false } },
  L: { point: (x, y) => ({ x, y }) },
  isFiniteCoord(lat, lon) {
    return Number.isFinite(lat) && Number.isFinite(lon) &&
      Math.abs(lat) <= 90 && Math.abs(lon) <= 180;
  },
  firstFinite(...values) {
    for (const value of values) {
      if (value !== null && value !== undefined && Number.isFinite(Number(value))) {
        return Number(value);
      }
    }
    return null;
  },
  shortestArcDeg(from, to) {
    return ((Number(to) - Number(from) + 540) % 360) - 180;
  },
};
vm.runInNewContext(
  haversineFn + "\n" + bearingFn + "\n" + snapFns +
  "\n;globalThis.__snap = { aircraftMarkerLatLng, ROUTE_AIRCRAFT_SNAP_NM, " +
  "ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF };",
  context
);
const snap = context.__snap;

// Rota reta para leste no equador; projeto/unproject lineares para o teste.
function routeMap() {
  return {
    _simnavRouteLatLngs: [{ lat: 0, lon: 0 }, { lat: 0, lon: 1 }],
    getZoom: () => 10,
    project: (value) => {
      const lat = Array.isArray(value) ? value[0] : value.lat;
      const lon = Array.isArray(value) ? value[1] : (value.lon ?? value.lng);
      return { x: Number(lon) * 1000, y: Number(lat) * 1000 };
    },
    unproject: (point) => ({ lat: point.y / 1000, lng: point.x / 1000 }),
  };
}

// O app desenha a magenta com pares [lat, lon], não com objetos LatLng.
function arrayRouteMap() {
  const map = routeMap();
  map._simnavRouteLatLngs = [[0, 0], [0, 1]];
  return map;
}

ok(snap.ROUTE_AIRCRAFT_SNAP_NM === 2.5, "limite de snap deve ser curto");
ok(snap.ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF === 55, "tolerância de proa deve ser explícita");

// Em voo, perto da linha e alinhado: ancora na magenta.
let d = { lat: 0.01, lon: 0.5, heading: 90 };
let out = snap.aircraftMarkerLatLng(routeMap(), d);
ok(Math.abs(out.lat) < 1e-9 && Math.abs(out.lon - 0.5) < 1e-9,
  "aeronave alinhada deveria ser ancorada na magenta");

// A geometria real do app usa [lat, lon]: a checagem de proa não pode se perder.
out = snap.aircraftMarkerLatLng(arrayRouteMap(), { lat: 0.01, lon: 0.5, heading: 0 });
ok(out.lat === 0.01 && out.lon === 0.5,
  "proa incompatível deve liberar também na magenta em pares [lat, lon]");

// Em solo (taxi/pátio): posição real, sem voltar para o aeroporto.
context.state.lastTelemetry.on_ground = true;
out = snap.aircraftMarkerLatLng(routeMap(), d);
ok(out.lat === d.lat && out.lon === d.lon, "aeronave no solo não pode ficar presa à magenta");
context.state.lastTelemetry.on_ground = false;

// Em solo sem o dataref de solo, a baixa velocidade também libera o ícone.
context.state.lastTelemetry.groundspeed_kt = 5;
out = snap.aircraftMarkerLatLng(routeMap(), d);
ok(out.lat === d.lat && out.lon === d.lon, "baixa velocidade não pode prender na magenta");
delete context.state.lastTelemetry.groundspeed_kt;
context.state.lastTelemetry.groundspeed_kt = 120;

// Proa incompatível (circuito: downwind/base): libera a posição real.
out = snap.aircraftMarkerLatLng(routeMap(), { lat: 0.01, lon: 0.5, heading: 0 });
ok(out.lat === 0.01 && out.lon === 0.5, "proa incompatível deveria liberar a aeronave");
out = snap.aircraftMarkerLatLng(routeMap(), { lat: 0.01, lon: 0.5, heading: 270 });
ok(out.lat === 0.01 && out.lon === 0.5, "downwind oposto deveria liberar a aeronave");

// Virada real do circuito: o track cru libera mesmo com a proa exibida
// (suavizada) ainda alinhada à magenta.
context.state.lastTelemetry.track_deg = 0;
out = snap.aircraftMarkerLatLng(routeMap(), { lat: 0.01, lon: 0.5, heading: 90 });
ok(out.lat === 0.01 && out.lon === 0.5,
  "track real em desvio deveria liberar a aeronave antes da proa suavizada");
delete context.state.lastTelemetry.track_deg;

// Desvio manual maior que o limite: não puxa de volta para a rota.
out = snap.aircraftMarkerLatLng(routeMap(), { lat: 0.1, lon: 0.5, heading: 90 });
ok(out.lat === 0.1 && out.lon === 0.5, "desvio manual deveria liberar a aeronave");

console.log(`${checks} checks OK · snap da aeronave`);
