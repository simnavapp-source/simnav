// Ícones do sistema: os SVG novos substituem os PNG no rail e no launcher.
// O Gravador de Dados sai da navegação e fica reservado para Configurações.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/system_icons.test.js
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

const ROOT = path.join(__dirname, "..");
const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=system-icons-test")
  .replace(/#.*$/, "");
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

// Launcher e rail usam a mesma sequência de uso; o clima é aberto pela Pesquisar.
// O botão Início fica apenas na rail: na tela inicial ele não teria função.
const LAUNCHER_ICONS = [
  ["Pesquisar", "pesquisar.svg"],
  ["Mapa", "mapa.svg"],
  ["Plano de Voo", "plano-de-voo.svg"],
  ["Painel de Voo", "painel-de-voo.svg"],
  ["Miscelâneos", "ferramentas.png"],
  ["Configurações", "configuracoes.svg"],
];
const RAIL_ICONS = [
  ["Pesquisar", "pesquisar.svg"],
  ["Mapa", "mapa.svg"],
  ["Plano de Voo", "plano-de-voo.svg"],
  ["Painel de Voo", "painel-de-voo.svg"],
  ["Miscelâneos", "ferramentas.png"],
  ["Início", "inicio.svg"],
  ["Configurações", "configuracoes.svg"],
];
const ALL_ICONS = [...new Map([...LAUNCHER_ICONS, ...RAIL_ICONS].map((item) => [item[1], item])).values()];
const ICON_VERSIONS = { "ferramentas.png": "icones5" };
function iconVersion(file) { return ICON_VERSIONS[file] || "icones4"; }
function iconSrc(file) { return `assets/icons/${file}?v=${iconVersion(file)}`; }

async function step(channel, name, fn) {
  const started = Date.now();
  await fn();
  const row = { canal: channel, fluxo: name, ok: true, ms: Date.now() - started };
  results.push(row);
  console.log(`OK  [${channel}] ${name} (${row.ms} ms)`);
}

function assertSourceGuards() {
  const html = fs.readFileSync(path.join(ROOT, "simnav", "static", "index.html"), "utf8");
  const app = fs.readFileSync(path.join(ROOT, "simnav", "static", "app.js"), "utf8");
  const iconDir = path.join(ROOT, "simnav", "static", "assets", "icons");

  assert(!html.includes("&amp;ficha10") && !html.includes("&amp;ficha11") &&
    !html.includes("&amp;ficha12") && !html.includes("&amp;ficha13") && html.includes("&amp;ficha14"),
  "o cache-bust precisa considerar app.js/index.html alterados");
  assert(!html.includes("?v=icones1") && !html.includes("?v=icones2") &&
    !html.includes("?v=icones3") && html.includes("?v=icones4"),
  "as URLs dos ícones precisam de cache-bust novo");

  const launcherFiles = new Set(LAUNCHER_ICONS.map(([, file]) => file));
  for (const [label, file] of ALL_ICONS) {
    const src = iconSrc(file);
    const expected = launcherFiles.has(file) ? 2 : 1;
    assert.strictEqual(html.split(src).length - 1, expected,
      `${label}: esperado ${expected} uso(s) de ${src}`);
    assert(fs.existsSync(path.join(iconDir, file)), `arquivo ausente: ${file}`);
    assert(html.includes(`aria-label="${label}"`), `rótulo ausente: ${label}`);
  }

  assert(fs.existsSync(path.join(iconDir, "clima.svg")),
    "o ícone do clima precisa continuar disponível para a Pesquisar");
  assert(app.includes('assets/icons/clima.svg?v=icones2') && app.includes('data-ap-weather="metar"'),
    "o atalho METAR decodificado com o ícone do clima não está na Pesquisar");
  assert(app.includes('assets/icons/wind.svg?v=wind2') && app.includes('data-ap-weather="wind"'),
    "o atalho de vento com ícone próprio não está na Pesquisar");
  assert(!app.includes("Centralizar na rota") && app.includes('data-goto-metar="1"'),
    "o Windy deve manter apenas os atalhos de ICAO e o METAR, sem o botão de centralizar na rota");
  assert(!html.includes('data-route="#/clima"'),
    "o clima não deve mais ocupar um ícone próprio na navegação");
  assert.deepStrictEqual(
    RAIL_ICONS.filter(([, file]) => file !== "inicio.svg").map(([label]) => label),
    LAUNCHER_ICONS.map(([label]) => label),
    "o launcher precisa espelhar a rail, sem o botão Início (que fica só na rail)");

  assert(html.includes('id="intro-overlay"') && html.includes('id="intro-video"') &&
    html.includes("assets/intro/intro.mp4"),
    "a introdução em vídeo precisa estar no HTML");
  assert(fs.existsSync(path.join(ROOT, "simnav", "static", "assets", "intro", "intro.mp4")),
    "o vídeo da introdução precisa existir em assets/intro/intro.mp4");

  assert(!html.includes("#/gravador") && !html.includes("Gravador de Dados"),
    "o Gravador de Dados ainda está na navegação");
  assert(!app.includes('"#/gravador"'), "a rota #/gravador precisa sair do ROUTE_MAP");
  assert(html.includes("cone_gravador_de_voo_hd.svg") &&
    fs.existsSync(path.join(iconDir, "cone_gravador_de_voo_hd.svg")),
    "o SVG do gravador deve ser usado pelo FDR nas Configurações");

  for (const old of ["inicio.png", "icone-mapa.png", "pesquisar.png", "icone-plano-voo.png",
    "dados_de_voo.png", "icone-clima.png", "icone-gravador.png", "config.png"]) {
    assert(!html.includes(old), `referência antiga ainda em uso: ${old}`);
  }
  console.log("OK  Código-fonte: Início só na rail, demais SVG na rail/launcher, clima na Pesquisar, atalhos do Windy, introdução em vídeo e cache ficha14/icones4 e icones5.");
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
    await step(channel, "Todos os ícones carregam sem fallback", async () => {
      await page.goto(BASE, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() =>
        typeof cfgState !== "undefined" && cfgState.loaded === true &&
        document.querySelector(".view.active"), null, { timeout: 20000 });
      const icons = await page.evaluate(() => {
        const nodes = [...document.querySelectorAll(".rail-nav .rail-btn img, #view-launcher .app-icon img")];
        return nodes.map((img) => {
          const src = img.getAttribute("src") || "";
          const file = src.replace(/^.*\//, "").split("?")[0];
          return {
            src,
            file,
            loaded: img.complete && img.naturalWidth > 0,
            fallback: img.parentElement.classList.contains("icon-fallback"),
          };
        });
      });
      assert.strictEqual(icons.length, RAIL_ICONS.length + LAUNCHER_ICONS.length,
        `esperados ${RAIL_ICONS.length + LAUNCHER_ICONS.length} ícones, encontrados ${icons.length}`);
      for (const icon of icons) {
        assert(icon.loaded, `SVG não carregou: ${icon.src}`);
        assert(!icon.fallback, `fallback textual apareceu: ${icon.src}`);
        assert(icon.src.includes("?v=" + iconVersion(icon.file)), `cache-bust ausente: ${icon.src}`);
      }
    });

    await step(channel, "Gravador não aparece na navegação", async () => {
      const state = await page.evaluate(() => ({
        rail: [...document.querySelectorAll(".rail-nav .rail-btn")]
          .map((b) => b.getAttribute("aria-label")),
        launcher: [...document.querySelectorAll("#view-launcher .app-icon")]
          .map((b) => b.getAttribute("aria-label")),
      }));
      assert.deepStrictEqual(state.rail, RAIL_ICONS.map(([label]) => label), `rail: ${state.rail}`);
      assert.deepStrictEqual(state.launcher, LAUNCHER_ICONS.map(([label]) => label), `launcher: ${state.launcher}`);
      await page.evaluate(() => { location.hash = "#/gravador"; });
      await page.waitForTimeout(150);
      const active = await page.evaluate(() =>
        [...document.querySelectorAll(".view.active")].map((v) => v.id));
      assert.deepStrictEqual(active, ["view-launcher"], `rota inválida ativou: ${active}`);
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
  const out = path.join(__dirname, "system_icons.results.json");
  fs.writeFileSync(out, JSON.stringify({ ok: process.exitCode !== 1, results }, null, 2));
  if (!process.exitCode) console.log(`OK: ${results.length} verificações. Resultado salvo em ${out}`);
})();
