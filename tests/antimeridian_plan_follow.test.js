// Mapa do Plano numa rota que cruza a linha de data: a magenta, o ícone da
// aeronave e o centralizador precisam estar na mesma cópia do mundo.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/antimeridian_plan_follow.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=antimeridian-follow-test")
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
      () => typeof drawRouteOnRouteMap === "function" &&
        typeof ensurePlanRouteWorldCopy === "function" &&
        typeof aircraftMarkerLatLng === "function" &&
        typeof routeMap !== "undefined" && !!routeMap,
      null, { timeout: 20000 },
    );

    const data = await page.evaluate(() => {
      const basePlan = {
        id: "plan-follow-a", origem: "manual", dep: "UHMA", arr: "PAOM", alt: "PADE",
        origin_lat: 64.7349415, origin_lon: 177.741668,
        destination_lat: 64.5143062, destination_lon: -165.4420382,
        waypoints: [],
        alternate_route: {
          dep: "PAOM", arr: "PADE",
          fixes: [
            { ident: "OME", lat: 64.5122, lon: -165.445 },
            { ident: "JIKSA", lat: 65.1, lon: -164.2 },
          ],
        },
      };
      const midLon = () => {
        const ll = routeMap._simnavRouteLatLngs || [];
        if (!ll.length) return null;
        const p = ll[Math.floor(ll.length / 2)];
        return Array.isArray(p) ? Number(p[1]) : Number(p.lng ?? p.lon);
      };

      // 1) Rota desenhada antes da telemetria: cópia desenrolada (177..194).
      state.aircraftDisplay = null;
      state.aircraft = null;
      planStore.set(basePlan, { persist: false });
      drawRouteOnRouteMap(basePlan);
      const before = midLon();

      // 2) Telemetria chega na cópia canônica (-176.75). O guarda do mapa do
      // Plano precisa trazer a rota para a mesma cópia da aeronave.
      const d = { lat: 64.25, lon: -176.75, heading: 100 };
      state.aircraftDisplay = d;
      state.lastTelemetry = { on_ground: false, groundspeed_kt: 140, track_deg: 100 };
      ensurePlanRouteWorldCopy(d);
      const after = midLon();
      const marker = aircraftMarkerLatLng(routeMap, d);

      // 3) Plano novo já com telemetria: o desenho nasce ancorado na aeronave
      // e o enquadramento fica no mesmo lado da linha de data.
      const planB = { ...basePlan, id: "plan-follow-b" };
      lastRoutePlanSignature = "";
      planStore.set(planB, { persist: false });
      drawRouteOnRouteMap(planB);
      const anchored = midLon();
      const center = routeMap.getCenter().lng;

      return { before, after, markerLon: marker.lon, anchored, center };
    });

    assert(data.before > 160 && data.before < 220,
      `pré-telemetria deveria usar a cópia desenrolada: ${data.before}`);
    assert(data.after < -150 && data.after > -190,
      `a rota não foi trazida para a cópia da aeronave: ${data.after}`);
    assert(Math.abs(data.markerLon - data.after) < 15,
      `ícone fora da cópia da rota: ícone ${data.markerLon}, rota ${data.after}`);
    assert(data.anchored < -150 && data.anchored > -190,
      `desenho com telemetria não ancorou na aeronave: ${data.anchored}`);
    assert(data.center < -150 && data.center > -190,
      `enquadramento ficou fora da cópia da aeronave: ${data.center}`);

    console.log(`OK  [${channel}] plano segue avião na linha de data: rota ${data.anchored.toFixed(1)}°, centro ${data.center.toFixed(1)}°`);
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const channel of channels) await runChannel(channel);
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
