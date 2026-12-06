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
      return {
        unwrappedSecond: unwrapped[1].lon,
        shift: routeFrameShift(unwrapped, -170),
        midJump,
        tailGap: Math.abs(tail - unwrapped[1].lon),
        count: ll.length,
        maxJump,
        span: max - min,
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
    console.log(`OK  [${channel}] antimeridiano: ${data.count} pontos, span ${data.span.toFixed(1)}°`);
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
