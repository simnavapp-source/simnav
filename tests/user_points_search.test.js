// Testes de interface da FASE 2: pontos do usuário + busca global.
// Usa somente eventos reais do Playwright (mouse/teclado). evaluate() é usado
// apenas para semear/ler localStorage e inspecionar o estado após a ação.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=user-points-test#/" node tests/user_points_search.test.js
//   SIMNAV_CHANNELS=chrome,msedge node tests/user_points_search.test.js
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
  "http://127.0.0.1:8000/?v=user-points-test#/";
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

async function waitForRequests(requests, predicate, count, fromIndex = 0, timeoutMs = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const found = requests.slice(fromIndex).filter(predicate);
    if (found.length >= count) return found;
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  throw new Error(`requisição não observada após ${timeoutMs} ms`);
}

function assertSourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  const html = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "index.html"), "utf8");
  assert(app.includes('USER_POINTS_STORAGE_KEY = "simnav.userPoints.v1"'),
    "chave de pontos do usuário ausente");
  assert(html.includes('id="wp-search"') && html.includes('id="search-results"'),
    "controles da busca global ausentes");
  assert(html.includes('id="up-dialog"'), "diálogo de ponto ausente");
  assert(app.includes('function parseUserCoord') && app.includes('replace(",", ".")'),
    "coordenadas com vírgula decimal precisam ser aceitas");
  assert(html.includes('id="up-lat" class="plan-field" type="text" inputmode="decimal"') &&
    html.includes('id="up-lon" class="plan-field" type="text" inputmode="decimal"'),
    "os campos de coordenadas precisam aceitar vírgula");
  assert(html.includes('id="up-add-route" type="checkbox"') &&
    app.includes('addToRoute && addUserPointToRoute(point.id, insertIndex)'),
    "salvar um ponto novo precisa poder inseri-lo na rota");
  assert(!app.includes('const lat = Number($("up-lat").value);') &&
    !app.includes('const lon = Number($("up-lon").value);'),
    "coordenadas vazias não podem virar zero");
  assert(!app.includes("user_point_id"), "FlightPlan não pode ganhar user_point_id");
}

async function setAirportExact(page, field, ident) {
  await page.fill("#route-" + field, ident.toLowerCase());
  await page.waitForFunction(({ field, ident }) => {
    const input = document.getElementById("route-" + field);
    const state = document.getElementById("route-" + field + "-name");
    return input && state && input.value === ident && state.classList.contains("ok");
  }, { field, ident }, { timeout: 12000 });
}

async function openEditor(page) {
  await page.goto(startUrl.replace(/#.*$/, "#/plano-voo"), { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() =>
    !!document.getElementById("choice-manual") &&
    typeof navigate === "function", null, { timeout: 15000 });

  if (await page.locator("#choice-manual").isVisible()) {
    // Estado A: nenhum plano carregado. Cria o plano manual de teste.
    await page.click("#choice-manual");
    await page.waitForFunction(() =>
      !document.getElementById("route-state-b").classList.contains("hidden"), null, { timeout: 10000 });
    const dep = await page.inputValue("#route-orig");
    if (dep.toUpperCase() !== "EDDG") {
      await setAirportExact(page, "orig", "EDDG");
      await setAirportExact(page, "dest", "EGLL");
      await setAirportExact(page, "alt", "EGGP");
      await page.waitForFunction(() => {
        const p = planStore.get();
        return p && p.origem === "manual" && p.dep === "EDDG" && p.arr === "EGLL";
      }, null, { timeout: 15000 });
    }
  } else {
    // Estado C: plano já restaurado do localStorage.
    await page.waitForFunction(() =>
      !document.getElementById("route-state-c").classList.contains("hidden"), null, { timeout: 10000 });
  }

  const open = await page.evaluate(() =>
    !document.getElementById("plan-editor").classList.contains("hidden"));
  if (!open) await page.click("#plan-editor-toggle");
  await page.waitForFunction(() =>
    !document.getElementById("plan-editor").classList.contains("hidden"), null, { timeout: 5000 });
}

async function setSearchMode(page, mode) {
  await page.evaluate((value) => { window.__searchMode = value; }, mode);
}

async function typeSearch(page, term) {
  if (await page.inputValue("#wp-search")) {
    await page.fill("#wp-search", "");
    await page.waitForFunction(() => {
      const el = document.getElementById("search-status");
      return el && el.textContent.includes("Digite ao menos 2 caracteres");
    }, null, { timeout: 3000 });
  }
  await page.fill("#wp-search", term);
  await page.waitForFunction(() => {
    const el = document.getElementById("search-status");
    return el && /resultado|Não foi possível buscar/.test(el.textContent) &&
      !el.textContent.includes("Buscando");
  }, null, { timeout: 10000 });
}

async function installSearchRoutes(page) {
  await setSearchMode(page, "ok");
  await page.route("**/api/navdata/search**", async (route) => {
    const mode = await page.evaluate(() => window.__searchMode);
    if (mode === "fail" || mode === "partial-nav") {
      return route.fulfill({ status: 500, contentType: "application/json",
        body: JSON.stringify({ detail: "falha forçada pelo teste" }) });
    }
    if (mode === "empty") {
      return route.fulfill({ status: 200, contentType: "application/json",
        body: JSON.stringify({ query: "NAV1", results: [] }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json",
      body: JSON.stringify({ query: "NAV1", results: [
        { ident: "NAV1", name: "Navaid Um", type: "VOR", lat: 51.2, lon: 7.1 },
      ] }) });
  });
  await page.route("**/api/airports/search**", async (route) => {
    const mode = await page.evaluate(() => window.__searchMode);
    if (mode === "fail") {
      return route.fulfill({ status: 500, contentType: "application/json",
        body: JSON.stringify({ detail: "falha forçada pelo teste" }) });
    }
    if (mode === "empty") {
      return route.fulfill({ status: 200, contentType: "application/json",
        body: JSON.stringify({ query: "EGLL", results: [] }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json",
      body: JSON.stringify({ query: "EGLL", results: [
        { ident: "EGLL", name: "Heathrow", city: "London", lat: 51.47, lon: -0.454 },
      ] }) });
  });
}

async function savePoint(page, ident, name, lat, lon) {
  await page.click("#user-points-new");
  await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
  await page.fill("#up-ident", ident);
  await page.fill("#up-name", name);
  await page.fill("#up-lat", String(lat));
  await page.fill("#up-lon", String(lon));
  // Os fluxos antigos verificam apenas o catálogo; a inserção automática tem
  // seu próprio cenário no fim deste arquivo.
  const addRoute = page.locator("#up-add-route");
  if (await addRoute.count() && await addRoute.isEnabled() && await addRoute.isChecked()) {
    await addRoute.uncheck();
  }
  await page.click("#up-save");
  await page.waitForFunction(() =>
    document.getElementById("up-dialog").classList.contains("hidden"), null, { timeout: 5000 });
}

async function emptyMapPoint(page) {
  const box = await page.locator("#route-map").boundingBox();
  return page.evaluate(({ box }) => {
    const pts = routePointsBasicFromPlan(planStore.get()).map((p) =>
      routeMap.latLngToContainerPoint([p.lat, p.lon]));
    const dist = (px, py, a, b) => {
      const dx = b.x - a.x, dy = b.y - a.y;
      const len2 = dx * dx + dy * dy;
      if (!len2) return Math.hypot(px - a.x, py - a.y);
      const t = Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / len2));
      return Math.hypot(px - (a.x + t * dx), py - (a.y + t * dy));
    };
    const cands = [[.72, .28], [.86, .68], [.55, .16], [.3, .78]].map(([fx, fy]) => {
      const x = box.width * fx, y = box.height * fy;
      const el = document.elementFromPoint(box.x + x, box.y + y);
      const cls = el ? String(el.className || "") : "";
      const d = pts.length > 1
        ? Math.min(...pts.slice(1).map((b, i) => dist(x, y, pts[i], b))) : 1e9;
      return { x, y, d, blocked: /plan-drag-marker|leaflet-control|plan-editor|plan-context-menu/.test(cls) };
    });
    const pick = cands.filter((c) => !c.blocked).sort((a, b) => b.d - a.d)[0] || cands[0];
    return { x: Math.round(box.x + pick.x), y: Math.round(box.y + pick.y) };
  }, { box });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ headless: true, channel });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  const requests = [];
  page.on("request", (r) => requests.push(r));
  let expectedSearch500 = 0;
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    const text = msg.text();
    if (expectedSearch500 > 0 && /Failed to load resource.*500/.test(text)) {
      expectedSearch500 -= 1;
      return;
    }
    errors.push(text);
  });

  try {
    await step(channel, "Preparação: catálogo vazio e plano manual", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.evaluate(() => localStorage.clear());
      await page.reload({ waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof navigate === "function" &&
        !!document.querySelector(".rail-btn"), null, { timeout: 15000 });
      await openEditor(page);
      await installSearchRoutes(page);
      await page.click("#user-points-toggle");
      await page.waitForFunction(() =>
        !document.getElementById("user-points-body").classList.contains("hidden"), null, { timeout: 5000 });
      const empty = await page.locator("#user-points-list").innerText();
      assert(empty.includes("Você ainda não tem pontos salvos."), `estado vazio: ${empty}`);
      assert.strictEqual(await page.locator("#user-points-count").innerText(), "0");
    });

    await step(channel, "Criar ponto salvo e validar persistência", async () => {
      await savePoint(page, "PONTOA", "Ponto de teste", -23.4356, -46.4731);
      await page.waitForFunction(() => {
        const raw = localStorage.getItem("simnav.userPoints.v1");
        if (!raw) return false;
        const data = JSON.parse(raw);
        return data.version === 1 && data.points.length === 1 && data.points[0].ident === "PONTOA";
      }, null, { timeout: 5000 });
      const row = await page.locator("#user-points-list").innerText();
      assert(row.includes("PONTOA") && row.includes("Ponto de teste"), `linha do ponto: ${row}`);

      await page.reload({ waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof navigate === "function" &&
        !!document.querySelector(".rail-btn"), null, { timeout: 15000 });
      await openEditor(page);
      await page.click("#user-points-toggle");
      await page.waitForFunction(() =>
        document.getElementById("user-points-list").textContent.includes("PONTOA"), null, { timeout: 5000 });
      assert.strictEqual(await page.locator("#user-points-count").innerText(), "1");
    });

    await step(channel, "Validação inline do formulário de ponto", async () => {
      await page.click("#user-points-new");
      await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
      await page.fill("#up-ident", "X");
      await page.fill("#up-name", "Inválido");
      await page.fill("#up-lat", "91");
      await page.fill("#up-lon", "10");
      await page.click("#up-save");
      const error = await page.locator("#up-error").innerText();
      assert(error.includes("Identificação deve ter pelo menos 2 caracteres."), `erro: ${error}`);
      const total = await page.evaluate(() =>
        JSON.parse(localStorage.getItem("simnav.userPoints.v1")).points.length);
      assert.strictEqual(total, 1, "ponto inválido foi gravado");
      await page.click("#up-cancel");
      await page.waitForFunction(() =>
        document.getElementById("up-dialog").classList.contains("hidden"), null, { timeout: 5000 });
    });

    await step(channel, "Editar ponto salvo", async () => {
      await page.locator('#user-points-list button[data-edit]').first().click();
      await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
      assert.strictEqual(await page.locator("#up-dialog-title").innerText(), "Editar ponto de usuário");
      assert.strictEqual(await page.inputValue("#up-ident"), "PONTOA");
      await page.fill("#up-name", "Ponto editado");
      await page.fill("#up-desc", "Referência visual conferida na carta");
      await page.click("#up-save");
      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
        return (data.points || []).some((p) => p.ident === "PONTOA" && p.name === "Ponto editado" &&
          p.description === "Referência visual conferida na carta");
      }, null, { timeout: 5000 });
      const row = await page.locator("#user-points-list").innerText();
      assert(row.includes("Ponto editado"), `lista não refletiu a edição: ${row}`);
      const total = await page.evaluate(() =>
        JSON.parse(localStorage.getItem("simnav.userPoints.v1")).points.length);
      assert.strictEqual(total, 1, "edição duplicou o ponto");
    });

    await step(channel, "Busca global: grupos, ordem e inserção por teclado", async () => {
      const before = requests.length;
      await typeSearch(page, "PON");
      await waitForRequests(requests, (r) => /\/api\/navdata\/search\?/.test(r.url()), 1, before);
      await waitForRequests(requests, (r) => /\/api\/airports\/search\?/.test(r.url()), 1, before);
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      const groups = await page.locator("#search-results .gs-group__label").allTextContents();
      assert.deepStrictEqual(groups, ["Pontos salvos", "Aeroportos", "Navdata"],
        `ordem dos grupos: ${JSON.stringify(groups)}`);
      const first = await page.locator("#search-results .gs-option").first().innerText();
      assert(first.includes("PONTOA"), `primeiro resultado: ${first}`);
      const aria = await page.locator("#wp-search").getAttribute("aria-expanded");
      assert.strictEqual(aria, "true");

      await page.locator("#wp-search").focus();
      await page.keyboard.press("ArrowDown");
      const activeId = await page.locator("#wp-search").getAttribute("aria-activedescendant");
      assert.strictEqual(activeId, "search-opt-0", `aria-activedescendant: ${activeId}`);
      await page.keyboard.press("Enter");
      const [request] = await waitForRequests(requests, (r) =>
        r.method() === "POST" && /\/api\/route\/plan(?:[?]|$)/.test(r.url()), 1, before, 15000);
      const payload = JSON.parse(request.postData() || "{}");
      assert(payload.points.some((p) => p.ident === "PONTOA" && p.lat === -23.4356 && p.lon === -46.4731),
        `payload sem o ponto salvo: ${request.postData()}`);
      assert(!JSON.stringify(payload).includes('"user_point_id"'), "payload vazou id do catálogo");
      assert(!JSON.stringify(payload).includes('"source"'), "payload vazou a origem do ponto");
      assert(!JSON.stringify(payload).includes('"user_point"'), "payload vazou tipo de ponto do catálogo");
      const savedPoint = payload.points.find((p) => p.ident === "PONTOA");
      // `name` é metadado legítimo do waypoint (o mesmo que fixos/corredor usam);
      // o que não pode vazar é a identidade do catálogo local.
      const forbidden = ["id", "createdAt", "updatedAt", "user_point_id", "source", "userPointId"];
      forbidden.forEach((key) => assert(!(key in savedPoint),
        `waypoint vazou metadado do catálogo (${key}): ${JSON.stringify(savedPoint)}`));
      await page.waitForFunction(() =>
        (planStore.get().waypoints || []).filter((w) => w.ident === "PONTOA").length === 1,
      null, { timeout: 15000 });
      assert.strictEqual(await page.inputValue("#wp-search"), "", "campo não foi limpo");
      assert.strictEqual(await page.evaluate(() => document.activeElement.id), "wp-search");
      await page.waitForFunction(() => {
        const raw = localStorage.getItem("simnav.planos.v1");
        if (!raw) return false;
        const data = JSON.parse(raw);
        const plan = data.planos.find((p) => p.id === data.ativo);
        return !!(plan && (plan.plan.waypoints || []).some((w) => w.ident === "PONTOA"));
      }, null, { timeout: 10000 });
    });

    await step(channel, "Salvar resultado da busca não altera o plano", async () => {
      const planBefore = await page.evaluate(() => localStorage.getItem("simnav.planos.v1"));
      await typeSearch(page, "EGLL");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      const saveDisabled = await page.locator("#wp-search-save").isDisabled();
      assert(!saveDisabled, "botão Salvar ponto não habilitou para resultado inserível");
      await page.click("#wp-search-save");
      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
        return (data.points || []).some((p) => p.ident === "EGLL");
      }, null, { timeout: 5000 });
      const planAfter = await page.evaluate(() => localStorage.getItem("simnav.planos.v1"));
      assert.strictEqual(planAfter, planBefore, "salvar ponto alterou o armazenamento de planos");
      const status = await page.locator("#search-status").innerText();
      assert(status.includes("Ponto salvo."), `status: ${status}`);
    });

    await step(channel, "Inserção por clique e deduplicação", async () => {
      await typeSearch(page, "EGLL");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      await page.locator("#search-results .gs-option", { hasText: "EGLL" }).first().click();
      await page.waitForFunction(() =>
        (planStore.get().waypoints || []).filter((w) => w.ident === "EGLL").length === 1,
      null, { timeout: 15000 });
      await typeSearch(page, "EGLL");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      await page.locator("#search-results .gs-option", { hasText: "EGLL" }).first().click();
      const status = await page.locator("#search-status").innerText();
      assert(status.includes("Ponto já está na rota."), `status duplicata: ${status}`);
      const count = await page.evaluate(() =>
        (planStore.get().waypoints || []).filter((w) => w.ident === "EGLL").length);
      assert.strictEqual(count, 1, "ponto duplicado na rota");
    });

    await step(channel, "Estados de erro, vazio e recuperação", async () => {
      await typeSearch(page, "NAV1");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      const labels = await page.locator("#search-results .gs-group__label").allTextContents();
      assert.deepStrictEqual(labels, ["Aeroportos", "Navdata"], `somente fontes que responderam: ${labels}`);
      const partial = await page.locator("#search-status").innerText();
      assert(partial.includes("Algumas fontes não responderam.") === false,
        `navdata mockado com sucesso não deveria ser parcial: ${partial}`);
      await page.keyboard.press("Escape");

      expectedSearch500 = 2;
      await setSearchMode(page, "fail");
      await typeSearch(page, "ZZ");
      await page.waitForFunction(() => {
        const el = document.getElementById("search-status");
        return el && el.textContent.includes("Não foi possível buscar.");
      }, null, { timeout: 10000 });
      assert(await page.locator("#search-retry").isVisible(), "botão Tentar novamente ausente");
      await setSearchMode(page, "ok");
      await page.click("#search-retry");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      assert(!(await page.locator("#search-retry").isVisible()), "retry não foi ocultado");

      expectedSearch500 = 1;
      await setSearchMode(page, "partial-nav");
      await typeSearch(page, "PARCIAL");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      const partialStatus = await page.locator("#search-status").innerText();
      assert(partialStatus.includes("Algumas fontes não responderam."), `status parcial: ${partialStatus}`);
      assert(await page.locator("#search-retry").isVisible(), "retry parcial ausente");
      await setSearchMode(page, "ok");
      await page.click("#search-retry");
      await page.waitForFunction(() => {
        const el = document.getElementById("search-status");
        return el && !el.textContent.includes("Algumas fontes");
      }, null, { timeout: 10000 });

      await setSearchMode(page, "empty");
      await typeSearch(page, "SEMRESULTADOXYZ");
      await page.waitForFunction(() => {
        const el = document.getElementById("search-status");
        return el && el.textContent.includes("Nenhum resultado para");
      }, null, { timeout: 10000 });
      assert(await page.locator("#search-results").isHidden(), "lista vazia ficou visível");
      await page.keyboard.press("Escape");
    });

    await step(channel, "Teclado, ARIA e foco", async () => {
      await setSearchMode(page, "ok");
      await typeSearch(page, "NAV1");
      await page.waitForSelector("#search-results:not(.hidden) .gs-option", { timeout: 10000 });
      await page.locator("#wp-search").focus();
      await page.keyboard.press("ArrowDown");
      await page.keyboard.press("ArrowDown");
      const aria = await page.locator("#wp-search").getAttribute("aria-activedescendant");
      const selected = await page.locator('#search-results .gs-option[aria-selected="true"]').count();
      assert.strictEqual(selected, 1, "mais de uma opção selecionada");
      assert(aria && /^search-opt-\d+$/.test(aria), `activedescendant inválido: ${aria}`);
      await page.keyboard.press("Escape");
      await page.waitForFunction(() =>
        document.getElementById("search-results").classList.contains("hidden"), null, { timeout: 5000 });
      assert.strictEqual(await page.evaluate(() => document.activeElement.id), "wp-search",
        "Escape não devolveu o foco ao campo");
    });

    await step(channel, "Menu do mapa salva ponto com coordenadas reais", async () => {
      const pt = await emptyMapPoint(page);
      await page.mouse.click(pt.x, pt.y, { button: "right" });
      await page.waitForSelector("#plan-context-menu:not(.hidden)", { timeout: 5000 });
      await page.locator("#plan-context-menu button", { hasText: "Salvar como ponto" }).click();
      await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
      const lat = await page.inputValue("#up-lat");
      const lon = await page.inputValue("#up-lon");
      assert(Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)) && lat && lon,
        `coordenadas do diálogo: ${lat}, ${lon}`);
      await page.fill("#up-ident", "MAPA1");
      await page.fill("#up-name", "Ponto do mapa");
      await page.click("#up-save");
      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
        return (data.points || []).some((p) => p.ident === "MAPA1");
      }, null, { timeout: 5000 });
      const total = await page.evaluate(() =>
        JSON.parse(localStorage.getItem("simnav.userPoints.v1")).points.length);
      assert.strictEqual(total, 3, `catálogo com ${total} pontos`);
      const panelOpen = await page.evaluate(() =>
        !document.getElementById("user-points-body").classList.contains("hidden"));
      if (!panelOpen) await page.click("#user-points-toggle");
      await page.waitForFunction(() =>
        document.getElementById("user-points-list").textContent.includes("MAPA1"), null, { timeout: 5000 });
      const remove = page.locator('#user-points-list button[data-remove]').last();
      await remove.click();
      assert.strictEqual(await remove.innerText(), "Confirmar", "remoção não pediu confirmação");
      await remove.click();
      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
        return !(data.points || []).some((p) => p.ident === "MAPA1");
      }, null, { timeout: 5000 });
    });

    await step(channel, "Coordenadas com vírgula entram na rota e persistem", async () => {
      await page.click("#user-points-new");
      await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
      await page.fill("#up-ident", "VISTA1");
      await page.fill("#up-name", "Ponto turístico");
      await page.fill("#up-lat", "43,06361");
      await page.fill("#up-lon", "131,90806");
      assert(await page.isChecked("#up-add-route"), "inserção na rota não veio marcada por padrão");
      await page.click("#up-save");
      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
        return (data.points || []).some((p) => p.ident === "VISTA1" &&
          p.lat === 43.06361 && p.lon === 131.90806);
      }, null, { timeout: 5000 });
      await page.waitForFunction(() =>
        (planStore.get().waypoints || []).some((w) => w.ident === "VISTA1" &&
          Math.abs(w.lat - 43.06361) < 1e-6 && Math.abs(w.lon - 131.90806) < 1e-6),
      null, { timeout: 15000 });
      const drawn = await page.evaluate(() => {
        let found = 0;
        routeMap.eachLayer((layer) => {
          const ll = layer.getLatLng && layer.getLatLng();
          if (ll && Math.abs(ll.lat - 43.06361) < 1e-5 &&
            Math.abs(ll.lng - 131.90806) < 1e-5) found++;
        });
        return found;
      });
      assert(drawn > 0, "o marcador do ponto não foi desenhado no mapa do Plano");
      const status = await page.locator("#search-status").innerText();
      assert(status.includes("Ponto salvo e inserido na rota."), `status: ${status}`);

      await page.waitForFunction(() => {
        const data = JSON.parse(localStorage.getItem("simnav.planos.v1") || "{}");
        const plan = data.planos.find((p) => p.id === data.ativo);
        return !!(plan && (plan.plan.waypoints || []).some((w) => w.ident === "VISTA1"));
      }, null, { timeout: 10000 });

      await page.reload({ waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof navigate === "function" &&
        !!document.querySelector(".rail-btn"), null, { timeout: 15000 });
      await openEditor(page);
      await page.waitForFunction(() =>
        (planStore.get().waypoints || []).some((w) => w.ident === "VISTA1"),
      null, { timeout: 10000 });
      const panelOpen = await page.evaluate(() =>
        !document.getElementById("user-points-body").classList.contains("hidden"));
      if (!panelOpen) await page.click("#user-points-toggle");
      await page.waitForFunction(() =>
        document.getElementById("user-points-list").textContent.includes("VISTA1"),
      null, { timeout: 5000 });
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
  }
}

(async () => {
  assertSourceGuards();
  for (const channel of channels) await runChannel(channel);
  const out = path.join(__dirname, "user_points_search.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2));
  console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})().catch((e) => { console.error(e); process.exit(1); });
