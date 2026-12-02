// A Pesquisar mantém o card de aeroporto exatamente como estava, com vento,
// pista sugerida, METAR e TAF; a tela de Clima continua completa. A refatoração
// de meteoResultHtml() não pode mudar o DOM/IDs da tela original.
//
// Uso:
//   SIMNAV_CHANNELS=chrome node tests/pesquisar_clima_integracao.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const base = process.env.SIMNAV_URL || "http://127.0.0.1:8000/";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
  console.log("OK  " + message);
}

const airportPayload = {
  ident: "SBGR", found: true, source: "ourairports",
  name: "Guarulhos", city: "Guarulhos", iso_country: "BR", iso_region: "BR-SP",
  elevation_ft: 2396, lat: -23.4356, lon: -46.4731, type: "large_airport",
  frequencies: [{ type: "TWR", mhz: 118.1 }, { type: "ATIS", mhz: 126.0 }],
  runways: [
    { le_ident: "09R", he_ident: "27L", length_ft: 9843, width_ft: 148, surface: "ASP" },
    { le_ident: "09L", he_ident: "27R", length_ft: 11811, width_ft: 148, surface: "CON" },
  ],
  suggested_runway: [
    { ident: "09R", runway: "09R", heading_true: 95, theta_deg: 85, headwind_kt: 6, crosswind_kt: 9, arrow_deg: 85, status: "ok", in_use: true },
  ],
  weather: {
    metar: {
      raw: "SBGR 271200Z 18010KT 9999 FEW030 25/18 Q1015",
      obs_time: new Date().toISOString(), wind_dir: 180, wind_kt: 10,
      clouds: [{ cover: "FEW", base_ft: 3000 }], flight_category: "VFR",
      qnh_hpa: 1015, qnh_inhg: 29.97, temp_c: 25, dewpoint_c: 18,
    },
    taf: { raw: "TAF SBGR 271100Z 2712/2812 18010KT 9999 FEW030" },
  },
};
const weatherPayload = {
  icao: "SBGR",
  metar: airportPayload.weather.metar,
  taf: airportPayload.weather.taf,
  airport: {
    ident: "SBGR", name: "Guarulhos", city: "Guarulhos", lat: -23.4356, lon: -46.4731,
    runways: airportPayload.runways,
  },
  suggested_runway: airportPayload.suggested_runway,
};

async function stubWeather(page) {
  await page.route("**/api/airports/SBGR*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(airportPayload) }));
  await page.route("**/api/weather/SBGR*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(weatherPayload) }));
  await page.route("**/api/taf/SBGR*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
      icao: "SBGR", available: true, taf: airportPayload.weather.taf, error: null,
    }) }));
  await page.route("**/api/charts?icao=SBGR*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ charts: [], links: [] }) }));
}

async function runChannel(channel) {
  const browser = await chromium.launch({ headless: true, channel });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    if (/favicon|Transition was skipped/i.test(msg.text())) return;
    errors.push(msg.text());
  });
  try {
    await stubWeather(page);
    const url = base.replace(/#.*$/, "") + "?v=pq-clima#/charts";
    await page.goto(url, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof loadCharts === "function", null, { timeout: 20000 });

    // Pesquisar: nada do tempo foi removido; tudo volta exatamente como estava.
    await page.evaluate(() => loadCharts("SBGR"));
    await page.waitForFunction(() => {
      const card = document.getElementById("airport-card");
      return card && !card.classList.contains("hidden") && /Guarulhos/.test(card.innerText);
    }, null, { timeout: 10000 });
    const cardText = await page.locator("#airport-card").innerText();
    ok(/Elevação/.test(cardText) && /Coordenadas/.test(cardText) && /Pistas/.test(cardText),
      `[${channel}] Pesquisar mantém elevação, coordenadas e pistas`);
    ok(/Comunicações/.test(cardText) && /TWR/.test(cardText),
      `[${channel}] Pesquisar mantém as frequências do aeroporto`);
    for (const label of ["Vento", "Pista sugerida", "Categoria VMC", "QNH", "METAR", "TAF"]) {
      ok(cardText.includes(label), `[${channel}] Pesquisar mantém "${label}"`);
    }
    ok(/180° \/ 10 kt/.test(cardText) && /09R/.test(cardText),
      `[${channel}] Pesquisar mantém a direção do vento e a pista sugerida`);
    ok(cardText.includes("SBGR 271200Z") && /TAF SBGR/.test(cardText),
      `[${channel}] Pesquisar mantém o texto cru de METAR/TAF`);

    // Clima: a tela original continua com o mesmo DOM e agora usa o mesmo
    // renderizador extraído para os cartões do painel.
    await page.goto(base.replace(/#.*$/, "") + "?v=pq-clima#/clima", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof meteoLoad === "function", null, { timeout: 20000 });
    await page.evaluate(() => {
      // A tela de Clima oferece "Usar esta pista" quando há plano de voo.
      window.state = window.state || { plan: { origin: "SBGR", runway_in_use: "" } };
      window.state.plan = window.state.plan || { origin: "SBGR", runway_in_use: "" };
      window.state.plan.origin = window.state.plan.origin || "SBGR";
      meteoLoad("SBGR", { force: true });
    });
    await page.waitForFunction(() => {
      const el = document.getElementById("meteo-result");
      return el && !el.classList.contains("hidden") && /SBGR 271200Z/.test(el.innerText);
    }, null, { timeout: 10000 });

    const clima = await page.locator("#meteo-result").innerHTML();
    ok(/SBGR 271200Z 18010KT/.test(clima), `[${channel}] Clima mantém o METAR cru`);
    ok(clima.includes('id="meteo-block-title"') && clima.includes('id="meteo-block-rwys"') &&
      clima.includes('id="meteo-refresh"'),
      `[${channel}] Clima mantém os IDs históricos do resultado`);
    ok(clima.includes('data-kind="category"') && clima.includes("meteo-catbg-VFR"),
      `[${channel}] Clima mantém as abas coloridas por categoria`);
    ok(clima.includes("meteo-wxicon") && clima.includes("meteo-anim"),
      `[${channel}] Clima mantém o ícone animado`);
    ok(clima.includes('data-rwy="09R"') && /Em uso/.test(clima),
      `[${channel}] Clima mantém a informação de pista`);
    ok(clima.includes("data-use-rwy"), `[${channel}] Clima mantém "Usar esta pista" na tela original`);
    ok(/TAF SBGR 271100Z/.test(clima), `[${channel}] Clima mantém o TAF`);
    ok(await page.locator("#meteo-result").count() === 1 &&
      await page.locator("#meteo-block-indicators").count() === 1,
      `[${channel}] Não há IDs duplicados na tela de Clima`);

    ok(errors.length === 0, `[${channel}] sem erros de console (${errors.length})`);
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const channel of channels) await runChannel(channel);
  console.log(`OK: ${checks} verificações. Resultado salvo em ${__dirname}/pesquisar_clima_integracao.results.json`);
  require("fs").writeFileSync(
    require("path").join(__dirname, "pesquisar_clima_integracao.results.json"),
    JSON.stringify({ checks, channels }, null, 2) + "\n"
  );
})().catch((e) => { console.error("FALHA", e); process.exit(1); });
