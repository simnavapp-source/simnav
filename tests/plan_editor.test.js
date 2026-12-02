// Testes de interface do editor manual do plano de voo (FASE 1).
// Usa somente eventos reais do Playwright (mouse/teclado), sem fallbacks por
// coordenadas. Também falha se o hit test do centro do mapa retornar <html>.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=plan-editor-test#/plano-voo" node tests/plan_editor.test.js
//   SIMNAV_CHANNELS=chrome,msedge node tests/plan_editor.test.js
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
  "http://127.0.0.1:8000/?v=plan-editor-test#/plano-voo";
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

function appPaths() {
  return {
    app: path.join(__dirname, "..", "simnav", "static", "app.js"),
    css: path.join(__dirname, "..", "simnav", "static", "style.css"),
  };
}

async function assertSourceGuards() {
  const { app, css } = appPaths();
  const appSrc = fs.readFileSync(app, "utf8");
  const cssSrc = fs.readFileSync(css, "utf8");
  assert(!appSrc.includes("handleContainerContextMenu"),
    "fallback de contextmenu por container/coordenadas ainda existe");
  assert(!appSrc.includes("editorFallbackDrag"),
    "fallback de arraste por proximidade ainda existe");
  assert(!appSrc.includes('document.addEventListener("contextmenu"'),
    "contextmenu ainda é tratado no document em vez do Leaflet");
  assert(cssSrc.includes("::view-transition { pointer-events: none; }"),
    "falta ::view-transition { pointer-events: none; }");
  assert(cssSrc.includes(":root { view-transition-name: none; }"),
    "falta :root { view-transition-name: none; }");
}

async function hitInfo(page) {
  return page.evaluate(() => {
    const el = document.getElementById("route-map");
    if (!el) return { ok: false, reason: "mapa ausente" };
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return { ok: false, reason: "mapa sem tamanho" };
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return {
      ok: !!hit && hit !== document.documentElement && !!hit.closest("#route-map"),
      tag: hit && hit.tagName,
      id: hit && hit.id,
      cls: hit && String(hit.className || "").slice(0, 80),
    };
  });
}

async function assertLeafletHit(page, label) {
  await page.waitForFunction(() => {
    const el = document.getElementById("route-map");
    if (!el) return false;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return false;
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return !!hit && hit !== document.documentElement && !!hit.closest("#route-map");
  }, null, { timeout: 6000 });
  const info = await hitInfo(page);
  assert(info.ok, `${label}: elementFromPoint no centro = ${JSON.stringify(info)}`);
}

function planInfo(page) {
  return page.evaluate(() => {
    const p = planStore.get();
    return {
      dep: p && p.dep, arr: p && p.arr, alt: p && p.alt,
      origin: p ? [Number(p.origin_lat), Number(p.origin_lon)] : null,
      destination: p ? [Number(p.destination_lat), Number(p.destination_lon)] : null,
      endpointsFromAirports: !!(p && p.endpointsFromAirports),
      waypoints: p ? (p.waypoints || []).map((w) => ({
        ident: w.ident, lat: Number(w.lat), lon: Number(w.lon), via: w.via || "DCT",
      })) : [],
      total: p ? Number(p.total_distance_nm) : null,
      route: p && p.route,
    };
  });
}

function mapPoint(page, lat, lon) {
  return page.evaluate(({ lat, lon }) => {
    const p = routeMap.latLngToContainerPoint(L.latLng(lat, lon));
    const r = routeMap.getContainer().getBoundingClientRect();
    return { x: r.left + p.x, y: r.top + p.y };
  }, { lat, lon });
}

async function emptyMapPoint(page) {
  const box = await page.locator("#route-map").boundingBox();
  return page.evaluate(({ box }) => {
    const pts = routePointsBasicFromPlan(planStore.get()).map((p) =>
      routeMap.latLngToContainerPoint([p.lat, p.lon]));
    const segDist = (px, py, a, b) => {
      const dx = b.x - a.x, dy = b.y - a.y;
      const len2 = dx * dx + dy * dy;
      if (!len2) return Math.hypot(px - a.x, py - a.y);
      const t = Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / len2));
      return Math.hypot(px - (a.x + t * dx), py - (a.y + t * dy));
    };
    const fractions = [[0.72, 0.28], [0.86, 0.68], [0.55, 0.16], [0.3, 0.78], [0.88, 0.18]];
    const candidates = fractions.map(([fx, fy]) => {
      const x = box.width * fx, y = box.height * fy;
      const el = document.elementFromPoint(box.x + x, box.y + y);
      const cls = el ? String(el.className || "") : "";
      const d = pts.length > 1
        ? Math.min(...pts.slice(1).map((b, i) => segDist(x, y, pts[i], b)))
        : 1e9;
      return { x, y, d, blocked: /plan-drag-marker|leaflet-control|pm-toolbar|pm-rail|plan-editor|plan-context-menu/.test(cls) };
    });
    const usable = candidates.filter((c) => !c.blocked);
    const pick = (usable.length ? usable : candidates).sort((a, b) => b.d - a.d)[0];
    return { x: Math.round(box.x + pick.x), y: Math.round(box.y + pick.y), distance: pick.d };
  }, { box });
}

async function waitAirportOk(page, field, ident) {
  await page.waitForFunction(({ field, ident }) => {
    const input = document.getElementById("route-" + field);
    const state = document.getElementById("route-" + field + "-name");
    return !!input && !!state && input.value === ident &&
      state.classList.contains("ok") && state.textContent.includes("✓");
  }, { field, ident }, { timeout: 12000 });
}

async function setAirportExact(page, field, ident) {
  await page.fill("#route-" + field, ident.toLowerCase());
  await waitAirportOk(page, field, ident);
}

async function runChannel(channel) {
  const browser = await chromium.launch({ headless: true, channel });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  let expectedTerrain500 = 0;
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    const text = msg.text();
    if (expectedTerrain500 > 0 && /Failed to load resource.*500/.test(text)) {
      expectedTerrain500 -= 1;
      return;
    }
    errors.push(text);
  });

  try {
    await step(channel, "Hit test do mapa durante a transição de navegação", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof navigate === "function" &&
        !!document.querySelector('.rail-btn'), null, { timeout: 15000 });
      await page.evaluate(() => navigate("#/plano-voo"));
      await assertLeafletHit(page, "navegação inicial");
      await page.waitForTimeout(600);
      await assertLeafletHit(page, "após a transição");
      const state = await page.evaluate(() => ({
        hash: location.hash,
        bound: !!(routeMap && routeMap._editorEventsBound),
      }));
      assert.strictEqual(state.hash, "#/plano-voo");
      assert(state.bound, "eventos do editor não foram vinculados ao abrir a tela");
    });

    let originIdent = "EDDG";

    await step(channel, "Formulário compacto e busca automática (teclado/mouse/erro)", async () => {
      await page.click("#choice-manual");
      await page.waitForFunction(() =>
        !document.getElementById("route-state-b").classList.contains("hidden"), null, { timeout: 5000 });
      assert.strictEqual(await page.locator("#route-yz").count(), 0, "campo Y/Z ainda existe");
      assert.strictEqual(await page.locator("#plan-section-airports, .plan-section").count() >= 4, true);
      assert(await page.locator("#plan-btn").isVisible(), "botão Autoroute não aparece");
      assert.strictEqual((await page.locator("#plan-btn").innerText()).trim(), "Autoroute");
      assert(await page.locator("#routefinder-btn").isVisible(), "botão Route Finder não aparece");

      await setAirportExact(page, "orig", "EDDG");
      await setAirportExact(page, "dest", "EGLL");

      // Setas + Enter em uma lista de sugestões.
      await page.fill("#route-alt", "lon");
      await page.waitForSelector("#route-alt-list:not(.hidden) .ap-item[data-ap-index]", { timeout: 10000 });
      await page.keyboard.press("ArrowDown");
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => {
        const v = document.getElementById("route-alt").value;
        const s = document.getElementById("route-alt-name");
        return /^[A-Z0-9]{4}$/.test(v) && s.classList.contains("ok");
      }, null, { timeout: 10000 });

      // Mouse na lista.
      await page.fill("#route-alt", "egl");
      await page.waitForSelector("#route-alt-list:not(.hidden) .ap-item[data-ap-index]", { timeout: 10000 });
      await page.locator("#route-alt-list .ap-item[data-ap-index]").first().click();
      await page.waitForFunction(() =>
        document.getElementById("route-alt-name").classList.contains("ok"), null, { timeout: 10000 });

      // ICAO inexistente: erro claro, sem apagar o texto.
      await page.fill("#route-alt", "ZZZZ");
      await page.waitForFunction(() => {
        const s = document.getElementById("route-alt-name");
        return s.classList.contains("error") && /ICAO não encontrado/i.test(s.textContent);
      }, null, { timeout: 10000 });
      assert.strictEqual(await page.inputValue("#route-alt"), "ZZZZ");

      // Esc fecha só a lista, sem navegar.
      await page.fill("#route-orig", "lon");
      await page.waitForSelector("#route-orig-list:not(.hidden) .ap-item[data-ap-index]", { timeout: 10000 });
      await page.keyboard.press("Escape");
      await page.waitForFunction(() =>
        document.getElementById("route-orig-list").classList.contains("hidden"), null, { timeout: 3000 });
      assert.strictEqual(await page.evaluate(() => location.hash), "#/plano-voo");
      await setAirportExact(page, "orig", "EDDG");
      await setAirportExact(page, "alt", "EGGP");
      // Nível explícito para que a tabela mostre o FL planejado (E0.1).
      await page.fill("#route-level", "350");
      await page.waitForFunction(() => {
        const p = planStore.get();
        return !!p && Number(p.cruise_alt) === 35000;
      }, null, { timeout: 12000 });
      originIdent = await page.inputValue("#route-orig");
    });

    let originCoord, destCoord;

    await step(channel, "Rota automática DCT, arco, rótulos, enquadramento e alternativa", async () => {
      await page.waitForFunction(() => {
        const p = planStore.get();
        return !!p && p.origem === "manual" && p.endpointsFromAirports === true &&
          p.dep === "EDDG" && p.arr === "EGLL" && p.alt === "EGGP" &&
          Number.isFinite(Number(p.alternate_lat));
      }, null, { timeout: 15000 });
      const plan = await planInfo(page);
      originCoord = plan.origin;
      destCoord = plan.destination;
      assert(plan.endpointsFromAirports);
      assert(plan.total > 0, "distânciatotal não calculada");

      const apiData = await page.evaluate(async () => ({
        orig: await (await fetch("/api/airports/EDDG")).json(),
        dest: await (await fetch("/api/airports/EGLL")).json(),
        alt: await (await fetch("/api/airports/EGGP")).json(),
      }));
      assert(Math.abs(plan.origin[0] - apiData.orig.lat) < 1e-6, "origem não veio da API");
      assert(Math.abs(plan.destination[0] - apiData.dest.lat) < 1e-6, "destino não veio da API");

      await page.waitForFunction(() => Array.from(document.querySelectorAll("path")).some((p) =>
        String(p.getAttribute("stroke") || "").toLowerCase() === "#7b8794" &&
        /4\s*5/.test(String(p.getAttribute("stroke-dasharray") || ""))), null, { timeout: 8000 });
      const visual = await page.evaluate(() => {
        const paths = Array.from(document.querySelectorAll("path"));
        const stroke = (p) => String(p.getAttribute("stroke") || "").toLowerCase();
        return {
          magenta: paths.filter((p) => stroke(p) === "#e8575a").length,
          casing: paths.filter((p) => stroke(p) === "#a02c30").length,
          altDashed: paths.some((p) => stroke(p) === "#7b8794" &&
            /4\s*5/.test(String(p.getAttribute("stroke-dasharray") || ""))),
          labels: document.querySelectorAll(".seg-label-wrap").length,
          fits: routeMap.getBounds().contains(planStore.get().origin_lat
            ? [planStore.get().origin_lat, planStore.get().origin_lon] : [0, 0]) &&
            routeMap.getBounds().contains([planStore.get().destination_lat, planStore.get().destination_lon]),
        };
      });
      assert(visual.magenta > 0, "linha magenta ausente");
      assert(visual.casing > 0, "casing da rota ausente");
      assert(visual.altDashed, "alternativa tracejada ausente");
      assert(visual.labels > 0, "rótulos de distância/proa ausentes");
      assert(visual.fits, "mapa não enquadrou origem e destino");

      const summary = await page.locator("#auto-route-summary").innerText();
      assert(/Rota automática DCT/i.test(summary), "resumo automático ausente");
      assert(/\d+\s*nm/i.test(summary) && /proa/i.test(summary) && /TAS/i.test(summary),
        `resumo incompleto: ${summary}`);

      // Arco de círculo máximo: a linha magenta tem mais vértices que a rota.
      const vertices = await page.evaluate(() => {
        const path = Array.from(document.querySelectorAll("path"))
          .find((p) => String(p.getAttribute("stroke") || "").toLowerCase() === "#e8575a");
        const d = path ? String(path.getAttribute("d") || "") : "";
        return (d.match(/[ML]/g) || []).length;
      });
      assert(vertices > 2, `DCT não foi curvado (vértices=${vertices})`);
    });

    await step(channel, "Editor aberto: clique direito insere antes do destino", async () => {
      await page.click("#plan-editor-toggle");
      await page.waitForFunction(() =>
        !document.getElementById("plan-editor").classList.contains("hidden"), null, { timeout: 5000 });
      await assertLeafletHit(page, "editor aberto");

      const pt = await emptyMapPoint(page);
      await page.mouse.click(pt.x, pt.y, { button: "right" });
      await page.waitForSelector("#plan-context-menu:not(.hidden)", { timeout: 5000 });
      const labels = await page.locator("#plan-context-menu button").allTextContents();
      assert(labels.some((t) => t.includes("Adicionar ponto aqui")),
        "item 'Adicionar ponto aqui' ausente");
      await page.locator("#plan-context-menu button", { hasText: "Adicionar ponto aqui" }).click();
      await page.waitForFunction(() => planStore.get().waypoints.length === 1, null, { timeout: 8000 });
      const plan = await planInfo(page);
      assert.deepStrictEqual(plan.origin, originCoord, "origem mudou ao inserir ponto");
      assert.deepStrictEqual(plan.destination, destCoord, "destino mudou ao inserir ponto");
      assert.strictEqual((await page.locator("#pe-points li.pe-point").count()), 1);
    });

    await step(channel, "Menu no trecho, arraste, pan, roda, duplo clique e botão flutuante", async () => {
      const before = await planInfo(page);
      const mid = {
        lat: (before.origin[0] + before.waypoints[0].lat) / 2 + 0.35,
        lon: (before.origin[1] + before.waypoints[0].lon) / 2,
      };
      const p = await mapPoint(page, mid.lat, mid.lon);
      await page.mouse.click(p.x, p.y, { button: "right" });
      await page.waitForSelector("#plan-context-menu:not(.hidden)", { timeout: 5000 });
      const labels = await page.locator("#plan-context-menu button").allTextContents();
      assert(labels.some((t) => t.includes("Inserir ponto no trecho")),
        "item 'Inserir ponto no trecho' ausente");
      await page.locator("#plan-context-menu button", { hasText: "Inserir ponto no trecho" }).click();
      await page.waitForFunction((n) => planStore.get().waypoints.length === n + 1,
        before.waypoints.length, { timeout: 8000 });

      // Arraste real do marcador do primeiro waypoint.
      await page.evaluate(() => {
        const w = planStore.get().waypoints[0];
        routeMap.panTo([w.lat, w.lon], { animate: false });
      });
      await page.waitForTimeout(250);
      const target = await page.evaluate(() => {
        const w = planStore.get().waypoints[0];
        const marker = routeOverlays.hit.getLayers().find((l) =>
          l instanceof L.Marker && Math.abs(l.getLatLng().lat - w.lat) < 1e-6 &&
          Math.abs(l.getLatLng().lng - w.lon) < 1e-6);
        if (!marker) return null;
        const q = routeMap.latLngToContainerPoint(marker.getLatLng());
        const r = routeMap.getContainer().getBoundingClientRect();
        return { x: r.left + q.x, y: r.top + q.y, lat: w.lat, lon: w.lon };
      });
      assert(target, "marcador arrastável não encontrado");
      await page.mouse.move(target.x, target.y);
      await page.mouse.down();
      await page.mouse.move(target.x + 48, target.y + 26, { steps: 12 });
      await page.mouse.up();
      await page.waitForFunction(({ lat, lon }) => {
        const w = planStore.get().waypoints[0];
        return Math.abs(w.lat - lat) > 1e-5 || Math.abs(w.lon - lon) > 1e-5;
      }, { lat: target.lat, lon: target.lon }, { timeout: 8000 });
      const afterDrag = await planInfo(page);
      assert.deepStrictEqual(afterDrag.origin, originCoord, "origem mudou ao arrastar");
      assert.deepStrictEqual(afterDrag.destination, destCoord, "destino mudou ao arrastar");

      // Pan em área vazia do mapa.
      const empty = await emptyMapPoint(page);
      const centerBefore = await page.evaluate(() => [
        routeMap.getCenter().lat, routeMap.getCenter().lng,
      ]);
      await page.mouse.move(empty.x, empty.y);
      await page.mouse.down();
      await page.mouse.move(empty.x - 90, empty.y - 40, { steps: 10 });
      await page.mouse.up();
      await page.waitForTimeout(250);
      const centerAfter = await page.evaluate(() => [
        routeMap.getCenter().lat, routeMap.getCenter().lng,
      ]);
      assert(Math.abs(centerAfter[0] - centerBefore[0]) + Math.abs(centerAfter[1] - centerBefore[1]) > 1e-4,
        "o mapa não respondeu ao arraste");

      // Roda do mouse.
      const zoomBeforeWheel = await page.evaluate(() => routeMap.getZoom());
      const box = await page.locator("#route-map").boundingBox();
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.wheel(0, -500);
      await page.waitForTimeout(350);
      const zoomAfterWheel = await page.evaluate(() => routeMap.getZoom());
      assert(zoomAfterWheel > zoomBeforeWheel, "roda do mouse não alterou o zoom");

      // Duplo clique.
      const zoomBeforeDbl = await page.evaluate(() => routeMap.getZoom());
      await page.mouse.dblclick(box.x + box.width / 2, box.y + box.height / 2);
      await page.waitForTimeout(450);
      const zoomAfterDbl = await page.evaluate(() => routeMap.getZoom());
      assert(zoomAfterDbl > zoomBeforeDbl, "duplo clique não alterou o zoom");

      // Botão flutuante de zoom continua clicável.
      const zoomBeforeBtn = await page.evaluate(() => routeMap.getZoom());
      await page.locator(".leaflet-control-zoom-in").first().click();
      await page.waitForTimeout(300);
      const zoomAfterBtn = await page.evaluate(() => routeMap.getZoom());
      assert(zoomAfterBtn > zoomBeforeBtn, "botão flutuante de zoom não respondeu");
    });

    await step(channel, "Escape fecha menu/campo e nunca volta à tela inicial", async () => {
      const pt = await emptyMapPoint(page);
      await page.mouse.click(pt.x, pt.y, { button: "right" });
      await page.waitForSelector("#plan-context-menu:not(.hidden)", { timeout: 5000 });
      await page.keyboard.press("Escape");
      await page.waitForFunction(() =>
        document.getElementById("plan-context-menu").classList.contains("hidden"), null, { timeout: 3000 });
      assert.strictEqual(await page.evaluate(() => location.hash), "#/plano-voo");

      await page.click("#route-orig");
      await page.keyboard.press("Escape");
      assert.strictEqual(await page.evaluate(() => location.hash), "#/plano-voo");
      assert.notStrictEqual(await page.evaluate(() => document.activeElement.id), "route-orig");
    });

    await step(channel, "Texto → lista → mapa, desfazer/refazer e erros", async () => {
      const text = "5200N00730E DCT 5210N00740E DCT 5220N00750E";
      await page.fill("#pe-route-text", text);
      await page.waitForFunction(() => planStore.get().waypoints.length === 3, null, { timeout: 12000 });
      let state = await planInfo(page);
      assert.strictEqual(await page.locator("#pe-points li.pe-point").count(), 3);
      const markers = await page.evaluate(() =>
        routeOverlays.hit.getLayers().filter((l) => l instanceof L.Marker).length);
      assert.strictEqual(markers, 3, "mapa não seguiu o texto");
      assert(state.route.includes("5210N00740E"));
      assert.deepStrictEqual(state.origin, originCoord, "texto alterou a origem confirmada");
      assert.deepStrictEqual(state.destination, destCoord, "texto alterou o destino confirmado");

      const ids = state.waypoints.map((w) => w.ident).join("|");
      await page.dragAndDrop("#pe-points li.pe-point:nth-child(1)", "#pe-points li.pe-point:nth-child(3)");
      await page.waitForFunction((old) =>
        planStore.get().waypoints.map((w) => w.ident).join("|") !== old, ids, { timeout: 5000 });
      const reordered = await planInfo(page);
      const reorderedIds = reordered.waypoints.map((w) => w.ident).join("|");
      await page.click("#pe-undo");
      await page.waitForFunction((old) =>
        planStore.get().waypoints.map((w) => w.ident).join("|") === old, ids, { timeout: 5000 });
      await page.click("#pe-redo");
      await page.waitForFunction((want) =>
        planStore.get().waypoints.map((w) => w.ident).join("|") === want,
        reorderedIds, { timeout: 5000 });

      const original = await page.inputValue("#pe-route-text");
      await page.fill("#pe-route-text", original + " ZZZZZZ");
      await page.waitForFunction(() => {
        const el = document.getElementById("pe-errors");
        return el && el.textContent.trim().length > 0;
      }, null, { timeout: 12000 });
      const err = await page.locator("#pe-errors").innerText();
      assert(err.includes("ZZZZZZ"), "erro não menciona o token inválido");
      assert.strictEqual(await page.inputValue("#pe-route-text"), original + " ZZZZZZ");
    });

    await step(channel, "Etapa 0: tabela/totais, relevo com rota e aviso de perfil", async () => {
      const terrainRequest = page.waitForRequest((req) =>
        req.method() === "POST" && /\/api\/terrain\/analyze(?:[?]|$)/.test(req.url()),
      { timeout: 15000 });

      // Navegação real: estado B → A → C (OFP do plano manual).
      await page.click('#plan-head [data-head="to-a"]');
      await page.waitForFunction(() =>
        !!document.querySelector('#plan-head [data-head="to-plan"]'), null, { timeout: 5000 });
      await page.click('#plan-head [data-head="to-plan"]');
      await page.waitForFunction(() =>
        !document.getElementById("route-state-c").classList.contains("hidden"), null, { timeout: 5000 });

      const request = await terrainRequest;
      let payload = null;
      try { payload = JSON.parse(request.postData() || "{}"); } catch (e) {}
      const points = Array.isArray(payload && payload.points) ? payload.points : [];
      assert(points.length >= 2, `relevo recebeu ${points.length} ponto(s), esperados >= 2`);
      assert(points.some((p) => String(p.ident || "").toUpperCase() === "EDDG"),
        "pedido de relevo não inclui a origem");
      assert(points.some((p) => String(p.ident || "").toUpperCase() === "EGLL"),
        "pedido de relevo não inclui o destino");

      await page.waitForFunction(() => {
        const el = document.getElementById("terrain-summary");
        return !!el && !el.classList.contains("loading") && el.textContent.trim().length > 0;
      }, null, { timeout: 20000 });

      const ui = await page.evaluate(() => {
        const headers = Array.from(document.querySelectorAll("#route-table-head th"))
          .map((th) => th.textContent.trim());
        const col = (needle) => headers.findIndex((h) => h.includes(needle));
        const iIdent = col("Ident"), iAirway = col("Aerovia"), iTrack = col("Rumo");
        const iDist = col("Dist."), iTime = col("Tempo"), iAlt = col("Alt.");
        const rows = Array.from(document.querySelectorAll("#route-table-body tr[data-row]"));
        const cells = rows.map((tr) => Array.from(tr.querySelectorAll("td")).map((td) => td.textContent.trim()));
        const p = planStore.get();
        return {
          headers,
          count: rows.length,
          idents: cells.map((c) => String(c[iIdent] || "").toUpperCase()),
          airways: cells.map((c) => String(c[iAirway] || "")),
          tracks: cells.map((c) => String(c[iTrack] || "")),
          distances: cells.map((c) => Number(String(c[iDist] || "").replace(",", ".")) || 0),
          times: cells.map((c) => String(c[iTime] || "")),
          altitudes: cells.map((c) => String(c[iAlt] || "")),
          alternateClass: rows.some((tr) => tr.classList.contains("alternate") &&
            String(tr.querySelector("td") && tr.querySelector("td").textContent || "").toUpperCase().includes("EGGP")),
          foot: document.getElementById("route-drawer-foot").textContent,
          planFoot: document.getElementById("plan-footer").textContent,
          auto: document.getElementById("auto-route-summary").textContent,
          content: document.getElementById("plan-content").textContent,
          terrain: document.getElementById("terrain-summary").textContent,
          planTotal: Number(p && p.total_distance_nm) || 0,
          navlog: p && p.ofp && Array.isArray(p.ofp.navlog) ? p.ofp.navlog.length : 0,
        };
      });

      assert(ui.navlog >= 2, `navlog sintético com ${ui.navlog} perna(s)`);
      assert(ui.count >= 4, `tabela com ${ui.count} linha(s)`);
      for (const ident of ["EDDG", "EGLL", "EGGP"]) {
        assert(ui.idents.some((x) => x.includes(ident)), `tabela sem ${ident}`);
      }
      assert(ui.alternateClass, "alternativa não aparece como linha alternativa na tabela");
      assert(ui.tracks.filter((t) => /°T/.test(t)).length >= 2, "rumo verdadeiro (°T) ausente nas pernas");
      assert(ui.distances.filter((d) => d > 0).length >= 2, "distâncias das pernas não preenchidas");
      assert(ui.airways.some((a) => /DCT/.test(a)), "aerovia DCT ausente na tabela");
      assert(ui.times.some((t) => /^\d{1,2}:\d{2}/.test(t)), "tempo de trecho ausente na tabela");
      assert(ui.altitudes.some((a) => /FL\d{3}|\d+\s*ft/.test(a)), "nível de cruzeiro ausente na tabela");

      const readNm = (text, re) => {
        const m = re.exec(text || "");
        return m ? Number(m[1].replace(",", ".")) : NaN;
      };
      const footNm = readNm(ui.foot, /Total\s+([\d.,]+)\s*NM/);
      const headNm = readNm(ui.planFoot, /OFP\s+([\d.,]+)\s*NM/);
      assert(Number.isFinite(footNm) && Number.isFinite(headNm),
        `totais ausentes: foot=${ui.foot} / header=${ui.planFoot}`);
      assert(Math.abs(footNm - headNm) <= 1,
        `total da tabela (${footNm}) divergente do cabeçalho (${headNm})`);
      assert(Math.abs(headNm - Math.round(ui.planTotal)) <= 1,
        `total exibido (${headNm}) divergente de plan.total_distance_nm (${ui.planTotal})`);

      assert(ui.auto.includes("usando TAS padrão de 250 kt"),
        `aviso de TAS padrão ausente no resumo: ${ui.auto}`);
      assert(ui.auto.includes("Criar perfil"), "atalho Criar perfil ausente no resumo");
      assert(ui.content.includes("usando TAS padrão de 250 kt"),
        "aviso de TAS padrão ausente no card do plano");
      assert(ui.content.includes("Criar perfil"), "atalho Criar perfil ausente no card do plano");
      assert(!/Relevo indisponível/.test(ui.terrain),
        `mensagem genérica de relevo com rota válida: ${ui.terrain}`);
      assert(/Elev\. máx\.|Falha ao obter elevação|Elevação não obtida/.test(ui.terrain),
        `mensagem de relevo inesperada: ${ui.terrain}`);
    });

    await step(channel, "Etapa 0.2: falha de relevo usa mensagem específica", async () => {
      const editorOpen = await page.evaluate(() =>
        !document.getElementById("plan-editor").classList.contains("hidden"));
      if (!editorOpen) await page.click("#plan-editor-toggle");
      await page.waitForFunction(() =>
        !document.getElementById("plan-editor").classList.contains("hidden"), null, { timeout: 5000 });

      const pt = await emptyMapPoint(page);
      await page.mouse.click(pt.x, pt.y, { button: "right" });
      await page.waitForSelector("#plan-context-menu:not(.hidden)", { timeout: 5000 });

      expectedTerrain500 = 1;
      await page.route("**/api/terrain/analyze", (route) => route.fulfill({
        status: 500, contentType: "application/json",
        body: JSON.stringify({ detail: "falha forçada pelo teste" }),
      }));
      try {
        const failedRequest = page.waitForRequest((req) =>
          req.method() === "POST" && /\/api\/terrain\/analyze(?:[?]|$)/.test(req.url()),
        { timeout: 15000 });
        await page.locator("#plan-context-menu button", { hasText: "Adicionar ponto aqui" }).click();
        await failedRequest;
        await page.waitForFunction(() => {
          const el = document.getElementById("terrain-summary");
          return !!el && /Falha ao obter elevação/.test(el.textContent);
        }, null, { timeout: 15000 });
        const text = await page.locator("#terrain-summary").innerText();
        assert(!/Relevo indisponível/.test(text), `mensagem genérica na falha: ${text}`);
      } finally {
        await page.unroute("**/api/terrain/analyze");
      }
    });

    await step(channel, "Etapa 0.3: atalho Criar perfil abre o editor", async () => {
      await page.locator('#plan-content [data-action="create-profile"]').first().click();
      await page.waitForFunction(() => {
        const sheet = document.getElementById("ofp-sheet");
        return !!sheet && sheet.classList.contains("open") && !!sheet.querySelector(".prof-editor");
      }, null, { timeout: 5000 });
      assert.strictEqual(await page.locator("#ofp-sheet .prof-editor").count(), 1,
        "editor de perfil não foi aberto");
      await page.keyboard.press("Escape");
      await page.waitForFunction(() =>
        !document.getElementById("ofp-sheet").classList.contains("open"), null, { timeout: 5000 });
    });

    await step(channel, "Etapa 0.4: Monitor reusa a paleta e os elementos da rota", async () => {
      const visualOf = (root) => {
        const el = document.querySelector(root);
        if (!el) return null;
        const paths = Array.from(el.querySelectorAll("path"));
        const stroke = (p) => String(p.getAttribute("stroke") || "").toLowerCase();
        return {
          magenta: paths.filter((p) => stroke(p) === "#e8575a").length,
          casing: paths.filter((p) => stroke(p) === "#a02c30").length,
          alternate: paths.some((p) => stroke(p) === "#7b8794" &&
            /4\s*5/.test(String(p.getAttribute("stroke-dasharray") || ""))),
          triangles: el.querySelectorAll(".fix-tri").length,
          labels: el.querySelectorAll(".seg-label-wrap").length,
          airports: el.querySelectorAll(".airport-label").length,
        };
      };
      const planVisual = await page.evaluate(visualOf, "#route-map");
      assert(planVisual && planVisual.magenta > 0 && planVisual.casing > 0,
        `estilo do mapa do plano incompleto: ${JSON.stringify(planVisual)}`);

      await page.evaluate(() => navigate("#/painel-voo"));
      await page.waitForFunction(() =>
        location.hash === "#/painel-voo" && !!document.querySelector("#monitor .leaflet-container"),
      null, { timeout: 15000 });
      await page.waitForFunction(() => {
        const el = document.getElementById("monitor");
        if (!el) return false;
        const paths = Array.from(el.querySelectorAll("path"));
        const stroke = (p) => String(p.getAttribute("stroke") || "").toLowerCase();
        return paths.some((p) => stroke(p) === "#e8575a") &&
          paths.some((p) => stroke(p) === "#a02c30") &&
          el.querySelectorAll(".fix-tri").length > 0 &&
          el.querySelectorAll(".seg-label-wrap").length > 0;
      }, null, { timeout: 15000 });

      const monitorVisual = await page.evaluate(visualOf, "#monitor");
      assert(monitorVisual.magenta > 0 && monitorVisual.casing > 0,
        `Monitor sem a mesma paleta magenta: ${JSON.stringify(monitorVisual)}`);
      assert(monitorVisual.alternate, "alternativa tracejada ausente no Monitor");
      assert(monitorVisual.triangles > 0, "marcadores triangulares ausentes no Monitor");
      assert(monitorVisual.labels > 0, "rótulos de distância/proa ausentes no Monitor");
      assert(monitorVisual.airports > 0, "rótulos de aeroporto ausentes no Monitor");
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

async function run() {
  await step("geral", "Ausência de fallbacks por coordenadas e correção do View Transition", assertSourceGuards);
  for (const channel of channels) {
    await runChannel(channel);
  }
  const out = path.join(__dirname, "plan_editor.results.json");
  fs.writeFileSync(out, JSON.stringify({
    url, startUrl, channels, generatedAt: new Date().toISOString(), results,
  }, null, 2) + "\n");
  console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
}

run().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(1);
});
