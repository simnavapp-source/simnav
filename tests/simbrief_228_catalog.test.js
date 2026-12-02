// Varredura dos 228 airframes públicos do SimBrief e da derivação de TAS/fpm.
// Uso: SIMNAV_CHANNELS=chrome node tests/simbrief_228_catalog.test.js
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

const ROOT = path.resolve(__dirname, "..");
const startUrl = process.env.SIMNAV_URL || "http://127.0.0.1:8000/?v=simbrief-228#/config";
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
  const catalogPath = path.join(ROOT, "simnav/static/simbrief_airframes_public.json");
  const catalog = JSON.parse(fs.readFileSync(catalogPath, "utf8"));
  const generator = fs.readFileSync(path.join(ROOT, "tools/build_simbrief_catalog.py"), "utf8");
  const audit = fs.readFileSync(path.join(ROOT, "SIMBRIEF_228_AUDITORIA.md"), "utf8");

  assert(app.includes('const SIMBRIEF_LOCAL_CATALOG_URL = "simbrief_airframes_public.json"') &&
    app.includes("function normalizeSimbriefPayload(data, now, offline)") &&
    app.includes("function tasFromMach(mach, altFt)") &&
    app.includes("function tasFromKias(kias, altFt)") &&
    app.includes("function gradientFpm(ktas)") &&
    app.includes("function simbriefProfileValue(rec, phase, fallbackKt)") &&
    app.includes("function normalizedCeilingFt(value)") &&
    app.includes("function specSetCeiling(spec, value, source, derived)"),
  "a cópia local, a conversão ISA/gradiente e a trava de teto não estão implementadas");
  assert.strictEqual(catalog.count, 228, "o catálogo local deve conter os 228 airframes públicos");
  assert.strictEqual(Object.keys(catalog.byCode).length, 228);
  assert(catalog.source === "https://www.simbrief.com/api/inputs.airframes.json");
  assert(generator.includes("SAFE_OPTION_KEYS") && generator.includes("airframe_id") &&
    generator.includes("opt.reg") === false && generator.includes("opt.fin") === false,
  "o gerador precisa usar somente a airframe padrão e a lista de campos permitidos");
  assert(audit.includes("Avião por avião") && audit.includes("228"), "a auditoria por aeronave não foi gerada");
  const forbidden = ["reg", "fin", "selcal", "hexcode", "registration", "user_id"];
  Object.values(catalog.byCode).forEach((rec) => {
    forbidden.forEach((key) => assert(!Object.prototype.hasOwnProperty.call(rec, key),
      `dado pessoal ${key} no airframe ${rec.icao}`));
  });
}

async function runChannel(channel) {
  let browser;
  try {
    browser = await chromium.launch({ channel, headless: true });
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    const catalogRaw = fs.readFileSync(path.join(ROOT, "simnav/static/simbrief_airframes_public.json"), "utf8");
    const codes = Object.keys(JSON.parse(catalogRaw).byCode);

    await page.route("**/*", async (route) => {
      const url = route.request().url();
      if (url.includes("simbrief_airframes_public.json")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: catalogRaw });
      }
      if (url.includes("simbrief.com/") || url.includes("wikipedia.org/") ||
          url.includes("githubusercontent.com") || url.includes("aerofly-data")) {
        return route.abort();
      }
      if (url.startsWith("http://127.0.0.1:8000")) return route.continue();
      return route.abort();
    });

    await step(channel, "catálogo local carrega os 228 tipos sem rede", async () => {
      await page.goto(startUrl, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof searchAircraftByIcao === "function" &&
        typeof cfgState !== "undefined" && cfgState.loaded === true, null, { timeout: 30000 });
      const info = await page.evaluate(async () => {
        const sb = await loadSimbriefCatalog();
        return { count: Object.keys(sb.byCode || {}).length, offline: sb.offline,
          date: sb.catalogDate || "", source: sb.source || "" };
      });
      assert.strictEqual(info.count, 228, `catálogo com ${info.count} tipos`);
      assert.strictEqual(info.offline, true, "o catálogo local deve ser marcado como offline");
      assert(info.date && info.source, "fonte/data do catálogo ausentes");
    });

    await step(channel, "sinônimos proxy não sobrescrevem o tipo e carga zero não é publicada", async () => {
      const out = await page.evaluate(() => {
        const spec = emptySpec("AT75", "teste");
        Object.assign(spec, {
          name: "72-500", manufacturer: "ATR", description: "L2T",
          emptyKg: 13600, mzfwKg: 20000,
        });
        const expected = { icao: "AT75", name: "72-500", manufacturer: "ATR", description: "L2T" };
        mergeOpenapSpec(spec, {
          aircraft: "Embraer ERJ145 (LR)", lookup_file: "e145",
          oew: 12110, mtow: 22000, ceiling: 11300,
          cruise: { height: 11000, mach: 0.72 }, pax: { max: 50, high: 50 },
        }, expected);
        mergeWrapSpec(spec, {
          lookup_file: "e190", cl_v_cas_const: 140, cl_vs_avg_cas_const: 8.93, cr_h_mean: 11.05,
        }, expected);
        // SimBrief publica maxcargo=false quando não há valor: não pode virar 0.
        specFill(spec, "maxCargoKg", false);
        finalizeSpec(spec);
        return {
          emptyKg: spec.emptyKg, ceilingFt: spec.ceilingFt, cruiseAltFt: spec.cruiseAltFt,
          capacity: spec.capacity, climbKt: spec.climbKt, maxCargoKg: spec.maxCargoKg, raw: spec.raw,
        };
      });
      assert.strictEqual(out.emptyKg, 13600, "OEW do ERJ145 entrou no ATR");
      assert(out.ceilingFt == null && out.cruiseAltFt == null, "teto/altitude do proxy entraram no ATR");
      assert(out.capacity == null, "lotação do proxy entrou no ATR");
      assert(out.climbKt == null, "velocidade de subida do proxy entrou no ATR");
      assert.strictEqual(out.maxCargoKg, 6400, "a carga deve ser derivada de MZFW − OEW");
      assert(out.raw.openap_rejected_source.includes("e145"), "a rejeição do OpenAP não foi registrada");
      assert(out.raw.wrap_rejected_source.includes("e190"), "a rejeição do WRAP não foi registrada");
      assert(out.raw.cargo_derivado.includes("6400 kg"), "a derivação da carga não foi registrada");
    });

    await step(channel, "teto máximo publicado e trava de conversão métrica prevalecem", async () => {
      const out = await page.evaluate(() => {
        const glex = specFromCatalogRow("GLEX", {
          name: "Global Express", service_ceiling: "41000", absolute_ceiling: "51000",
        });
        const glf6 = emptySpec("GLF6", "teste");
        specSetCeiling(glf6, 16000 * 3.280839895, "OpenAP 16000 m (conversão)", true);
        const derived = glf6.ceilingFt;
        const derivedNote = glf6.raw.ceiling_travado;
        const kindAfterOpenap = glf6.raw.ceiling_kind;
        specSetCeiling(glf6, 51000, "SimBrief catálogo público (sem login)", false);
        return {
          glex: {
            ceilingFt: glex.ceilingFt, source: glex.raw.ceiling_source || "",
            note: glex.raw.service_ceiling_note || "",
          },
          glf6: {
            derived, derivedNote, kindAfterOpenap, ceilingFt: glf6.ceilingFt,
            source: glf6.raw.ceiling_source || "",
          },
        };
      });
      assert.strictEqual(out.glex.ceilingFt, 51000, "GLEX deve usar o teto máximo publicado");
      assert(/teto máximo publicado/.test(out.glex.source), out.glex.source);
      assert(/51000 ft/.test(out.glex.note), out.glex.note);
      assert.strictEqual(out.glf6.derived, 52000, "conversão de 16.000 m não pode virar 52.493,4 ft");
      assert(out.glf6.kindAfterOpenap === "derivado", "a conversão precisa ser marcada como derivada");
      assert(/52000 ft/.test(out.glf6.derivedNote), out.glf6.derivedNote);
      assert.strictEqual(out.glf6.ceilingFt, 51000, "SimBrief publicado deve substituir a conversão");
      assert(/SimBrief/.test(out.glf6.source), out.glf6.source);
    });

    let sweep = [];
    await step(channel, "varredura de todos os 228 com velocidade, subida, descida e pesos", async () => {
      sweep = await page.evaluate(async (allCodes) => {
        const fields = ["cruiseKt", "climbKt", "climbFpm", "descentKt", "descentFpm",
          "cruiseAltFt", "fuelFlowKgH", "ceilingFt", "capacity", "emptyKg", "mtowKg",
          "fuelKg", "maxCargoKg", "paxWgtKg", "bagWgtKg", "diversionNm", "rangeNm"];
        const out = [];
        for (const icao of allCodes) {
          const spec = (await searchAircraftByIcao(icao))[0];
          if (!spec) { out.push({ icao, found: false }); continue; }
          const row = { icao, found: true, name: spec.name };
          fields.forEach((k) => { row[k] = spec[k]; });
          row.rawKeys = Object.keys(spec.raw || {});
          row.speedRaw = (spec.raw || {}).simbrief_speed_raw || "";
          row.descentFpmRaw = (spec.raw || {}).simbrief_descent_fpm || "";
          row.catalogDate = (spec.raw || {}).simbrief_catalog_date || "";
          out.push(row);
        }
        return out;
      }, codes);
      assert.strictEqual(sweep.length, 228);
      const notFound = sweep.filter((r) => !r.found).map((r) => r.icao);
      assert.deepStrictEqual(notFound, [], `ICAO sem ficha: ${notFound.join(", ")}`);
      const fields = ["cruiseKt", "climbKt", "climbFpm", "descentKt", "descentFpm",
        "cruiseAltFt", "fuelFlowKgH", "ceilingFt", "capacity", "emptyKg", "mtowKg",
        "fuelKg", "paxWgtKg", "bagWgtKg", "diversionNm"];
      fields.forEach((key) => {
        const blank = sweep.filter((r) => !(r[key] > 0)).map((r) => r.icao);
        assert.deepStrictEqual(blank, [], `${key} em branco: ${blank.join(", ")}`);
      });
      sweep.forEach((r) => {
        assert(r.rawKeys.includes("simbrief_catalog_source"), `${r.icao} sem fonte do catálogo`);
        assert(r.rawKeys.includes("simbrief_catalog_date"), `${r.icao} sem data do catálogo`);
        assert(r.rawKeys.includes("simbrief_speed_raw"), `${r.icao} sem velocidade publicada`);
        assert(r.catalogDate, `${r.icao} sem data de consulta`);
        ["reg", "fin", "selcal", "hexcode", "airframe_registration"].forEach((key) => {
          assert(!r.rawKeys.includes(key), `${r.icao} expôs dado pessoal ${key}`);
        });
      });
    });

    await step(channel, "Global 6000, G650 e ATR 75 usam dados publicados com derivação registrada", async () => {
      const glex = sweep.find((r) => r.icao === "GLEX");
      const glf6 = sweep.find((r) => r.icao === "GLF6");
      const at75 = sweep.find((r) => r.icao === "AT75");
      assert(glex && glf6 && at75);
      assert.strictEqual(glex.speedRaw, "Mach 0.85");
      assert(glex.rawKeys.includes("simbrief_speed_basis"));
      assert.strictEqual(glex.ceilingFt, 51000, `teto GLEX = ${glex.ceilingFt}`);
      assert.strictEqual(glf6.ceilingFt, 51000, `teto GLF6 = ${glf6.ceilingFt}`);
      [glex, glf6].forEach((r) => {
        assert(r.maxCargoKg > 0, `${r.icao} com carga zero`);
        assert(r.rawKeys.includes("cargo_derivado"), `${r.icao} sem origem da carga`);
      });
      assert.strictEqual(at75.speedRaw, "240 KIAS");
      assert(at75.cruiseKt > 260 && at75.cruiseKt < 300, `TAS ATR 75 = ${at75.cruiseKt}`);
      assert(at75.cruiseAltFt === 10000, `referência ISA indevida: ${at75.cruiseAltFt} ft`);
      assert(at75.maxCargoKg > 0, "a carga do ATR 75 não pode ser zero");
      assert(at75.rawKeys.includes("cargo_derivado"), "a carga derivada não foi registrada");
      assert.strictEqual(at75.descentFpm, 1500, "o FPM publicado do ATR 75 deve prevalecer");
      assert(/publicado no perfil de descida/.test(at75.descentFpmRaw), at75.descentFpmRaw);
      assert.strictEqual(at75.rangeNm, 772, `alcance publicado do ATR 72-500 = ${at75.rangeNm} NM`);
      assert(at75.rawKeys.includes("wikitable_range_nm"), "a tabela ATR não foi registrada na ficha");
      assert(at75.rawKeys.includes("wikitable_divergence"), "a divergência 275 kt × 279 kt deve ficar registrada");
    });

    await step(channel, "o alcance publicado limita o traslado do ATR 75", async () => {
      const out = await page.evaluate(() => {
        const perfil = {
          nome: "ATR 72-500", icao: "AT75",
          combustivel: { capacidade: 5000, capacidadeKg: 5000, autonomiaNm: null,
            contingenciaPct: 0, rangePublicadoNm: null },
          cruzeiro: { ktas: 279, consumoHora: 635, altitudeFt: 10000 },
          subida: {}, descida: {}, operacoes: { minRunwayFt: 4300, surfaces: ["paved"] },
        };
        const tabela = publishedFerryRange(perfil);
        const autonomia = ferryAutonomyForProfile(perfil);
        const comDeclarada = ferryAutonomyForProfile({ ...perfil,
          combustivel: { ...perfil.combustivel, autonomiaNm: 300 } });
        return { tabela, autonomia, comDeclarada };
      });
      assert.strictEqual(out.tabela.nm, 772, "a tabela ATR deve fornecer 772 NM");
      assert.strictEqual(out.autonomia, 772, "o traslado não pode passar do alcance publicado");
      assert.strictEqual(out.comDeclarada, 300, "a autonomia declarada pelo usuário continua soberana");
    });

  } finally {
    if (browser) await browser.close();
  }
}

(async () => {
  checkSource();
  console.log("OK  Código-fonte: catálogo local, 228 airframes, ISA/gradiente e auditoria sem dados pessoais.");
  for (const channel of channels) await runChannel(channel);
  console.log(`OK: ${results.length}/${results.length} verificações.`);
  fs.writeFileSync(path.join(ROOT, "tests/simbrief_228_catalog.results.json"),
    JSON.stringify(results, null, 2));
})().catch((e) => { console.error(e); process.exitCode = 1; });
