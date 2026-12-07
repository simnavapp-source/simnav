// Precisão da magenta em qualquer zoom: linha, rótulo "NNNM NNN°" e aeronave
// usam o mesmo arco de círculo máximo desenhado, sem simplificação pelo Leaflet.
// Roda sem Playwright: `node tests/zoom_route.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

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

// ---------- funções extraídas do app.js ----------
const haversineFn = slice("function _haversineNm(", "function _bearingDeg(");
const shiftFn = slice("function shiftLonNear(", "// Copia os pontos");
const gcFns = slice("const ROUTE_GC_STEP_NM", "// Ponto médio e tangente");
const midpointFn = slice("function screenPathMidpointFromPoints(", "function screenPathMidpoint(map");
const closestFn = slice("function closestPointOnScreenPath(", "function aircraftMarkerLatLng(");
const context = {
  isFiniteCoord(lat, lon) {
    return Number.isFinite(lat) && Number.isFinite(lon) &&
      Math.abs(lat) <= 90 && Math.abs(lon) <= 180;
  },
};
vm.runInNewContext(
  haversineFn + "\n" + shiftFn + "\n" + gcFns + "\n" + midpointFn + "\n" + closestFn +
  "\n;globalThis.__f = { greatCircleIntermediate, greatCircleMidpoint, screenPathMidpointFromPoints, closestPointOnScreenPath, ROUTE_GC_STEP_NM };",
  context
);
const { greatCircleIntermediate, greatCircleMidpoint, screenPathMidpointFromPoints, closestPointOnScreenPath, ROUTE_GC_STEP_NM } = context.__f;

ok(ROUTE_GC_STEP_NM === 1, `passo DCT deveria ser 1 NM: ${ROUTE_GC_STEP_NM}`);

// Trecho real usado no teste manual (SBGO -> VUDOT, ~107 NM).
const a = { lat: -16.632, lon: -49.220699 };
const b = { lat: -18.305680556, lon: -48.58735 };
const curve = greatCircleIntermediate(a, b);
ok(curve.length >= 100, `malha DCT muito esparsa: ${curve.length} pontos`);

const haversine = (p, q) => {
  const r = Math.PI / 180;
  const dLat = (q.lat - p.lat) * r;
  const dLon = (q.lon - p.lon) * r;
  const h = Math.sin(dLat / 2) ** 2 +
    Math.cos(p.lat * r) * Math.cos(q.lat * r) * Math.sin(dLon / 2) ** 2;
  return 3440.065 * 2 * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
};

// A corda entre dois pontos consecutivos da malha deve coincidir com o arco
// real dentro de alguns centímetros — antes eram dezenas de pixels no zoom 19.
let worstNm = 0;
const full = [[a.lat, a.lon], ...curve, [b.lat, b.lon]];
for (let i = 0; i < full.length - 1; i += 1) {
  const p = { lat: full[i][0], lon: full[i][1] };
  const q = { lat: full[i + 1][0], lon: full[i + 1][1] };
  const exact = greatCircleMidpoint(p, q);
  const chord = { lat: (p.lat + q.lat) / 2, lon: (p.lon + q.lon) / 2 };
  worstNm = Math.max(worstNm, haversine(
    { lat: exact[0], lon: exact[1] }, chord
  ));
}
ok(worstNm < 0.0001, `desvio da malha DCT demasiado grande: ${worstNm.toFixed(6)} NM`);

// Ponto médio e tangente na tela: o rótulo fica exatamente na polyline.
const mid = screenPathMidpointFromPoints([
  { x: 0, y: 0 }, { x: 50, y: 0 }, { x: 100, y: 0 },
]);
ok(mid && Math.abs(mid.point.x - 50) < 1e-6 && Math.abs(mid.point.y) < 1e-6,
  "ponto médio na tela incorreto");
ok(mid && Math.abs(mid.vx - 100) < 1e-6 && Math.abs(mid.vy) < 1e-6,
  "tangente na tela incorreta");

// A projeção na polyline continua disponível para rótulos, não para o avião.
const near = closestPointOnScreenPath(
  [{ x: 0, y: 0 }, { x: 100, y: 0 }, { x: 100, y: 100 }],
  { x: 50, y: 8 }
);
ok(near && Math.abs(near.x - 50) < 1e-6 && Math.abs(near.y) < 1e-6,
  "projeção da aeronave na magenta incorreta");

// Zoom baixo: vários pontos de 1 NM caem no mesmo pixel (segmentos de len 0).
// A tangente não pode virar 0° — ela usa uma janela de ~20 px ao redor do meio.
const tiny = [];
for (let i = 0; i <= 200; i += 1) {
  tiny.push({ x: i * 0.25, y: i * 0.25 });
  tiny.push({ x: i * 0.25, y: i * 0.25 });
}
const lowZoomMid = screenPathMidpointFromPoints(tiny);
const lowZoomAngle = lowZoomMid
  ? Math.atan2(lowZoomMid.vy, lowZoomMid.vx) * 180 / Math.PI : NaN;
ok(lowZoomMid && Math.abs(lowZoomAngle - 45) < 1,
  `tangente instável no zoom baixo: ${lowZoomAngle}°`);

// ---------- integração no app.js ----------
ok(app.includes("const ROUTE_GC_MAX_POINTS = 2000"), "teto de pontos da malha ausente");
ok(app.includes("const step = Number.isFinite(stepNm) && stepNm > 0 ? stepNm : ROUTE_GC_STEP_NM"),
  "passo inválido da malha não está protegido");
ok(app.includes("const legCurves = new Map()") && app.includes("legCurves.set(i, curve)"),
  "curva da perna não foi guardada para o rótulo");
ok(app.includes("!next.procApprox && !next.procDashed"),
  "a malha densa continua restrita a DCT; aerovias ainda ficam retas");
ok(app.includes("smoothFactor: 0"), "simplificação do Leaflet ainda desalinha o rótulo no zoom baixo");
ok(app.includes("curve.slice(1, -1).forEach((ll) => latlngs.push(ll))"),
  "malha densa não está sendo usada no desenho da magenta");
ok(app.includes("isCurvedLeg, curve });"), "rótulo não recebeu a mesma curva da linha");
ok(app.includes("screenPathMidpointFromPoints(pts)") && app.includes("Math.atan2(mid.vy, mid.vx)"),
  "rótulo não usa ponto médio/tangente da própria polyline");
ok(app.includes("while (left > 0 && dl < 10)") && app.includes("while (right < segs.length && dr < 10)"),
  "tangente do rótulo ainda usa um único segmento sub-pixel");
ok(app.includes("function aircraftMarkerLatLng(map, d)") &&
  app.includes("const ROUTE_AIRCRAFT_SNAP_NM = 2.5") &&
  app.includes("const ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF = 55") &&
  app.includes("if (s.on_ground) return out;") &&
  app.includes("closestPointOnScreenPath(projected, q)") &&
  app.includes("offNm > ROUTE_AIRCRAFT_SNAP_NM") &&
  app.includes("diff > ROUTE_AIRCRAFT_SNAP_MAX_HDG_DIFF") &&
  app.includes("positionAircraftMarkers()"),
  "a aeronave só deve ser ancorada na magenta quando está seguindo a rota");
ok(app.includes("ctxMap._simnavRouteLatLngs = latlngs.length >= 2 ? latlngs : null"),
  "a polyline desenhada não foi disponibilizada para a aeronave");
ok(app.includes("// O mapa principal mantém a corda reta aprovada") &&
  app.includes("if (planStyle && next && isFiniteCoord(next.lat, next.lon) &&") &&
  app.includes("// Mesma geometria do L.polyline: arco DCT no plano, corda nos demais mapas"),
  "a magenta do mapa principal volta à corda usada pelo snap; o arco fica só no plano");
ok(!app.includes("greatCircleIntermediate({ lat: sl.la, lon: sl.lo }, { lat: sl.lb, lon: sl.lob }, 30)"),
  "aproximação antiga de 30 NM ainda está no rótulo");
ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "cache bust/build não foi atualizado");

// Rótulos compactos de aeroporto no mapa do plano + rota destino→alternativa.
ok(app.includes('airport-label--plan') &&
  app.includes('class="airport-label__body" data-airport-icao=') &&
  app.includes('class="airport-label__hover"'),
  "rótulo de aeroporto do plano não é compacto/com hover");
ok(!app.includes('class="airport-label__name"'),
  "nome do aeroporto ainda aparece no rótulo antes do hover");
ok(app.includes("openSearchFromMap(body.dataset.airportIcao)") &&
  app.includes("setTab(\"charts\")") && app.includes("loadCharts(code)"),
  "clique no ICAO não abre a tela Pesquisar");
ok(app.includes("<br><span>METAR ${escHtml(metarRaw.length > 110") &&
  app.includes("Elevação ${Math.round(Number(elevValue))} ft") &&
  app.includes("Clique para abrir no Pesquisar"),
  "hover do aeroporto não mostra os dados que eram exibidos no clique");
ok(html.includes('id="alt-route-btn"') && app.includes("runAlternateAutoroute"),
  "botão de rota destino→alternativa ausente");
ok(app.includes("alternate_route: altRoutePayload") &&
  app.includes("...altFixes.map((f) => [f.lat, f.lon])"),
  "rota gerada da alternativa não está sendo desenhada");
ok(app.includes('color: altGenerated ? "#f59e0b" : "#7b8794"') &&
  app.includes('], "plan-alt-tip", 4);') &&
  css.includes(".leaflet-tooltip.plan-alt-tip"),
  "rota destino→alternativa gerada não ficou visível no mapa");
ok(app.includes("latlngs.push([Number(f.lat), fitLon(f.lon)])") &&
  app.includes("const ac = airportCoords(normIcao(altRoute.arr))") &&
  app.includes("const fitLon = (lon) => (refLon != null && Number.isFinite(refLon))") &&
  app.includes("? shiftLonNear(Number(lon), refLon) : Number(lon)"),
  "mapa não enquadra os fixes/aeroporto da alternativa na mesma cópia da rota");
ok(app.includes("fmtNumber(Math.round(distNm)) + \" NM\"") &&
  app.includes("fmtNumber(Math.round(num))"),
  "distância/combustível do resumo não foram arredondados");
ok(!app.includes('class="plan-foot-attr"'),
  "atribuição de relevo ainda aparece no rodapé do plano");

// Plano manual: sugestões de procedimento antes do render + edição de campos.
const submitFn = app.slice(app.indexOf("async function submitManualPlanFromForm()"), app.indexOf("async function runAutoroute()"));
ok(submitFn.includes("await preparePlanFlightInfo(plan);") &&
  submitFn.indexOf("await preparePlanFlightInfo(plan);") < submitFn.indexOf("planStore.set(plan);") &&
  !submitFn.includes("preparePlanFlightInfo(plan).catch"),
  "procedimentos do plano manual ainda são carregados depois do primeiro render");
ok(app.includes('data-head="to-b"') && app.includes('data-head="apply-b"') &&
  app.includes('else if (action === "to-b") showRouteState("b")') &&
  app.includes('else if (action === "apply-b")'),
  "botões editar/aplicar do plano manual ausentes");
ok(app.includes('data-action="edit-route"') && app.includes("openEditorPanel();"),
  "botão de editar fixos do navlog ausente");
ok((app.match(/provider: "routefinder"/g) || []).length >= 2,
  "autoroute principal/alternativa não usa o provider Route Finder");
ok(app.includes("resp.source === \"routefinder\"") && app.includes("Autoroute local"),
  "summary do autoroute não mostra a origem da rota");

console.log(`${checks} checks OK`);
