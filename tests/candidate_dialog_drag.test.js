// Regressão de interação real (Playwright): a janela do seletor do clique é
// flutuante, arrastável pelo título e não bloqueia nem fecha ao mexer no mapa.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=candidate-drag#/mapa" node tests/candidate_dialog_drag.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=candidate-drag#/mapa";
let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
  console.log("OK  " + message);
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function run() {
  const browser = await chromium.launch({
    headless: true,
    channel: process.env.SIMNAV_CHANNEL || "chrome",
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });
  try {
    await page.goto(url, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof window.navigate === "function", null, { timeout: 15000 });
    await wait(600);
    await page.evaluate(() => { location.hash = "#/mapa"; });
    await page.waitForFunction(() => typeof state !== "undefined" && !!state.map, null, { timeout: 15000 })
      .catch(async (err) => {
        const diag = await page.evaluate(() => ({ hash: location.hash, map: typeof state !== "undefined" && !!state.map }));
        throw new Error(`mapa não montou: ${JSON.stringify(diag)} erros=${JSON.stringify(errors)} (${err.message})`);
      });
    await wait(500);

    const box = await page.locator("#map").boundingBox();
    ok(!!box, "mapa principal disponível");

    // Pressão longa real: abre o seletor sem inserir ponto sozinho.
    const px = Math.round(box.x + 140), py = Math.round(box.y + 220);
    await page.mouse.move(px, py);
    await page.mouse.down();
    await wait(700);
    await page.mouse.up();
    await page.waitForSelector("#candidate-dialog:not(.hidden) .map-candidate-row", { timeout: 15000 });

    const initial = await page.evaluate(() => {
      const d = document.getElementById("candidate-dialog");
      const card = d.querySelector(".confirm-dialog__card");
      return {
        floating: d.classList.contains("confirm-dialog--floating"),
        overlayPointer: getComputedStyle(d).pointerEvents,
        cardPointer: getComputedStyle(card).pointerEvents,
        left: card.offsetLeft, top: card.offsetTop,
      };
    });
    ok(initial.floating, "seletor aberto é flutuante");
    ok(initial.overlayPointer === "none" && initial.cardPointer === "auto",
      "fundo da janela não intercepta o mapa; só o cartão recebe cliques");

    // Arraste pelo título (h2), com eventos reais de mouse.
    const header = await page.locator("#candidate-dialog h2").boundingBox();
    await page.mouse.move(header.x + header.width / 2, header.y + header.height / 2);
    await page.mouse.down();
    await page.mouse.move(header.x + header.width / 2 - 180, header.y + header.height / 2 + 90, { steps: 8 });
    await page.mouse.up();
    const dragged = await page.evaluate(() => {
      const card = document.querySelector("#candidate-dialog .confirm-dialog__card");
      return {
        left: card.offsetLeft, top: card.offsetTop,
        offset: appDialogDragState.get("candidate-dialog").offset,
        corridorKey: appDialogDragState.has("app-dialog"),
      };
    });
    ok(dragged.left !== initial.left || dragged.top !== initial.top,
      `janela mudou de posição ao arrastar o título (${initial.left},${initial.top} → ${dragged.left},${dragged.top})`);
    ok(dragged.offset && dragged.offset.x === dragged.left && dragged.offset.y === dragged.top,
      "posição da janela do seletor é lembrada");
    ok(!dragged.corridorKey, "arrastar o seletor não mexe na posição da janela do corredor");

    // O mapa continua navegável com a janela aberta.
    const before = await page.evaluate(() => {
      const c = state.map.getCenter(); return [c.lat, c.lng];
    });
    // Usa o canto inferior esquerdo do mapa, fora do cartão já deslocado.
    const mx = Math.round(box.x + 110), my = Math.round(box.y + box.height - 110);
    await page.mouse.move(mx, my);
    await page.mouse.down();
    await page.mouse.move(mx + 160, my + 40, { steps: 8 });
    await page.mouse.up();
    await wait(300);
    const panned = await page.evaluate(() => {
      const c = state.map.getCenter();
      return { center: [c.lat, c.lng], open: !document.getElementById("candidate-dialog").classList.contains("hidden") };
    });
    ok(Math.abs(panned.center[0] - before[0]) > 1e-5 || Math.abs(panned.center[1] - before[1]) > 1e-5,
      "mapa pode ser arrastado com a janela aberta");
    ok(panned.open, "arrastar o mapa não fecha a janela");

    await page.mouse.click(mx, my);
    await wait(200);
    const afterClick = await page.evaluate(() =>
      !document.getElementById("candidate-dialog").classList.contains("hidden"));
    ok(afterClick, "clicar no mapa não fecha a janela");

    await page.locator("#candidate-dialog button", { hasText: "Cancelar" }).click();
    await wait(200);
    const closed = await page.evaluate(() =>
      document.getElementById("candidate-dialog").classList.contains("hidden"));
    ok(closed, "somente Cancelar fecha a janela");

    ok(errors.length === 0, `sem erros de console (${errors.length})`);
  } finally {
    await browser.close();
  }
}

run().then(() => {
  console.log(`candidate_dialog_drag.test.js: ${checks} checks OK`);
}).catch((err) => {
  console.error("FALHOU:", err && err.message ? err.message : err);
  process.exitCode = 1;
});
