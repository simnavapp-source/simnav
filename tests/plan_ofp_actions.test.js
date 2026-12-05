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
  assert(app.includes('data-foot="generate-ofp"'), "geração local do OFP ausente no rodapé");
  assert(app.includes('data-foot="vatsim-export"') && app.includes('data-foot="ivao-export"'),
    "ações de VATSIM/IVAO ausentes no rodapé");
  assert(app.includes('openNetworkFlightPlan("vatsim", plan)') &&
    app.includes('openNetworkFlightPlan("ivao", plan)'),
  "cliques de VATSIM/IVAO não estão ligados ao envio");
  assert(app.includes("generator: \"simnav-local\"") && app.includes("p.ofp.plan_html = buildLocalOfpHtml(p);"),
    "o OFP gerado localmente não ficou disponível para download");
  assert(app.includes('data-action="download-ofp"'), "ação de download na prévia ausente");
  assert(app.includes("function regeneratePlanOfp(btn)") &&
    app.includes('data-action="preview-regenerate"'),
  "regeneração do OFP sem editar a rota ausente");
  assert(app.includes('id="plan-generated-preview"') &&
    app.includes('data-ofp-action="print"') && app.includes('data-ofp-action="edit"') &&
    app.includes('openOfpModal(generated.ofp.plan_html, { generated: true })'),
    "a prévia em tela cheia do plano gerado não existe");
  assert(app.includes("function ofpPreviewHtml(html)") &&
    app.includes("html,body{background:#fff!important}") &&
    app.includes("frame.srcdoc = generated ? ofpPreviewHtml(html)"),
    "o preview do OFP precisa ter papel branco e tipografia própria");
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
      dep: "SBGR", arr: "SBSP", route: opts.route || "SBGR DCT SBSP",
      cruise_alt: opts.cruise_alt || 35000, cruise_fl: opts.cruise_fl || 350,
      rules: opts.rules || "IFR",
      origin_lat: -23.4356, origin_lon: -46.4731,
      destination_lat: -23.6267, destination_lon: -46.6553,
      endpointsFromAirports: true,
      waypoints: opts.waypoints || [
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
  await page.waitForFunction(() => {
    const foot = document.getElementById("plan-footer");
    return !!(foot && foot.children.length > 0);
  }, null, { timeout: 10000 });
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

    await step(channel, "Geração local preserva impressão, exportação e SimBrief", async () => {
      await seedPlan(page, { origem: "manual" });
      await page.click('[data-foot="generate-ofp"]');
      await page.waitForFunction(() => {
        const p = planStore.get();
        return !!(p && p.ofp && p.ofp.generator === "simnav-local" &&
          p.ofp.plan_html && p.ofp.navlog.length);
      }, null, { timeout: 20000 });
      await page.waitForSelector("#plan-ofp-modal:not(.hidden)", { timeout: 5000 });
      await page.click("#plan-ofp-modal [data-close]");
      for (const sel of [
        '[data-foot="generate-ofp"]', '[data-foot="ofp-download"]',
        '[data-foot="print-ofp"]', '[data-foot="export"]',
        '[data-foot="simbrief-export"]',
      ]) {
        assert.strictEqual(await page.locator(sel).count(), 1, `ação ausente após gerar: ${sel}`);
      }

      const [printPage] = await Promise.all([
        page.waitForEvent("popup", { timeout: 10000 }),
        page.click('[data-foot="print-ofp"]'),
      ]);
      await printPage.waitForLoadState("domcontentloaded").catch(() => {});
      assert((await printPage.title()).includes("OFP"), "a impressão não abriu o OFP");
      await printPage.close();

      await page.click('[data-foot="export"]');
      await page.waitForSelector("#simnav-export-modal", { timeout: 5000 });
      assert(await page.locator('#simnav-export-modal [data-act="export"]').isVisible(),
        "a exportação não abriu as opções de arquivo");
      await page.click('#simnav-export-modal [data-act="cancel"]');

      await page.evaluate(() => {
        window.__simbriefOpened = [];
        window.open = (url) => { window.__simbriefOpened.push(String(url || "")); return null; };
      });
      await page.evaluate(() => document.querySelector('[data-foot="simbrief-export"]').click());
      const simbriefUrl = await page.evaluate(() => (window.__simbriefOpened || []).pop() || "");
      assert(simbriefUrl.includes("dispatch.simbrief.com/options/custom"),
        `SimBrief não recebeu o plano: ${simbriefUrl}`);
      assert(simbriefUrl.includes("orig=SBGR") && simbriefUrl.includes("dest=SBSP"),
        `SimBrief recebeu origem/destino errados: ${simbriefUrl}`);
    });

    await step(channel, "VATSIM e IVAO abrem com o FPL atual", async () => {
      await seedPlan(page, { origem: "manual" });
      await page.evaluate(() => {
        const p = planStore.get();
        p.flight_number = "NAV123";
        p.aircraft_icao = "A320";
        p.aircraft_reg = "PRABC";
        p.operator = "NAV";
        p.cruise_fl = 350;
        p.cruise_alt = 35000;
        p.etd = "2026-12-03T13:45:00Z";
        p.ofp = p.ofp || {};
        p.ofp.times = { est_time_enroute: "02:10:00", endurance: "03:25:00" };
        p.ofp.aircraft_info = {
          icaocode: "A320", reg: "PRABC", equip_category: "M",
          equip_navigation: "SDE2E3FGHIRWY", equip_transponder: "LB1",
        };
        p.ofp.atc = { flight_type: "S", flight_rules: "I",
          section18: "PBN/B2 PER/C RMK/TCAS" };
        planStore.set(p, { persist: false });
        renderPlanFooter(p, !!(p.ofp && p.ofp.plan_html));
        window.__networkOpened = [];
        window.open = (url) => { window.__networkOpened.push(String(url || "")); return null; };
      });

      await page.click('[data-foot="vatsim-export"]');
      const vatsimUrl = await page.evaluate(() => window.__networkOpened.pop() || "");
      assert(vatsimUrl.startsWith("https://my.vatsim.net/pilots/flightplan?"),
        `VATSIM não abriu: ${vatsimUrl}`);
      const vatsim = new URL(vatsimUrl);
      assert.strictEqual(vatsim.searchParams.get("fuel_time"), "0325");
      assert.strictEqual(vatsim.searchParams.get("altitude"), "35000",
        `altitude em pés ausente: ${vatsim.searchParams.get("altitude")}`);
      const rawFpl = vatsim.searchParams.get("raw");
      const rawSpeed = (rawFpl.match(/-N(\d{4})F/) || [])[1] || "";
      assert(Number(vatsim.searchParams.get("speed")) > 0 &&
        String(Number(vatsim.searchParams.get("speed"))) === String(Number(rawSpeed)),
        `TAS do campo não casa com o FPL: ${vatsim.searchParams.get("speed")} / ${rawSpeed}`);
      assert(rawFpl.includes("(FPL-NAV123-IS") &&
        rawFpl.includes("-A320/M-SDE2E3FGHIRWY/LB1"),
        `FPL da VATSIM incorreto: ${rawFpl}`);

      await page.click('[data-foot="ivao-export"]');
      const ivaoUrl = await page.evaluate(() => window.__networkOpened.pop() || "");
      assert(ivaoUrl.startsWith("https://fpl.ivao.aero/flight-plans/create?flightPlan="),
        `IVAO não abriu: ${ivaoUrl}`);
      const payload = JSON.parse(Buffer.from(
        decodeURIComponent(ivaoUrl.split("flightPlan=")[1]), "base64").toString("utf8"));
      assert.strictEqual(payload.callsign, "NAV123");
      assert.strictEqual(payload.aircraftId, "A320");
      assert.deepStrictEqual(payload.aircraftEquipments,
        ["S", "D", "E2", "E3", "F", "G", "H", "I", "R", "W", "Y"]);
      assert.strictEqual(payload.altitudeType, "F");
      assert.strictEqual(payload.altitude, 350);
      assert.strictEqual(payload.eet, 7800);
      assert.strictEqual(payload.endurance, 12300);
    });

    await step(channel, "Regeneração direta sem editar a rota", async () => {
      await seedPlan(page, { origem: "manual" });
      await page.click('[data-foot="generate-ofp"]');
      await page.waitForFunction(() => {
        const p = planStore.get();
        return !!(p && p.ofp && p.ofp.generated_at);
      }, null, { timeout: 20000 });
      const firstAt = await page.evaluate(() => planStore.get().ofp.generated_at);
      await page.waitForSelector("#plan-ofp-modal:not(.hidden)", { timeout: 5000 });
      await page.click("#plan-ofp-modal [data-close]");
      assert.strictEqual(await page.locator('[data-foot="generate-ofp"]').innerText(),
        "Gerar novamente");
      assert.strictEqual(await page.locator(
        '#plan-generated-preview [data-action="preview-regenerate"]').count(), 1);
      await page.click('#plan-generated-preview [data-action="preview-regenerate"]');
      await page.waitForFunction((prev) => {
        const p = planStore.get();
        return !!(p && p.ofp && p.ofp.generated_at && p.ofp.generated_at !== prev);
      }, firstAt, { timeout: 20000 });
      assert.strictEqual(await page.locator('[data-foot="generate-ofp"]').count(), 1);
      assert.strictEqual(await page.locator(
        '#plan-generated-preview [data-action="preview-regenerate"]').count(), 1);
      await page.waitForSelector("#plan-ofp-modal:not(.hidden)", { timeout: 5000 });
      await page.click("#plan-ofp-modal [data-close]");
    });

    await step(channel, "Prévia em tela cheia após gerar o plano", async () => {
      await seedPlan(page, { origem: "manual" });
      await page.click('[data-foot="generate-ofp"]');
      await page.waitForSelector("#plan-ofp-modal:not(.hidden)", { timeout: 20000 });
      assert.strictEqual(await page.locator("#plan-ofp-modal .plan-modal__title").innerText(),
        "Prévia do OFP gerado");
      const frameText = await page.locator("#plan-ofp-modal iframe").getAttribute("srcdoc");
      assert(frameText.includes("SIMNAV · OPERATIONAL FLIGHT PLAN") &&
        frameText.includes("SBGR") && frameText.includes("SBSP"),
        "a prévia não mostrou o OFP impresso");
      const visual = await page.frameLocator("#plan-ofp-modal iframe").locator("body").evaluate((b) => ({
        bg: getComputedStyle(b).backgroundColor,
        title: (b.querySelector("h1") || {}).textContent,
        titleSize: b.querySelector("h1") ? getComputedStyle(b.querySelector("h1")).fontSize : "",
      }));
      assert.strictEqual(visual.bg, "rgb(255, 255, 255)", `preview com fundo escuro: ${visual.bg}`);
      assert(visual.title === "SIMNAV · OPERATIONAL FLIGHT PLAN" && visual.titleSize === "20px",
        `preview sem tipografia ampliada: ${JSON.stringify(visual)}`);
      for (const sel of [
        '#plan-ofp-modal [data-ofp-action="print"]',
        '#plan-ofp-modal [data-ofp-action="edit"]',
        '#plan-ofp-modal [data-ofp-action="export"]',
      ]) {
        assert(await page.locator(sel).isVisible(), `ação ausente na prévia: ${sel}`);
      }
      await page.click('#plan-ofp-modal [data-ofp-action="export"]');
      await page.waitForSelector("#simnav-export-modal", { timeout: 5000 });
      await page.click('#simnav-export-modal [data-act="cancel"]');
      await page.waitForSelector("#plan-generated-preview", { timeout: 5000 });
    });

    await step(channel, "VFR: ponto local vira coordenada na rota, OFP e SimBrief", async () => {
      await seedPlan(page, {
        origem: "manual", rules: "VFR", cruise_alt: 3500, cruise_fl: 35,
        route: "SBGR DCT SBSP",
        waypoints: [
          { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
          { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
        ],
      });
      await page.evaluate(() => insertWaypointFromSearch("MEUPO", -23.5, -46.6, "user"));
      await page.waitForFunction(() =>
        (document.getElementById("route-input") || {}).value?.includes("233000S0463600W"),
      null, { timeout: 10000 });

      const outputs = await page.evaluate(() => {
        const p = planStore.get();
        const u = new URL(simbriefExportUrl(p));
        return {
          input: document.getElementById("route-input").value,
          storedRoute: p.route,
          simbrief: u.searchParams.get("route"),
          ofp: buildLocalOfpHtml(p).includes("233000S0463600W"),
          fpl: buildFplText(p).includes("233000S0463600W"),
        };
      });
      assert(!outputs.input.includes("MEUPO"), `apelido local no campo de rota: ${outputs.input}`);
      assert(!outputs.storedRoute.includes("MEUPO"), `apelido local na rota salva: ${outputs.storedRoute}`);
      assert(outputs.simbrief.includes("233000S0463600W"), `SimBrief sem coordenada: ${outputs.simbrief}`);
      assert(!outputs.simbrief.includes("MEUPO"), `SimBrief recebeu apelido local: ${outputs.simbrief}`);
      assert(outputs.ofp && outputs.fpl, "OFP/FPL não receberam a coordenada do ponto local");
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
