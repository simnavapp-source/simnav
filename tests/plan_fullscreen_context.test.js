// Menu de contexto do mapa do Plano em tela cheia.
// O Fullscreen API coloca #route-map na camada superior do navegador: um menu
// position:fixed no body fica atrás do mapa e não recebe cliques. Estes testes
// verificam que menu, seletor de waypoints e janela de ponto entram no elemento
// em tela cheia, voltam ao body ao sair, e que inserir na rota continua funcionando.
//
// Uso:
//   SIMNAV_CHANNELS=chrome node tests/plan_fullscreen_context.test.js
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
const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=fs-context-test#/";
const startUrl = url.replace(/#.*$/, "#/plano-voo");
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
  assert(app.includes('const FULLSCREEN_MAP_OVERLAY_IDS = [\n  "plan-context-menu", "candidate-dialog", "app-dialog", "up-dialog",'),
    "a lista de overlays do mapa em tela cheia está ausente");
  assert(app.includes('"plan-map-toolbar", "plan-measure-readout", "plan-measure-help", "plan-map-legend",'),
    "a régua precisa continuar visível e acionável em tela cheia");
  assert(app.includes("function planMapIsFullscreen()") && app.includes('fs.id === "route-map"'),
    "a detecção de tela cheia precisa ser específica do mapa do Plano");
  assert(app.includes('document.addEventListener("fullscreenchange", syncFullscreenOverlays)'),
    "a sincronização de overlays no fullscreenchange está ausente");
  assert(app.includes("function restoreFullscreenOverlays()") &&
    app.includes("fullscreenOverlayHomes.clear()"),
    "os overlays precisam voltar ao lugar ao sair da tela cheia");
  assert(app.includes("moveOverlayIntoFullscreen(menu)"),
    "o menu de contexto precisa entrar na tela cheia");
  assert(app.includes("moveOverlayIntoFullscreen(dlg)"),
    "o seletor de waypoints precisa entrar na tela cheia");
  assert(html.includes("&amp;pesq50") && !html.includes("&amp;pesq37") && !html.includes("&amp;pesq38") && !html.includes("&amp;pesq39"),
    "o cache-bust da etapa 79 ausente");
}

async function setAirportExact(page, field, ident) {
  await page.fill("#route-" + field, ident.toLowerCase());
  await page.waitForFunction(({ field, ident }) => {
    const input = document.getElementById("route-" + field);
    const state = document.getElementById("route-" + field + "-name");
    return input && state && input.value === ident && state.classList.contains("ok");
  }, { field, ident }, { timeout: 12000 });
}

async function openPlan(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() =>
    !!document.getElementById("choice-manual") && typeof navigate === "function",
  null, { timeout: 15000 });
  if (await page.locator("#choice-manual").isVisible()) {
    await page.click("#choice-manual");
    await page.waitForFunction(() =>
      !document.getElementById("route-state-b").classList.contains("hidden"), null, { timeout: 10000 });
    await setAirportExact(page, "orig", "EDDG");
    await setAirportExact(page, "dest", "EGLL");
    await page.waitForFunction(() => {
      const p = planStore.get();
      return p && p.origem === "manual" && p.dep === "EDDG" && p.arr === "EGLL";
    }, null, { timeout: 15000 });
  } else {
    await page.waitForFunction(() => planStore.get() && planStore.get().origem === "manual",
      null, { timeout: 10000 });
  }
}

async function parentName(page, id) {
  return page.evaluate((elementId) => {
    const parent = document.getElementById(elementId).parentElement;
    return parent.id || parent.tagName;
  }, id);
}

async function menuHit(page) {
  return page.evaluate(() => {
    const menu = document.getElementById("plan-context-menu");
    const r = menu.getBoundingClientRect();
    const hit = document.elementFromPoint(Math.round(r.x + r.width / 2), Math.round(r.y + 12));
    return !!(hit && menu.contains(hit));
  });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1296, height: 886 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    await step(channel, "Plano manual preparado", async () => {
      await openPlan(page);
      await page.waitForFunction(() => typeof routeMap !== "undefined" &&
        !!document.querySelector(".pm-fullscreen-btn"), null, { timeout: 15000 });
      assert.strictEqual(await parentName(page, "plan-context-menu"), "BODY");
    });

    await step(channel, "Overlays entram na tela cheia", async () => {
      await page.click(".pm-fullscreen-btn");
      await page.waitForFunction(() =>
        document.fullscreenElement && document.fullscreenElement.id === "route-map" &&
        ["plan-context-menu", "candidate-dialog", "up-dialog"].every((id) =>
          document.getElementById(id).parentElement.id === "route-map"),
      null, { timeout: 5000 });
      assert.strictEqual(await parentName(page, "plan-context-menu"), "route-map");
      assert.strictEqual(await parentName(page, "candidate-dialog"), "route-map");
      assert.strictEqual(await parentName(page, "up-dialog"), "route-map");
    });

    let beforeWps = 0;
    await step(channel, "Botão direito abre um menu clicável", async () => {
      const box = await page.locator("#route-map").boundingBox();
      await page.mouse.click(Math.round(box.x + box.width * 0.55),
        Math.round(box.y + box.height * 0.6), { button: "right" });
      await page.waitForFunction(() =>
        !document.getElementById("plan-context-menu").classList.contains("hidden"),
      null, { timeout: 5000 });
      const items = await page.evaluate(() =>
        Array.from(document.querySelectorAll("#plan-context-menu button")).map((b) => b.textContent));
      assert(items.some((s) => /Adicionar ponto aqui|Inserir ponto no trecho/.test(s)),
        `sem ação de inserir: ${JSON.stringify(items)}`);
      assert(items.includes("Salvar como ponto de usuário"),
        `sem ação de ponto de usuário: ${JSON.stringify(items)}`);
      assert(await menuHit(page), "o menu está atrás do mapa em tela cheia");
    });

    await step(channel, "Seletor de waypoints visível em tela cheia", async () => {
      beforeWps = await page.evaluate(() => (planStore.value.waypoints || []).length);
      await page.click('#plan-context-menu button[data-editor-action="add-here"], ' +
        '#plan-context-menu button[data-editor-action="insert-leg"]');
      await page.waitForFunction(() =>
        !document.getElementById("candidate-dialog").classList.contains("hidden"),
      null, { timeout: 10000 });
      assert.strictEqual(await parentName(page, "candidate-dialog"), "route-map");
      const cardHit = await page.evaluate(() => {
        const dlg = document.getElementById("candidate-dialog");
        const card = dlg.querySelector(".confirm-dialog__card");
        const r = card.getBoundingClientRect();
        const hit = document.elementFromPoint(Math.round(r.x + r.width / 2), Math.round(r.y + 20));
        return !!(hit && card.contains(hit));
      });
      assert(cardHit, "o seletor de waypoints está atrás do mapa em tela cheia");
      assert(await page.locator('#candidate-dialog [data-dialog="insert"]').count() === 1,
        "o seletor não oferece Inserir na rota");
    });

    await step(channel, "Waypoint inserido em tela cheia e salvo", async () => {
      await page.click('#candidate-dialog [data-dialog="insert"]');
      await page.waitForFunction((before) =>
        (planStore.value.waypoints || []).length === before + 1,
      beforeWps, { timeout: 15000 });
      await page.waitForFunction((before) => {
        const data = JSON.parse(localStorage.getItem("simnav.planos.v1") || "{}");
        const plan = data.planos.find((p) => p.id === data.ativo);
        return !!(plan && (plan.plan.waypoints || []).length === before + 1);
      }, beforeWps, { timeout: 15000 });
    });

    await step(channel, "Measuring Tape mede em tela cheia", async () => {
      await page.waitForFunction(() =>
        document.getElementById("candidate-dialog").classList.contains("hidden"),
      null, { timeout: 5000 });
      assert.strictEqual(await parentName(page, "plan-map-toolbar"), "route-map");
      const dock = page.locator('#plan-map-toolbar [data-maptool-toggle="plan"]');
      if (await dock.getAttribute("aria-expanded") !== "true") await dock.click();
      const chip = '#plan-map-toolbar [data-plan-layer="ruler"]';
      await page.click(chip);
      await page.waitForFunction(() =>
        typeof planMeasureTool !== "undefined" && planMeasureTool.active,
      null, { timeout: 5000 });
      const box = await page.locator("#route-map").boundingBox();
      await page.mouse.click(Math.round(box.x + box.width * 0.45),
        Math.round(box.y + box.height * 0.55));
      await page.mouse.click(Math.round(box.x + box.width * 0.65),
        Math.round(box.y + box.height * 0.7));
      await page.waitForFunction(() => {
        const el = document.getElementById("plan-measure-readout");
        return el && !el.classList.contains("hidden") && /Rumo/.test(el.textContent) && /NM/.test(el.textContent);
      }, null, { timeout: 5000 });
      assert.strictEqual(await parentName(page, "plan-measure-readout"), "route-map");
      assert.strictEqual(await parentName(page, "plan-measure-help"), "route-map");
      const drawn = await page.evaluate(() =>
        planMeasureTool.group ? planMeasureTool.group.getLayers().length : 0);
      assert(drawn > 0, "a fita não desenhou trechos em tela cheia");
      await page.mouse.click(Math.round(box.x + box.width * 0.5),
        Math.round(box.y + box.height * 0.5), { button: "right" });
      await page.waitForFunction(() =>
        typeof planMeasureTool !== "undefined" && planMeasureTool.count === 0 &&
        (!planMeasureTool.group || planMeasureTool.group.getLayers().length === 0),
      null, { timeout: 5000 });
      assert(!(await page.evaluate(() =>
        document.getElementById("plan-context-menu").classList.contains("hidden"))),
      "o botão direito precisa abrir o menu do ponto medido");
      const addAction = '#plan-context-menu [data-editor-action="add-here"], ' +
        '#plan-context-menu [data-editor-action="insert-leg"]';
      assert.strictEqual(await page.locator(addAction).count(), 1,
        "o menu precisa oferecer inserir o ponto medido na rota");
      assert(await page.evaluate(() => planMeasureTool.active),
        "limpar com botão direito não pode desarmar a ferramenta");
      await page.click(addAction);
      await page.waitForSelector("#candidate-dialog:not(.hidden)", { timeout: 5000 });
      assert((await page.locator("#candidate-dialog").innerText()).includes("Coordenadas"),
        "o seletor de ponto não recebeu a coordenada medida da fita");
      await page.click('#candidate-dialog [data-dialog="cancel"]');
      await page.keyboard.press("Escape");
      await page.waitForFunction(() =>
        typeof planMeasureTool !== "undefined" && !planMeasureTool.active,
      null, { timeout: 5000 });
      await page.waitForFunction(() =>
        typeof planMeasureTool !== "undefined" && !planMeasureTool.active,
      null, { timeout: 5000 });
    });

    await step(channel, "Overlays voltam ao lugar ao sair da tela cheia", async () => {
      await page.click(".pm-fullscreen-btn");
      await page.waitForFunction(() =>
        !document.fullscreenElement &&
        ["plan-context-menu", "candidate-dialog", "up-dialog"].every((id) => {
          const p = document.getElementById(id).parentElement;
          return !p.id && p.tagName === "BODY";
        }) &&
        ["plan-map-toolbar", "plan-measure-readout", "plan-measure-help", "plan-map-legend"].every((id) => {
          const p = document.getElementById(id).parentElement;
          return !p.id && p.tagName === "DIV";
        }), null, { timeout: 5000 });
      assert.strictEqual(await parentName(page, "plan-context-menu"), "BODY");
      assert.strictEqual(await parentName(page, "candidate-dialog"), "BODY");
      assert.strictEqual(await parentName(page, "up-dialog"), "BODY");
      for (const id of ["plan-map-toolbar", "plan-measure-readout", "plan-measure-help", "plan-map-legend"]) {
        assert.strictEqual(await parentName(page, id), "DIV", `${id} não voltou para .plan-map`);
      }
      const box = await page.locator("#route-map").boundingBox();
      await page.mouse.click(Math.round(box.x + box.width * 0.5),
        Math.round(box.y + box.height * 0.5), { button: "right" });
      await page.waitForFunction(() =>
        !document.getElementById("plan-context-menu").classList.contains("hidden"),
      null, { timeout: 5000 });
      assert(await menuHit(page), "o menu parou de funcionar no modo normal");
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: overlays no fullscreen e cache pesq50.");
  for (const channel of channels) await runChannel(channel);
  const failed = results.filter((r) => !r.ok);
  const out = path.join(ROOT, "tests", "plan_fullscreen_context.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2) + "\n");
  console.log(`OK: ${results.length - failed.length}/${results.length} verificações. Resultado salvo em ${out}`);
  if (failed.length) process.exitCode = 1;
})().catch((e) => {
  console.error(String(e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
