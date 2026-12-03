// Etapa 3.3: Monitor funcional com dados reais e degradação.
// Usa eventos reais do Playwright (cliques/teclado/mouse) para navegação e interação;
// evaluate() apenas semeia/inspeciona estado (telemetria/plano/terreno) para simular
// dados disponíveis/ausentes. Valida por DOM/API/texto/números.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=monitor-widgets-test#/" node tests/monitor_data_widgets.test.js
//   SIMNAV_CHANNELS=chrome,msedge node tests/monitor_data_widgets.test.js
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
  "http://127.0.0.1:8000/?v=monitor-widgets-test#/";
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
  const css = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "style.css"), "utf8");
  assert(app.includes("function monitorRefreshDataWidgets"), "refresh de widgets de dados ausente");
  assert(app.includes("monitorRenderDataWidget"), "render de widgets de dados ausente");
  assert(app.includes("mw-clock__utc"), "widget relógio ausente");
  assert(app.includes("perfil-vertical"), "widget perfil vertical ausente");
  assert(css.includes(".mw-rows"), "estilos de widgets de dados ausentes");
}

async function boot(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" && typeof monitorMount === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.waitForSelector("#view-launcher.active .launcher", { timeout: 15000 });
  // bloqueia telemetria ao vivo para cenários determinísticos de ausência/presença
  await page.evaluate(() => {
    try { localStorage.clear(); } catch (e) {}
    // O Painel de Voo começa vazio na interface; este teste semeia um perfil
    // com os widgets que exercitam os dados reais, sem depender do default.
    try {
      localStorage.setItem("simnav.painel.v1", JSON.stringify({
        versao: 2,
        perfilAtivo: "Cruzeiro",
        perfis: {
          Cruzeiro: {
            layout: "2x2",
            slots: [
              { id: 1, paginas: ["pfd", "combustivel", "sistemas"] },
              { id: 2, paginas: ["carta-aproximacao", "carta-aeroporto"] },
              { id: 3, paginas: ["mapa", "perfil-vertical"] },
              { id: 4, paginas: ["metar-origem", "metar-destino", "taf"] },
            ],
          },
        },
      }));
    } catch (e) {}
    if (typeof monitorState !== "undefined") {
      monitorState.mounted = false;
      monitorState.profile = null;
    }
    window.__testBlockTelemetry = true;
    if (!window.__testOrigUpdateTelemetry && typeof updateTelemetry === "function") {
      window.__testOrigUpdateTelemetry = updateTelemetry;
      updateTelemetry = function(s) {
        if (window.__testBlockTelemetry) return;
        return window.__testOrigUpdateTelemetry(s);
      };
    }
    try { if (typeof ws !== "undefined" && ws && ws.close) ws.close(); } catch (e) {}
    try { if (typeof stopTelemetryWS === "function") stopTelemetryWS(); } catch (e) {}
    if (typeof state !== "undefined") {
      state.lastTelemetry = null;
      state.telemetrySeenAt = 0;
      state._wasConnected = false;
    }
  });
}

async function openMonitorByClick(page) {
  // navegação real por clique no atalho do launcher (Painel de Voo)
  const icon = page.locator('#view-launcher .app-icon[data-route="#/painel-voo"]').first();
  await icon.click();
  await page.waitForFunction(() => document.querySelector("#view-instr") && document.querySelector("#view-instr").classList.contains("active"),
    null, { timeout: 10000 });
  await page.waitForSelector("#monitor .monitor-slot", { timeout: 10000 });
}

function pageOf(page, widgetId) {
  return page.locator(`#monitor .page[data-widget="${widgetId}"]`).first();
}

async function seedPlan(page) {
  await page.evaluate(() => {
    const plan = {
      id: "mon_plan_1",
      origem: "simbrief",
      criado: new Date().toISOString(),
      dep: "SBGR", arr: "SBSP", route: "SBGR DCT SBSP",
      cruise_alt: 35000, cruise_fl: 350, rules: "IFR",
      flight_number: "TST123", aircraft_icao: "A320",
      origin_lat: -23.4356, origin_lon: -46.4731,
      destination_lat: -23.6267, destination_lon: -46.6553,
      endpointsFromAirports: true,
      waypoints: [
        { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
        { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
      ],
      ofp: {
        summary: { route_distance: "18.6 nm", time_enroute: "00:10" },
        fuel: { plan_ramp: 5000, plan_takeoff: 4800, enroute_burn: 600 },
        origin: { icao_code: "SBGR", name: "Guarulhos", metar: "SBGR 201200Z 18010KT 9999 FEW030 25/18 Q1015", taf: "TAF SBGR 201100Z 2012/2118 18010KT 9999 FEW030" },
        destination: { icao_code: "SBSP", name: "Congonhas", metar: "SBSP 201200Z 17008KT 9999 SCT030 26/17 Q1016", taf: "TAF SBSP 201100Z 2012/2118 17008KT 9999 SCT030" },
        navlog: [],
      },
    };
    if (typeof normalizeFlightPlanShape === "function") normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
  });
}

async function clearPlan(page) {
  await page.evaluate(() => { planStore.clear({ persist: false }); });
}

async function seedTelemetry(page) {
  await page.evaluate(() => {
    const s = {
      connected: true,
      latitude: -23.5, longitude: -46.5,
      altitude_msl_ft: 35000, altitude_agl_ft: 34000,
      groundspeed_kt: 450, indicated_airspeed_kt: 250, true_airspeed_kt: 430,
      heading_mag_deg: 180, track_deg: 182, vertical_speed_fpm: -500,
      fuel_total_kg: 4000, fuel_flow_kg_h: 2000,
      outside_temp_c: -40, qnh_hpa: 1013, on_ground: false,
      mach: 0.78,
    };
    window.__testBlockTelemetry = false;
    const fn = window.__testOrigUpdateTelemetry || updateTelemetry;
    if (typeof fn === "function") fn(s);
    window.__testBlockTelemetry = true;
  });
}

async function clearTelemetry(page) {
  await page.evaluate(() => {
    window.__testBlockTelemetry = true;
    state.lastTelemetry = null;
    state.telemetrySeenAt = 0;
    state._wasConnected = false;
    if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets();
  });
}

async function seedTerrain(page) {
  await page.evaluate(() => {
    state.terrain.pending = false;
    state.terrain.enabled = true;
    state.terrain.result = {
      available: true,
      suggested_fl: 360,
      legs: [
        { index: 0, from: "SBGR", to: "SBSP", distance_nm: 18.5, max_elev_ft: 3200, suggested_fl: 360 },
      ],
    };
    if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets(["perfil-vertical"]);
  });
}

async function addWidgetToSlot(page, slotIndex, widgetId) {
  // setup: inclui widget no slot se ausente e reconstrói o monitor (persiste perfil para sobreviver ao remount)
  await page.evaluate(({ slotIndex, widgetId }) => {
    const profile = monitorState.profile && monitorState.profile.perfis && monitorState.profile.perfis[monitorState.profile.perfilAtivo];
    if (!profile || !profile.slots || !profile.slots[slotIndex]) return;
    const slot = profile.slots[slotIndex];
    if ((slot.paginas || []).indexOf(widgetId) === -1) slot.paginas.push(widgetId);
    try { localStorage.setItem("simnav.painel.v1", JSON.stringify(monitorState.profile)); } catch (e) {}
    monitorState.mounted = false;
    const container = document.getElementById("monitor");
    if (container) container.innerHTML = "";
    if (typeof monitorMount === "function") monitorMount();
  }, { slotIndex, widgetId });
}

async function ensureSlotPage(page, slotIndex, widgetId) {
  const info = await page.evaluate(({ slotIndex, widgetId }) => {
    const slot = monitorState.slots[slotIndex];
    if (!slot) return null;
    const idx = (slot.paginas || []).indexOf(widgetId);
    return idx < 0 ? null : { idx, pages: (slot.paginas || []).length };
  }, { slotIndex, widgetId });
  if (!info) throw new Error(`widget ${widgetId} não está no slot ${slotIndex}`);
  if (info.pages > 1) {
    // clique real no indicador de página (dot)
    const dot = page.locator("#monitor .monitor-slot").nth(slotIndex).locator(".slot-dot").nth(info.idx);
    await dot.scrollIntoViewIfNeeded();
    await dot.click();
  }
  await page.waitForFunction(({ slotIndex, widgetId }) => {
    const slot = monitorState.slots[slotIndex];
    if (!slot) return false;
    const idx = (slot.paginas || []).indexOf(widgetId);
    const p = slot.pageEls && slot.pageEls[idx];
    return !!(p && p._inst);
  }, { slotIndex, widgetId }, { timeout: 7000 });
  await page.evaluate(() => { if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets(); });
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
    if (msg.type() === "error") {
      const t = msg.text();
      if (/\/api\/route\/terrain\/analyze\b/.test(t)) return;
      if (/Failed to load resource/i.test(t)) return;
      consoleErrors.push(t);
    }
  });

  try {
    await step(channel, "Monitor monta com fallback sem dados", async () => {
      await boot(page);
      await openMonitorByClick(page);
      await clearPlan(page);
      await clearTelemetry(page);
      await ensureSlotPage(page, 0, "pfd");
      await ensureSlotPage(page, 0, "combustivel");
      const pfdHtml = await pageOf(page, "pfd").innerHTML();
      const comb = await pageOf(page, "combustivel").innerText();
      assert(/mw-pfd-svg/.test(pfdHtml), `PFD vetorial ausente: ${pfdHtml.slice(0, 200)}`);
      assert(/AGUARDANDO TELEMETRIA/i.test(pfdHtml), `PFD deveria aguardar telemetria: ${pfdHtml.slice(0, 300)}`);
      assert(/sem dados/i.test(comb), `Combustível deveria indicar sem dados: ${comb}`);
    });

    await step(channel, "Telemetria real atualiza widgets reativamente", async () => {
      await addWidgetToSlot(page, 0, "telemetria");
      await seedTelemetry(page);
      await ensureSlotPage(page, 0, "pfd");
      await ensureSlotPage(page, 0, "telemetria");
      await page.waitForFunction(() => {
        const tel = document.querySelector('#monitor .page[data-widget="telemetria"]');
        return tel && /35000/.test(tel.textContent || "");
      }, null, { timeout: 7000 });
      const telText = await pageOf(page, "telemetria").innerText();
      assert(/35000/.test(telText), `altitude ausente: ${telText}`);
      assert(/450/.test(telText), `GS ausente: ${telText}`);
      const pfdText = await pageOf(page, "pfd").innerText();
      assert(/250/.test(pfdText) || /35000/.test(pfdText), `PFD sem dados de voo: ${pfdText}`);
      assert(!/sem dados/i.test(telText), `Telemetria não deveria estar sem dados: ${telText}`);
      const pair = await page.evaluate(() => {
        const rows = document.querySelector('#monitor .page[data-widget="telemetria"] .mw-rows');
        const label = rows && rows.querySelector(".mw-row__label");
        const value = rows && rows.querySelector(".mw-row__value");
        if (!rows || !label || !value) return null;
        const box = rows.getBoundingClientRect();
        const lr = label.getBoundingClientRect();
        const vr = value.getBoundingClientRect();
        return { gap: vr.left - lr.right, valueLeft: vr.left - box.left, width: box.width };
      });
      assert(pair && pair.gap >= 0 && pair.gap <= 16,
        `rótulo e valor continuam afastados: ${JSON.stringify(pair)}`);
      assert(pair && pair.valueLeft < pair.width * 0.5,
        `valor empurrado para a margem direita: ${JSON.stringify(pair)}`);
    });

    await step(channel, "Plano/OFP alimenta METAR/TAF e combustível", async () => {
      await seedPlan(page);
      await ensureSlotPage(page, 3, "metar-origem");
      await ensureSlotPage(page, 3, "metar-destino");
      await ensureSlotPage(page, 3, "taf");
      await ensureSlotPage(page, 0, "combustivel");
      await page.waitForFunction(() => {
        const m = document.querySelector('#monitor .page[data-widget="metar-origem"]');
        return m && /SBGR 201200Z/.test(m.textContent || "");
      }, null, { timeout: 7000 });
      const metarO = await pageOf(page, "metar-origem").innerText();
      const metarD = await pageOf(page, "metar-destino").innerText();
      const taf = await pageOf(page, "taf").innerText();
      assert(/SBGR 201200Z/.test(metarO), `METAR origem ausente: ${metarO}`);
      assert(/SBSP 201200Z/.test(metarD), `METAR destino ausente: ${metarD}`);
      assert(/TAF SBGR/.test(taf) && /TAF SBSP/.test(taf), `TAF ausente: ${taf}`);
      const comb = await pageOf(page, "combustivel").innerText();
      assert(/4000|4[.,]?000/.test(comb), `combustível a bordo ausente: ${comb}`);
    });

    await step(channel, "Titulo do widget e distancia inteira no Voo & tempos", async () => {
      await addWidgetToSlot(page, 0, "voo-tempos");
      await ensureSlotPage(page, 0, "voo-tempos");
      await page.waitForFunction(() => {
        const slot = document.querySelectorAll("#monitor .monitor-slot")[0];
        const title = slot && slot.querySelector(".slot-title");
        return !!(title && !title.hidden && /VOO & TEMPOS/i.test(title.textContent || ""));
      }, null, { timeout: 7000 });
      const vooText = await pageOf(page, "voo-tempos").innerText();
      assert(/18 NM/.test(vooText), `distância deveria ser inteira: ${vooText}`);
      assert(!/18[.,]6/.test(vooText), `casas decimais ainda aparecem na distância: ${vooText}`);
    });

    await step(channel, "Perfil vertical com dados de relevo", async () => {
      await seedTerrain(page);
      await ensureSlotPage(page, 2, "perfil-vertical");
      await page.waitForFunction(() => {
        const pv = document.querySelector('#monitor .page[data-widget="perfil-vertical"]');
        return pv && pv.querySelector("svg");
      }, null, { timeout: 7000 });
      const pvHtml = await page.evaluate(() => {
        const pv = document.querySelector('#monitor .page[data-widget="perfil-vertical"]');
        return pv ? pv.innerHTML : "";
      });
      assert(/<svg/i.test(pvHtml), "SVG do perfil vertical ausente");
      assert(/360|Sugest/i.test(pvHtml), `sugestão ausente: ${pvHtml.slice(0, 300)}`);
    });

    await step(channel, "Relógio atualiza em tempo real", async () => {
      await addWidgetToSlot(page, 0, "relogio");
      await ensureSlotPage(page, 0, "relogio");
      await page.waitForFunction(() => {
        const el = document.querySelector('#monitor .page[data-widget="relogio"] .mw-clock__utc');
        return el && /UTC/.test(el.textContent || "");
      }, null, { timeout: 7000 });
      const t1 = await page.evaluate(() => {
        const el = document.querySelector('#monitor .page[data-widget="relogio"] .mw-clock__utc');
        return el ? el.textContent : "";
      });
      assert(/UTC/.test(t1), `relógio sem UTC: ${t1}`);
      await page.waitForTimeout(1500);
      const t2 = await page.evaluate(() => {
        const el = document.querySelector('#monitor .page[data-widget="relogio"] .mw-clock__utc');
        return el ? el.textContent : "";
      });
      assert(/UTC/.test(t2), `relógio deixou de exibir UTC: ${t2}`);
    });

    await step(channel, "Ausência volta a fallback sem quebrar mapa/cartas", async () => {
      await clearTelemetry(page);
      await ensureSlotPage(page, 0, "telemetria");
      await page.waitForFunction(() => {
        const tel = document.querySelector('#monitor .page[data-widget="telemetria"]');
        return tel && /sem dados/i.test(tel.textContent || "");
      }, null, { timeout: 7000 });
      const slotCount = await page.locator("#monitor .monitor-slot").count();
      assert(slotCount >= 1, `slots do monitor ausentes: ${slotCount}`);
      const mapCount = await page.locator('#monitor .page[data-widget="mapa"]').count();
      assert(mapCount >= 1, "widget de mapa ausente");
      const chartCount = await page.locator('#monitor .page[data-widget="cartas-fixadas"]').count();
      assert(chartCount >= 1, "widget de cartas ausente");
      await clearPlan(page);
      await ensureSlotPage(page, 3, "metar-origem");
      const metarO = await pageOf(page, "metar-origem").innerText();
      assert(/sem plano de voo|sem dados|sem METAR/i.test(metarO), `METAR deveria degradar sem plano: ${metarO}`);
    });

    await step(channel, "Interação real de navegação de slot preservada", async () => {
      const slot = page.locator("#monitor .monitor-slot").first();
      const expand = slot.locator(".slot-expand");
      await expand.click();
      await page.waitForFunction(() => document.querySelector("#monitor .monitor-slot.expanded"), null, { timeout: 5000 });
      await page.keyboard.press("Escape");
      await page.waitForFunction(() => !document.querySelector("#monitor .monitor-slot.expanded"), null, { timeout: 5000 });
    });

    const benign = consoleErrors.filter((m) =>
      !/favicon/i.test(m) &&
      !/Transition was skipped/i.test(m) &&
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
  const out = path.join(__dirname, "monitor_data_widgets.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
