// Etapa 82: cada formato de exportação tem seu próprio botão de pasta.
// Vários formatos marcados devem gerar um arquivo em cada destino escolhido.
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

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=export-paths#/";
const startUrl = url.replace(/#.*$/, "#/");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);

function assertSourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  const modal = app.slice(app.indexOf("function openExportModal("), app.indexOf("\nfunction localEtdText("));
  assert(app.includes("const EXPORT_FORMATS = ["), "a tabela de formatos de exportação não existe");
  assert(app.includes("async function idbPutExportDir(") && app.includes("async function idbGetExportDir("),
    "as pastas escolhidas não são persistidas");
  assert(app.includes('EXPORT_SELECTION_KEY = "simnav.exportFormats.v1"') &&
    app.includes("exportFormatChecked(savedSelection, item.fmt)"),
    "as marcações dos formatos precisam ser persistidas");
  assert(modal.includes("data-path='${item.fmt}'"), "o modal não tem botão de pasta por formato");
  assert(modal.includes("data-path-clear='${item.fmt}'"), "o modal não permite voltar ao download padrão");
  assert(modal.includes("dir: dirs[item.fmt]"), "o arquivo não carrega a pasta escolhida");
  const save = app.slice(app.indexOf("async function saveExportFiles("), app.indexOf("\nfunction openExportModal("));
  assert(save.includes("if (f.dir)") && save.includes("dir.getFileHandle(f.name"),
    "saveExportFiles não escreve em cada pasta");
  assert(app.includes('{ fmt: "gtn", label: "PLN (GTN 750)"') &&
    app.includes('add(EXPORT_FORMATS[4], buildPlnText(plan), "FPL.pln")'),
    "o formato GTN 750 precisa gerar FPL.pln");
}

async function seedPlanAndOpenModal(page) {
  await page.goto(startUrl, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => typeof navigate === "function" && typeof planStore !== "undefined",
    null, { timeout: 15000 });
  await page.evaluate(() => navigate("#/plano-voo"));
  await page.waitForFunction(() => location.hash === "#/plano-voo", null, { timeout: 10000 });
  await page.evaluate(() => {
    const plan = {
      id: "export_paths_" + Date.now(),
      origem: "manual",
      criado: new Date().toISOString(),
      dep: "SBGR", arr: "SBSP", route: "SBGR DCT SBSP", rules: "VFR",
      cruise_alt: 3500, cruise_fl: 35,
      origin_lat: -23.4356, origin_lon: -46.4731,
      destination_lat: -23.6267, destination_lon: -46.6553,
      endpointsFromAirports: true,
      waypoints: [
        { ident: "SBGR", lat: -23.4356, lon: -46.4731, via: "DCT" },
        { ident: "SBSP", lat: -23.6267, lon: -46.6553, via: "DCT" },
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
  await page.evaluate(() => document.querySelector('[data-foot="export"]').click());
  await page.waitForSelector("#simnav-export-modal", { timeout: 5000 });
}

async function installFakePicker(page) {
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
    window.__exportDirs = {
      json: makeDir("Planos JSON"),
      fms: makeDir("FMS XPlane"),
      pln: makeDir("PLN MSFS"),
      gtn: makeDir("GTN 750"),
    };
    window.__picked = {};
    window.__downloads = [];
    window.showDirectoryPicker = async (opts) => {
      const fmt = String((opts && opts.id) || "").replace("simnav-export-", "");
      return window.__exportDirs[fmt] || { name: fmt, writes: [] };
    };
    window.idbPutExportDir = async (fmt, handle) => { window.__picked[fmt] = handle; };
    window.idbGetExportDir = async (fmt) => window.__picked[fmt] || null;
    window.idbDeleteExportDir = async (fmt) => { delete window.__picked[fmt]; };
    const realClick = HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click = function () {
      if (this.download) window.__downloads.push(this.download);
      else realClick.call(this);
    };
  });
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await seedPlanAndOpenModal(page);
  await installFakePicker(page);

  await page.click('#simnav-export-modal [data-path="json"]');
  await page.click('#simnav-export-modal [data-path="fms"]');
  await page.click('#simnav-export-modal [data-path="pln"]');
  await page.click('#simnav-export-modal [data-path="gtn"]');
  await page.check('#simnav-export-modal input[data-fmt="fms"]');
  await page.check('#simnav-export-modal input[data-fmt="pln"]');
  await page.check('#simnav-export-modal input[data-fmt="gtn"]');
  await page.uncheck('#simnav-export-modal input[data-fmt="fpl"]');

  const labels = await page.evaluate(() => ({
    json: document.querySelector('[data-path-label="json"]').textContent,
    fms: document.querySelector('[data-path-label="fms"]').textContent,
    pln: document.querySelector('[data-path-label="pln"]').textContent,
    fpl: document.querySelector('[data-path-label="fpl"]').textContent,
    gtn: document.querySelector('[data-path-label="gtn"]').textContent,
  }));
  assert.deepStrictEqual(labels, {
    json: "Planos JSON", fms: "FMS XPlane", pln: "PLN MSFS", fpl: "Download padrão",
    gtn: "GTN 750",
  }, ` rótulos de pasta errados: ${JSON.stringify(labels)}`);

  await page.evaluate(() => document.querySelector('#simnav-export-modal [data-act="export"]').click());
  await page.waitForFunction(() => Object.values(window.__exportDirs)
    .reduce((n, d) => n + d.writes.length, 0) >= 4, null, { timeout: 10000 });

  const result = await page.evaluate(() => ({
    files: Object.fromEntries(Object.entries(window.__exportDirs).map(([k, d]) => [k, d.writes])),
    downloads: window.__downloads,
    modal: !!document.getElementById("simnav-export-modal"),
  }));
  assert.strictEqual(result.files.json.length, 1, "o JSON não foi salvo na pasta escolhida");
  assert.ok(result.files.json[0].name.endsWith(".json"), "nome do JSON errado");
  assert.ok(result.files.json[0].text.includes('"schema": "simnav.plan-export.v1"'), "conteúdo do JSON errado");
  assert.strictEqual(result.files.fms.length, 1, "o FMS não foi salvo na sua pasta");
  assert.ok(result.files.fms[0].name.endsWith(".fms"), "nome do FMS errado");
  assert.ok(result.files.fms[0].text.startsWith("I\n1100 Version"), "conteúdo do FMS errado");
  assert.strictEqual(result.files.pln.length, 1, "o PLN não foi salvo na sua pasta");
  assert.ok(result.files.pln[0].text.includes("<SimBase.Document"), "conteúdo do PLN errado");
  assert.strictEqual(result.files.gtn.length, 1, "o PLN do GTN não foi salvo na sua pasta");
  assert.strictEqual(result.files.gtn[0].name, "FPL.pln", "o GTN exige o arquivo FPL.pln");
  assert.ok(result.files.gtn[0].text.includes("<ICAOIdent>"), "o PLN do GTN perdeu a identidade do waypoint");
  assert.deepStrictEqual(result.downloads, [], "formatos com pasta não devem baixar pelo navegador");
  assert.strictEqual(result.modal, false, "o modal não fechou após exportar");
  assert.deepStrictEqual(errors, [], `erros de console: ${errors.join(" | ")}`);

  await page.evaluate(() => document.querySelector('[data-foot="export"]').click());
  await page.waitForSelector("#simnav-export-modal", { timeout: 5000 });
  const restored = await page.evaluate(() => Object.fromEntries(
    Array.from(document.querySelectorAll("#simnav-export-modal input[data-fmt]"))
      .map((cb) => [cb.dataset.fmt, cb.checked])));
  assert.deepStrictEqual(restored, { json: true, fms: true, pln: true, fpl: false, gtn: true },
    `marcações não persistiram: ${JSON.stringify(restored)}`);
  await page.click('#simnav-export-modal [data-act="cancel"]');
  await browser.close();
  console.log(`OK  [${channel}] um arquivo por pasta escolhida (${result.files.json.length}/${result.files.fms.length}/${result.files.pln.length}/${result.files.gtn.length})`);
}

(async () => {
  assertSourceGuards();
  for (const channel of channels) await runChannel(channel);
})().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
