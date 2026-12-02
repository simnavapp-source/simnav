// Regressão headless da tela #/plano-voo (cenários A, B e C).
// Requer Playwright instalado no ambiente:
//   npm i -D playwright && npx playwright install chromium
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=plan-regression#/plano-voo" node tests/plan_view_regression.test.js
// O resultado também é gravado em tests/plan_view_regression.results.json.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  console.error("Instale com: npm i -D playwright && npx playwright install chromium");
  process.exit(2);
}

const url = process.env.SIMNAV_URL ||
  "http://127.0.0.1:8000/?v=plan-regression#/plano-voo";

const PROFILE_A = {
  id: "pf_test_cl60", nome: "CL60 Teste", icao: " CL60 ", padrao: false, incompleto: false,
  unidade: "lb", tetoServicoFt: 41000,
  combustivel: { reserva: 1000, taxi: 200, extra: 0, contingenciaPct: 5 },
  subida: { ktas: 300, fpm: 2500, consumoHora: 3000 },
  cruzeiro: { ktas: 450, consumoHora: 2400 },
  descida: { ktas: 280, fpm: 1800, consumoHora: 900 },
  observacoes: "Perfil sintético usado apenas no teste de regressão.",
  iconeId: null,
};

const MEASURE = `(() => {
  const h = (sel) => {
    const el = document.querySelector(sel);
    return el ? Math.round(el.getBoundingClientRect().height) : 0;
  };
  const text = (sel) => {
    const el = document.querySelector(sel);
    return el ? el.textContent.replace(/\\s+/g, " ").trim() : null;
  };
  const bar = document.getElementById("flight-charts-bar");
  const plan = planStore.get();
  return {
    grid: document.querySelector(".plan-screen")
      ? getComputedStyle(document.querySelector(".plan-screen")).gridTemplateColumns : null,
    mapHeight: h(".plan-map"),
    drawerHeight: h(".route-drawer"),
    tiles: document.querySelectorAll(".leaflet-tile-loaded").length,
    planLayers: planLayer ? planLayer.getLayers().length : 0,
    routeRows: document.querySelectorAll("#route-table-body tr").length,
    tabs: [...document.querySelectorAll("[data-drawer-tab]")].map((b) => b.textContent.trim()),
    chartsBarExists: !!bar,
    chartsBarVisible: bar ? !bar.classList.contains("hidden") : false,
    chip: text(".plan-profile-chip"),
    legend: text("#route-drawer-legend"),
    warning: text("#plan-feature-warning"),
    plan: plan ? { dep: plan.dep, arr: plan.arr, fixos: (plan.waypoints || []).length, perfilId: plan.perfilId } : null,
  };
})()`;

async function seedPlan(page) {
  await page.evaluate(async () => {
    await applyPlan({
      id: "plano_regressao_" + Date.now(),
      origem: "manual",
      criado: new Date().toISOString(),
      dep: "EDDG",
      arr: "EGLL",
      aircraft: "CL60",
      route: "EDDG DCT EGLL",
      cruise_alt: 35000,
      waypoints: [
        { ident: "EDDG", lat: 51.786, lon: 7.125, via: "DCT" },
        { ident: "AMSAN", lat: 52.15, lon: 6.05, via: "DCT" },
        { ident: "EGLL", lat: 51.47, lon: -0.454, via: "DCT" },
      ],
      origin_lat: 51.786, origin_lon: 7.125,
      destination_lat: 51.47, destination_lon: -0.454,
    });
    showRouteState("c");
  });
}

async function setupScenario(page, scenario) {
  await page.evaluate(({ scenario, profile }) => {
    const clone = (v) => JSON.parse(JSON.stringify(v));
    const plan = planStore.get();
    if (!plan) throw new Error("Plano de teste não restaurado.");

    if (scenario === "A") {
      cfgState.perfis = [clone(profile)];
      autoSelectPlanProfile(plan);
    } else if (scenario === "B") {
      cfgState.perfis = [];
      plan.perfilId = null;
      plan.perfilBase = false;
    } else if (scenario === "C") {
      const invalid = clone(profile);
      invalid.id = "pf_test_cl60_invalid";
      invalid.nome = "CL60 Inválido";
      Object.defineProperty(invalid.subida, "ktas", {
        enumerable: true,
        get() { throw new Error("campo inválido: subida.ktas"); },
      });
      cfgState.perfis = [invalid];
      plan.perfilId = invalid.id;
    }
    planStore.set(plan);
  }, { scenario, profile: PROFILE_A });
  await page.waitForTimeout(350);
}

function validateCommon(result, scenario, consoleDelta) {
  assert(result.mapHeight > 0, `${scenario}: .plan-map sem altura`);
  assert(result.drawerHeight > 0, `${scenario}: gaveta sem altura`);
  assert(result.tiles > 0, `${scenario}: nenhum tile carregado`);
  assert(result.planLayers > 0, `${scenario}: planLayer vazio`);
  assert(result.routeRows > 0, `${scenario}: tabela de rota sem linhas`);
  assert.deepStrictEqual(result.tabs, ["Plano", "Procedimentos", "Cartas"], `${scenario}: abas ausentes`);
  assert(result.chartsBarExists, `${scenario}: faixa Cartas do voo ausente do DOM`);
  // 3 colunas = painel + divisor arrastável + mapa (2 quando o divisor não existe).
  const cols = result.grid ? result.grid.split(/\s+/).filter(Boolean).length : 0;
  assert(cols === 2 || cols === 3, `${scenario}: tela não tem 2/3 colunas (${result.grid})`);
  if (scenario !== "C") {
    assert.strictEqual(consoleDelta.length, 0, `${scenario}: console com erros: ${JSON.stringify(consoleDelta)}`);
  } else {
    assert(consoleDelta.some((m) => m.includes("[SimNav][computeTocTod]")),
      "C: erro de computeTocTod não foi registrado");
    assert(result.warning && result.warning.includes("TOC/TOD"), "C: aviso discreto ausente");
  }
}

async function run() {
  const browser = await chromium.launch({ headless: true, channel: "chromium" });
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 } });
  const consoleMessages = [];
  page.on("console", (msg) => {
    if (msg.type() === "error" || msg.type() === "warning") consoleMessages.push(msg.text());
  });
  page.on("pageerror", (err) => consoleMessages.push(String(err && err.message ? err.message : err)));

  await page.goto(url, { waitUntil: "networkidle" });
  await page.waitForFunction(() => {
    const map = document.querySelector(".plan-map");
    const tiles = document.querySelectorAll(".leaflet-tile-loaded").length;
    return !!map && map.getBoundingClientRect().height > 0 && tiles > 0;
  }, null, { timeout: 15000 });

  await seedPlan(page);
  await page.waitForFunction(() => {
    const rows = document.querySelectorAll("#route-table-body tr").length;
    const plan = planStore.get();
    const layers = typeof planLayer !== "undefined" && planLayer ? planLayer.getLayers().length : 0;
    return rows > 0 && !!plan && (plan.waypoints || []).length >= 3 && layers > 0;
  }, null, { timeout: 10000 });

  const results = [];
  for (const scenario of ["A", "B", "C"]) {
    const before = consoleMessages.length;
    await setupScenario(page, scenario);
    const measured = await page.evaluate(MEASURE);
    const consoleDelta = consoleMessages.slice(before);
    validateCommon(measured, scenario, consoleDelta);

    if (scenario === "A") {
      assert(measured.chip && measured.chip.startsWith("Perfil: CL60 · CL60 Teste"), "A: chip de CL60 incorreto");
      assert(measured.legend && measured.legend.includes("Calculado"), "A: TOC/TOD não calculado");
    }
    if (scenario === "B") {
      assert(measured.chip && measured.chip.includes("Sem perfil para CL60"), "B: chip sem perfil incorreto");
    }
    if (scenario === "C") {
      assert(measured.legend, "C: legenda da gaveta ausente");
    }

    const row = { scenario, consoleErrors: consoleDelta, ...measured };
    results.push(row);
    console.log(JSON.stringify(row, null, 2));
  }

  const out = path.join(__dirname, "plan_view_regression.results.json");
  fs.writeFileSync(out, JSON.stringify({ url, generatedAt: new Date().toISOString(), results }, null, 2) + "\n");
  console.log(`OK: 3 cenários validados. Resultado salvo em ${out}`);
  await browser.close();
}

run().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(1);
});
