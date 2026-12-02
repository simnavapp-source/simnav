// Contrato do overlay SID/STAR do mapa do Plano de Voo.
// Sem SID/STAR escolhida no plano, o mapa não pode desenhar a primeira
// saída/chegada da lista: isso criava uma linha verde na origem e uma âmbar
// tracejada no destino. O overlay só existe para o procedimento selecionado.
//
// Roda sem Playwright: `node tests/plan_procedure_overlay.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

const start = app.indexOf("const planRouteExtras = {");
const end = app.indexOf("// ---------- Etapa 7", start);
ok(start > 0 && end > start, "bloco do planRouteExtras não encontrado");

const apiCalls = [];
const drawn = [];
const group = {
  id: "procedures",
  clearCalls: 0,
  clearLayers() { this.clearCalls += 1; },
};

const procedureData = {
  UHSH: {
    found: true,
    sids: [
      { ident: "ABNA1C", runway: "13", fixes: [{ lat: 53.6, lon: 142.9 }, { lat: 53.7, lon: 143.0 }] },
      { ident: "ABNA1D", runway: "31", fixes: [{ lat: 53.4, lon: 142.8 }, { lat: 53.3, lon: 142.7 }] },
    ],
    stars: [],
  },
  UHMM: {
    found: true,
    sids: [],
    stars: [
      { ident: "BANO5F", runway: "10", fixes: [{ lat: 59.8, lon: 150.6 }, { lat: 59.7, lon: 150.5 }] },
      { ident: "BANO5G", runway: "28", fixes: [{ lat: 60.0, lon: 150.8 }, { lat: 60.1, lon: 150.9 }] },
    ],
  },
};

const context = {
  console,
  planLayerManager: {
    group(id) { return id === "procedures" ? group : null; },
    renderer() { return null; },
  },
  L: {
    polyline(coords, options) {
      const layer = {
        options,
        coords,
        bindTooltip() { return layer; },
        addTo(parent) {
          drawn.push({ coords, options, parent });
          return layer;
        },
      };
      return layer;
    },
  },
  api: async (url) => {
    apiCalls.push(url);
    const match = /[?&]icao=([^&]+)/.exec(url);
    const icao = match ? decodeURIComponent(match[1]) : "";
    return procedureData[icao] || { found: false };
  },
  safeFeature: (name, fallback, fn) => {
    try { return fn(); } catch (e) { return fallback; }
  },
  normIdent: (value) => String(value == null ? "" : value).toUpperCase().trim(),
  escHtml: (value) => String(value == null ? "" : value),
  isFiniteCoord: (lat, lon) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)),
  clearFeatureWarning: () => {},
};

vm.runInNewContext(
  app.slice(start, end) + "\n;globalThis.__extras = planRouteExtras;",
  context
);
const extras = context.__extras;
ok(!!extras && typeof extras.renderProcedures === "function", "renderProcedures ausente");

extras.attached = true;
extras.map = {};
extras.plan = null;

function setPlan({ sid = "", star = "", depRwy = "", arrRwy = "" } = {}) {
  return {
    dep: "UHSH",
    arr: "UHMM",
    saida: { sidIdent: sid, pista: depRwy },
    chegada: { starIdent: star, pista: arrRwy },
  };
}

async function renderWith(plan) {
  drawn.length = 0;
  apiCalls.length = 0;
  extras.procCache.clear();
  extras.plan = plan;
  await extras.renderProcedures();
}

(async () => {
  // 1) Plano sem SID/STAR: nenhuma linha e nenhuma consulta desnecessária.
  await renderWith(setPlan());
  ok(drawn.length === 0, "plano sem procedimento não pode desenhar SID/STAR");
  ok(apiCalls.length === 0, "plano sem procedimento não deve consultar /api/procedures");
  ok(group.clearCalls > 0, "overlay antigo precisa ser limpo mesmo sem procedimento");

  // 2) SID escolhida: só a perna SID, em teal.
  await renderWith(setPlan({ sid: "ABNA1C", depRwy: "13" }));
  ok(drawn.length === 1, "SID escolhida deve desenhar exatamente uma linha");
  ok(drawn[0] && drawn[0].options.color === "#2dd4bf",
    "SID precisa manter o teal aprovado (#2dd4bf)");
  ok(drawn[0] && !drawn[0].options.dashArray,
    "SID precisa continuar em linha contínua");

  // 3) STAR escolhida: só a perna STAR, âmbar tracejada.
  await renderWith(setPlan({ star: "BANO5F", arrRwy: "10" }));
  ok(drawn.length === 1, "STAR escolhida deve desenhar exatamente uma linha");
  ok(drawn[0] && drawn[0].options.color === "#f0a35e",
    "STAR precisa manter o âmbar aprovado (#f0a35e)");
  ok(drawn[0] && drawn[0].options.dashArray === "5 3",
    "STAR precisa continuar tracejada (5 3)");

  // 4) Ident que não existe não pode cair no primeiro item da lista.
  await renderWith(setPlan({ sid: "NAOEXISTE" }));
  ok(drawn.length === 0, "SID inexistente não pode desenhar a primeira da lista");

  // 5) SID e STAR juntas desenham as duas pernas selecionadas.
  await renderWith(setPlan({ sid: "ABNA1C", depRwy: "13", star: "BANO5F", arrRwy: "10" }));
  ok(drawn.length === 2, "SID e STAR selecionadas devem desenhar duas linhas");
  ok(drawn.some((layer) => layer.options.color === "#2dd4bf") &&
    drawn.some((layer) => layer.options.color === "#f0a35e"),
    "as duas cores aprovadas precisam estar presentes");

  console.log(`${checks} checks OK`);
})().catch((error) => {
  console.error(error && error.stack ? error.stack : error);
  process.exit(1);
});
