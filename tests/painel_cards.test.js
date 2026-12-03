// Painel de Voo: retângulo vazio com "+" centralizado, configuração por painel,
// reordenação/remoção de páginas e pontinhos que se recolhem ao estabilizar.
//
// Uso:
//   SIMNAV_URL="http://127.0.0.1:8000/?v=pains-test#/painel-voo" node tests/painel_cards.test.js
const assert = require("assert");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (e) {
  console.error("Playwright não está instalado neste ambiente.");
  process.exit(2);
}

const url = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=pains-test#/painel-voo";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
  console.log("OK  " + message);
}

async function run() {
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (err) => errors.push(String(err && err.message ? err.message : err)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });
  try {
    await page.goto(url, { waitUntil: "domcontentloaded" });
    await page.waitForSelector("#monitor .monitor-slot", { timeout: 20000 });

    const slots = page.locator("#monitor .monitor-slot");
    ok((await slots.count()) === 4, "painel abre com quatro retângulos vazios");

    const first = slots.nth(0);
    const empty = first.locator(".mw-empty-card");
    ok((await empty.getAttribute("data-panel-label")) === "PAINEL 1" &&
      (await empty.locator(".mw-empty-card__title").isHidden()),
      "PAINEL 1 existe só no DOM, oculto para quem usa");
    ok((await empty.locator(".mw-empty-card__hint").innerText()).trim() === "Toque para adicionar painel",
      "convite diz Toque para adicionar painel");

    const cardBox = await empty.boundingBox();
    const plusBox = await empty.locator(".mw-empty-card__plus").boundingBox();
    ok(cardBox && plusBox &&
      Math.abs((cardBox.x + cardBox.width / 2) - (plusBox.x + plusBox.width / 2)) < 2 &&
      Math.abs((cardBox.y + cardBox.height / 2) - (plusBox.y + plusBox.height / 2)) < 2,
      "o '+' está centralizado no retângulo");
    ok(cardBox.width < 300 && cardBox.height < 210, "retângulo é pequeno, não ocupa o quadro inteiro");

    const cfg = first.locator(".slot-config");
    const exp = first.locator(".slot-expand");
    ok((await cfg.count()) === 1, "cada painel tem botão de configuração");
    ok(await exp.isVisible(), "painel vazio também tem a setinha de expandir");
    const cfgBox = await cfg.boundingBox();
    const expBox = await exp.boundingBox();
    ok(cfgBox && expBox && cfgBox.x < expBox.x && cfgBox.y < cardBox.y,
      "engrenagem padronizada no canto superior esquerdo, expandir à direita");

    const monitorBox = await page.locator("#monitor").boundingBox();
    for (const idx of [0, 1]) {
      const slot = slots.nth(idx);
      await slot.locator(".slot-expand").click();
      await wait(350);
      const box = await slot.boundingBox();
      ok(box && Math.abs(box.x - monitorBox.x) < 3 && Math.abs(box.y - monitorBox.y) < 3 &&
        Math.abs(box.width - monitorBox.width) < 3 && Math.abs(box.height - monitorBox.height) < 3,
        `painel ${idx + 1} expande para a tela cheia, não só para o quadrante`);
      await slot.locator(".slot-expand").click();
      await wait(200);
    }
    ok(!(await page.locator("#monitor-sidepanel").evaluate((el) => el.classList.contains("open"))),
      "expandir não abre o painel de edição");

    await empty.click();
    await page.waitForSelector(".mw-slot-catalog", { timeout: 5000 });
    ok((await page.locator(".mw-slot-catalog__head span").textContent()).trim() === "Configurar conteúdo",
      "catálogo abre sem nome numerado");
    ok((await page.locator(".mw-slot-catalog").getAttribute("data-panel-label")) === "PAINEL 1",
      "identificação do painel existe só no DOM do catálogo");

    await page.locator(".mw-slot-catalog__item").filter({ hasText: "Voo & tempos" }).click();
    await page.waitForSelector('.monitor-slot[data-slot-id="1"] .page[data-widget="voo-tempos"]');
    ok(true, "widget Voo & tempos foi adicionado ao painel");
    ok(await first.locator(".slot-title").isVisible() &&
      (await first.locator(".slot-title").innerText()).trim() === "VOO & TEMPOS" &&
      (await first.locator('.page[data-widget="voo-tempos"] .mw-title').count()) === 0,
      "titulo do widget ativo deveria aparecer no painel");

    await cfg.click();
    await page.waitForSelector(".mw-slot-catalog__current");
    ok((await page.locator(".mw-slot-catalog__row").count()) === 1,
      "configuração mostra o que já está no painel");

    await page.locator(".mw-slot-catalog__item").filter({ hasText: "PFD" }).click();
    await page.waitForSelector('.monitor-slot[data-slot-id="1"] .page[data-widget="pfd"]');
    await page.locator(".mw-slot-catalog__item").filter({ hasText: "Clima & vento" }).click();
    await page.waitForSelector('.monitor-slot[data-slot-id="1"] .page[data-widget="clima-vento"]');
    await wait(400); // debounce do monitorSave()
    ok((await first.locator(".slot-dot").count()) === 3, "três páginas geram três pontinhos");
    ok((await first.locator(".slot-dot.active").count()) === 1, "um pontinho está destacado");

    await page.locator(".mw-slot-catalog__save").click();
    ok((await page.locator(".mw-slot-catalog__head span").textContent()).trim() === "Salvo",
      "Salvar confirma 'Salvo' antes de recolher a janela");
    await wait(600);
    ok((await page.locator(".mw-slot-catalog").count()) === 0, "Salvar fecha o catálogo");
    const savedNow = await page.evaluate(() =>
      JSON.parse(localStorage.getItem("simnav.painel.v1")).perfis.Cruzeiro.slots[0].paginas.slice());
    ok(savedNow.length === 3, "Salvar persiste imediatamente, sem esperar o debounce");
    ok(!(await page.locator("#monitor-sidepanel").evaluate((el) => el.classList.contains("open"))) &&
      (await page.evaluate(() => getComputedStyle(document.querySelector(".monitor-toolbar")).display)) !== "none",
      "Salvar não abre o painel de edição nem esconde a barra de ferramentas");

    await cfg.click();
    await page.waitForSelector(".mw-slot-catalog__current");
    const orderBefore = await page.evaluate(() =>
      JSON.parse(localStorage.getItem("simnav.painel.v1")).perfis.Cruzeiro.slots[0].paginas.slice());
    await page.locator(".mw-slot-catalog__row").nth(0).locator('[data-act="down"]').click();
    await wait(400);
    const orderAfter = await page.evaluate(() =>
      JSON.parse(localStorage.getItem("simnav.painel.v1")).perfis.Cruzeiro.slots[0].paginas.slice());
    ok(orderAfter[0] === orderBefore[1] && orderAfter[1] === orderBefore[0],
      "seta para baixo reordena as páginas e persiste no perfil");

    const dots = first.locator(".slot-dots");
    await page.mouse.move(700, 500);
    ok(!(await dots.evaluate((el) => el.classList.contains("is-idle"))),
      "pontinhos aparecem quando o piloto mexe na tela");
    await wait(3000);
    ok(await dots.evaluate((el) => el.classList.contains("is-idle")),
      "pontinhos se recolhem depois que a tela estabiliza");
    const slotBox = await first.boundingBox();
    await page.mouse.move(Math.round(slotBox.x + slotBox.width / 2), Math.round(slotBox.y + slotBox.height / 2));
    await wait(100);
    ok(!(await dots.evaluate((el) => el.classList.contains("is-idle"))),
      "um novo toque faz os pontinhos reaparecerem");

    await cfg.click();
    await page.locator(".mw-slot-catalog__row").nth(0).locator('[data-act="remove"]').click();
    await wait(400);
    ok((await first.locator(".slot-dot").count()) === 2, "remover página atualiza os pontinhos");

    await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForSelector("#monitor .monitor-slot", { timeout: 20000 });
    const restored = await page.evaluate(() =>
      JSON.parse(localStorage.getItem("simnav.painel.v1")).perfis.Cruzeiro.slots[0].paginas.slice());
    ok(JSON.stringify(restored) === JSON.stringify(orderAfter.slice(1)),
      "disposição volta exatamente como foi salva no perfil, por perfil e no dispositivo");
    ok((await slots.nth(1).locator(".mw-empty-card").getAttribute("data-panel-label")) === "PAINEL 2" &&
      (await slots.nth(1).locator(".mw-empty-card__title").isHidden()),
      "os outros painéis continuam vazios, com nome só no DOM");

    ok(errors.length === 0, `sem erros de console (${errors.length})`);
  } finally {
    await browser.close();
  }
}

run().then(() => {
  console.log(`painel_cards.test.js: ${checks} checks OK`);
}).catch((err) => {
  console.error("FALHOU:", err && err.message ? err.message : err);
  process.exitCode = 1;
});
