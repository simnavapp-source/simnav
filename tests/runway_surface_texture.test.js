// Texturas de pavimento no desenho da pista (Pesquisar > aeroporto).
// Cobre três coisas: o agrupamento dos códigos crus do OurAirports, a presença
// dos arquivos normalizados e a ligação do app.js com esses arquivos.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const assetDir = path.join(root, "simnav", "static", "assets", "surfaces");
const manifestPath = path.join(assetDir, "surface-textures.json");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

function slice(startMark, endMark) {
  const start = app.indexOf(startMark);
  const end = app.indexOf(endMark, start + 1);
  assert.ok(start >= 0 && end > start, `trecho não encontrado: ${startMark}`);
  return app.slice(start, end);
}

// ---------- agrupamento dos códigos ----------
const block = slice("const RUNWAY_SURFACE_LABELS =", "function airportTrueHeading(");
const context = {};
vm.runInNewContext(
  block + "\n;globalThis.__f = { runwaySurfaceGroup, airportSurfaceLabel, RUNWAY_SURFACE_GROUPS };",
  context
);
const { runwaySurfaceGroup, airportSurfaceLabel, RUNWAY_SURFACE_GROUPS } = context.__f;

const cases = {
  asphalt: ["ASP", "ASPH", "ASPH-G", "ASPH/ CONC", "ASPHALT", "ASFALT", "TARMAC", "BIT"],
  concrete: ["CON", "CONC", "CONCRETE", "CONC-G", "CEMENT"],
  paved: ["PAVED", "PAVEMENT", "HARD"],
  gravel: ["GRVL", "GRAVEL", "GVL", "GRE", "GRV", "CALICHE"],
  grass: ["TURF", "GRASS", "GRS", "TURF-G", "GRASS / SOD", "GRASSED BROWN CLAY"],
  dirt: ["DIRT", "EARTH", "CLAY", "PIÇARRA", "SAIBRO", "MURRAM", "GROUND", "DIRT-G"],
  sand: ["SAND", "SAN"],
  water: ["WATER", "WAT", "WATER-E"],
  snow: ["SNOW", "SNO", "ICE"],
  other: ["MATS", "PSP", "METAL", "WOOD", "ROOF-TOP", "ALUMINUM"],
};
for (const [group, codes] of Object.entries(cases)) {
  for (const code of codes) {
    assert.strictEqual(runwaySurfaceGroup(code), group, `${code} deveria ser ${group}`);
    checks += 1;
  }
}

// Código ilegível continua no preenchimento sólido, não vira "outro".
for (const code of ["", "   ", "UNK", "N", "X", "C", "S", "G", "B", "L", "U", "UNPAVED", "TER", "PEM"]) {
  assert.strictEqual(runwaySurfaceGroup(code), "", `${JSON.stringify(code)} não deveria ter textura`);
  checks += 1;
}

// TURF-GRVL é grama com cascalho: a ordem das regras precisa manter grama.
ok(runwaySurfaceGroup("TURF-GRVL") === "grass", "TURF-GRVL deveria continuar grama");
ok(runwaySurfaceGroup("ASPH-TURF") === "asphalt", "ASPH-TURF deveria continuar asfalto");

ok(Object.keys(RUNWAY_SURFACE_GROUPS).length === 10, "precisam existir 10 grupos de textura");
ok(RUNWAY_SURFACE_GROUPS.sand.ink === "escuro" && RUNWAY_SURFACE_GROUPS.snow.ink === "escuro",
  "areia e neve precisam de tinta escura no desenho");

// ---------- rótulo legível para códigos que antes apareciam crus ----------
ok(airportSurfaceLabel("ASP") === "asfalto", "ASP deveria virar asfalto");
ok(airportSurfaceLabel("CON") === "cimento", "CON deveria virar cimento");
ok(airportSurfaceLabel("ASPH-G") === "asfalto", "ASPH-G deveria virar asfalto");
ok(airportSurfaceLabel("GRVL") === "cascalho", "GRVL deveria virar cascalho");
ok(airportSurfaceLabel("TURF-G") === "grama", "TURF-G deveria virar grama");
ok(airportSurfaceLabel("PIÇARRA") === "terra", "PIÇARRA deveria virar terra");
ok(airportSurfaceLabel("WATER") === "água", "WATER deveria virar água");
ok(airportSurfaceLabel("ZZZZ") === "zzzz", "código sem grupo continua cru em minúsculas");

// ---------- arquivos e manifesto ----------
ok(fs.existsSync(manifestPath), "manifesto surface-textures.json ausente");
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
ok(manifest.size === 512 && manifest.tile === 256, "tamanho/tile do manifesto fora do esperado");
ok(Object.keys(manifest.groups).length === 10, "manifesto precisa listar os 10 grupos");
const expected = ["asphalt", "concrete", "paved", "gravel", "grass", "dirt", "sand", "water", "snow", "other"];
for (const group of expected) {
  const entry = manifest.groups[group];
  ok(entry && entry.file === `surface-${group}.webp`, `grupo ${group} ausente no manifesto`);
  const file = path.join(assetDir, entry.file);
  ok(fs.existsSync(file), `textura ${entry.file} não existe`);
  const bytes = fs.readFileSync(file);
  ok(bytes.length === entry.bytes, `${entry.file}: tamanho diverge do manifesto`);
  ok(bytes.slice(0, 4).toString("ascii") === "RIFF" && bytes.slice(8, 12).toString("ascii") === "WEBP",
    `${entry.file} não é WebP`);
  ok(Math.abs(entry.lum - entry.target_lum) <= 3,
    `${entry.file}: luminância ${entry.lum} fora do alvo ${entry.target_lum}`);
}
const total = Object.values(manifest.groups).reduce((sum, g) => sum + g.bytes, 0);
ok(total < 1.2 * 1024 * 1024, "as texturas somam mais de 1,2 MB");

// ---------- ligação com o desenho da pista ----------
const diagram = slice("function airportRunwayDiagram(", "function airportSunTimes(");
ok(diagram.includes("runwaySurfaceGroup(r.surface)"), "desenho não consulta o grupo da superfície");
ok(diagram.includes('patternUnits="userSpaceOnUse"') && diagram.includes("assets/surfaces/surface-${group}.webp"),
  "desenho não usa a textura via <pattern>");
ok(diagram.includes('fill = textureId ? `url(#${textureId})` : "#374151"'),
  "sem textura o desenho precisa cair no preenchimento sólido");
ok(!diagram.includes("/GRASS|GRV|TURF/"), "a regra antiga de três cores precisa sair");
ok(diagram.includes("ink.main") && diagram.includes("ink.stripe") && diagram.includes("ink.center"),
  "faixas e textos precisam acompanhar a tinta clara/escura");

// O <pattern> e o retângulo ficam no mesmo <svg>: referência entre SVGs
// diferentes não é confiável no WebView.
ok(diagram.indexOf("${defs}<rect") > 0, "defs e retângulo precisam estar no mesmo svg");
ok(diagram.includes('preserveAspectRatio="xMidYMid slice"'), "a textura precisa preencher a faixa");

console.log(`runway_surface_texture: ok (${checks} verificações)`);
