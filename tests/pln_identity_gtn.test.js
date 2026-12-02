// Etapa 84: identidade longa do ponto do usuário no PLN e exportação GTN 750.
// O nome completo vai em ATCWaypoint/ICAOIdent; o GTN exige o arquivo FPL.pln.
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

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=pln-gtn#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

function assertSourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  assert(app.includes("function plnWaypointLabel(p)"), "o nome do waypoint não chega ao PLN");
  assert(app.includes("<ICAORegion>") && app.includes("<ICAOIdent>"),
    "o PLN não tem os campos ICAO do Little Navmap");
  assert(app.includes('{ fmt: "gtn", label: "PLN (GTN 750)"'), "formato GTN 750 ausente");
  assert(app.includes('add(EXPORT_FORMATS[4], buildPlnText(plan), "FPL.pln")'),
    "o GTN 750 precisa gravar FPL.pln");
  const html = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "index.html"), "utf8");
  assert(html.includes('id="up-region"'), "o diálogo precisa do campo de região/país");
}

async function openEditor(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" &&
    typeof planStore !== "undefined", null, { timeout: 15000 });
  await page.evaluate(() => navigate("#/plano-voo"));
  await page.waitForFunction(() => location.hash === "#/plano-voo", null, { timeout: 10000 });
  const open = await page.evaluate(() =>
    !document.getElementById("plan-editor").classList.contains("hidden"));
  if (!open) await page.click("#plan-editor-toggle");
  await page.waitForFunction(() =>
    !document.getElementById("plan-editor").classList.contains("hidden"), null, { timeout: 5000 });
  await page.click("#user-points-toggle");
  await page.waitForSelector("#user-points-list", { timeout: 5000 });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error" && !/favicon/i.test(m.text())) errors.push(m.text()); });

  await openEditor(page);

  await page.click("#user-points-new");
  await page.waitForSelector("#up-dialog:not(.hidden)", { timeout: 5000 });
  await page.fill("#up-ident", "Seongsan Ilchulbong");
  await page.fill("#up-region", "Coreia do Sul");
  await page.fill("#up-lat", "33,4583");
  await page.fill("#up-lon", "126,9425");
  await page.uncheck("#up-add-route");
  await page.click("#up-save");
  await page.waitForFunction(() => {
    const data = JSON.parse(localStorage.getItem("simnav.userPoints.v1") || "{}");
    return (data.points || []).some((p) => p.name === "Seongsan Ilchulbong" &&
      p.region === "Coreia do Sul" && Math.abs(p.lat - 33.4583) < 1e-6);
  }, null, { timeout: 5000 });
  const catalog = await page.evaluate(() =>
    JSON.parse(localStorage.getItem("simnav.userPoints.v1")).points[0]);
  assert(/^[A-Z0-9]{2,8}$/.test(catalog.ident), `token curto inválido: ${catalog.ident}`);
  const row = await page.locator("#user-points-list").innerText();
  assert(row.includes("Seongsan Ilchulbong"), `catálogo sem o nome completo: ${row}`);
  console.log(`OK  [${channel}] diálogo aceita identificação longa e região (${catalog.ident})`);

  await page.evaluate(() => {
    const saved = JSON.parse(localStorage.getItem("simnav.userPoints.v1")).points[0];
    const plan = {
      id: "pln_gtn_" + Date.now(), origem: "manual", criado: new Date().toISOString(),
      dep: "RKPC", arr: "UHWW", route: "RKPC DCT UHWW", rules: "IFR",
      cruise_alt: 11000, cruise_fl: 110,
      origin_lat: 33.5022, origin_lon: 126.4927,
      destination_lat: 43.3983, destination_lon: 132.1488,
      endpointsFromAirports: true,
      waypoints: [
        { ident: "RKPC", lat: 33.5022, lon: 126.4927, via: "DCT" },
        {
          ident: saved.ident, name: saved.name, region: saved.region, type: "USER",
          lat: saved.lat, lon: saved.lon, via: "DCT",
        },
        { ident: "UHWW", lat: 43.3983, lon: 132.1488, via: "DCT" },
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

  const pln = await page.evaluate(() => buildPlnText(planStore.get()));
  for (const needle of [
    '<ATCWaypoint id="Seongsan Ilchulbong">',
    "<ATCWaypointType>User</ATCWaypointType>",
    "<ICAORegion>Coreia do Sul</ICAORegion>",
    "<ICAOIdent>Seongsan Ilchulbong</ICAOIdent>",
    "N33° 27'", "E126° 56'", "+011000.00",
  ]) {
    assert(pln.includes(needle), `PLN sem ${needle}:\n${pln}`);
  }
  assert(pln.includes('<ATCWaypoint id="RKPC">') && pln.includes("<ICAOIdent>RKPC</ICAOIdent>"),
    "a identidade dos aeroportos não pode virar nome completo");
  console.log(`OK  [${channel}] PLN com nome e região do ponto salvo`);

  await page.evaluate(() => {
    const makeDir = (name) => {
      const dir = { name, writes: [] };
      dir.getFileHandle = (fileName) => ({
        createWritable: async () => ({
          write: async (blob) => { dir.writes.push({ name: fileName, text: await blob.text() }); },
          close: async () => {},
        }),
      });
      return dir;
    };
    window.__gtnDir = makeDir("GTN 750");
    window.showDirectoryPicker = async () => window.__gtnDir;
    window.idbPutExportDir = async () => {};
    window.idbGetExportDir = async (fmt) => (fmt === "gtn" ? window.__gtnDir : null);
    window.__downloads = [];
    const realClick = HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click = function () {
      if (this.download) window.__downloads.push(this.download);
      else realClick.call(this);
    };
  });
  await page.evaluate(() => document.querySelector('[data-foot="export"]').click());
  await page.waitForSelector("#simnav-export-modal", { timeout: 5000 });
  await page.click('#simnav-export-modal [data-path="gtn"]');
  await page.check('#simnav-export-modal input[data-fmt="gtn"]');
  await page.uncheck('#simnav-export-modal input[data-fmt="json"]');
  await page.click('#simnav-export-modal [data-act="export"]');
  await page.waitForFunction(() => window.__gtnDir.writes.length === 1, null, { timeout: 10000 });
  const saved = await page.evaluate(() => ({
    file: window.__gtnDir.writes[0], downloads: window.__downloads,
  }));
  assert.strictEqual(saved.file.name, "FPL.pln", `nome de arquivo errado: ${saved.file.name}`);
  assert(saved.file.text.includes("<ICAOIdent>Seongsan Ilchulbong</ICAOIdent>"),
    "o FPL.pln perdeu o nome do ponto");
  assert.deepStrictEqual(saved.downloads, [], "o GTN não deve cair no download padrão");
  assert.deepStrictEqual(errors, [], `erros de console: ${errors.join(" | ")}`);
  console.log(`OK  [${channel}] exportação GTN 750 grava FPL.pln`);
  await browser.close();
}

(async () => {
  assertSourceGuards();
  for (const channel of channels) await runChannel(channel);
  console.log(`OK: identidade PLN e GTN 750 (${channels.join(",")})`);
})().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
