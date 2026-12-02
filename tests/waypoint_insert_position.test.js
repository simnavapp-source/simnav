// Regressão etapa 83: inserir no trecho clicado (não no fim) e preservar o
// apelido/nome do ponto de usuário dentro do plano.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=wp-insert#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

function sourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  assert(app.includes("function waypointIndexForLeg(plan, legIndex)"),
    "falta a conversão de índice do trecho para índice de waypoint");
  assert(app.includes("restoreWaypointMeta("), "o reparse não restaura metadados do usuário");
  assert(app.includes("entry.name = saved.name"), "a inserção não preserva o nome do catálogo");
  assert(app.includes("target.kind === \"leg\" ? waypointIndexForLeg(planStore.value, target.index) : null"),
    "o diálogo de salvar ponto não recebe a posição do trecho");
}

async function seed(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.evaluate(() => navigate("#/plano-voo"));
  await page.waitForFunction(() => location.hash === "#/plano-voo", null, { timeout: 10000 });
  await page.evaluate(() => {
    const plan = {
      id: "wp_insert_" + Date.now(),
      origem: "manual",
      criado: new Date().toISOString(),
      dep: "SBGR", arr: "SBSP", rules: "IFR",
      route: "SBGR DCT VISTA1 DCT VISTA2 DCT SBSP",
      cruise_alt: 3500, cruise_fl: 35,
      origin_lat: -23.4356, origin_lon: -46.4731,
      destination_lat: -23.6267, destination_lon: -46.6553,
      endpointsFromAirports: true,
      waypoints: [
        { ident: "VISTA1", name: "Primeiro ponto", lat: -23.48, lon: -46.52, via: "DCT", type: "USER" },
        { ident: "VISTA2", name: "Segundo ponto", lat: -23.55, lon: -46.59, via: "DCT", type: "USER" },
      ],
    };
    normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
    showRouteState("c");
  });
  await page.waitForFunction(() => {
    const foot = document.getElementById("plan-footer");
    return !!(foot && foot.children.length > 0);
  }, null, { timeout: 10000 });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await seed(page);

  // 1. O clique direito no trecho VISTA1→VISTA2 (índice 2 do desenho) deve
  //    gerar índice 1 no array de waypoints, não o fim.
  const inserted = await page.evaluate(async () => {
    const captured = [];
    const real = window.chooseAndInsertPoint;
    window.chooseAndInsertPoint = async (ll, index) => {
      captured.push(index);
      const wps = (planStore.value.waypoints || []).slice();
      wps.splice(index == null ? wps.length : index, 0, {
        ident: "MEIO", name: "Meio do trecho", lat: ll[0], lon: ll[1], via: "DCT", type: "USER",
      });
      planStore.value.waypoints = wps;
      return true;
    };
    showPlanContextMenu(
      { originalEvent: { clientX: 200, clientY: 200 }, latlng: { lat: -23.51, lng: -46.55 } },
      { kind: "leg", index: 2, latlng: [-23.51, -46.55] },
    );
    await handleEditorContextAction("insert-leg");
    window.chooseAndInsertPoint = real;
    return {
      index: captured[0],
      idents: (planStore.value.waypoints || []).map((w) => w.ident),
    };
  });
  assert.strictEqual(inserted.index, 1, `índice do trecho errado: ${inserted.index}`);
  assert.deepStrictEqual(inserted.idents, ["VISTA1", "MEIO", "VISTA2"],
    `o ponto entrou fora da posição: ${inserted.idents.join(",")}`);

  // 2. O diálogo “salvar ponto” herdou a mesma posição do clique na magenta.
  const dialogIndex = await page.evaluate(async () => {
    let index = "não chamado";
    const real = window.openUserPointDialog;
    window.openUserPointDialog = (point, ll, hint, at) => { index = at; };
    showPlanContextMenu(
      { originalEvent: { clientX: 200, clientY: 200 }, latlng: { lat: -23.52, lng: -46.56 } },
      { kind: "leg", index: 2, latlng: [-23.52, -46.56] },
    );
    await handleEditorContextAction("save-point");
    window.openUserPointDialog = real;
    return index;
  });
  assert.strictEqual(dialogIndex, 1, `o diálogo não recebeu a posição do trecho: ${dialogIndex}`);

  // 3. Salvar pelo diálogo com “adicionar à rota” preserva ident/nome/type e
  //    insere no mesmo ponto, sem precisar arrastar depois.
  await page.evaluate(() => {
    showPlanContextMenu(
      { originalEvent: { clientX: 200, clientY: 200 }, latlng: { lat: -23.51, lng: -46.55 } },
      { kind: "leg", index: 2, latlng: [-23.51, -46.55] },
    );
    document.querySelector('#plan-context-menu button[data-editor-action="save-point"]').click();
  });
  await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
  await page.fill("#up-ident", "MEUPO");
  await page.fill("#up-name", "Ponte Aérea");
  await page.check("#up-add-route");
  await page.click("#up-dialog button[type=submit]");
  await page.waitForFunction(() =>
    (planStore.value.waypoints || []).some((w) => w.ident === "MEUPO"),
  null, { timeout: 10000 });
  const saved = await page.evaluate(() => {
    persistPlan(planStore.value);
    const wps = planStore.value.waypoints || [];
    const w = wps.find((x) => x.ident === "MEUPO");
    return {
      idents: wps.map((x) => x.ident),
      waypoint: { ident: w.ident, name: w.name, type: w.type },
      stored: (JSON.parse(localStorage.getItem("simnav.planos.v1")).planos || [])
        .find((p) => p.id === planStore.value.id)
        ?.plan?.waypoints?.find((x) => x.ident === "MEUPO") || null,
    };
  });
  assert.deepStrictEqual(saved.idents, ["VISTA1", "MEUPO", "MEIO", "VISTA2"],
    `o ponto salvo entrou fora da posição: ${saved.idents.join(",")}`);
  assert.deepStrictEqual(saved.waypoint, { ident: "MEUPO", name: "Ponte Aérea", type: "USER" },
    `metadados perdidos: ${JSON.stringify(saved.waypoint)}`);
  assert.ok(saved.stored && saved.stored.name === "Ponte Aérea" && saved.stored.type === "USER",
    "o plano salvo perdeu o apelido do ponto de usuário");

  // 4. Reparse da rota em VFR não troca o apelido interno por “Lat/Lon”.
  await page.evaluate(async () => {
    const plan = planStore.value;
    plan.rules = "VFR";
    plan.route = planToRouteText(plan);
    planStore.set(plan, { persist: false });
    await parseEditorText(plan.route);
  });
  const reparsed = await page.evaluate(() => {
    const p = planStore.value;
    const u = (p.waypoints || []).find((w) => w.ident === "MEUPO");
    return {
      route: p.route,
      idents: (p.waypoints || []).map((w) => w.ident),
      waypoint: u ? { ident: u.ident, name: u.name, type: u.type } : null,
    };
  });
  assert.ok(reparsed.route.includes("MEUPO") === false,
    `a rota VFR não pode expor o apelido: ${reparsed.route}`);
  assert.deepStrictEqual(reparsed.waypoint, { ident: "MEUPO", name: "Ponte Aérea", type: "USER" },
    `o apelido não sobreviveu ao texto VFR: ${JSON.stringify(reparsed.waypoint)}`);

  assert.deepStrictEqual(errors.filter((m) => !/favicon/i.test(m)), [],
    `erros de console: ${errors.join(" | ")}`);
  await browser.close();
  console.log(`OK  [${channel}] inserção no trecho e metadados preservados`);
}

(async () => {
  sourceGuards();
  for (const channel of channels) await runChannel(channel);
})().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
