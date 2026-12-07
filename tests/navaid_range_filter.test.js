// Filtro de alcance dos VOR/NDB no mapa principal: opção exclusiva, círculo
// visível em qualquer zoom centrado na aeronave, alfinetes realçados e lista
// viva no popover, ordenada do auxílio mais próximo ao mais distante.
// Uso: SIMNAV_CHANNELS=chrome node tests/navaid_range_filter.test.js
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
const rawStartUrl = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=navaid-range-test";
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
  const css = fs.readFileSync(path.join(ROOT, "simnav/static/style.css"), "utf8");
  const configPy = fs.readFileSync(path.join(ROOT, "simnav/config.py"), "utf8");

  assert(html.includes('id="map-navaid-filter-gear"') &&
    html.includes("data-navaid-filter-gear") &&
    html.includes('id="navaid-filter-pop"') &&
    html.includes('data-layer="navaids">VOR/NDB<') &&
    html.includes("Alcance dos VOR/NDB"),
  "o botão/popover do filtro de VOR/NDB não existe no mapa principal");
  for (const nm of [50, 100, 200]) {
    assert(html.includes(`data-navaid-range="${nm}"`), `a opção de ${nm} NM está ausente`);
  }
  assert(html.includes("Raio a partir da aeronave em voo") &&
    html.includes("VOR terminal · NDB H") &&
    html.includes("Teto de DOC da ICAO"),
  "o popover precisa explicar o raio e as classes de alcance");
  assert(app.includes("const NAVAID_RANGE_OPTIONS = [50, 100, 200];") &&
    app.includes('const NAVAID_RANGE_STORAGE_KEY = "simnav.navaidRange.v1";') &&
    app.includes('const NAVAID_RANGE_COLOR = "#7dd3fc";'),
  "constantes do filtro de alcance ausentes");
  assert(app.includes("function loadNavaidRangePref()") &&
    app.includes("function setNavaidRange(value, opts)") &&
    app.includes("function navaidRangeHits()") &&
    app.includes("function refreshNavaidRangeOverlay(opts)") &&
    app.includes("function isVorNdbFeature(f)") &&
    app.includes("if (!isVorNdbFeature(feature)) return;"),
  "lógica do filtro de alcance ausente ou incluindo ILS/LOC/DME");
  assert(app.includes("radius: nm * 1852") && app.includes('dashArray: "6 7"') &&
    app.includes("fillOpacity: 0.04") && app.includes("weight: 2") &&
    !app.includes("L.polyline(path") && !app.includes('dashArray: "4 4"'),
  "o círculo precisa ser visível em qualquer zoom, sem linhas nem anéis por auxílio");
  assert(app.includes("setFollowAircraft(true);") &&
    app.includes("state.map.setView([origin.lat, origin.lon], state.map.getZoom(), { animate: false });"),
  "ao escolher o alcance o mapa precisa centralizar no avião para o círculo ficar visível");
  assert(app.includes("function navaidRangeTipHtml(hit)") &&
    app.includes('const prefix = kind === "NDB" ? "B" : "R";') &&
    app.includes("pad3(Math.round(Number(hit.radial) || 0) % 360)") &&
    app.includes("navaidNm1(hit.distance)") &&
    app.includes("function navaidRangeTipFor(f)"),
  "o tooltip do alfinete precisa mostrar radial/bearing, distância e frequência");
  assert(app.includes('className: "navaid-range-tip"') &&
    app.includes("marker.bindTooltip(html") &&
    app.includes('marker.on("tooltipopen"') &&
    app.includes("el.classList.add(\"navaid-hit\")") &&
    !app.includes("function navaidHitLabel(") &&
    !app.includes("function navaidLabelSpot(") &&
    !app.includes("L.marker(spot.latlng"),
  "os auxílios no raio precisam ser alfinetes realçados com tooltip no hover");
  assert(app.includes("function renderNavaidFilterHits(hits)") &&
    app.includes("navaidFilterHitsHtml(hits)") &&
    app.includes("box._simnavHitsHtml === html") &&
    html.includes('id="navaid-filter-hits"') &&
    html.includes("No raio · mais próximo primeiro"),
  "o popover precisa listar os VOR/NDB do raio sem reconstruir a lista a cada frame");
  assert(app.includes("Date.now() - state.navaidRangeAt < 250") &&
    app.includes("marker._simnavHit") &&
    app.includes("refreshNavaidRangeOverlay({ throttle: true });"),
  "o overlay precisa ser limitado no tempo e reaproveitar o destaque");
  assert(app.includes("group.addLayer(navaidMarker(f));"),
    "o marcador compartilhado de VOR/NDB não pode ser alterado");
  assert(css.includes(".navaid-hit") && css.includes(".leaflet-tooltip.navaid-range-tip") &&
    css.includes(".navaid-range-label") && !css.includes(".navaid-hit-label"),
  "CSS do alfinete/tooltip do filtro ausente");
  assert(configPy.includes('"navaid_range_nm": None,') &&
    app.includes("navaid_range_nm: state.navaidRangeNm") &&
    app.includes("normalizeNavaidRange(mp.navaid_range_nm)"),
  "o alcance precisa ser persistido em map.navaid_range_nm");
  assert(app.includes("function regeneratePlanOfp(btn)") &&
    app.includes('data-action="preview-regenerate"'),
  "a regeração do OFP sem voltar ao editor ausente");
  assert(html.includes("&amp;pesq50") && !html.includes("&amp;pesq49"),
    "o cache-bust da etapa 90 ausente");
}

async function injectFixture(page, nm) {
  await page.evaluate((rangeNm) => {
    // Um refreshGeo pendente pode limpar o grupo e trocar os marcadores do
    // fixture no meio do hover. O teste usa só estes auxílios controlados.
    clearTimeout(state.geoTimer);
    state.geoTimer = null;
    window.refreshGeo = () => {};
    setFollowAircraft(false);
    // Congela a interpolação da aeronave para que distância/radial do tooltip
    // não mudem enquanto o mouse está sobre o alfinete.
    state.simTrack.enabled = false;
    if (state.aircraftRaf) cancelAnimationFrame(state.aircraftRaf);
    state.aircraftRaf = 0;
    state.aircraftAnim = null;
    window.setAircraftSample = () => {};
    state.mapLayers.navaids = true;
    document.querySelector('#map-layers [data-layer="navaids"]').classList.add("on");
    state.aircraftDisplay = { lat: -23.5, lon: -46.6, heading: 90 };
    state.map.setView([-23.5, -46.6], 8, { animate: false });
    const raw = [
      { id: "NEARVOR", type: "VOR", name: "VOR próximo", freq: "112.30 MHz", lat: -23.55, lon: -46.6 },
      { id: "NEARNDB", type: "NDB", name: "NDB próximo", freq: "385 kHz", lat: -23.5, lon: -46.45 },
      { id: "FARVOR", type: "VOR", name: "VOR distante", freq: "115.10 MHz", lat: -20.0, lon: -46.6 },
      { id: "NEARILS", type: "ILS", name: "ILS próximo", freq: "110.30 MHz", lat: -23.5, lon: -46.61 },
      { id: "NEARLOC", type: "LOC", name: "Localizador", freq: "110.30 MHz", lat: -23.51, lon: -46.61 },
    ];
    state.navaidFeatures = raw.filter(isVorNdbFeature);
    const group = state.navLayers.navaids;
    group.clearLayers();
    state.navaidFeatures.forEach((f) => {
      group.addLayer(navaidMarker(f));
      const marker = group.getLayers()[group.getLayers().length - 1];
      marker._simnavNavaid = f;
    });
    setNavaidRange(rangeNm, { skipPersist: true });
  }, nm);
}

function readOverlay(page) {
  return page.evaluate(() => {
    const layers = state.navaidRangeLayer.getLayers();
    const circle = layers.find((l) => l.options && l.options.dashArray === "6 7");
    const lines = layers.filter((l) => typeof l.getLatLngs === "function").length;
    const box = circle && circle._path && circle._path.getBoundingClientRect();
    const listRows = Array.from(document.querySelectorAll("#navaid-filter-hits .navaid-filter-hits__row"))
      .map((el) => el.textContent.replace(/\s+/g, " ").trim());
    const markers = {};
    state.navLayers.navaids.eachLayer((m) => {
      const f = m._simnavNavaid;
      if (!f) return;
      const tip = m.getTooltip && m.getTooltip();
      markers[f.id] = {
        hit: !!(m.getElement && m.getElement().classList.contains("navaid-hit")),
        tip: tip ? String(tip.getContent() || "") : "",
      };
    });
    return {
      count: layers.length,
      radius: circle ? circle.getRadius() : null,
      circleBox: box ? { w: box.width, h: box.height } : null,
      lines,
      labelsInDom: document.querySelectorAll(".navaid-hit-label").length,
      listRows,
      listEmpty: document.getElementById("navaid-filter-hits").textContent.trim(),
      markers,
      selected: state.navaidRangeNm,
      follow: !!state.follow,
      status: document.getElementById("navaid-filter-status").textContent,
    };
  });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1296, height: 886 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));

    await step(channel, "Mapa principal abre com o botão de filtro", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof state !== "undefined" && !!state.map,
        null, { timeout: 20000 });
      assert.strictEqual(await page.locator("#navaid-filter-pop").evaluate((el) => el.classList.contains("hidden")), true);
      await page.locator('#map-layers [data-maptool-toggle="map"]').click();
      await page.click("#map-navaid-filter-gear");
      assert.strictEqual(await page.locator("#navaid-filter-pop").evaluate((el) => el.classList.contains("hidden")), false);
    });

    await step(channel, "50 NM desenha círculo visível, alfinetes e lista ordenada", async () => {
      await injectFixture(page, 50);
      const out = await readOverlay(page);
      assert.strictEqual(out.selected, 50);
      assert(out.radius && Math.abs(out.radius - 50 * 1852) < 1,
        `raio errado: ${out.radius}`);
      assert(out.circleBox && out.circleBox.w > 0 && out.circleBox.h > 0,
        `círculo precisa estar visível na tela: ${JSON.stringify(out.circleBox)}`);
      assert.strictEqual(out.follow, true, "o mapa precisa centralizar no avião ao ativar o raio");
      assert.strictEqual(out.lines, 0, "não pode haver linhas até a aeronave");
      assert.strictEqual(out.count, 2, `overlay deveria ter só círculo e rótulo: ${out.count}`);
      assert.strictEqual(out.labelsInDom, 0, "não pode haver etiqueta fixa no mapa");
      assert.strictEqual(out.listRows.length, 2, `lista do popover errada: ${JSON.stringify(out.listRows)}`);
      assert(out.listRows[0].includes("VORNEARVOR") && out.listRows[0].includes("112.30 MHz") &&
        out.listRows[0].includes("R000°") && out.listRows[0].includes("3,0 NM"),
      `primeiro da lista deveria ser o VOR mais próximo: ${out.listRows[0]}`);
      assert(out.listRows[1].includes("NDBNEARNDB") && out.listRows[1].includes("385 kHz") &&
        out.listRows[1].includes("B270°") && out.listRows[1].includes("8,3 NM"),
      `segundo da lista deveria ser o NDB: ${out.listRows[1]}`);
      assert(/VOR NEARVOR/.test(out.markers.NEARVOR.tip) &&
        /112\.30 MHz/.test(out.markers.NEARVOR.tip) &&
        /R000°/.test(out.markers.NEARVOR.tip) &&
        /3,0 NM/.test(out.markers.NEARVOR.tip),
      `tooltip do VOR ausente: ${out.markers.NEARVOR.tip}`);
      assert(/NDB NEARNDB/.test(out.markers.NEARNDB.tip) &&
        /385 kHz/.test(out.markers.NEARNDB.tip) &&
        /B270°/.test(out.markers.NEARNDB.tip) &&
        /8,3 NM/.test(out.markers.NEARNDB.tip),
      `tooltip do NDB ausente: ${out.markers.NEARNDB.tip}`);
      assert.strictEqual(out.markers.NEARVOR.hit, true);
      assert.strictEqual(out.markers.NEARNDB.hit, true);
      assert.strictEqual(out.markers.FARVOR.hit, false);
      assert.strictEqual(out.markers.FARVOR.tip, "");
      assert.strictEqual(out.markers.NEARILS, undefined);
      assert.strictEqual(out.markers.NEARLOC, undefined);
      assert(/2 auxílio\(s\)/.test(out.status), `status errado: ${out.status}`);
    });

    await step(channel, "Tooltip aparece no hover do alfinete", async () => {
      await page.waitForTimeout(500);
      await page.locator(".plan-nav-icon.navaid-hit").first().hover();
      await page.waitForSelector(".leaflet-tooltip.navaid-range-tip", { state: "visible", timeout: 5000 });
      const text = await page.locator(".leaflet-tooltip.navaid-range-tip").first().innerText();
      assert(/VOR NEARVOR|NDB NEARNDB/.test(text) && /R000°|B270°/.test(text) &&
        /112\.30 MHz|385 kHz/.test(text) && /3,0 NM|8,3 NM/.test(text),
      `tooltip no hover incompleto: ${text}`);
      await page.mouse.move(4, 4);
    });

    await step(channel, "Só um filtro por vez", async () => {
      await page.click('#navaid-filter-pop [data-navaid-range="100"]');
      const out = await readOverlay(page);
      assert.strictEqual(out.selected, 100);
      assert(out.radius && Math.abs(out.radius - 100 * 1852) < 1,
        `raio de 100 NM errado: ${out.radius}`);
      assert(out.listRows.length === 2 && /VOR\s*NEARVOR/.test(out.listRows[0]),
        `a lista precisa acompanhar o novo raio: ${JSON.stringify(out.listRows)}`);
      assert.strictEqual(await page.locator('#navaid-filter-pop [data-navaid-range="50"]').isChecked(), false);
      assert.strictEqual(await page.locator('#navaid-filter-pop [data-navaid-range="100"]').isChecked(), true);
    });

    await step(channel, "Filtro depende do chip VOR/NDB", async () => {
      await page.click('#map-layers [data-layer="navaids"]');
      await page.waitForFunction(() => state.navaidRangeLayer.getLayers().length === 0,
        null, { timeout: 5000 });
      const off = await readOverlay(page);
      assert(/ative VOR\/NDB/.test(off.status));
      assert.strictEqual(off.listRows.length, 0);
      assert(/Ative a camada/.test(off.listEmpty));
      await injectFixture(page, 100);
    });

    await step(channel, "A escolha sobrevive ao recarregamento", async () => {
      await page.evaluate(() => setNavaidRange(100));
      await page.waitForFunction(async () => {
        const cfg = await (await fetch("/api/config")).json();
        return cfg.map && cfg.map.navaid_range_nm === 100;
      }, null, { timeout: 10000 });
      await page.reload({ waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof state !== "undefined" && !!state.map &&
        state.navaidRangeNm === 100, null, { timeout: 20000 });
      assert.strictEqual(await page.locator('#map-layers [data-navaid-filter-gear]').evaluate(
        (el) => el.classList.contains("on")), true);
    });

    await step(channel, "Limpar volta a mostrar todos os VOR/NDB", async () => {
      await page.locator('#map-layers [data-maptool-toggle="map"]').click();
      await page.click("#map-navaid-filter-gear");
      await page.click("#navaid-filter-clear");
      const out = await readOverlay(page);
      assert.strictEqual(out.selected, null);
      assert.strictEqual(out.count, 0);
      assert.strictEqual(Object.values(out.markers).every((m) => !m.hit && !m.tip), true,
        "limpar precisa remover destaque e tooltip");
      assert.strictEqual(out.listRows.length, 0);
      assert(/Escolha um alcance/.test(out.listEmpty));
      assert(/Sem filtro/.test(out.status));
      assert.strictEqual(await page.locator('#navaid-filter-pop [data-navaid-range="100"]').isChecked(), false);
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: círculo visível, alfinetes, lista ordenada e cache pesq50.");
  for (const channel of channels) await runChannel(channel);
  const failed = results.filter((r) => !r.ok);
  const out = path.join(ROOT, "tests", "navaid_range_filter.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2) + "\n");
  console.log(`OK: ${results.length - failed.length}/${results.length} verificações. Resultado salvo em ${out}`);
  if (failed.length) process.exitCode = 1;
})().catch((e) => {
  console.error(String(e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
