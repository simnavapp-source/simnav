// Regressão: camadas da aba Mapa precisam renderizar no primeiro acesso e
// depois de recarregar a página, sem exigir desativar/ativar o chip.
// Uso: SIMNAV_CHANNELS=chrome node tests/map_layers_reload.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const ROOT = path.resolve(__dirname, "..");
const rawStartUrl = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=map-reload-test";
// O app usa o hash para escolher a tela; sem ele o mapa não é inicializado e
// o teste expira antes de state.map existir.
const startUrl = rawStartUrl.includes("#")
  ? rawStartUrl.replace(/#.*$/, "#/mapa")
  : rawStartUrl + "#/mapa";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

async function step(channel, name, fn) {
  const started = Date.now();
  try {
    await fn();
    results.push({ channel, name, ok: true, ms: Date.now() - started });
    console.log(`OK  [${channel}] ${name} (${Date.now() - started} ms)`);
  } catch (err) {
    results.push({ channel, name, ok: false, ms: Date.now() - started, error: String(err) });
    console.error(`FAIL [${channel}] ${name}: ${err && err.stack ? err.stack : err}`);
    throw err;
  }
}

function checkSource() {
  const app = fs.readFileSync(path.join(ROOT, "simnav/static/app.js"), "utf8");
  const html = fs.readFileSync(path.join(ROOT, "simnav/static/index.html"), "utf8");
  assert(app.includes("syncAirportFilterPopover();\n  // O primeiro desenho"),
    "o mapa principal precisa disparar o primeiro carregamento de navdata");
  assert(app.includes("if (state.map) scheduleGeoRefresh();"),
    "loadConfig precisa redesenhar as camadas com as preferências já carregadas");
  assert(app.includes("state.geoRenderedSignature = null;\n      if (!state.mapLayers[name])"),
    "religar uma camada limpa precisa invalidar a assinatura do viewport");
  assert(html.includes("&amp;pesq50") && !html.includes("&amp;pesq39") && !html.includes("&amp;pesq38"),
    "o cache-bust da etapa 81 ausente");
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1296, height: 886 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    await step(channel, "Primeiro acesso desenha aeroportos", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof state !== "undefined" && !!state.map,
        null, { timeout: 20000 });
      await page.waitForFunction(() => {
        const g = state.navLayers.airports;
        return g && g.getLayers().length > 0;
      }, null, { timeout: 20000 });
      assert.strictEqual(await page.evaluate(() =>
        document.querySelector('#map-layers [data-layer="airports"]').classList.contains("on")), true);
    });

    await step(channel, "Toggle off/on continua desenhando", async () => {
      const dock = page.locator('#map-layers [data-maptool-toggle="map"]');
      if (await dock.getAttribute("aria-expanded") !== "true") await dock.click();
      await page.click('#map-layers [data-layer="airports"]');
      await page.waitForFunction(() => {
        const g = state.navLayers.airports;
        return g && g.getLayers().length === 0;
      }, null, { timeout: 5000 });
      await page.click('#map-layers [data-layer="airports"]');
      await page.waitForFunction(() => {
        const g = state.navLayers.airports;
        return g && g.getLayers().length > 0;
      }, null, { timeout: 20000 });
    });

    await step(channel, "Recarregar mantém chip e marcadores", async () => {
      await page.reload({ waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof state !== "undefined" && !!state.map,
        null, { timeout: 20000 });
      await page.waitForFunction(() => {
        const g = state.navLayers.airports;
        return g && g.getLayers().length > 0;
      }, null, { timeout: 20000 });
      const snap = await page.evaluate(() => ({
        chip: document.querySelector('#map-layers [data-layer="airports"]').classList.contains("on"),
        layers: JSON.parse(JSON.stringify(state.mapLayers)),
        markers: state.navLayers.airports.getLayers().length,
      }));
      assert.strictEqual(snap.chip, true);
      assert.strictEqual(snap.layers.airports, true);
      assert(snap.markers > 0, "aeroportos voltaram ligados mas sem marcadores");
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: refresh inicial e após loadConfig.");
  for (const channel of channels) await runChannel(channel);
  const failed = results.filter((r) => !r.ok);
  const out = path.join(ROOT, "tests", "map_layers_reload.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2) + "\n");
  console.log(`OK: ${results.length - failed.length}/${results.length} verificações. Resultado salvo em ${out}`);
  if (failed.length) process.exitCode = 1;
})().catch((e) => {
  console.error(String(e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
