// Introdução em vídeo: cobre o primeiro carregamento, mantém o app carregando
// por baixo e revela a tela atual quando o vídeo termina.
//
// Uso: SIMNAV_CHANNELS=chrome node tests/intro_video.test.js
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
const STATIC = path.join(ROOT, "simnav", "static");
const VIDEO = path.join(STATIC, "assets", "intro", "intro.mp4");
const BASE = (process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=intro-video-test")
  .replace(/#.*$/, "");
const URL = BASE + (BASE.includes("?") ? "&" : "?") + "force-intro=1";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const RAIL = ["Pesquisar", "Mapa", "Plano de Voo", "Painel de Voo", "Miscelâneos", "Início", "Configurações"];

function assertSources() {
  const html = fs.readFileSync(path.join(STATIC, "index.html"), "utf8");
  const app = fs.readFileSync(path.join(STATIC, "app.js"), "utf8");
  assert(html.includes('id="intro-overlay"') && html.includes('id="intro-video"'),
    "overlay da introdução ausente no HTML");
  assert(html.includes("assets/intro/intro.mp4"), "vídeo da introdução não é referenciado");
  assert(!html.includes('id="intro-skip"'), "o botao Pular introducao deveria ter sido removido");
  assert(html.includes('id="intro-sound"'), "fallback Ativar som ausente");
  assert(html.includes("intro-running"), "classe inicial da introdução ausente");
  assert(app.includes("function initIntro()") && app.includes("function warmRouteViewForIntro()"),
    "controle da introdução/rota ausente no app.js");
  assert(fs.existsSync(VIDEO), `vídeo ausente: ${VIDEO}`);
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
    await page.goto(URL, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.documentElement.classList.contains("intro-running"),
      null, { timeout: 15000 });

    const intro = await page.evaluate(() => {
      const overlay = document.getElementById("intro-overlay");
      const video = document.getElementById("intro-video");
      const sound = document.getElementById("intro-sound");
      const r = overlay.getBoundingClientRect();
      const rail = [...document.querySelectorAll(".rail-nav .rail-btn")]
        .map((b) => b.getAttribute("aria-label"));
      return {
        overlay: { w: r.width, h: r.height, z: getComputedStyle(overlay).zIndex },
        video: video ? {
          src: video.getAttribute("src"),
          muted: video.muted,
          playsInline: video.playsInline,
          paused: video.paused,
        } : null,
        skip: !!document.getElementById("intro-skip"),
        sound: sound ? { hidden: sound.hidden, text: sound.textContent.trim() } : null,
        rail,
        railVisibility: getComputedStyle(document.querySelector(".rail")).visibility,
        mainVisibility: getComputedStyle(document.querySelector("main")).visibility,
        viewport: { w: innerWidth, h: innerHeight },
      };
    });

    assert(intro.video, "elemento de vídeo ausente");
    assert(intro.video.src.includes("assets/intro/intro.mp4"), `vídeo inesperado: ${intro.video.src}`);
    assert(intro.video.muted === false || (intro.sound && !intro.sound.hidden),
      "o video deve tentar com som ou mostrar o fallback Ativar som");
    assert(intro.video.playsInline, "o vídeo precisa de playsinline");
    assert.strictEqual(intro.skip, false, "o botao Pular introducao deveria ter sido removido");
    assert(intro.sound && intro.sound.text === "Ativar som", "fallback Ativar som ausente");
    assert.deepStrictEqual(intro.rail, RAIL, `ordem da rail: ${intro.rail}`);
    assert.strictEqual(intro.railVisibility, "hidden", "a rail não deveria aparecer sobre o vídeo");
    assert.strictEqual(intro.mainVisibility, "hidden", "o conteúdo não deveria aparecer sobre o vídeo");
    assert(intro.overlay.w === intro.viewport.w && intro.overlay.h === intro.viewport.h,
      `overlay não cobre a tela: ${JSON.stringify(intro.overlay)} vs ${JSON.stringify(intro.viewport)}`);

    await page.evaluate(() => introFinish());
    await page.waitForFunction(() => !document.documentElement.classList.contains("intro-running"),
      null, { timeout: 3000 });
    await page.waitForFunction(() => typeof cfgState !== "undefined" && cfgState.loaded === true,
      null, { timeout: 15000 });
    await page.waitForFunction(() => !document.getElementById("intro-overlay"),
      null, { timeout: 3000 });

    const after = await page.evaluate(() => ({
      overlay: !!document.getElementById("intro-overlay"),
      active: [...document.querySelectorAll(".view.active")].map((v) => v.id),
      railVisibility: getComputedStyle(document.querySelector(".rail")).visibility,
    }));
    assert.strictEqual(after.overlay, false, "overlay deveria sair do DOM depois do fade");
    assert.deepStrictEqual(after.active, ["view-launcher"], `tela ativa: ${after.active}`);

    // Link direto para outra rota: a vinheta entrega a tela inicial mesmo assim.
    await page.goto(URL + "&deep=1#/config", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.documentElement.classList.contains("intro-running"),
      null, { timeout: 15000 });
    await page.evaluate(() => introFinish());
    await page.waitForFunction(() => !document.documentElement.classList.contains("intro-running"),
      null, { timeout: 3000 });
    const deep = await page.evaluate(() => ({
      hash: location.hash,
      active: [...document.querySelectorAll(".view.active")].map((v) => v.id),
    }));
    assert.strictEqual(deep.hash, "#/", `hash depois da vinheta: ${deep.hash}`);
    assert.deepStrictEqual(deep.active, ["view-launcher"], `tela ativa no link direto: ${deep.active}`);

    assert.deepStrictEqual(consoleErrors, [], `erros de console [${channel}]: ${JSON.stringify(consoleErrors)}`);
    console.log(`OK  [${channel}] introdução em vídeo, ordem da rail e retorno à tela inicial`);
  } finally {
    await page.close();
    await context.close();
    await browser.close();
  }
}

(async () => {
  assertSources();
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
  if (!process.exitCode) console.log("OK: introdução validada.");
})();
