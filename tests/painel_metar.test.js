// Painel de Voo: METAR codificado e decodificado para origem, destino e
// alternativa, sempre lido do plano de voo ativo (sem pesquisa de aeroporto).
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=metar-test#/painel-voo" node tests/painel_metar.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=metar-test#/painel-voo";
let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
  console.log("OK  " + message);
}

async function seedPlan(page) {
  await page.evaluate(() => {
    const plan = {
      id: "painel_metar_plano",
      origem: "simbrief",
      criado: new Date().toISOString(),
      dep: "SBGR", arr: "SBSP", alt: "SBKP",
      route: "SBGR DCT SBSP",
      cruise_alt: 35000, cruise_fl: 350, rules: "IFR",
      alternates: [{ icao: "SBKP", name: "Viracopos" }],
      ofp: {
        summary: { route_distance: "18 nm", time_enroute: "00:10" },
        fuel: { plan_ramp: 5000, plan_takeoff: 4800, enroute_burn: 600 },
        origin: { icao_code: "SBGR", name: "Guarulhos", metar: "SBGR 201200Z 18010KT 9999 FEW030 25/18 Q1015" },
        destination: { icao_code: "SBSP", name: "Congonhas", metar: "SBSP 201200Z 17008KT 3000 BKN015 26/17 Q1016" },
        alternate: { icao_code: "SBKP", name: "Viracopos", metar: "SBKP 201200Z 09005KT CAVOK 24/19 Q1013" },
        navlog: [],
      },
    };
    if (typeof normalizeFlightPlanShape === "function") normalizeFlightPlanShape(plan);
    planStore.set(plan, { persist: false });
    // Pistas publicadas já carregadas no cache local do app: o cartão não busca
    // nada na rede, mas mostra a mesma informação de pista da tela de Clima.
    if (typeof flightCharts !== "undefined") {
      flightCharts.airports = flightCharts.airports || {};
      flightCharts.airports.SBGR = {
        ident: "SBGR", name: "Guarulhos", lat: -23.4356, lon: -46.4731,
        runways: [{ le_ident: "09R", he_ident: "27L", le_heading_degT: 95, he_heading_degT: 275 }],
        suggested_runway: [{ ident: "09R", heading_true: 95, theta_deg: 85, headwind_kt: 6.4, crosswind_kt: 9.8, arrow_deg: 85, status: "ok", in_use: true }],
      };
      flightCharts.airports.SBSP = {
        ident: "SBSP", name: "Congonhas", lat: -23.6267, lon: -46.6553,
        runways: [{ le_ident: "17", he_ident: "35", le_heading_degT: 175, he_heading_degT: 355 }],
        suggested_runway: [{ ident: "17", heading_true: 175, theta_deg: 175, headwind_kt: -7.7, crosswind_kt: 0.7, arrow_deg: 175, status: "ok" }],
      };
      flightCharts.airports.SBKP = {
        ident: "SBKP", name: "Viracopos", lat: -23.0074, lon: -47.1345,
        runways: [{ le_ident: "15", he_ident: "33", le_heading_degT: 150, he_heading_degT: 330 }],
        suggested_runway: [{ ident: "15", heading_true: 150, theta_deg: 60, headwind_kt: 2.5, crosswind_kt: 4.3, arrow_deg: 60, status: "ok", in_use: true }],
      };
    }
    if (typeof refreshMonitorChartWidgets === "function") refreshMonitorChartWidgets();
  });
}

async function addWidget(page, slotId, title, widgetId) {
  await page.locator(`.monitor-slot[data-slot-id="${slotId}"] .mw-empty-card`).click();
  await page.locator(".mw-slot-catalog__item").filter({
    has: page.locator("b", { hasText: new RegExp("^" + title + "$") }),
  }).click();
  await page.waitForSelector(`.monitor-slot[data-slot-id="${slotId}"] .page[data-widget="${widgetId}"]`, { timeout: 5000 });
}

async function run() {
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  const weatherRequests = [];
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });
  page.on("request", (req) => { if (req.url().includes("/api/weather/")) weatherRequests.push(req.url()); });
  try {
    await page.goto(url, { waitUntil: "domcontentloaded" });
    await page.waitForSelector("#monitor .monitor-slot", { timeout: 20000 });
    await seedPlan(page);

    await addWidget(page, 1, "METAR", "metar-origem");
    await addWidget(page, 2, "METAR destino", "metar-destino");
    await addWidget(page, 3, "METAR alternativa", "metar-alternativa");

    const text = (id) => page.locator(`.page[data-widget="${id}"]`).innerText();
    const html = (id) => page.locator(`.page[data-widget="${id}"]`).innerHTML();
    const origem = await text("metar-origem");
    const destino = await text("metar-destino");
    const alternativa = await text("metar-alternativa");

    ok(/SBGR 201200Z 18010KT/.test(origem), "origem traz o METAR codificado do plano");
    ok(/SBSP 201200Z 17008KT/.test(destino), "destino traz o METAR codificado do plano");
    ok(/SBKP 201200Z 09005KT CAVOK/.test(alternativa), "alternativa traz o METAR codificado do plano");

    ok(/METAR SBGR/.test(origem) && /METAR SBSP/.test(destino) && /METAR SBKP/.test(alternativa),
      "cada cartão traz o título da tela de Clima com a sigla do plano");
    ok(/Fonte: plano de voo \(OFP\)/.test(origem) && /Fonte: plano de voo \(OFP\)/.test(destino) &&
      /Fonte: plano de voo \(OFP\)/.test(alternativa), "os três cartões mantêm a fonte do dado do plano");

    const hOrigem = await html("metar-origem");
    const hDestino = await html("metar-destino");
    const hAlternativa = await html("metar-alternativa");
    ok(hOrigem.includes('data-kind="category"') && hOrigem.includes("meteo-catbg-VFR"),
      "origem replica as abas coloridas da Clima");
    ok(hOrigem.includes("meteo-wxicon") && hOrigem.includes("meteo-anim"),
      "origem replica o ícone animado da Clima");
    ok(hDestino.includes("meteo-catbg-IFR"), "destino calcula a categoria a partir do teto e da visibilidade");
    ok(hAlternativa.includes("meteo-catbg-VFR"), "alternativa CAVOK também usa a cor da Clima");
    ok(hOrigem.includes('data-rwy="09R"') && /Em uso/.test(hOrigem),
      "origem mostra a pista sugerida com a informação da Clima");
    ok(hDestino.includes('data-rwy="17"') && hAlternativa.includes('data-rwy="15"'),
      "destino e alternativa mostram as pistas do próprio aeroporto do plano");
    ok(!/data-use-rwy/.test(hOrigem + hDestino + hAlternativa),
      "o botão de pista em uso não é duplicado nos três cartões");
    ok(!/id="meteo-result"|id="meteo-block-|id="meteo-refresh"/.test(hOrigem + hDestino + hAlternativa),
      "os cartões não duplicam IDs globais da tela de Clima");
    ok(await page.locator("#meteo-result").count() === 1,
      "a tela de Clima continua com um único #meteo-result");

    ok(weatherRequests.length === 0, `nenhum METAR foi buscado fora do plano (${weatherRequests.length})`);
    ok(errors.length === 0, `sem erros de console (${errors.length})`);
  } finally {
    await browser.close();
  }
}

run().then(() => {
  console.log(`painel_metar.test.js: ${checks} checks OK`);
}).catch((err) => {
  console.error("FALHOU:", err && err.message ? err.message : err);
  process.exitCode = 1;
});
