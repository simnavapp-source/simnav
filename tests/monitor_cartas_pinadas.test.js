// Painel de Voo: o widget "Cartas" é um único botão no catálogo. Ao adicioná-lo,
// ele mostra só as cartas fixadas no voo; o piloto escolhe uma e o PDF abre
// dentro do próprio quadro. Cada página adicionada guarda a sua escolha.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=monitor-cartas-test#/" node tests/monitor_cartas_pinadas.test.js
//   SIMNAV_CHANNELS=chrome node tests/monitor_cartas_pinadas.test.js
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

const url = process.env.SIMNAV_URL ||
  "http://127.0.0.1:8000/?v=monitor-cartas-test#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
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
  const catalog = app.slice(app.indexOf("const MONITOR_WIDGET_GROUPS = ["),
    app.indexOf("const MONITOR_WIDGET_CATALOG = MONITOR_WIDGET_GROUPS.flatMap"));
  assert(!catalog.includes("carta-aproximacao") && !catalog.includes("carta-aeroporto"),
    "catálogo ainda oferece cartas individuais");
  assert.strictEqual((catalog.match(/id:"cartas-fixadas"/g) || []).length, 1,
    "deve existir apenas um botão Cartas no catálogo");
  assert(app.includes("function monitorChartChooser") && app.includes("function monitorChartLoad") &&
    app.includes("function monitorChartRenderPage") && app.includes("function monitorSetSlotChartKey") &&
    app.includes("function monitorChartZoomAt") && app.includes("function monitorAddChartPage"),
    "o card de Cartas não escolhe, renderiza, aplica zoom nem adiciona página");
  const viewerHtml = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "index.html"), "utf8");
  assert(app.includes("async function stepPdfPage(delta)") &&
    app.includes('bind("v-prev", async () => { if (!await stepPdfPage(-1)) stepFlightChart(-1); })') &&
    app.includes('bind("v-next", async () => { if (!await stepPdfPage(1)) stepFlightChart(1); })') &&
    app.includes("$(\"v-page\").value = state.pdfPage"),
    "as setas do visualizador precisam mudar de página no PDF e só depois trocar de carta");
  const closeBtn = viewerHtml.slice(viewerHtml.indexOf('id="v-close"'),
    viewerHtml.indexOf("</button>", viewerHtml.indexOf('id="v-close"')));
  assert(closeBtn.includes(">Fechar") && !closeBtn.includes("<svg"),
    "o botão Fechar do visualizador não pode ter o ícone X");
  assert(app.includes('stage.addEventListener("wheel"') && app.includes("e.ctrlKey") &&
    app.includes("Math.min(availW"),
    "o visualizador do card não tem zoom com mouse nem enquadra a página inteira");
  assert(app.includes('mk("⟲", "Rotacionar 90° à esquerda"') &&
    app.includes("monitorChartRotate(inst, -1)") &&
    app.includes('mk("⟳", "Rotacionar 90° à direita"') &&
    app.includes("monitorChartRotate(inst, 1)") &&
    app.includes('mk("+", "Adicionar outra carta"') &&
    app.includes("function monitorChartInsets") && app.includes("rotation: inst.chartRotation"),
    "o card não tem giro para os dois lados, adicionar página e enquadramento");
  assert(!app.includes('mk("−"') && !app.includes("monitorChartMaximize") &&
    !app.includes("mk(\"⤢\"") && !app.includes('"Ampliar"'),
    "a barra do card ainda tem botões de zoom/maximizar");
  const css = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "style.css"), "utf8");
  assert(app.includes("stage.style.padding") && app.includes("stage.scrollLeft = canvas.offsetLeft") &&
    app.includes("stage.scrollTop = canvas.offsetTop") &&
    css.includes(".mw-chart-stage") && css.includes("overflow: auto"),
    "o card ainda usa moldura/transform que corta a folha em vez de rolagem");
  assert(!app.includes('title="Escolher outra carta pinada"') && !app.includes('mk("Trocar"'),
    "o card ainda troca a carta em vez de adicionar outra página");
  assert(app.includes("current.push(monitorSlotPageEntry(w.id))") &&
    !app.includes("current.length > 6") && !app.includes("slot.paginas.length >= 6"),
    "o catálogo ainda limita ou bloqueia páginas extras de Cartas");
  const views = app.slice(app.indexOf("function monitorSlotViewPages(paginas, slotId)"),
    app.indexOf("function monitorDataInstances(ids)"));
  assert(!views.includes("pinned.forEach") && views.includes("chartKey"),
    "as páginas Cartas ainda são escolhidas automaticamente");
}

function stubPdf(page) {
  return page.evaluate(() => {
    window.__chartUrls = [];
    window.__pdfViewports = [];
    window.pdfjsLib = { GlobalWorkerOptions: { workerSrc: "" }, getDocument: ({ url }) => {
      window.__chartUrls.push(url);
      return {
        promise: Promise.resolve({
          numPages: 1,
          getPage: async () => ({
            getViewport: (opts = {}) => {
              const rotation = ((opts.rotation || 0) % 360 + 360) % 360;
              window.__pdfViewports.push({ scale: opts.scale || 1, rotation });
              const sideways = rotation === 90 || rotation === 270;
              const w = sideways ? 240 : 160;
              const h = sideways ? 160 : 240;
              return { width: w * (opts.scale || 1), height: h * (opts.scale || 1) };
            },
            render: () => ({ promise: Promise.resolve(), cancel: () => {} }),
          }),
          destroy: () => {},
        }),
      };
    } };
  });
}

async function waitBoot(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" &&
    typeof monitorMount === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.waitForSelector("#view-launcher.active .launcher", { timeout: 15000 });
}

async function boot(page) {
  await waitBoot(page);
  await page.evaluate(() => {
    try { localStorage.clear(); } catch (e) {}
    try {
      localStorage.setItem("simnav.painel.v1", JSON.stringify({
        versao: 2,
        perfilAtivo: "Cruzeiro",
        perfis: {
          Cruzeiro: {
            layout: "2x2",
            slots: [
              { id: 1, paginas: [] },
              { id: 2, paginas: [] },
              { id: 3, paginas: [] },
              { id: 4, paginas: [] },
            ],
          },
        },
      }));
    } catch (e) {}
    if (typeof monitorState !== "undefined") {
      monitorState.mounted = false;
      monitorState.profile = null;
    }
    try { if (typeof ws !== "undefined" && ws && ws.close) ws.close(); } catch (e) {}
    try { if (typeof stopTelemetryWS === "function") stopTelemetryWS(); } catch (e) {}
  });
  await openMonitor(page);
}

async function openMonitor(page) {
  await stubPdf(page);
  const icon = page.locator('#view-launcher .app-icon[data-route="#/painel-voo"]').first();
  await icon.click();
  await page.waitForFunction(() => document.querySelector("#view-instr") &&
    document.querySelector("#view-instr").classList.contains("active"), null, { timeout: 10000 });
  await page.waitForSelector("#monitor .monitor-slot", { timeout: 10000 });
}

function seedPlan(page) {
  return page.evaluate(() => {
    const c1 = { id: "adc-go", source: "aisweb", name: "SBGO ADC", type: "ADC", url: "/api/charts/fake/adc-go", page: 1 };
    const c2 = { id: "sid-go", source: "aisweb", name: "SBGO SID", type: "SID", url: "/api/charts/fake/sid-go", page: 1 };
    const automatica = { id: "iac-auto", source: "aisweb", name: "SBGO IAC AUTOMÁTICA", type: "IAC", url: "/api/charts/fake/iac-auto", page: 1 };
    const plan = {
      id: "cartas_pinadas_plan",
      origem: "manual",
      criado: new Date().toISOString(),
      dep: "SBGO", arr: "SBSP", route: "SBGO DCT SBSP",
      cruise_alt: 10000, cruise_fl: 100, rules: "IFR",
      flight_number: "TSTCRT", aircraft_icao: "C172",
      origin_lat: -16.6799, origin_lon: -49.2550,
      destination_lat: -23.4356, destination_lon: -46.4731,
      cartasVoo: [
        { key: "aisweb|adc-go|1", role: "fixada", suggested: false, icao: "SBGO", chart: c1 },
        { key: "aisweb|sid-go|1", role: "fixada", suggested: false, icao: "SBGO", chart: c2 },
        { key: "aisweb|iac-auto|1", role: "chegada", suggested: true, icao: "SBGO", chart: automatica },
      ],
      cartasRemovidas: [],
    };
    if (typeof normalizeFlightPlanShape === "function") normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
    if (typeof refreshMonitorChartWidgets === "function") refreshMonitorChartWidgets();
  });
}

async function addCartasPage(page) {
  const slot = page.locator("#monitor .monitor-slot").first();
  const item = slot.locator(".mw-slot-catalog__item").filter({ hasText: "Cartas" }).first();
  await item.waitFor();
  assert(await item.isEnabled(), "Cartas ficou desativado; o piloto precisa poder adicionar outra página");
  await item.click();
  await slot.locator(".mw-slot-catalog__save").click();
  await slot.locator(".page[data-widget=\"cartas-fixadas\"] .mw-chart-choose__head").last().waitFor();
}

async function choosePinned(page, pageIndex, name, urlPart) {
  const slot = page.locator("#monitor .monitor-slot").first();
  if (pageIndex > 0) {
    await slot.locator(`.slot-dot[data-page="${pageIndex}"]`).click();
  }
  const pageEl = slot.locator(`.page[data-page-index="${pageIndex}"]`);
  await pageEl.locator(".mw-chart", { hasText: name }).click();
  await page.waitForFunction(({ index, part }) => {
    const canvas = document.querySelector(`#monitor .monitor-slot .page[data-page-index="${index}"] canvas.mw-chart-canvas`);
    const used = (window.__chartUrls || []).some((u) => u.includes(part));
    return !!(canvas && canvas.width > 0 && used);
  }, { index: pageIndex, part: urlPart }, { timeout: 8000 });
  const state = await page.evaluate(() => ({
    viewerOpen: !document.querySelector("#viewer").classList.contains("hidden"),
    panelExpanded: document.querySelector("#monitor .monitor-slot").classList.contains("expanded"),
  }));
  assert(!state.viewerOpen, "a carta abriu no visualizador grande em vez de ficar no quadro");
  assert(!state.panelExpanded, "clicar/arrastar a carta expandiu o painel");
}

async function chartState(page, index) {
  return page.evaluate((i) => {
    const pg = document.querySelector(`#monitor .monitor-slot .page[data-page-index="${i}"]`);
    const inst = pg && pg._inst;
    const stage = pg && pg.querySelector(".mw-chart-stage");
    const canvas = pg && pg.querySelector("canvas.mw-chart-canvas");
    const sr = stage && stage.getBoundingClientRect();
    const cr = canvas && canvas.getBoundingClientRect();
    const slot = stage && stage.closest(".monitor-slot");
    const header = slot && slot.querySelector(".slot-header");
    const tools = pg && pg.querySelector(".mw-chart-tools");
    const hr = header && header.getBoundingClientRect();
    const tr = tools && tools.getBoundingClientRect();
    return {
      zoom: inst ? inst.chartZoom : null,
      rotation: inst ? inst.chartRotation : null,
      scrollLeft: stage ? stage.scrollLeft : 0,
      scrollTop: stage ? stage.scrollTop : 0,
      scrollOverflow: stage ? getComputedStyle(stage).overflowY : "",
      canvasTransform: canvas ? canvas.style.transform : "",
      canvasW: cr ? cr.width : 0,
      canvasH: cr ? cr.height : 0,
      canvasTop: cr ? cr.top : 0,
      canvasBottom: cr ? cr.bottom : 0,
      stageW: sr ? sr.width : 0,
      stageH: sr ? sr.height : 0,
      headerBottom: hr ? hr.bottom : 0,
      toolsTop: tr ? tr.top : 0,
      rotateLeftBtn: !!(pg && pg.querySelector('button[title="Rotacionar 90° à esquerda"]')),
      rotateRightBtn: !!(pg && pg.querySelector('button[title="Rotacionar 90° à direita"]')),
      addBtn: !!(pg && pg.querySelector('button[title="Adicionar outra carta"]')),
      buttonCount: pg ? pg.querySelectorAll(".mw-chart-tools button").length : 0,
      trocarBtn: !!(pg && pg.querySelector('button[title="Escolher outra carta pinada"]')),
    };
  }, index);
}

async function storePages(page) {
  return page.evaluate(() => {
    const p = JSON.parse(localStorage.getItem("simnav.painel.v1") || "{}");
    const slot = p.perfis && p.perfis[p.perfilAtivo] && p.perfis[p.perfilAtivo].slots[0];
    return slot ? slot.paginas : [];
  });
}

async function runChannel(channel) {
  const launchOptions = { headless: true };
  if (channel !== "chromium") launchOptions.channel = channel;
  const browser = await chromium.launch(launchOptions);
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("console", (msg) => {
    if (msg.type() === "error" && !/Failed to load resource/i.test(msg.text())) {
      consoleErrors.push(msg.text());
    }
  });

  try {
    await step(channel, "Catálogo mostra um único Cartas; sem pin não há carta para abrir", async () => {
      await boot(page);
      const slot = page.locator("#monitor .monitor-slot").first();
      await slot.locator(".mw-empty-card").click();
      const names = await slot.locator(".mw-slot-catalog__item b").allInnerTexts();
      assert.strictEqual(names.filter((n) => n.trim() === "Cartas").length, 1,
        `botões de carta no catálogo: ${JSON.stringify(names)}`);
      await addCartasPage(page);
      const text = await slot.locator(".page[data-widget=\"cartas-fixadas\"]").innerText();
      assert(/fixe cartas/i.test(text), `sem pin o card deveria convidar a fixar: ${text}`);
    });

    await step(channel, "Ao clicar em Cartas, só aparecem as cartas pinadas", async () => {
      await seedPlan(page);
      const slot = page.locator("#monitor .monitor-slot").first();
      const chooser = slot.locator(".page[data-widget=\"cartas-fixadas\"]").first();
      await chooser.locator(".mw-chart-choose__head").waitFor();
      const names = await chooser.locator(".mw-chart").allInnerTexts();
      assert(names.some((n) => /ADC/.test(n) && /SBGO ADC/.test(n)),
        `ADC pinada não apareceu: ${JSON.stringify(names)}`);
      assert(names.some((n) => /SID/.test(n) && /SBGO SID/.test(n)),
        `SID pinada não apareceu: ${JSON.stringify(names)}`);
      assert(!names.some((n) => /AUTOMÁTICA/.test(n)),
        `carta automática entrou na lista: ${JSON.stringify(names)}`);
    });

    await step(channel, "Escolher ADC abre a carta inteira dentro do próprio quadro", async () => {
      await choosePinned(page, 0, "SBGO ADC", "/api/charts/fake/adc-go");
      const st = await chartState(page, 0);
      assert(st.canvasW > 0 && st.canvasW <= st.stageW && st.canvasH <= st.stageH,
        `a carta saiu cortada: ${JSON.stringify(st)}`);
      assert(st.canvasTop >= st.headerBottom - 1 && st.canvasBottom <= st.toolsTop + 1,
        `a borda do card corta a folha: ${JSON.stringify(st)}`);
      assert(st.rotateLeftBtn && st.rotateRightBtn && st.addBtn && !st.trocarBtn &&
        st.buttonCount === 3 && st.scrollOverflow === "auto" && !st.canvasTransform,
        "a barra do card deveria ter só girar ←/→ e +, em área de rolagem sem transform");
      const pages = await storePages(page);
      assert.strictEqual(pages.length, 1, `páginas salvas: ${JSON.stringify(pages)}`);
      assert(pages[0] && pages[0].id === "cartas-fixadas" && pages[0].chartKey === "aisweb|adc-go|1",
        `escolha da ADC não foi salva: ${JSON.stringify(pages)}`);
    });

    await step(channel, "A seta do card adiciona outra página e abre a SID lá", async () => {
      const slot = page.locator("#monitor .monitor-slot").first();
      await slot.locator('.page[data-page-index="0"] button[title="Adicionar outra carta"]').click();
      await page.waitForFunction(() => document.querySelectorAll(
        '#monitor .monitor-slot .page[data-widget="cartas-fixadas"]').length === 2,
        null, { timeout: 8000 });
      const dots = await slot.locator(".slot-dot").count();
      assert.strictEqual(dots, 2, `pontinhos das páginas: ${dots}`);
      await choosePinned(page, 1, "SBGO SID", "/api/charts/fake/sid-go");
      const pages = await storePages(page);
      assert.strictEqual(pages.length, 2, `páginas salvas: ${JSON.stringify(pages)}`);
      assert(pages[1] && pages[1].chartKey === "aisweb|sid-go|1",
        `escolha da SID não foi salva: ${JSON.stringify(pages)}`);
      const keys = await page.evaluate(() => (window.__chartUrls || []).join("|"));
      assert(!keys.includes("iac-auto"), `carta automática foi aberta: ${keys}`);
    });

    await step(channel, "Zoom com mouse, rolagem e arraste ajustam a carta", async () => {
      const slot = page.locator("#monitor .monitor-slot").first();
      await slot.locator('.slot-dot[data-page="0"]').click();
      await page.waitForTimeout(250);
      const before = await chartState(page, 0);
      const box = await slot.locator('.page[data-page-index="0"] .mw-chart-stage').boundingBox();
      const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
      await page.mouse.move(cx, cy);
      await page.keyboard.down("Control");
      await page.mouse.wheel(0, -240);
      await page.mouse.wheel(0, -240);
      await page.keyboard.up("Control");
      await page.waitForFunction(() => {
        const inst = document.querySelector('#monitor .page[data-page-index="0"]')._inst;
        return inst && inst.chartZoom > 1.2;
      }, null, { timeout: 5000 });
      const zoomed = await chartState(page, 0);
      assert(zoomed.canvasW > before.canvasW,
        `Ctrl+roda não ampliou: ${JSON.stringify({ before, zoomed })}`);

      await page.mouse.wheel(0, 120);
      await page.waitForTimeout(120);
      const scrolled = await chartState(page, 0);
      assert(scrolled.scrollTop > zoomed.scrollTop,
        `a rolagem não deslocou a carta: ${JSON.stringify({ zoomed, scrolled })}`);

      await page.evaluate(() => {
        const stage = document.querySelector('#monitor .page[data-page-index="0"] .mw-chart-stage');
        stage.scrollLeft = 40;
        stage.scrollTop = 60;
      });
      const beforeDrag = await chartState(page, 0);
      await page.mouse.move(cx, cy);
      await page.mouse.down();
      await page.mouse.move(cx + 30, cy + 20, { steps: 4 });
      await page.mouse.up();
      const dragged = await chartState(page, 0);
      assert(dragged.scrollTop < beforeDrag.scrollTop,
        `o arraste não moveu a carta: ${JSON.stringify({ beforeDrag, dragged })}`);
    });

    await step(channel, "Rotacionar para os dois lados no card e no visualizador grande", async () => {
      const slot = page.locator("#monitor .monitor-slot").first();
      await slot.locator('.slot-dot[data-page="0"]').click();
      await page.waitForTimeout(250);
      // O teste anterior deixou a carta ampliada; voltar ao enquadramento para
      // conferir se a folha girada cabe inteira.
      await page.evaluate(() => {
        const pg = document.querySelector('#monitor .page[data-page-index="0"]');
        pg._inst.chartZoom = 1;
        const stage = pg.querySelector(".mw-chart-stage");
        stage.scrollLeft = 0;
        stage.scrollTop = 0;
        monitorChartRenderPage(pg._inst);
      });
      await page.waitForFunction(() => {
        const inst = document.querySelector('#monitor .page[data-page-index="0"]')._inst;
        return inst && inst.chartZoom === 1 && inst.chartCanvas && inst.chartCanvas.width > 0;
      }, null, { timeout: 5000 });
      await slot.locator('.page[data-page-index="0"] button[title="Rotacionar 90° à esquerda"]').click();
      await page.waitForFunction(() => {
        const inst = document.querySelector('#monitor .page[data-page-index="0"]')._inst;
        const vp = window.__pdfViewports.slice(-1)[0];
        return inst && inst.chartRotation === 270 && vp && vp.rotation === 270;
      }, null, { timeout: 5000 });
      const rotated = await chartState(page, 0);
      assert(rotated.canvasW > rotated.canvasH,
        `a carta não virou para a esquerda: ${JSON.stringify(rotated)}`);
      assert(rotated.canvasTop >= rotated.headerBottom - 1 &&
        rotated.canvasBottom <= rotated.toolsTop + 1,
        `a borda do card cortou a carta girada: ${JSON.stringify(rotated)}`);
      const leftVp = await page.evaluate(() => window.__pdfViewports.slice(-1)[0]);
      assert(leftVp && leftVp.rotation === 270,
        `o pdf.js não recebeu o giro à esquerda: ${JSON.stringify(leftVp)}`);

      await slot.locator('.page[data-page-index="0"] button[title="Rotacionar 90° à direita"]').click();
      await page.waitForFunction(() => {
        const inst = document.querySelector('#monitor .page[data-page-index="0"]')._inst;
        const vp = window.__pdfViewports.slice(-1)[0];
        return inst && inst.chartRotation === 0 && vp && vp.rotation === 0;
      }, null, { timeout: 5000 });

      await page.evaluate(() => {
        const entry = monitorPinnedCharts(planStore.get())[0];
        openChart(entry.chart, { context: "charts", title: "SBGO ADC" });
      });
      await page.waitForFunction(() => {
        const c = document.querySelector("#v-canvas");
        return c && c.width > 0 && state.pdf;
      }, null, { timeout: 8000 });
      await page.click("#v-rotate-left");
      await page.waitForFunction(() => state.pdfRotation === 270, null, { timeout: 5000 });
      const bigLeft = await page.evaluate(() => window.__pdfViewports.slice(-1)[0]);
      assert(bigLeft && bigLeft.rotation === 270,
        `o visualizador grande não girou à esquerda: ${JSON.stringify(bigLeft)}`);
      await page.click("#v-rotate");
      await page.waitForFunction(() => state.pdfRotation === 0, null, { timeout: 5000 });
      const bigRight = await page.evaluate(() => window.__pdfViewports.slice(-1)[0]);
      assert(bigRight && bigRight.rotation === 0,
        `o visualizador grande não girou à direita: ${JSON.stringify(bigRight)}`);
      await page.click("#v-close");
    });

    await step(channel, "As duas cartas continuam abertas depois de recarregar", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof navigate === "function" &&
        typeof monitorMount === "function" && typeof planStore !== "undefined",
        null, { timeout: 15000 });
      await openMonitor(page);
      await page.waitForFunction(() => {
        const cards = document.querySelectorAll('#monitor .monitor-slot .page[data-widget="cartas-fixadas"]');
        const canvases = document.querySelectorAll('#monitor .monitor-slot .page canvas.mw-chart-canvas');
        return cards.length === 2 && canvases.length === 2 &&
          Array.from(canvases).every((c) => c.width > 0);
      }, null, { timeout: 8000 });
      const slot = page.locator("#monitor .monitor-slot").first();
      assert.strictEqual(await slot.locator('button[title="Escolher outra carta pinada"]').count(), 0,
        "o botão de trocar voltou depois de recarregar");
      assert.strictEqual(await slot.locator('button[title="Adicionar outra carta"]').count(), 2,
        "as setas de adicionar não voltaram depois de recarregar");
    });

    await step(channel, "Não há limite de páginas: a seta/catálogo seguem adicionando cartas", async () => {
      const slot = page.locator("#monitor .monitor-slot").first();
      for (let total = 3; total <= 7; total += 1) {
        await slot.locator(".slot-config").click();
        const item = slot.locator(".mw-slot-catalog__item").filter({ hasText: "Cartas" }).first();
        assert(await item.isEnabled(), `Cartas desativou ao passar de ${total - 1} páginas`);
        await item.click();
        await slot.locator(".mw-slot-catalog__save").click();
        await page.waitForFunction((n) => document.querySelectorAll(
          '#monitor .monitor-slot .page[data-widget="cartas-fixadas"]').length === n,
          total, { timeout: 8000 });
      }
      const pages = await storePages(page);
      assert.strictEqual(pages.length, 7, `páginas salvas: ${JSON.stringify(pages)}`);
      assert.strictEqual(await slot.locator(".slot-dot").count(), 7, "pontinhos não acompanharam as páginas");
      assert.strictEqual(await page.locator('#monitor .monitor-slot canvas.mw-chart-canvas').count(), 2,
        "as duas cartas já abertas foram perdidas ao adicionar páginas");
    });

    const benign = consoleErrors.filter((m) =>
      !/favicon/i.test(m) && !/Transition was skipped/i.test(m) &&
      !/\/api\/route\/terrain\/analyze\b/.test(m));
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
  const out = path.join(__dirname, "monitor_cartas_pinadas.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
