// A folha compartilhada (perfis, editor de perfil, OFP e frequências) precisa
// ser dispensada por qualquer navegação. Sem isso, clicar em "Início" com o
// cadastro de aeronave aberto troca a rota, mas o editor continua visível.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/profile_sheet_navigation.test.js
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

const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=profile-sheet-nav-test")
  .replace(/#.*$/, "");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

async function step(channel, name, fn) {
  const started = Date.now();
  await fn();
  const row = { canal: channel, fluxo: name, ok: true, ms: Date.now() - started };
  results.push(row);
  console.log(`OK  [${channel}] ${name} (${row.ms} ms)`);
}

function assertSourceGuards() {
  const app = fs.readFileSync(path.join(__dirname, "..", "simnav", "static", "app.js"), "utf8");
  assert(app.includes("navigate = function(route) {\n  const nextHash = String(route || \"\").toLowerCase();"),
    "navigate() não dispensa a folha aberta");
  assert(app.includes("if (ofpSheetNavPending) ofpSheetNavPending = false;\n  else closeOfpSheet();"),
    "hashchange não dispensa a folha aberta");
  assert(app.includes("function closeOfpSheet()") &&
    app.includes("ofpSheetOpen = false;") && app.includes('ofpSheetMode = "";') &&
    app.includes('if (body) body.innerHTML = "";\n  sheet.classList.remove("open")'),
    "closeOfpSheet() não limpa o estado nem o rascunho da folha");
}

async function sheetState(page) {
  return page.evaluate(() => ({
    hash: location.hash,
    active: [...document.querySelectorAll(".view.active")].map((x) => x.id),
    open: document.getElementById("ofp-sheet").classList.contains("open"),
    hidden: document.getElementById("ofp-sheet").getAttribute("aria-hidden"),
    mode: ofpSheetMode,
    editor: !!document.querySelector(".prof-editor"),
    dirty: !!(typeof cfgState !== "undefined" && cfgState.dirty),
  }));
}

function assertOpen(state) {
  assert.strictEqual(state.open, true, "a folha não abriu");
  assert.strictEqual(state.hidden, "false", "folha aberta sem aria-hidden=false");
  assert.strictEqual(state.mode, "perfil-edit", `modo inesperado: ${state.mode}`);
  assert.strictEqual(state.editor, true, "editor de perfil não foi montado");
  assert.strictEqual(state.dirty, false, "abrir o editor não pode marcar config como suja");
}

function assertClosed(state, expectedView, expectedHash) {
  assert.strictEqual(state.open, false, "a folha continuou aberta após navegar");
  assert.strictEqual(state.hidden, "true", "folha fechada sem aria-hidden=true");
  assert.strictEqual(state.mode, "", `modo não foi limpo: ${state.mode}`);
  assert.strictEqual(state.editor, false, "o editor de perfil continuou no DOM");
  assert.deepStrictEqual(state.active, [expectedView], `view ativa: ${state.active}`);
  assert.strictEqual(state.hash, expectedHash, `hash: ${state.hash}`);
  assert.strictEqual(state.dirty, false, "navegar não pode salvar o rascunho");
}

async function load(page, hash) {
  await page.goto(BASE + hash, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() =>
    typeof cfgState !== "undefined" && cfgState.loaded === true &&
    document.querySelector(".view.active"), null, { timeout: 20000 });
}

async function openEditor(page) {
  await page.click("#cfg-perfis-link");
  await page.waitForFunction(() => ofpSheetMode === "perfis", null, { timeout: 5000 });
  await page.click('#ofp-sheet [data-pf-action="new"]');
  await page.waitForFunction(() => ofpSheetMode === "perfil-edit", null, { timeout: 5000 });
  assertOpen(await sheetState(page));
}

async function runChannel(channel) {
  const launchOptions = { headless: true };
  if (channel !== "chromium") launchOptions.channel = channel;
  const browser = await chromium.launch(launchOptions);
  const context = await browser.newContext({ viewport: { width: 1296, height: 886 } });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on("pageerror", (err) => {
    const text = String(err);
    // Chrome aborta a transição anterior quando outra navegação começa;
    // não é erro da aplicação.
    if (/Transition was skipped/i.test(text)) return;
    consoleErrors.push(text);
  });
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    const text = msg.text();
    if (/Transition was skipped|Failed to load resource|favicon/i.test(text)) return;
    consoleErrors.push(text);
  });

  try {
    await step(channel, "Botão Início do rail fecha o editor e mostra o launcher", async () => {
      await load(page, "#/config");
      await openEditor(page);
      await page.click('.rail-btn[data-route="#/"]');
      await page.waitForFunction(() =>
        document.getElementById("view-launcher").classList.contains("active") &&
        !document.getElementById("ofp-sheet").classList.contains("open"),
      null, { timeout: 5000 });
      assertClosed(await sheetState(page), "view-launcher", "#/");
    });

    await step(channel, "Voltar do navegador fecha o editor", async () => {
      await load(page, "#/");
      await page.click('.app-icon[data-route="#/config"]');
      await page.waitForFunction(() =>
        document.getElementById("view-settings").classList.contains("active"),
      null, { timeout: 5000 });
      await openEditor(page);
      await page.goBack();
      await page.waitForFunction(() =>
        document.getElementById("view-launcher").classList.contains("active") &&
        !document.getElementById("ofp-sheet").classList.contains("open"),
      null, { timeout: 5000 });
      assertClosed(await sheetState(page), "view-launcher", "#/");
    });

    await step(channel, "Navegação com o mesmo hash também dispensa o editor", async () => {
      await load(page, "#/config");
      await openEditor(page);
      await page.evaluate(() => navigate("#/config"));
      await page.waitForFunction(() =>
        !document.getElementById("ofp-sheet").classList.contains("open"),
      null, { timeout: 5000 });
      assertClosed(await sheetState(page), "view-settings", "#/config");
    });

    await step(channel, "Folha aberta logo após navegar não é fechada pelo hashchange", async () => {
      await load(page, "#/plano-voo");
      await page.evaluate(() => {
        navigate("#/config");
        renderPerfisSheet(); // mesmo padrão de criar perfil a partir do plano
      });
      await page.waitForFunction(() => location.hash === "#/config", null, { timeout: 5000 });
      await page.waitForTimeout(200); // deixa o hashchange da navegação chegar
      const state = await sheetState(page);
      assert.strictEqual(state.hash, "#/config", `hash: ${state.hash}`);
      assert.strictEqual(state.open, true, "o hashchange fechou a folha recém-aberta");
      assert.strictEqual(state.mode, "perfis", `modo inesperado: ${state.mode}`);
      assert.strictEqual(state.dirty, false, "abrir a folha não pode marcar config como suja");
      await page.evaluate(() => closeOfpSheet());
    });

    assert.deepStrictEqual(consoleErrors, [], `erros de console [${channel}]: ${JSON.stringify(consoleErrors)}`);
  } finally {
    await page.close();
    await context.close();
    await browser.close();
  }
}

(async () => {
  assertSourceGuards();
  for (const channel of channels) {
    try {
      await runChannel(channel);
    } catch (err) {
      console.error(`FALHA [${channel}] ${err && err.message ? err.message : err}`);
      if (err && err.stack) console.error(err.stack);
      process.exitCode = 1;
      break;
    }
  }
  const out = path.join(__dirname, "profile_sheet_navigation.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
