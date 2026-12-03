// Painel de Voo: mapa em qualquer slot com enquadramento inicial da rota e
// interação preservada depois de expandir/recolher.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=monitor-map-test#/" node tests/monitor_map_interaction.test.js
//   SIMNAV_CHANNELS=chrome node tests/monitor_map_interaction.test.js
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
  "http://127.0.0.1:8000/?v=monitor-map-test#/";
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
  assert(app.includes("function monitorFitSlotMaps"), "re-enquadramento dos mapas do painel ausente");
  assert(app.includes("monitorSetInteractive(slotEl);"), "interação do mapa ao recolher não foi preservada");
  assert(app.includes('e.target.closest(".mw-map")) return'), "clique no mapa ainda pode expandir o painel");
  assert(app.includes('monitorDataInstances(["mapa"]).forEach'), "redesenho não percorre todos os mapas dos painéis");
  assert(app.includes("function monitorFitWidgetWhenReady"), "encaixe adiado do mapa recém-adicionado ausente");
  assert(app.includes("monitorDrawRoute(mounted.map, mounted.layer, { fit: false })"),
    "mapa recém-criado ainda faz fit com o contêiner sem tamanho");
  assert(app.includes("function monitorAircraftMaps") && app.includes("_simnavAircraftMarker"),
    "mapa do Painel sem marcador próprio da aeronave");
  assert(app.includes("mw-map-center") && app.includes("function monitorCenterMap"),
    "mapa do Painel sem botão de centralizar na rota");
}

async function boot(page, slots) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" &&
    typeof monitorMount === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.waitForSelector("#view-launcher.active .launcher", { timeout: 15000 });
  const perfis = slots || [
    { id: 1, paginas: ["pfd"] },
    { id: 2, paginas: ["mapa"] },
    { id: 3, paginas: ["mapa"] },
    { id: 4, paginas: ["relogio"] },
  ];
  await page.evaluate((cfg) => {
    try { localStorage.clear(); } catch (e) {}
    try {
      localStorage.setItem("simnav.painel.v1", JSON.stringify({
        versao: 2,
        perfilAtivo: "Cruzeiro",
        perfis: {
          Cruzeiro: { layout: "2x2", slots: cfg },
        },
      }));
    } catch (e) {}
    if (typeof monitorState !== "undefined") {
      monitorState.mounted = false;
      monitorState.profile = null;
    }
    try { if (typeof ws !== "undefined" && ws && ws.close) ws.close(); } catch (e) {}
    try { if (typeof stopTelemetryWS === "function") stopTelemetryWS(); } catch (e) {}
  }, perfis);
  const icon = page.locator('#view-launcher .app-icon[data-route="#/painel-voo"]').first();
  await icon.click();
  await page.waitForFunction(() => document.querySelector("#view-instr") &&
    document.querySelector("#view-instr").classList.contains("active"), null, { timeout: 10000 });
  if (perfis.some((s) => (s.paginas || []).includes("mapa"))) {
    await page.waitForSelector('#monitor .page[data-widget="mapa"] .mw-map', { timeout: 10000 });
  } else {
    await page.waitForSelector("#monitor .monitor-slot", { timeout: 10000 });
  }
}

async function seedLongRoute(page, override) {
  const r = override || {};
  const dep = r.dep || "SBGR";
  const arr = r.arr || "SBJR";
  const origin = r.origin || { lat: -23.4356, lon: -46.4731 };
  const destination = r.destination || { lat: -22.9328, lon: -43.7208 };
  await page.evaluate((cfg) => {
    const plan = {
      id: "map_fit_plan",
      origem: "simbrief",
      criado: new Date().toISOString(),
      dep: cfg.dep, arr: cfg.arr, route: cfg.dep + " DCT " + cfg.arr,
      cruise_alt: 12000, cruise_fl: 120, rules: "VFR",
      flight_number: "TSTMAP", aircraft_icao: "C172",
      origin_lat: cfg.origin.lat, origin_lon: cfg.origin.lon,
      destination_lat: cfg.destination.lat, destination_lon: cfg.destination.lon,
      endpointsFromAirports: true,
      waypoints: [
        { ident: cfg.dep, lat: cfg.origin.lat, lon: cfg.origin.lon, via: "DCT" },
        { ident: cfg.arr, lat: cfg.destination.lat, lon: cfg.destination.lon, via: "DCT" },
      ],
      ofp: { summary: { route_distance: "435 nm", time_enroute: "01:05" }, navlog: [] },
    };
    if (typeof normalizeFlightPlanShape === "function") normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
  }, { dep, arr, origin, destination });
  await page.waitForFunction((cfg) => {
    const plan = typeof planStore !== "undefined" && planStore.value;
    return plan && plan.dep === cfg.dep && plan.arr === cfg.arr;
  }, { dep, arr }, { timeout: 10000 });
}

async function waitFit(page, slotIndex) {
  await page.waitForFunction((idx) => {
    const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
    const pg = slot && slot.querySelector('.page[data-widget="mapa"]');
    const map = pg && pg._inst && pg._inst.map;
    if (!map) return false;
    const bounds = map.getBounds();
    const ll = map._simnavRouteLatLngs || [];
    return ll.length >= 2 && ll.every((p) => bounds.contains(p));
  }, slotIndex, { timeout: 8000 });
}

async function mapState(page, slotIndex) {
  return page.evaluate((idx) => {
    const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
    const pg = slot && slot.querySelector('.page[data-widget="mapa"]');
    const map = pg && pg._inst && pg._inst.map;
    if (!map) return null;
    const bounds = map.getBounds();
    const ll = map._simnavRouteLatLngs || [];
    return {
      zoom: map.getZoom(),
      center: [map.getCenter().lat, map.getCenter().lng],
      fit: ll.length >= 2 && ll.every((p) => bounds.contains(p)),
      pointerEvents: getComputedStyle(pg.querySelector(".mw-map")).pointerEvents,
      expanded: !!slot.classList.contains("expanded"),
    };
  }, slotIndex);
}

async function clickMapAndDrag(page, slotIndex) {
  const pg = page.locator("#monitor .monitor-slot").nth(slotIndex)
    .locator('.page[data-widget="mapa"]').first();
  await page.evaluate((idx) => {
    const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
    const map = slot.querySelector('.page[data-widget="mapa"]')._inst.map;
    window.__monitorMapClicks = 0;
    map.once("click", () => { window.__monitorMapClicks += 1; });
  }, slotIndex);
  const box = await pg.locator(".mw-map").boundingBox();
  assert(box && box.width > 100 && box.height > 100, "mapa sem área clicável");
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  await page.mouse.click(cx, cy);
  const clicks = await page.evaluate(() => window.__monitorMapClicks || 0);
  assert(clicks > 0, "clique no mapa não chegou ao Leaflet após recolher");

  const before = await page.evaluate((idx) => {
    const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
    const c = slot.querySelector('.page[data-widget="mapa"]')._inst.map.getCenter();
    return [c.lat, c.lng];
  }, slotIndex);
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.move(cx + 110, cy + 45, { steps: 12 });
  await page.mouse.up();
  const after = await page.evaluate((idx) => {
    const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
    const c = slot.querySelector('.page[data-widget="mapa"]')._inst.map.getCenter();
    return [c.lat, c.lng];
  }, slotIndex);
  const delta = Math.abs(after[0] - before[0]) + Math.abs(after[1] - before[1]);
  assert(delta > 0.001, `mapa não arrastou após recolher: ${JSON.stringify({ before, after })}`);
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
    await step(channel, "Mapas de dois slots abrem com a rota completa", async () => {
      await boot(page);
      await seedLongRoute(page);
      for (const idx of [1, 2]) {
        await waitFit(page, idx);
        const st = await mapState(page, idx);
        assert(st && st.fit, `rota não cabe no mapa do slot ${idx + 1}: ${JSON.stringify(st)}`);
        assert(st.pointerEvents === "auto", `mapa do slot ${idx + 1} começou travado`);
      }
    });

    await step(channel, "Pacote de telemetria posiciona a aeronave sem abrir a tela Mapa", async () => {
      await page.evaluate(() => {
        const pg = document.querySelector('#monitor .page[data-widget="mapa"]');
        const map = pg && pg._inst && pg._inst.map;
        const ll = (map && map._simnavRouteLatLngs) || [];
        const p = ll[Math.floor(ll.length / 2)];
        state.simTrack.enabled = false;
        updateAircraft(p[0], p[1], 90, 90, 90, 120);
      });
      await page.waitForFunction(() => {
        const pages = Array.from(document.querySelectorAll('#monitor .page[data-widget="mapa"]'));
        return pages.length > 0 && pages.every((pg) => {
          const map = pg._inst && pg._inst.map;
          const marker = map && map._simnavAircraftMarker;
          const el = marker && marker.getElement && marker.getElement();
          const pos = marker && marker.getLatLng && marker.getLatLng();
          return !!(el && !el.classList.contains("is-hidden") &&
            pos && Number.isFinite(pos.lat) && Number.isFinite(pos.lng));
        });
      }, null, { timeout: 8000 });
    });

    await step(channel, "Expandir outro painel não desliga o mapa do painel 3", async () => {
      const slot2 = page.locator("#monitor .monitor-slot").nth(1);
      await slot2.locator(".slot-expand").click();
      await page.waitForFunction(() => document.querySelector("#monitor .monitor-slot.expanded"), null, { timeout: 5000 });
      await slot2.locator(".slot-expand").click();
      await page.waitForFunction(() => !document.querySelector("#monitor .monitor-slot.expanded"), null, { timeout: 5000 });
      await page.waitForTimeout(400);
      const st = await mapState(page, 2);
      assert(st && st.pointerEvents === "auto", `mapa do painel 3 travou: ${JSON.stringify(st)}`);
      assert(st.fit, `rota saiu do enquadramento após recolher: ${JSON.stringify(st)}`);
    });

    await step(channel, "Clique e arraste reais no mapa após tela cheia", async () => {
      await clickMapAndDrag(page, 2);
      const st = await mapState(page, 2);
      assert(!st.expanded, "clique no mapa abriu tela cheia por engano");
    });

    await step(channel, "Segundo mapa continua com a rota e interativo", async () => {
      const st = await mapState(page, 1);
      assert(st && st.fit, `segundo mapa perdeu o enquadramento: ${JSON.stringify(st)}`);
      assert(st.pointerEvents === "auto", "segundo mapa ficou com pointer-events:none");
      await clickMapAndDrag(page, 1);
    });

    await step(channel, "Aeronave aparece no mapa do painel e o botão reenquadra a rota", async () => {
      await page.evaluate(() => {
        const pg = document.querySelector('#monitor .page[data-widget="mapa"]');
        const map = pg && pg._inst && pg._inst.map;
        const ll = (map && map._simnavRouteLatLngs) || [];
        const p = ll[Math.floor(ll.length / 2)] || ll[0];
        state.aircraftDisplay = { lat: p[0], lon: p[1], heading: 90 };
        ensureAircraftMarkers();
        applyAircraftDisplay();
      });
      await page.waitForFunction(() => {
        const pages = Array.from(document.querySelectorAll('#monitor .page[data-widget="mapa"]'));
        return pages.length > 0 && pages.every((pg) => {
          const map = pg._inst && pg._inst.map;
          const marker = map && map._simnavAircraftMarker;
          const el = marker && marker.getElement && marker.getElement();
          return !!(el && !el.classList.contains("is-hidden") && el.querySelector(".aircraft-marker"));
        });
      }, null, { timeout: 8000 });

      const mapPage = page.locator("#monitor .monitor-slot").nth(1)
        .locator('.page[data-widget="mapa"]').first();
      const centerBtn = mapPage.locator(".mw-map-center");
      await centerBtn.waitFor({ state: "visible", timeout: 5000 });

      // Afasta a rota da tela e recupera com o botão, sem gesto de mapa.
      await page.evaluate((idx) => {
        const slot = document.querySelectorAll("#monitor .monitor-slot")[idx];
        const map = slot.querySelector('.page[data-widget="mapa"]')._inst.map;
        map.setView([0, 0], 4, { animate: false });
      }, 1);
      const moved = await mapState(page, 1);
      assert(moved && !moved.fit, `mapa não saiu da rota para testar o botão: ${JSON.stringify(moved)}`);

      await centerBtn.click();
      await waitFit(page, 1);
      const restored = await mapState(page, 1);
      assert(restored && restored.fit,
        `botão de centralizar não reenquadrou a rota: ${JSON.stringify(restored)}`);
    });

    await step(channel, "Mapa adicionado depois da rota abre completo nos três primeiros quadros", async () => {
      await boot(page, [
        { id: 1, paginas: [] },
        { id: 2, paginas: [] },
        { id: 3, paginas: [] },
        { id: 4, paginas: ["relogio"] },
      ]);
      await seedLongRoute(page, {
        dep: "SBGO", arr: "SBSP",
        origin: { lat: -16.6799, lon: -49.2550 },
        destination: { lat: -23.4356, lon: -46.4731 },
      });
      for (const idx of [0, 1, 2]) {
        const slot = page.locator("#monitor .monitor-slot").nth(idx);
        await slot.locator(".mw-empty-card").click();
        await slot.locator(".mw-slot-catalog").waitFor();
        await slot.locator(".mw-slot-catalog__item").filter({ hasText: "Mapa" }).first().click();
        await page.waitForFunction((i) => {
          const el = document.querySelectorAll("#monitor .monitor-slot")[i];
          const pg = el && el.querySelector('.page[data-widget="mapa"]');
          return !!(pg && pg._inst && pg._inst.map);
        }, idx, { timeout: 8000 });
        await waitFit(page, idx);
        const st = await mapState(page, idx);
        assert(st && st.fit,
          `mapa recém-adicionado no quadro ${idx + 1} não mostra Goiânia → São Paulo: ${JSON.stringify(st)}`);
        assert(st.zoom <= 12, `zoom inicial do quadro ${idx + 1} ficou apertado: ${JSON.stringify(st)}`);
        assert(st.pointerEvents === "auto", `mapa recém-adicionado no quadro ${idx + 1} começou travado`);
      }
    });

    const benign = consoleErrors.filter((m) =>
      !/favicon/i.test(m) && !/Transition was skipped/i.test(m));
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
  const out = path.join(__dirname, "monitor_map_interaction.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
