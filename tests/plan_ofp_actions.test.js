// Etapa 3.2: ações de OFP (acesso/saída), aditivas.
// Valida presença/ausência de ações e downloads via eventos reais do Playwright.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=ofp-actions-test#/" node tests/plan_ofp_actions.test.js
//   SIMNAV_CHANNELS=chrome,msedge node tests/plan_ofp_actions.test.js
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const url = process.env.SIMNAV_URL ||
  "http://127.0.0.1:8000/?v=ofp-actions-test#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chromium,chrome,msedge")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

async function step(channel, name, fn) {
  const started = Date.now();
  await fn();
  const row = { canal: channel, fluxo: name, ok: true, ms: Date.now() - started };
  results.push(row);
  console.log(`OK  [${channel}] ${name} (${row.ms} ms)`);
}

function assertSourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  assert(app.includes("downloadOfpHtml"), "função de download do OFP ausente");
  assert(app.includes('data-foot="ofp-download"'), "ação de download no rodapé ausente");
  assert(app.includes('data-action="download-ofp"'), "ação de download na prévia ausente");
  assert(!/\.parse_ofp\b|def _parse_ofp/.test(app) || !app.includes("downloadOfpHtml"),
    "sanidade: alteração deve ser frontend");
  const py = fs.readFileSync(path.join(__dirname, "..", "simnav", "simbrief.py"), "utf8");
  assert(py.includes("def _parse_ofp"), "simbrief.py alterado indevidamente?");
}

async function readDownloadText(download) {
  const filePath = await download.path();
  if (filePath) return { name: download.suggestedFilename(), text: fs.readFileSync(filePath, "utf8") };
  const tmp = path.join(os.tmpdir(), "simnav-ofp-" + Date.now() + ".html");
  await download.saveAs(tmp);
  const text = fs.readFileSync(tmp, "utf8");
  try { fs.unlinkSync(tmp); } catch (e) {}
  return { name: download.suggestedFilename(), text };
}

async function seedPlan(page, opts) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.evaluate(() => navigate("#/plano-voo"));
  await page.waitForFunction(() => location.hash === "#/plano-voo", null, { timeout: 10000 });
  await page.evaluate((opts) => {
    const plan = {
      id: "ofp_test_" + Date.now(),
      origem: opts.origem || "simbrief",
      criado: new Date().toISOString(),
      dep: "SBGR", arr: "SBSP", route: "SBGR DCT SBSP",
      cruise_alt: 35000, cruise_fl: 350, rules: "IFR",
      origin_lat: -23.4356, origin_lon: -46.4731,
      destination_lat: -23.6267, destination_lon: -46.6553,
      endpointsFromAirports: true,
      waypoints: [
        { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
        { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
      ],
      ofp: opts.ofp || null,
    };
    if (typeof normalizeFlightPlanShape === "function") normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
    if (typeof showRouteState === "function") showRouteState("c");
  }, opts);
  await page.waitForFunction(() => !document.getElementById("route-state-c").classList.contains("hidden"),
    null, { timeout: 10000 });
  await page.waitForSelector('#plan-footer [data-foot="monitor"]', { timeout: 10000 });
}

async function openOfpSheet(page) {
  await page.click('[data-action="ofp-sheet"]');
  await page.waitForFunction(() =>
    document.getElementById("ofp-sheet") &&
    document.getElementById("ofp-sheet").getAttribute("aria-hidden") === "false",
  null, { timeout: 5000 });
}

async function expandSheetSection(page, title) {
  const section = page.locator("#ofp-sheet details.plan-section", { hasText: title }).first();
  const isOpen = await section.evaluate((el) => el.open).catch(() => false);
  if (!isOpen) await section.locator("summary").click();
  await page.waitForFunction((t) => {
    const el = Array.from(document.querySelectorAll("#ofp-sheet details.plan-section"))
      .find((d) => (d.textContent || "").includes(t));
    return !!(el && el.open);
  }, title, { timeout: 5000 });
}

async function closeOfpSheet(page) {
  await page.click("#ofp-sheet-back");
  await page.waitForFunction(() =>
    document.getElementById("ofp-sheet") &&
    document.getElementById("ofp-sheet").getAttribute("aria-hidden") === "true",
  null, { timeout: 5000 });
}

async function runChannel(channel) {
  const launchOptions = { headless: true };
  if (channel !== "chromium") launchOptions.channel = channel;
  const browser = await chromium.launch(launchOptions);
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("console", (msg) => {
    if (msg.type() === "error") {
      const t = msg.text();
      if (/\/api\/route\/terrain\/analyze\b/.test(t)) return;
      if (/Failed to load resource/i.test(t)) return;
      consoleErrors.push(t);
    }
  });

  try {
    await step(channel, "OFP com html e pdf: ações visíveis e download funciona", async () => {
      await seedPlan(page, {
        origem: "simbrief",
        ofp: {
          plan_html: "<html><body><h1>OFP TESTE SBGR-SBSP</h1></body></html>",
          pdf_url: "https://example.test/simbrief/ofp.pdf",
          summary: { route_distance: 18.5 },
          origin: { icao_code: "SBGR" }, destination: { icao_code: "SBSP" },
        },
      });
      const pdfHref = await page.locator('#plan-footer a.plan-foot-secondary[href*="example.test"]').getAttribute("href");
      assert.strictEqual(pdfHref, "https://example.test/simbrief/ofp.pdf", `href pdf: ${pdfHref}`);
      assert(await page.locator('[data-foot="ofp-download"]').isVisible(), "baixar OFP ausente no rodapé");

      const [dl1] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.click('[data-foot="ofp-download"]'),
      ]);
      const f1 = await readDownloadText(dl1);
      assert(/SBGR-SBSP-OFP\.html$/i.test(f1.name), `nome: ${f1.name}`);
      assert(f1.text.includes("OFP TESTE SBGR-SBSP"), "conteúdo do html incorreto");

      await openOfpSheet(page);
      await expandSheetSection(page, "Prévia do Briefing");
      await page.waitForSelector('#ofp-sheet [data-action="view-ofp"]', { state: "visible", timeout: 5000 });
      assert(await page.locator('#ofp-sheet [data-action="download-ofp"]').isVisible(), "baixar OFP ausente na prévia");

      // aciona download via clique real no botão (handler direto ou delegado)
      const [dl2] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.locator('#ofp-sheet [data-action="download-ofp"]').click(),
      ]);
      const f2 = await readDownloadText(dl2);
      assert(f2.text.includes("OFP TESTE SBGR-SBSP"), "conteúdo do download da prévia incorreto");

      await page.click('#ofp-sheet [data-action="view-ofp"]');
      await page.waitForSelector("#plan-ofp-modal:not(.hidden)", { timeout: 5000 });
      await page.click("#plan-ofp-modal [data-close]");
      await page.waitForFunction(() => document.getElementById("plan-ofp-modal").classList.contains("hidden"),
        null, { timeout: 5000 });
      await closeOfpSheet(page);
    });

    await step(channel, "OFP sem html: fallback explícito e sem ações de html", async () => {
      await seedPlan(page, {
        origem: "manual",
        ofp: {
          summary: { route_distance: 18.5 },
          origin: { icao_code: "SBGR" }, destination: { icao_code: "SBSP" },
          navlog: [],
        },
      });
      assert.strictEqual(await page.locator('[data-foot="ofp-download"]').count(), 0, "download html não deveria aparecer no rodapé");
      assert.strictEqual(await page.locator('#plan-footer a[href*="example.test"]').count(), 0, "link PDF não deveria aparecer");

      await openOfpSheet(page);
      await expandSheetSection(page, "Prévia do Briefing");
      const sheetText = await page.locator("#ofp-sheet-body").innerText();
      assert(sheetText.includes("Texto bruto do OFP indisponível"), `fallback ausente: ${sheetText.slice(0, 300)}`);
      assert.strictEqual(await page.locator('#ofp-sheet [data-action="view-ofp"]').count(), 0, "tela cheia não deveria aparecer");
      assert.strictEqual(await page.locator('#ofp-sheet [data-action="download-ofp"]').count(), 0, "baixar OFP na prévia não deveria aparecer");
      assert.strictEqual(await page.locator("#plan-preview-frame").count(), 0, "iframe de prévia não deveria existir sem html");
      await closeOfpSheet(page);
    });

    await step(channel, "OFP com pdf sem html: mostra PDF e fallback de html", async () => {
      await seedPlan(page, {
        origem: "simbrief",
        ofp: {
          pdf_url: "https://example.test/only.pdf",
          summary: { route_distance: 18.5 },
          origin: { icao_code: "SBGR" }, destination: { icao_code: "SBSP" },
        },
      });
      const pdfHref = await page.locator('#plan-footer a.plan-foot-secondary[href]').getAttribute("href");
      assert.strictEqual(pdfHref, "https://example.test/only.pdf");
      assert.strictEqual(await page.locator('[data-foot="ofp-download"]').count(), 0);

      await openOfpSheet(page);
      await expandSheetSection(page, "Prévia do Briefing");
      const sheetText = await page.locator("#ofp-sheet-body").innerText();
      assert(sheetText.includes("Texto bruto do OFP indisponível"), "fallback ausente com pdf sem html");
      await closeOfpSheet(page);
    });

    const benign = consoleErrors.filter((m) => !/favicon/i.test(m));
    assert.deepStrictEqual(benign, [], `erros de console [${channel}]: ${JSON.stringify(benign)}`);
  } finally {
    await page.close();
    await context.close();
    await browser.close();
  }
}

(async () => {
  assertSourceGuards();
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
  const out = path.join(__dirname, "plan_ofp_actions.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
