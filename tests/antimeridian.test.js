// Rota que cruza a linha internacional de data (UHMA → PAOM): a linha deve
// ficar contínua (sem salto de 360°) e o enquadramento deve cobrir só o trecho,
// não o mundo inteiro.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/antimeridian.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=antimeridian-test")
  .replace(/#.*$/, "");
const URL = BASE + (BASE.includes("?") ? "&" : "?") + "no-intro=1#/plano-voo";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

async function runChannel(channel) {
  const launchOptions = { headless: true };
  if (channel !== "chromium") launchOptions.channel = channel;
  const browser = await chromium.launch(launchOptions);
  const page = await browser.newPage();
  page.on("pageerror", (err) => console.error("pageerror:", String(err)));
  try {
    await page.goto(URL, { waitUntil: "load" });
    await page.waitForFunction(
      () => typeof greatCircleIntermediate === "function" &&
        typeof unwrapRoutePoints === "function" &&
        typeof routeFrameShift === "function" &&
        typeof routeMap !== "undefined" && !!routeMap,
      null, { timeout: 20000 },
    );

    const data = await page.evaluate(() => {
      const a = { lat: 64.7349415, lon: 177.741668 };
      const b = { lat: 64.5143062, lon: -165.4420382 };
      const unwrapped = unwrapRoutePoints([a, b]);
      const mids = greatCircleIntermediate({ lat: a.lat, lon: unwrapped[0].lon },
        { lat: b.lat, lon: unwrapped[1].lon });
      const tail = mids.length ? mids[mids.length - 1][1] : unwrapped[0].lon;
      let midJump = 0;
      for (let i = 1; i < mids.length; i += 1) {
        midJump = Math.max(midJump, Math.abs(mids[i][1] - mids[i - 1][1]));
      }
      const pts = [
        { ident: "UHMA", lat: a.lat, lon: a.lon },
        { ident: "PAOM", lat: b.lat, lon: b.lon },
      ];
      const legNm = distanceNm(pts[0], pts[1]);
      const track = trackCumulative(pts);
      const half = pointOnTrack(pts, track, legNm / 2);
      const projected = projectRoutePositionNm(64.8291185, -179.5306553, pts);
      drawRoute(pts, {
        map: routeMap, layer: planLayer, plan: null, planStyle: true,
        variant: "plan", tocTod: [], fit: null,
      });
      const ll = routeMap._simnavRouteLatLngs || [];
      let maxJump = 0, min = Infinity, max = -Infinity;
      ll.forEach((p, i) => {
        const lon = p[1];
        if (lon < min) min = lon;
        if (lon > max) max = lon;
        if (i) maxJump = Math.max(maxJump, Math.abs(lon - ll[i - 1][1]));
      });
      // bbox do mapa precisa virar minLon > maxLon quando a viewport cruza a
      // linha de data, para o backend consultar os dois lados.
      const bounds = (w, e) => ({
        getWest: () => w, getSouth: () => 57.96, getEast: () => e, getNorth: () => 69.08,
      });
      return {
        unwrappedSecond: unwrapped[1].lon,
        shift: routeFrameShift(unwrapped, -170),
        midJump,
        tailGap: Math.abs(tail - unwrapped[1].lon),
        count: ll.length,
        maxJump,
        span: max - min,
        bboxEastOf180: viewportBbox(bounds(168.09, 204.21)),
        bboxWestOf180: viewportBbox(bounds(-192.0, -155.79)),
        normalizedLon: normalizeLon180(194.5579618),
        nearLegNm: pointSegmentNm(64.6, 186.0, 64.7349415, 177.741668,
          64.5143062, 194.5579618),
        legNm,
        trackTotal: track[track.length - 1],
        half,
        projected,
      };
    });

    assert(data.unwrappedSecond > 180 && data.unwrappedSecond < 200,
      `longitude não foi desenrolada: ${data.unwrappedSecond}`);
    assert.strictEqual(data.shift, -360, `deslocamento de cópia errado: ${data.shift}`);
    assert(data.midJump < 1, `arco saltou ${data.midJump}° no meio`);
    assert(data.tailGap < 1, `arco não terminou no destino: ${data.tailGap}°`);
    assert(data.count > 100, `poucos pontos na rota: ${data.count}`);
    assert(data.maxJump < 1, `polyline saltou ${data.maxJump}° na linha de data`);
    assert(data.span > 10 && data.span < 30, `extensão da rota irreal: ${data.span}°`);
    const bboxEast = data.bboxEastOf180.split(",").map(Number);
    const bboxWest = data.bboxWestOf180.split(",").map(Number);
    assert(bboxEast[0] > bboxEast[2] && bboxEast[2] === -155.79,
      `bbox a leste de 180° não virou travessia: ${data.bboxEastOf180}`);
    assert(bboxWest[0] === 168 && bboxWest[0] > bboxWest[2],
      `bbox a oeste de -180° não virou travessia: ${data.bboxWestOf180}`);
    assert.strictEqual(data.normalizedLon, -165.4420382, "longitude não foi normalizada");
    assert(data.nearLegNm < 20,
      `trecho na linha de data não reconhece o clique: ${data.nearLegNm} NM`);
    assert(Math.abs(data.legNm - 431.62) < 1,
      `distância UHMA-PAOM errada: ${data.legNm} NM`);
    assert(Math.abs(data.trackTotal - data.legNm) < 1e-6,
      `distância acumulada diverge da perna: ${data.trackTotal}`);
    assert(data.half && Math.abs(data.half.lon) > 170,
      `posição no meio da rota caiu fora da linha de data: ${data.half && data.half.lon}`);
    assert(data.projected && data.projected.offNm < 20 &&
      Math.abs(data.projected.alongNm - 70) < 3,
      `projeção na linha de data errada: ${JSON.stringify(data.projected)}`);
    console.log(`OK  [${channel}] antimeridiano: ${data.count} pontos, span ${data.span.toFixed(1)}°`);

    // Remove apenas o ponto tocado, inclusive quando o marcador do aeroporto
    // cobre o do waypoint (São Lourenço).
    const planResult = await page.evaluate(async () => {
      // Isola a cópia do mundo da telemetria: sem aeronave o mapa do Plano usa
      // o centro atual e a rota fica na cópia desenrolada (177°..194°).
      state.aircraftDisplay = null;
      const plan = {
        id: "antimeridian-test", origem: "manual", dep: "UHMA", arr: "PAOM",
        origin_lat: 64.7349415, origin_lon: 177.741668,
        destination_lat: 64.5143062, destination_lon: -165.4420382,
        waypoints: [{ ident: "SLI", name: "Sao Lourenco", lat: 63.4, lon: -170.3, via: "DCT" }],
        editor: { snap: true, revisoes: 0 },
      };
      planStore.set(plan, { persist: false });
      drawRouteOnRouteMap(plan);
      let marker = null;
      routeOverlays.hit.eachLayer((layer) => {
        if (marker == null && layer._editorWpIndex === 0) marker = layer;
      });
      const markerLng = marker ? marker.getLatLng().lng : null;
      const fakeEv = {
        latlng: marker ? marker.getLatLng() : L.latLng(63.4, -170.3),
        originalEvent: {
          clientX: 200, clientY: 200,
          preventDefault() {}, stopPropagation() {},
        },
      };
      const menuItems = () => [...document.querySelectorAll("#plan-context-menu [data-editor-action]")]
        .map((btn) => btn.textContent.trim());
      showPlanContextMenu(fakeEv, { kind: "point", index: 0,
        latlng: [63.4, -170.3], map: routeMap });
      const pointItems = menuItems();
      showPlanContextMenu(fakeEv, { kind: "airport", ident: "PAGM",
        lat: 63.4, lon: -170.3, latlng: [63.4, -170.3], map: routeMap });
      const airportItems = menuItems();
      await handleEditorContextAction("remove-waypoint");
      return {
        markerLng, pointItems, airportItems,
        waypoints: (planStore.value.waypoints || []).length,
        dep: planStore.value.dep, arr: planStore.value.arr,
      };
    });
    assert(planResult.markerLng > 180,
      `marcador do waypoint ficou fora da cópia do mundo: ${planResult.markerLng}°`);
    assert(planResult.pointItems.includes("Remover ponto"),
      `menu do ponto sem remover: ${JSON.stringify(planResult.pointItems)}`);
    assert(planResult.airportItems.some((t) => t.startsWith("Remover ponto SLI")),
      `aeroporto sobre o ponto sem remover: ${JSON.stringify(planResult.airportItems)}`);
    assert.strictEqual(planResult.waypoints, 0, "o ponto não foi removido");
    assert.strictEqual(planResult.dep, "UHMA", "a origem foi alterada ao remover o ponto");
    assert.strictEqual(planResult.arr, "PAOM", "o destino foi alterado ao remover o ponto");
    console.log(`OK  [${channel}] remoção de ponto na linha de data`);

    // Remover um ponto intermediário não pode reescrever origem/destino com os
    // waypoints restantes (era o que fazia a rota "perder" os outros pontos).
    const endpointResult = await page.evaluate(async () => {
      const plan = {
        id: "endpoint-test", origem: "manual", dep: "UHMA", arr: "PAOM",
        origin_lat: 64.7349415, origin_lon: 177.741668,
        destination_lat: 64.5143062, destination_lon: -165.4420382,
        waypoints: [
          { ident: "WP1", lat: 64.9, lon: 179.2, via: "DCT" },
          { ident: "SLI", name: "Sao Lourenco", lat: 63.4, lon: -170.3, via: "DCT" },
        ],
        editor: { snap: true, revisoes: 0 },
      };
      planStore.set(plan, { persist: false });
      const before = {
        origin: [plan.origin_lat, plan.origin_lon],
        destination: [plan.destination_lat, plan.destination_lon],
      };
      removePoint(0);
      // Redesenho da rota é assíncrono; 60 ms ficava no limite e o teste
      // ocasionalmente lia waypoints já limpos no meio da atualização.
      await new Promise((r) => setTimeout(r, 180));
      return {
        before,
        origin: [planStore.value.origin_lat, planStore.value.origin_lon],
        destination: [planStore.value.destination_lat, planStore.value.destination_lon],
        waypoints: (planStore.value.waypoints || []).map((w) => w.ident),
      };
    });
    assert.deepStrictEqual(endpointResult.origin, endpointResult.before.origin,
      `origem mudou ao remover um ponto: ${endpointResult.origin}`);
    assert.deepStrictEqual(endpointResult.destination, endpointResult.before.destination,
      `destino mudou ao remover um ponto: ${endpointResult.destination}`);
    assert.deepStrictEqual(endpointResult.waypoints, ["SLI"],
      `os demais pontos sumiram: ${JSON.stringify(endpointResult.waypoints)}`);
    console.log(`OK  [${channel}] remoção preserva origem, destino e demais pontos`);

    // "Definir como alternativa" em plano carregado (sem formulário preenchido)
    // precisa atualizar o plano, não apenas o campo de texto.
    const altResult = await page.evaluate(async () => {
      const plan = {
        id: "alternate-test", origem: "manual", dep: "UHMA", arr: "PAOM", alt: "",
        origin_lat: 64.7349415, origin_lon: 177.741668,
        destination_lat: 64.5143062, destination_lon: -165.4420382,
        waypoints: [{ ident: "SLI", name: "Sao Lourenco", lat: 63.4, lon: -170.3, via: "DCT" }],
        editor: { snap: true, revisoes: 0 },
      };
      planStore.set(plan, { persist: false });
      await setPlanAirportFromMapTarget("alt", {
        ident: "PAPC", name: "Port Clarence", lat: 65.2537, lon: -166.85899,
      });
      const started = Date.now();
      while (Date.now() - started < 10000 && planStore.value.alt !== "PAPC") {
        await new Promise((r) => setTimeout(r, 100));
      }
      return {
        alt: planStore.value.alt,
        alternates: planStore.value.alternates || [],
        alternateLat: planStore.value.alternate_lat,
        waypoints: (planStore.value.waypoints || []).map((w) => w.ident),
        field: (document.getElementById("route-alt") || {}).value,
      };
    });
    assert.strictEqual(altResult.alt, "PAPC", `alternativa não entrou no plano: ${altResult.alt}`);
    assert.strictEqual(altResult.alternates[0] && altResult.alternates[0].icao, "PAPC",
      "alternativa não foi gravada na lista de alternados");
    assert(Number.isFinite(Number(altResult.alternateLat)),
      "alternativa sem coordenada no plano");
    assert.deepStrictEqual(altResult.waypoints, ["SLI"],
      `definir alternativa apagou waypoints: ${JSON.stringify(altResult.waypoints)}`);
    assert.strictEqual(altResult.field, "PAPC", "campo de alternativa não foi preenchido");
    console.log(`OK  [${channel}] alternativa aplicada ao plano carregado`);
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const channel of channels) {
    try {
      await runChannel(channel);
    } catch (err) {
      console.error(`FALHA [${channel}] ${err && err.message ? err.message : err}`);
      if (err && err.stack) console.error(err.stack);
      process.exitCode = 1;
      break;
    }
  }
  if (!process.exitCode) console.log("OK: rota UHMA→PAOM contínua na linha de data.");
})();
