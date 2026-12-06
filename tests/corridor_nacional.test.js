// Cobertura nacional dos vetores oficiais DECEA/AISWEB instalados no Autoroute.
// Roda sem Playwright: `node tests/corridor_nacional.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const vectors = fs.readFileSync(path.join(root, "simnav", "static", "corridor_vectors.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(condition, message, got, exp) {
  assert.ok(condition, message + (condition ? "" : ` (got ${JSON.stringify(got)}, exp ${JSON.stringify(exp)})`));
  checks += 1;
}

const marker = "window.CORRIDOR_VECTOR_CHARTS = ";
const start = vectors.indexOf(marker) + marker.length;
const charts = JSON.parse(vectors.slice(start, vectors.lastIndexOf("];") + 1));
const byKey = Object.fromEntries(charts.map((c) => [c.key, c]));

ok(charts.length === 26, "devem existir 26 catálogos oficiais", charts.length, 26);
ok(new Set(charts.map((c) => c.key)).size === 26, "as chaves dos catálogos devem ser únicas");
ok(charts.filter((c) => /_REA_/.test(c.wfs)).length === 23,
  "23 folhas REA oficiais", charts.filter((c) => /_REA_/.test(c.wfs)).length, 23);
ok(charts.filter((c) => /_REH_/.test(c.wfs)).length === 3,
  "3 folhas REH oficiais", charts.filter((c) => /_REH_/.test(c.wfs)).length, 3);

const expected = {
  ANAPOLIS: "ICA:CV_REA_XN_ANAPOLIS", SAO_PAULO: "ICA:CV_REA_XP1_SAO_PAULO",
  SAO_PAULO_REH: "ICA:CV_REH_XP_SAO_PAULO", PARINTINS: "ICA:CV_REA_PI_PARINTINS",
  TABATINGA: "ICA:CV_REA_WA_TABATINGA", BELEM: "ICA:CV_REA_WB_BELEM",
  RECIFE: "ICA:CV_REA_WF_RECIFE", CAMPO_GRANDE: "ICA:CV_REA_WG_CAMPO_GRANDE",
  RIO_DE_JANEIRO: "ICA:CV_REA_WJ1_RIO_DE_JANEIRO", PORTO_SEGURO: "ICA:CV_REA_WK_PORTO_SEGURO",
  MANAUS: "ICA:CV_REA_WN_MANAUS", PORTO_ALEGRE: "ICA:CV_REA_WP1_PORTO_ALEGRE",
  BRASILIA: "ICA:CV_REA_WR_BRASILIA", SAO_LUIS: "ICA:CV_REA_WS_SAO_LUIS",
  SANTAREM: "ICA:CV_REA_WX_SANTAREM", CUIABA: "ICA:CV_REA_WY_CUIABA",
  FORTALEZA: "ICA:CV_REA_WZ_FORTALEZA", FLORIANOPOLIS: "ICA:CV_REA_XF_FLORIANOPOLIS",
  MACAPA: "ICA:CV_REA_XK_MACAPA", LONDRINA: "ICA:CV_REA_XO_LONDRINA",
  RIBEIRAO_PRETO: "ICA:CV_REA_XQ_RIBEIRAO_PRETO", VITORIA: "ICA:CV_REA_XR_VITORIA",
  SALVADOR: "ICA:CV_REA_XS_SALVADOR", NATAL: "ICA:CV_REA_XT_NATAL",
  RIO_DE_JANEIRO_REH: "ICA:CV_REH_WJ2_RIO_DE_JANEIRO",
  VITORIA_REH: "ICA:CV_REH_XR_VITORIA",
};
for (const [key, wfs] of Object.entries(expected)) {
  ok(byKey[key] && byKey[key].wfs === wfs,
    `catálogo ${key} aponta para o WFS oficial ${wfs}`, byKey[key] && byKey[key].wfs, wfs);
}

// Portão ≠ posição visual. A lista `gates` é a classificação publicada; o
// restante do grafo (Capivari, Atibaia, Través Americana...) é posição visual.
const normGate = (value) => String(value || "").normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "").toUpperCase().replace(/[^A-Z0-9]+/g, " ").trim();
const spGates = new Set((byKey.SAO_PAULO.gates || []).map(normGate));
for (const name of ["DUTRA", "ANHANGUERA", "PARQUE DO CARMO", "PENTEADO",
  "RAPOSO", "ITAQUERA", "ESCOLA PM", "LAGOA", "ESTADIO"]) {
  ok(spGates.has(name), `XP1-SAO PAULO: ${name} é portão publicado`, [...spGates], name);
}
for (const name of ["CAPIVARI", "ATIBAIA", "TRAVES AMERICANA", "TRAVES JARINU",
  "PERUS", "TOBIAS", "TRAVES AMPARO"]) {
  ok(!spGates.has(name), `XP1-SAO PAULO: ${name} é posição visual, não portão`, [...spGates], name);
}
ok(byKey.SAO_PAULO.features.every((f) => f.g === /^Portão\b/i.test(String(f.n || ""))),
  "g:true continua reservado às linhas 'Portão ...' do WFS");
ok(!byKey.SAO_PAULO.features.some((f) => f.g && !f.b && /Través Americana|Capivari|Atibaia/i.test(f.n || "")),
  "o conversor não pode criar portão sintético para um fixo de trecho");
const rehGates = new Set((byKey.SAO_PAULO_REH.gates || []).map(normGate));
for (const name of ["DUMONT", "LUZ", "MEMORIAL", "PORTUGUESA", "ENTRONCAMENTO"]) {
  ok(rehGates.has(name), `REH XP-SAO PAULO: ${name} é portão publicado`, [...rehGates], name);
}
ok(!rehGates.has("PIRATININGA") && !rehGates.has("BRAS"),
  "REH XP-SAO PAULO: Piratininga/Brás são posições visuais", [...rehGates]);

// Camada WMS publicada no GetCapabilities oficial (33 CCV REA/REH).
const wmsLayers = new Set([
  "ICA:CCV_REA_CY_CUIABA", "ICA:CCV_REA_PI-PARINTINS", "ICA:CCV_REA_WA_TABATINGA",
  "ICA:CCV_REA_WB_BELEM", "ICA:CCV_REA_WF_RECIFE", "ICA:CCV_REA_WG_CAMPO_GRANDE",
  "ICA:CCV_REA_WH_BELO_HORIZONTE", "ICA:CCV_REA_WJ1_RIO_DE_JANEIRO",
  "ICA:CCV_REA_WK_PORTO_SEGURO", "ICA:CCV_REA_WN2_MANAUS", "ICA:CCV_REA_WP_PORTO_ALEGRE",
  "ICA:CCV_REA_WR_BRASILIA", "ICA:CCV_REA_WS_SAO_LUIS", "ICA:CCV_REA_WX_SANTAREM",
  "ICA:CCV_REA_WZ_FORTALEZA", "ICA:CCV_REA_XF_FLORIANOPOLIS", "ICA:CCV_REA_XK_MACAPA",
  "ICA:CCV_REA_XN-ANAPOLIS", "ICA:CCV_REA_XP1_SAO_PAULO", "ICA:CCV_REA_XP2_SAO_PAULO",
  "ICA:CCV_REA_XR_VITORIA", "ICA:CCV_REA_XS_SALVADOR", "ICA:CCV_REA_XT_NATAL",
  "ICA:CCV_REH_WH_BELO_HORIZONTE", "ICA:CCV_REH_WJ1_CABO_FRIO",
  "ICA:CCV_REH_WJ2_RIO_DE_JANEIRO", "ICA:CCV_REH_WJ3_RIO_DE_JANEIRO",
  "ICA:CCV_REH_XP1_SAO_JOSE_DOS_CAMPOS", "ICA:CCV_REH_XP1_SOROCABA",
  "ICA:CCV_REH_XP2_CAMPINAS", "ICA:CCV_REH_XP2_SAO_PAULO",
  "ICA:CCV_REH_XP2_SAO_PAULO_1", "ICA:CCV_REH_XP2_SAO_PAULO_2",
]);
for (const c of charts) {
  ok(c.layer === null || wmsLayers.has(c.layer),
    `camada WMS de ${c.key} existe no GetCapabilities`, c.layer, "publicada ou null");
}
ok(byKey.VITORIA_REH.layer === null,
  "REH XR-VITÓRIA não tem WMS CCV publicada: layer fica null, sem inventar nome",
  byKey.VITORIA_REH.layer, null);
ok(byKey.LONDRINA.layer === null && byKey.RIBEIRAO_PRETO.layer === null,
  "XO-LONDRINA e XQ-RIBEIRAO PRETO têm vetor WFS, mas não têm WMS CCV publicada",
  [byKey.LONDRINA.layer, byKey.RIBEIRAO_PRETO.layer], [null, null]);
ok(vectors.includes("XO-LONDRINA e XQ-RIBEIRAO PRETO nao tem camada WMS CCV"),
  "as ausências de WMS devem estar documentadas no arquivo");

// Metadados e integridade: nada é deduzido pelo aplicativo.
for (const c of charts) {
  ok(/^\d{4}-\d{2}-\d{2}$/.test(c.effective), `${c.key} com vigência publicada`, c.effective, "YYYY-MM-DD");
  ok(typeof c.identifier === "string" && c.features.length > 0,
    `${c.key} com identificador e feições`);
  ok(Array.isArray(c.bbox) && c.bbox.length === 4 && c.bbox.every(Number.isFinite) &&
     c.bbox[0] < c.bbox[2] && c.bbox[1] < c.bbox[3],
    `${c.key} com bbox válido`, c.bbox, "4 números");
  for (const f of c.features) {
    for (const pair of [f.a, f.b]) {
      if (pair) ok(pair.length === 2 && pair[0] >= -34 && pair[0] <= 6 &&
        pair[1] >= -75 && pair[1] <= -33,
        `${c.key} com coordenada dentro do Brasil`, pair, "lat/lon reais");
    }
    for (const k of ["br", "rb"]) {
      if (f[k] != null) ok(f[k] >= 0 && f[k] <= 360, `${c.key} com rumo publicado`, f[k], "0..360");
    }
    if (f.w != null) ok(f.w > 0, `${c.key} com semi-largura publicada`, f.w, "> 0");
  }
}

// Detecção da terminal pelos aeroportos, com as 26 folhas carregadas.
function contains(bbox, lat, lon, pad) {
  return lon >= bbox[0] - pad && lon <= bbox[2] + pad &&
         lat >= bbox[1] - pad && lat <= bbox[3] + pad;
}
function score(bbox, lat, lon) {
  return contains(bbox, lat, lon, 0) ? 2 : (contains(bbox, lat, lon, 0.25) ? 1 : 0);
}
function detect(lat, lon, rotary) {
  let best = null, bestScore = 0, bestArea = Infinity;
  charts.forEach((c, i) => {
    if (/_REH_/.test(c.wfs) !== !!rotary) return;
    const s = score(c.bbox, lat, lon) * 2;
    const area = (c.bbox[2] - c.bbox[0]) * (c.bbox[3] - c.bbox[1]);
    if (s > bestScore || (s === bestScore && s > 0 && area < bestArea)) {
      best = c.key; bestScore = s; bestArea = area;
    }
  });
  return best;
}
const airports = [
  ["BRASILIA", -15.8697, -47.9208, false],
  ["SAO_PAULO", -23.6261, -46.6565, false],
  ["ANAPOLIS", -16.632, -49.2207, false],
  ["CAMPO_GRANDE", -20.469, -54.669, false],
  ["RIO_DE_JANEIRO", -22.809, -43.251, false],
  ["VITORIA", -20.259, -40.289, false],
  ["SALVADOR", -12.911, -38.321, false],
  ["FORTALEZA", -3.775, -38.532, false],
  ["MANAUS", -3.036, -60.050, false],
  ["CUIABA", -15.605, -56.104, false],
  ["SAO_PAULO_REH", -23.6261, -46.6565, true],
  ["RIO_DE_JANEIRO_REH", -22.809, -43.251, true],
];
for (const [expectedKey, lat, lon, rotary] of airports) {
  ok(detect(lat, lon, rotary) === expectedKey,
    `origem/destino em ${expectedKey} deve selecionar essa folha`,
    detect(lat, lon, rotary), expectedKey);
}
ok(detect(-25.532, -49.169, false) === null,
  "aeroporto sem folha publicada (Curitiba) não pode cair em bbox inventada",
  detect(-25.532, -49.169, false), null);

// O WFS oficial do REH WJ2-Rio não publica rumo em nenhum dos 111 trechos.
// O conversor preserva o vazio: nenhum rumo é deduzido das coordenadas e o
// Autoroute não inventa caminho para essa folha (consulta/clique continuam).
const wj2 = byKey.RIO_DE_JANEIRO_REH;
const wj2Tracks = wj2.features.filter((f) => f.b);
ok(wj2Tracks.length === 111, "REH WJ2-Rio deve ter 111 trechos oficiais", wj2Tracks.length, 111);
ok(wj2Tracks.every((f) => f.br == null && f.rb == null),
  "REH WJ2-Rio não tem rumo publicado em nenhum sentido: nada pode ser inventado");
ok(charts.filter((c) => c.features.filter((f) => f.b && f.br == null && f.rb == null).length ===
  c.features.filter((f) => f.b).length).map((c) => c.key).join(",") === "RIO_DE_JANEIRO_REH",
  "nenhuma outra folha pode ficar sem rumo publicado em todos os trechos");

ok(html.includes("corridor_vectors.js?v=20261125painel30&amp;reh1&amp;nacional1&amp;gates1"),
  "cache-bust do arquivo vetorial deve subir com a cobertura nacional");
ok(vectors.includes("Cobertura nacional: 23 folhas REA + 3 folhas REH"),
  "o cabeçalho deve declarar a cobertura nacional");

console.log(`${checks} verificações OK`);
