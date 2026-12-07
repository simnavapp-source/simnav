// Rota que cruza a linha de data + alternativa (UHMA → PAOM, alternativa
// PADE): os fixes da alternativa chegam na cópia canônica (-165°) enquanto a
// rota principal está desenrolada (177°..194°). O enquadramento não pode somar
// as duas cópias e abrir o mapa no mundo inteiro, escondendo a rota.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/antimeridian_alternate_fit.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=antimeridian-alt-test")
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
      () => typeof routePointsFromPlan === "function" &&
        typeof drawRouteOnRouteMap === "function" &&
        typeof routeMap !== "undefined" && !!routeMap,
      null, { timeout: 20000 },
    );

    const data = await page.evaluate(() => {
      // Isola o teste da telemetria: o enquadramento da alternativa é o alvo,
      // não a cópia do mundo escolhida pela aeronave.
      state.aircraftDisplay = null;
      const plan = {
        id: "antimeridian-alt-test", origem: "manual", dep: "UHMA", arr: "PAOM",
        alt: "PADE",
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
      planStore.set(plan, { persist: false });
      drawRouteOnRouteMap(plan);
      const ll = routeMap._simnavRouteLatLngs || [];
      const center = routeMap.getCenter();
      return {
        points: ll.length,
        zoom: routeMap.getZoom(),
        centerLng: center.lng,
      };
    });

    assert(data.points > 100, `poucos pontos na rota: ${data.points}`);
    assert(data.zoom >= 4,
      `o mapa abriu no mundo inteiro (zoom ${data.zoom}) ao enquadrar a alternativa`);
    assert(data.centerLng > 160 && data.centerLng < 220,
      `centro do mapa fora do trecho: ${data.centerLng}`);
    console.log(`OK  [${channel}] alternativa na linha de data: zoom ${data.zoom}, centro ${data.centerLng.toFixed(1)}°`);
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
