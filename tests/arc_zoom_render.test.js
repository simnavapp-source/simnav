// Regressão visual da ARC: os PNGs regenerados precisam carregar sem 404,
// com a versão própria de cache-bust e sem ilhas vazias durante o zoom.
//
//   SIMNAV_CHANNELS=chrome node tests/arc_zoom_render.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=arc-zoom#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

async function run(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  const page = await browser.newPage({ viewport: { width: 1100, height: 760 } });
  const failed = [];
  const arcUrls = new Set();
  page.on("response", (r) => {
    const u = r.url();
    if (!u.includes("/chart_tiles/arc/")) return;
    arcUrls.add(u);
    if (r.status() >= 400) failed.push(`${r.status()} ${u}`);
  });
  page.on("requestfailed", (r) => {
    const u = r.url();
    const err = (r.failure() && r.failure().errorText) || "";
    // O cancelamento é esperado quando o zoom descarta tiles ainda na fila.
    if (u.includes("/chart_tiles/arc/") && err !== "net::ERR_ABORTED") {
      failed.push(`requestfailed ${err} ${u}`);
    }
  });

  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(
    () => typeof setBasemap === "function" && typeof navigate === "function" &&
      document.querySelector("#view-launcher.active .app-icon[data-route=\"#/mapa\"]"),
    null, { timeout: 20000 }
  );
  await page.locator('#view-launcher .app-icon[data-route="#/mapa"]').first().click();
  await page.waitForFunction(
    () => typeof state !== "undefined" && state.map && state.map._simnavBasemap,
    null, { timeout: 20000 }
  );
  // Com telemetria conectada o follow recentraliza o mapa a cada quadro e
  // desfaz o setView usado no teste. Desligar o follow aqui mantém a cena
  // determinística sem gravar config.json (hash protegido).
  await page.evaluate(() => setFollowAircraft(false));
  // `persist = false`: o teste não pode gravar config.json (hash protegido).
  await page.evaluate(() => setBasemap("chart_arc", false));
  await page.waitForFunction(
    () => state.map._simnavBasemap && state.map._simnavBasemap.localGroup === "arc",
    null, { timeout: 10000 }
  );

  const limit = await page.evaluate(() => state.map._simnavBasemap.layer._simnavTileLimit);
  assert.strictEqual(limit, 8, "os tiles locais precisam de fila mais larga que o WMS ao vivo");

  // Borda leste de ARC_MANAUS: era onde o BORDER_REPLICATE criava o maior
  // retângulo preto (tile 10/344/523).
  await page.evaluate(() => state.map.setView([-3.9, -59.0], 10, { animate: false }));
  for (const z of [9, 10, 11, 12, 13, 12, 11, 10]) {
    await page.evaluate((zoom) => state.map.setZoom(zoom, { animate: false }), z);
    await page.waitForTimeout(160);
  }
  await page.waitForFunction(
    () => document.querySelectorAll('img.leaflet-tile[src*="/chart_tiles/arc/"]').length > 0,
    null, { timeout: 15000 }
  );
  await page.waitForTimeout(600);

  const loaded = await page.evaluate(() =>
    Array.from(document.querySelectorAll('img.leaflet-tile[src*="/chart_tiles/arc/"]'))
      .filter((img) => img.complete && img.naturalWidth > 0).length
  );
  assert.ok(loaded > 0, "nenhum tile ARC carregou após a sequência de zoom");
  assert.strictEqual(failed.length, 0, `requisições ARC falharam: ${failed.join(" | ")}`);
  assert.ok(arcUrls.size > 0, "nenhuma requisição de tile ARC foi observada");
  const stale = [...arcUrls].filter((u) => !u.includes("v=20261212webp2"));
  assert.strictEqual(stale.length, 0, `tile ARC com cache antigo: ${stale.join(" | ")}`);

  await browser.close();
  console.log(`OK  [${channel}] ARC zoom contínuo (${loaded} tiles, ${arcUrls.size} URLs)`);
}

(async () => {
  for (const channel of channels) await run(channel);
})().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
