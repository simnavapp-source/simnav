// Regressão da camada própria de espaços aéreos (DECEA GeoAISWEB).
// Valida o snapshot tipificado, o chip no Mapa e no Plano, o popup e o filtro.
// Uso: SIMNAV_CHANNELS=msedge node tests/airspace_layer.test.js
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

const ROOT = path.resolve(__dirname, "..");
const rawStartUrl = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=airspace-test";
const startUrl = rawStartUrl.includes("#")
  ? rawStartUrl.replace(/#.*$/, "#/mapa")
  : rawStartUrl + "#/mapa";
const channels = (process.env.SIMNAV_CHANNELS || "chrome")
  .split(",").map((s) => s.trim()).filter(Boolean);
const results = [];

async function step(channel, name, fn) {
  const started = Date.now();
  try {
    await fn();
    results.push({ channel, name, ok: true, ms: Date.now() - started });
    console.log(`OK  [${channel}] ${name} (${Date.now() - started} ms)`);
  } catch (err) {
    results.push({ channel, name, ok: false, ms: Date.now() - started, error: String(err) });
    console.error(`FAIL [${channel}] ${name}: ${err && err.stack ? err.stack : err}`);
    throw err;
  }
}

function checkSource() {
  const app = fs.readFileSync(path.join(ROOT, "simnav/static/app.js"), "utf8");
  const html = fs.readFileSync(path.join(ROOT, "simnav/static/index.html"), "utf8");
  const css = fs.readFileSync(path.join(ROOT, "simnav/static/style.css"), "utf8");
  assert(app.includes("const airspaceBR = {") &&
    app.includes('fetch("data/airspaces-br.json")'),
  "camada de espaços aéreos não carrega o snapshot local");
  assert(app.includes("AIRSPACE_TYPES") && app.includes("AIRSPACE_DEFAULT_TYPES") &&
    app.includes("data-airspace-filter-gear"),
  "tipificação/filtro da camada de espaços aéreos ausente");
  assert(html.includes("data-airspace-toggle") && html.includes("data-airspace-filter-gear"),
    "chips de espaços aéreos ausentes no mapa principal");
  assert(css.includes(".airspace-filter-pop") && css.includes(".airspace-pop__grid"),
    "visual do filtro/popup de espaços aéreos ausente");

  const dataPath = path.join(ROOT, "simnav/static/data/airspaces-br.json");
  assert(fs.existsSync(dataPath), "snapshot airspaces-br.json ausente");
  const data = JSON.parse(fs.readFileSync(dataPath, "utf8"));
  assert.strictEqual(data.type, "FeatureCollection");
  assert(data.features.length > 1000, "snapshot com poucas feições");
  for (const code of ["FIR", "TMA", "CTR", "CTA", "ATZ", "P", "R", "D", "ADIZ"]) {
    assert(data.counts && data.counts[code] > 0, `tipo ${code} ausente do snapshot`);
  }
  assert(data.features.every((f) => f.properties && f.properties.p &&
    f.properties.id && f.properties.lo && f.properties.hi && Array.isArray(f.properties.b)),
  "feição sem tipo/limites/bbox");
  assert(data.features.every((f) => f.geometry && f.geometry.type === "Polygon"),
    "geometria inválida no snapshot");

  const classesPath = path.join(ROOT, "simnav/static/data/airspace-classes-br.json");
  assert(fs.existsSync(classesPath), "tabela airspace-classes-br.json ausente");
  const classes = JSON.parse(fs.readFileSync(classesPath, "utf8"));
  assert(classes.airspaces && classes.airspaces["CTR|SBSP"]?.classes[0]?.c === "D",
    "classe D do CTR São Paulo ausente");
  assert(classes.airspaces["TMA|SBXP_02"]?.classes[0]?.c === "C",
    "classe C do TMA São Paulo 2 ausente");
  assert(app.includes('fetch("data/airspace-classes-br.json")') &&
    html.includes("data-airspace-class-toggle") && css.includes(".airspace-now"),
  "painel de classe do espaço aéreo ausente");
}

async function runChannel(channel) {
  const browser = await chromium.launch({ channel, headless: true });
  let originalMap = {};
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));

    await page.goto(startUrl, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof state !== "undefined" && !!state.map,
      null, { timeout: 20000 });
    // Guarda a seção mapa inteira: ativar chips persiste todas as preferências
    // de camada e o teste não pode deixar config.json alterado.
    originalMap = await page.evaluate(async () => {
      const cfg = await fetch("/api/config").then((r) => r.json());
      return cfg.map || {};
    });

    await step(channel, "Mapa principal desenha espaços aéreos", async () => {
      // Garante viewport sobre o Brasil (o teste não deve depender da última
      // posição salva no config do servidor).
      await page.evaluate(() => { state.map.setView([-15.78, -47.93], 5); });
      await page.waitForTimeout(300);
      const dock = page.locator('#map-layers [data-maptool-toggle="map"]');
      if (await dock.getAttribute("aria-expanded") !== "true") await dock.click();
      if (!(await page.evaluate(() => state.airspaceOn))) {
        await page.click("#map-layers [data-airspace-toggle]");
      }
      await page.waitForFunction(() => typeof airspaceBR !== "undefined" &&
        !!airspaceBR.data, null, { timeout: 20000 });
      await page.waitForFunction(() => {
        const ctx = airspaceBR.contexts.map;
        return ctx && ctx.enabled && ctx.rendered > 0 &&
          ctx.group.getLayers().length > 0;
      }, null, { timeout: 20000 });
      const snap = await page.evaluate(() => {
        const chip = document.querySelector("#map-layers [data-airspace-toggle]");
        const ctx = airspaceBR.contexts.map;
        const geo = ctx.group.getLayers()[0];
        const layer = geo.getLayers().find((l) => l.feature &&
          l.feature.properties.p === "TMA");
        if (layer) layer.openPopup();
        const pop = document.querySelector(".airspace-pop");
        return {
          chip: chip.classList.contains("on"),
          pressed: chip.getAttribute("aria-pressed"),
          rendered: ctx.rendered,
          types: airspaceBR.types.size,
          popup: pop ? pop.innerText : "",
        };
      });
      assert.strictEqual(snap.chip, true);
      assert.strictEqual(snap.pressed, "true");
      assert(snap.rendered > 0, "nenhum polígono desenhado");
      assert.strictEqual(snap.types, 11, "conjunto padrão de tipos mudou");
      assert(/Área de Controle Terminal/.test(snap.popup),
        "popup não mostra a tipificação do espaço aéreo");
      assert(/não publicada nesta camada/.test(snap.popup) ||
        /AIP ENR 2\.1|AIP AD 2\.17/.test(snap.popup),
        "popup não mostra a classe ICAO publicada na AIP");
      // O autoPan do popup dispara moveend; o redesenho não pode fechá-lo.
      await page.waitForTimeout(900);
      assert(await page.evaluate(() => !!document.querySelector(".airspace-pop")),
        "popup fechou sozinho depois do autoPan");
    });

    await step(channel, "Classe A-G e rótulo de FIR no hover", async () => {
      const snap = await page.evaluate(() => {
        const at = (alt) => {
          const found = airspaceClassBR.find(-23.627, -46.656, alt);
          const chosen = found.find((item) => item.applies);
          return chosen ? `${chosen.props.p}|${chosen.props.id}|${chosen.band.c}` : null;
        };
        state.airspaceClassOn = true;
        syncAirspaceClassChip();
        updateTelemetry({
          connected: true, latitude: -23.627, longitude: -46.656,
          altitude_msl_ft: 8000, groundspeed_kt: 120,
          heading_true_deg: 90, track_deg: 90, on_ground: false,
        });
        const firTooltip = [];
        airspaceBR.contexts.map.group.eachLayer((geo) => {
          if (typeof geo.eachLayer !== "function") return;
          geo.eachLayer((layer) => {
            const props = layer.feature && layer.feature.properties;
            if (props && props.p === "FIR" && props.id === "SBAO" && layer.getTooltip()) {
              firTooltip.push(layer.getTooltip().getContent());
            }
          });
        });
        return {
          ctr: at(2000),
          tma2: at(4000),
          tma1: at(8000),
          high: at(20000),
          popup: airspaceClassBR.popupText({ p: "TMA", id: "SBXP_02" }),
          panelClass: document.getElementById("airspace-now-class").textContent,
          panelName: document.getElementById("airspace-now-name").textContent,
          panelHidden: document.getElementById("airspace-now").classList.contains("hidden"),
          firTooltip,
        };
      });
      assert.strictEqual(snap.ctr, "CTR|SBSP|D");
      assert.strictEqual(snap.tma2, "TMA|SBXP_02|C");
      assert(/^TMA\|SBXP(_01)?\|C$/.test(snap.tma1), snap.tma1);
      assert(/^TMA\|SBXP(_01)?\|A$/.test(snap.high), snap.high);
      assert(snap.popup.includes("C · 3.600 ft–5.500 ft"), snap.popup);
      assert.strictEqual(snap.panelClass, "C");
      assert(snap.panelName.includes("São Paulo"), snap.panelName);
      assert.strictEqual(snap.panelHidden, false);
      assert(snap.firTooltip.some((text) => /SBAO-FIR/.test(text) && /Atlântico/.test(text)),
        `rótulo da FIR não aparece no hover: ${JSON.stringify(snap.firTooltip)}`);
    });

    await step(channel, "CTR sem classe não vira G", async () => {
      const snap = await page.evaluate(() => {
        state.airspaceClassOn = true;
        syncAirspaceClassChip();
        const read = (lat, lon, alt) => {
          updateTelemetry({
            connected: true, latitude: lat, longitude: lon,
            altitude_msl_ft: alt, groundspeed_kt: 120,
            heading_true_deg: 90, track_deg: 90, on_ground: false,
          });
          return {
            cls: document.getElementById("airspace-now-class").textContent,
            name: document.getElementById("airspace-now-name").textContent,
            note: document.getElementById("airspace-now-note").textContent,
          };
        };
        return {
          ilheusLow: read(-14.8, -39.03, 2000),
          ilheusTma: read(-14.8, -39.03, 4000),
          remote: read(-5.0, -60.0, 2000),
        };
      });
      assert.strictEqual(snap.ilheusLow.cls, "?",
        "CTR Ilhéus sem classe AIP não pode ser rotulado como G");
      assert(/CTR.*Ilh/.test(snap.ilheusLow.name), snap.ilheusLow.name);
      assert(/publicada/i.test(snap.ilheusLow.note), snap.ilheusLow.note);
      assert.strictEqual(snap.ilheusTma.cls, "D",
        "acima do teto do CTR, o TMA Ilhéus deve assumir a classe D");
      assert(/TMA.*Ilh/.test(snap.ilheusTma.name), snap.ilheusTma.name);
      assert.strictEqual(snap.remote.cls, "G",
        "fora de área controlada abaixo de FL145 a FIR continua G");
      assert(/FIR/.test(snap.remote.name), snap.remote.name);
    });

    await step(channel, "Filtro por tipo redesenha e volta ao padrão", async () => {
      await page.locator("#map-layers [data-airspace-filter-gear]").click();
      await page.waitForFunction(() => !!document.getElementById("airspace-filter-pop"),
        null, { timeout: 5000 });
      const before = await page.evaluate(() => airspaceBR.contexts.map.rendered);
      await page.locator('#airspace-filter-pop input[data-airspace-type="TMA"]').uncheck();
      await page.waitForFunction(() => !airspaceBR.types.has("TMA"), null, { timeout: 5000 });
      await page.waitForTimeout(500);
      const after = await page.evaluate(() => airspaceBR.contexts.map.rendered);
      assert(after < before, "desligar TMA não reduziu os polígonos");
      await page.locator('#airspace-filter-pop input[data-airspace-type="TMA"]').check();
      await page.waitForFunction(() => airspaceBR.types.has("TMA"), null, { timeout: 5000 });
      await page.keyboard.press("Escape");
    });

    await step(channel, "Mapa do Plano usa a mesma camada", async () => {
      await page.evaluate(() => navigate("#/plano-voo"));
      await page.waitForTimeout(6000);
      await page.evaluate(() => { if (routeMap) routeMap.setView([-15.78, -47.93], 5); });
      await page.waitForTimeout(800);
      const dock = page.locator('#plan-map-toolbar [data-maptool-toggle="plan"]');
      if (await dock.getAttribute("aria-expanded") !== "true") await dock.click();
      if (!(await page.evaluate(() => planLayerManager.prefs.layers.airspace))) {
        await page.click('#plan-map-toolbar [data-plan-layer="airspace"]');
      }
      await page.waitForFunction(() => {
        const ctx = airspaceBR.contexts.plan;
        return ctx && ctx.enabled && ctx.rendered > 0 &&
          ctx.group.getLayers().length > 0;
      }, null, { timeout: 20000 });
      const snap = await page.evaluate(() => ({
        chip: document.querySelector('#plan-map-toolbar [data-plan-layer="airspace"]')
          .classList.contains("on"),
        pref: planLayerManager.prefs.layers.airspace,
        rendered: airspaceBR.contexts.plan.rendered,
        gear: !!document.querySelector('#plan-map-toolbar [data-airspace-filter-gear]'),
      }));
      assert.strictEqual(snap.chip, true);
      assert.strictEqual(snap.pref, true);
      assert(snap.rendered > 0, "espaços aéreos não desenhados no Plano");
      assert.strictEqual(snap.gear, true);
    });

    assert.deepStrictEqual(errors, [], `erros de console [${channel}]: ${JSON.stringify(errors)}`);
  } finally {
    await browser.close();
    // O app persiste as preferências ao descarregar a página; só dá para
    // devolver a configuração original depois que o navegador fecha.
    const res = await fetch(new URL("/api/config", startUrl), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ map: originalMap }),
    });
    assert(res.ok, `não foi possível restaurar config.json (${res.status})`);
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: snapshot tipificado, chips e filtro.");
  for (const channel of channels) await runChannel(channel);
  const failed = results.filter((r) => !r.ok);
  const out = path.join(ROOT, "tests", "airspace_layer.results.json");
  fs.writeFileSync(out, JSON.stringify(results, null, 2) + "\n");
  console.log(`OK: ${results.length - failed.length}/${results.length} verificações. Resultado salvo em ${out}`);
  if (failed.length) process.exitCode = 1;
})().catch((e) => {
  console.error(String(e && e.stack ? e.stack : e));
  process.exitCode = 1;
});
