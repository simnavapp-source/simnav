// Cobertura das cartas contínuas: com a carta de corredores visuais ativa, um
// clique na Argentina não pode abrir o card de corredor do Brasil; dentro das
// folhas brasileiras o card continua funcionando.
//
// Uso: SIMNAV_CHANNELS=msedge node tests/chart_coverage_gate.test.js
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

const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=chart-coverage-test")
  .replace(/#.*$/, "");
const URL = BASE + (BASE.includes("?") ? "&" : "?") + "no-intro=1#/plano-voo";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

const app = fs.readFileSync(
  path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8"
);

// Catálogo: o Brasil precisa continuar disponível e os vizinhos não podem ser
// anunciados como camada pronta quando só publicam PDF.
const catalog = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "catalog", "map_layers.json"), "utf8"
));
// Os países vivem agrupados por continente; achatamos para validar o gate.
const countries = catalog.continents.flatMap((continent) =>
  continent.countries.map((country) => ({ ...country, continent: continent.code }))
);
const byCode = Object.fromEntries(countries.map((c) => [c.code, c]));
assert(byCode.BR, "catálogo sem o Brasil");
assert(byCode.BR.status === "available",
  "as camadas do Brasil precisam continuar disponíveis");
assert(byCode.AR.status === "document_only",
  "Argentina deve constar como document_only");
assert(byCode.CL.status === "licensed",
  "Chile deve constar como licensed");
assert(["PE", "BO"].every((code) => byCode[code].status === "restricted"),
  "Peru e Bolívia devem constar como restricted");
const validStatuses = new Set(Object.keys(catalog.statuses));
assert(countries.every((c) => validStatuses.has(c.status)),
  "status inválido no catálogo de camadas");
assert(app.includes('class="basemap-coverage"'),
  "o seletor precisa mostrar o selo de cobertura");

async function runChannel(channel) {
  const launchOptions = { headless: true };
  if (channel !== "chromium") launchOptions.channel = channel;
  const browser = await chromium.launch(launchOptions);
  const page = await browser.newPage();
  page.on("pageerror", (err) => console.error("pageerror:", String(err)));
  try {
    await page.goto(URL, { waitUntil: "load" });
    await page.waitForFunction(
      () => typeof basemapCoversLatLng === "function" &&
        typeof showMapInfoPopup === "function" &&
        typeof BASEMAPS === "object" &&
        typeof routeMap !== "undefined" && !!routeMap,
      null, { timeout: 20000 },
    );

    const data = await page.evaluate(() => {
      const buenosAires = [-34.6, -58.4];
      const saoPaulo = [-23.55, -46.63];
      const covered = (lat, lon) =>
        basemapCoversLatLng(BASEMAPS.chart_corredores, lat, lon);
      const popupText = () => {
        const popup = routeMap._popup;
        const el = popup && popup.getElement ? popup.getElement() : null;
        return el ? el.textContent : "";
      };
      const hasCorridorCard = () => {
        const popup = routeMap._popup;
        const el = popup && popup.getElement ? popup.getElement() : null;
        return !!(el && el.querySelector(".corridor-card"));
      };

      state.basemap = "chart_corredores";
      routeMap.closePopup();
      showMapInfoPopup(routeMap, L.latLng(buenosAires[0], buenosAires[1]));
      const outsideCorridor = hasCorridorCard();
      const outsideText = popupText();

      routeMap.closePopup();
      showMapInfoPopup(routeMap, L.latLng(saoPaulo[0], saoPaulo[1]));
      const insideCorridor = hasCorridorCard();
      const insideText = popupText();

      routeMap.closePopup();
      state.basemap = "osm";
      showMapInfoPopup(routeMap, L.latLng(buenosAires[0], buenosAires[1]));
      const plainCorridor = hasCorridorCard();

      return {
        buenosAiresCovered: covered(buenosAires[0], buenosAires[1]),
        saoPauloCovered: covered(saoPaulo[0], saoPaulo[1]),
        outsideCorridor,
        outsideText,
        insideCorridor,
        insideText,
        plainCorridor,
        label: basemapCoverageLabel(BASEMAPS.chart_corredores),
      };
    });

    assert.strictEqual(data.buenosAiresCovered, false,
      "Buenos Aires não pode estar na cobertura dos corredores brasileiros");
    assert.strictEqual(data.saoPauloCovered, true,
      "São Paulo precisa estar na cobertura dos corredores brasileiros");
    assert.strictEqual(data.outsideCorridor, false,
      "clique na Argentina abriu o card de corredor do Brasil");
    assert(data.outsideText.includes("Coordenadas"),
      `clique na Argentina deveria abrir o popup de coordenadas: ${data.outsideText}`);
    assert.strictEqual(data.insideCorridor, true,
      "clique em São Paulo precisa manter o card de corredor");
    assert(data.insideText.includes("Corredor visual"),
      `card de corredor ausente em São Paulo: ${data.insideText}`);
    assert.strictEqual(data.plainCorridor, false,
      "sem a carta de corredores o clique não pode abrir o card");
    assert.strictEqual(data.label, "Brasil",
      `selo de cobertura inesperado: ${data.label}`);

    console.log(`OK  [${channel}] cobertura de cartas: Argentina fora, Brasil dentro`);
  } finally {
    await browser.close();
  }
}

(async () => {
  for (const channel of channels) await runChannel(channel);
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
