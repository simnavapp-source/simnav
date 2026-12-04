// Descoberta automática de X-Plane/MSFS e respeito ao caminho manual.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

function extract(name) {
  let start = app.indexOf("function " + name + "(");
  assert.ok(start >= 0, "função " + name + " não encontrada");
  if (start >= 6 && app.slice(start - 6, start) === "async ") start -= 6;
  let i = app.indexOf("{", start), depth = 0;
  for (; i < app.length; i += 1) {
    if (app[i] === "{") depth += 1;
    else if (app[i] === "}") {
      depth -= 1;
      if (depth === 0) return app.slice(start, i + 1);
    }
  }
  throw new Error("função " + name + " não foi fechada");
}

let htmlChecks = 0;
function htmlHas(needle) {
  assert.ok(html.includes(needle), "index.html deveria conter: " + needle);
  htmlChecks += 1;
}
htmlHas('id="cfg-sim-detect"');
htmlHas('id="cfg-sim-detect-warning"');
htmlHas("Detectar novamente");
htmlHas("automático</span>");
htmlHas("simdetect1");

const els = {};
function el(id, value) {
  const classes = {};
  els[id] = {
    value: value || "",
    textContent: "",
    innerHTML: "",
    classList: { toggle: (name, on) => { classes[name] = !!on; } },
    classes,
  };
  return els[id];
}
el("cfg-sim-detect");
el("cfg-sim-detect-title");
el("cfg-sim-detect-detail");
el("cfg-sim-detect-warning");
el("n-root", "antigo");
el("n-custom", "antigo");
el("n-apt", "antigo");

const ctx = {
  String, Array, Boolean, Set, console,
  document: { getElementById: (id) => els[id] || null },
  $: (id) => els[id] || null,
  escHtml: (v) => String(v),
  showActionToast: () => {},
  api: async (url) => { ctx.urls.push(url); return ctx.response; },
  cfgState: { manualNavPaths: true },
  manualNavPathIds: new Set(["n-root"]),
  MANUAL_NAV_PATH_IDS: new Set(["n-root", "n-custom", "n-apt"]),
  urls: [],
  response: null,
};
vm.createContext(ctx);
vm.runInContext([extract("renderSimulatorDetection"),
  extract("refreshSimulatorDetection")].join("\n"), ctx);

const noSim = {
  found: false,
  message: "Nenhum simulador instalado foi encontrado. Importe a base de navegação.",
  warning: "",
  xplane: {},
  msfs: { versions: [] },
};
ctx.renderSimulatorDetection(noSim);
assert.strictEqual(els["cfg-sim-detect-title"].textContent, "Nenhum simulador detectado");
assert.ok(els["cfg-sim-detect-detail"].innerHTML.includes("Nenhum simulador instalado"));
assert.strictEqual(els["cfg-sim-detect"].classes["is-warning"], true);
assert.strictEqual(els["cfg-sim-detect-warning"].classes["hidden"], true);

const discovered = {
  found: true,
  message: "Base BGL da Navigraph convertida automaticamente",
  warning: "",
  xplane: { xplane_root: "E:\\XPlane", apt_dat_path: "E:\\XPlane\\apt.dat" },
  msfs: { cycle: "2612", versions: [] },
  navdata: {
    custom_data_path: "E:\\XPlane\\Custom Data",
    bgl_paths: ["C:\\Community\\navigraph-navdata-base"],
  },
};
ctx.response = discovered;
ctx.cfgState.manualNavPaths = true;
ctx.manualNavPathIds.add("n-root");
(async () => {
  await ctx.refreshSimulatorDetection({ apply: true });
  assert.strictEqual(els["n-root"].value, "antigo", "caminho manual não pode ser sobrescrito");
  assert.ok(ctx.urls.includes("/api/simulators/discover"));

  await ctx.refreshSimulatorDetection({ force: true });
  assert.ok(ctx.urls.some((url) => url.includes("force=1")),
    "detecção explícita deve ignorar os caminhos salvos");
  assert.strictEqual(els["n-root"].value, "E:\\XPlane");
  assert.strictEqual(els["n-custom"].value, "E:\\XPlane\\Custom Data");
  assert.strictEqual(els["n-apt"].value, "E:\\XPlane\\apt.dat");
  assert.strictEqual(ctx.cfgState.manualNavPaths, false);
  assert.strictEqual(ctx.manualNavPathIds.size, 0);
  assert.ok(els["cfg-sim-detect-detail"].innerHTML.includes("Base BGL em uso"));

  assert.ok(app.includes('manual_paths: v.manualNavPaths'),
    "salvamento deve registrar se os caminhos são manuais");
  console.log("simulator_detection: ok (" + htmlChecks + " checks de HTML)");
})().catch((e) => { console.error(e); process.exit(1); });
