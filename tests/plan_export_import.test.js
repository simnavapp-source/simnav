// Testes da Etapa 3.1: exportar/importar planos locais (arquivo).
// Usa eventos reais do Playwright para cliques e setInputFiles para o seletor
// de arquivo (simula escolha do usuário). evaluate() apenas semeia/inspeciona estado.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=plan-export-test#/" node tests/plan_export_import.test.js
//   SIMNAV_CHANNELS=chrome,msedge node tests/plan_export_import.test.js
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright");
  process.exit(2);
}

const url = process.env.SIMNAV_URL ||
  "http://127.0.0.1:8000/?v=plan-export-test#/";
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
  const html = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "index.html"), "utf8");
  assert(app.includes('PLAN_EXPORT_SCHEMA = "simnav.plan-export.v1"'), "schema de exportação ausente");
  assert(html.includes('id="my-plans-export-all"'), "botão exportar todos ausente");
  assert(html.includes('id="my-plans-import"'), "botão importar ausente");
  assert(html.includes('id="my-plans-import-file"'), "input de importação ausente");
  assert(!app.includes("user_point_id"), "FlightPlan não pode ganhar user_point_id");
}

async function gotoPlanStateB(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" && !!document.querySelector(".rail-btn"),
    null, { timeout: 15000 });
  await page.evaluate(() => navigate("#/plano-voo"));
  await page.waitForFunction(() => location.hash === "#/plano-voo", null, { timeout: 10000 });
  await page.waitForSelector("#route-state-a:not(.hidden), #route-state-b:not(.hidden), #route-state-c:not(.hidden)",
    { timeout: 10000 });
  if (await page.locator("#route-state-a").isVisible()) {
    await page.click("#choice-manual");
  } else if (await page.locator("#route-state-c").isVisible()) {
    await page.click('[data-head="to-plans"]').catch(() => {});
    await page.evaluate(() => showRouteState("b")).catch(() => {});
  }
  await page.waitForSelector("#route-state-b:not(.hidden)", { timeout: 10000 });
  await page.waitForSelector("#my-plans", { timeout: 10000 });
}

async function seedPlans(page) {
  await page.evaluate(() => {
    const plans = [
      {
        id: "exp_plan_1",
        nome: "SBGR - SBSP",
        origem: "manual",
        criado: "2026-11-20T10:00:00.000Z",
        plan: {
          id: "exp_plan_1", origem: "manual", criado: "2026-11-20T10:00:00.000Z",
          dep: "SBGR", arr: "SBSP", alt: "", route: "SBGR DCT SBSP",
          cruise_alt: 35000, cruise_fl: 350, rules: "IFR", tas: null, etd: "",
          origin_lat: -23.4356, origin_lon: -46.4731,
          destination_lat: -23.6267, destination_lon: -46.6553,
          endpointsFromAirports: true,
          waypoints: [
            { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
            { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
          ],
          ofp: { summary: { route_distance: 18.5 } },
        },
      },
      {
        id: "exp_plan_2",
        nome: "SBGL - SBRJ",
        origem: "manual",
        criado: "2026-11-20T11:00:00.000Z",
        plan: {
          id: "exp_plan_2", origem: "manual", criado: "2026-11-20T11:00:00.000Z",
          dep: "SBGL", arr: "SBRJ", alt: "", route: "SBGL DCT SBRJ",
          cruise_alt: 10000, cruise_fl: 100, rules: "IFR", tas: null, etd: "",
          origin_lat: -22.81, origin_lon: -43.2506,
          destination_lat: -22.91, destination_lon: -43.1625,
          endpointsFromAirports: true,
          waypoints: [
            { ident: "SBGL", lat: -22.81, lon: -43.2506, via: "DCT" },
            { ident: "SBRJ", lat: -22.91, lon: -43.1625, via: "DCT" },
          ],
          ofp: { summary: { route_distance: 8.0 } },
        },
      },
    ];
    localStorage.setItem("simnav.planos.v1", JSON.stringify({ versao: 1, ativo: null, planos: plans }));
  });
}

async function readDownloadJson(download) {
  const filePath = await download.path();
  if (filePath) return JSON.parse(fs.readFileSync(filePath, "utf8"));
  const tmp = path.join(os.tmpdir(), "simnav-export-" + Date.now() + ".json");
  await download.saveAs(tmp);
  const data = JSON.parse(fs.readFileSync(tmp, "utf8"));
  try { fs.unlinkSync(tmp); } catch (e) {}
  return data;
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
      consoleErrors.push(t);
    }
  });

  try {
    await step(channel, "Preparação e estado vazio", async () => {
      await gotoPlanStateB(page);
      await page.evaluate(() => localStorage.clear());
      await page.reload({ waitUntil: "domcontentloaded" });
      await gotoPlanStateB(page);
      const text = await page.locator("#my-plans").innerText();
      assert(text.includes("Nenhum plano salvo ainda."), `esperava lista vazia: ${text}`);
    });

    await step(channel, "Exportar um plano", async () => {
      await seedPlans(page);
      await page.evaluate(() => renderMyPlans());
      await page.waitForSelector('#my-plans .my-plan[data-id="exp_plan_1"] [data-export]', { timeout: 10000 });
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.click('#my-plans .my-plan[data-id="exp_plan_1"] [data-export]'),
      ]);
      const json = await readDownloadJson(download);
      assert.strictEqual(json.schema, "simnav.plan-export.v1", `schema: ${json.schema}`);
      assert(Array.isArray(json.plans) && json.plans.length === 1, "esperava 1 plano");
      const p = json.plans[0].plan || {};
      assert.strictEqual(p.dep, "SBGR");
      assert.strictEqual(p.arr, "SBSP");
      assert(Array.isArray(p.waypoints) && p.waypoints.length === 2, "waypoints ausentes");
      assert(!JSON.stringify(json).includes("user_point_id"), "export vazou user_point_id");
    });

    await step(channel, "Exportar todos os planos", async () => {
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.click("#my-plans-export-all"),
      ]);
      const json = await readDownloadJson(download);
      assert.strictEqual(json.schema, "simnav.plan-export.v1");
      assert.strictEqual((json.plans || []).length, 2, `esperava 2 planos: ${(json.plans || []).length}`);
      const ids = json.plans.map((e) => e && e.id).sort();
      assert.deepStrictEqual(ids, ["exp_plan_1", "exp_plan_2"]);
    });

    await step(channel, "Importar arquivo e carregar plano", async () => {
      // captura do último export para reimportar
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.click("#my-plans-export-all"),
      ]);
      const exported = await readDownloadJson(download);
      const tmpFile = path.join(os.tmpdir(), "simnav-import-" + channel + "-" + Date.now() + ".json");
      fs.writeFileSync(tmpFile, JSON.stringify(exported, null, 2), "utf8");

      await page.evaluate(() => {
        localStorage.setItem("simnav.planos.v1", JSON.stringify({ versao: 1, ativo: null, planos: [] }));
        renderMyPlans();
      });
      await page.waitForFunction(() => document.querySelector("#my-plans").textContent.includes("Nenhum plano salvo"),
        null, { timeout: 5000 });

      await page.setInputFiles("#my-plans-import-file", tmpFile);
      try { fs.unlinkSync(tmpFile); } catch (e) {}
      await page.waitForFunction(() => (readPlanData().planos || []).length === 2, null, { timeout: 10000 });
      await page.waitForSelector('#my-plans .my-plan [data-load]', { timeout: 10000 });

      const importedIds = await page.evaluate(() => (readPlanData().planos || []).map((p) => p.id));
      assert.strictEqual(new Set(importedIds).size, 2, `ids duplicados: ${importedIds}`);
      // ids podem ser preservados se não colidem; ao reimportar em base vazia devem manter
      assert(importedIds.includes("exp_plan_1") && importedIds.includes("exp_plan_2"),
        `ids inesperados: ${importedIds}`);

      await page.click('#my-plans .my-plan[data-id="exp_plan_1"] [data-load]');
      await page.waitForFunction(() => planStore.get() && planStore.get().dep === "SBGR",
        null, { timeout: 10000 });
      const plan = await page.evaluate(() => {
        const p = planStore.get();
        return { dep: p.dep, arr: p.arr, route: p.route, wps: (p.waypoints || []).length };
      });
      assert.deepStrictEqual(plan, { dep: "SBGR", arr: "SBSP", route: "SBGR DCT SBSP", wps: 2 });
      // voltar para o estado B para acessar "Exportar todos" (estado C oculta a lista)
      await page.evaluate(() => { if (typeof showRouteState === "function") showRouteState("b"); });
      await page.waitForSelector("#route-state-b:not(.hidden)", { timeout: 10000 });
    });

    await step(channel, "Importar arquivo inválido não quebra estado", async () => {
      const before = await page.evaluate(() => (readPlanData().planos || []).length);
      const badFile = path.join(os.tmpdir(), "simnav-bad-" + channel + "-" + Date.now() + ".json");
      fs.writeFileSync(badFile, "{isso nao e json", "utf8");
      await page.setInputFiles("#my-plans-import-file", badFile);
      try { fs.unlinkSync(badFile); } catch (e) {}
      await page.waitForFunction((n) => (readPlanData().planos || []).length === n, before, { timeout: 5000 });
      const after = await page.evaluate(() => (readPlanData().planos || []).length);
      assert.strictEqual(after, before, "estado alterado por importação inválida");
    });

    await step(channel, "Reimportação trata colisão de ids", async () => {
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 10000 }),
        page.click("#my-plans-export-all"),
      ]);
      const exported = await readDownloadJson(download);
      const tmpFile = path.join(os.tmpdir(), "simnav-reimport-" + channel + "-" + Date.now() + ".json");
      fs.writeFileSync(tmpFile, JSON.stringify(exported, null, 2), "utf8");
      const before = await page.evaluate(() => (readPlanData().planos || []).length);
      await page.setInputFiles("#my-plans-import-file", tmpFile);
      try { fs.unlinkSync(tmpFile); } catch (e) {}
      await page.waitForFunction((n) => (readPlanData().planos || []).length === n + 2, before, { timeout: 10000 });
      const ids = await page.evaluate(() => (readPlanData().planos || []).map((p) => p.id));
      assert.strictEqual(new Set(ids).size, ids.length, `ids colidiram: ${ids}`);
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
  const out = path.join(__dirname, "plan_export_import.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
