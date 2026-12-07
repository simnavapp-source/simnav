// Card ampliado da Pesquisar: dados locais + derivados, FIR estimada e nada inventado.
// Roda sem Playwright: `node tests/airport_search_info.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}
function slice(startMark, endMark, source = app) {
  const start = source.indexOf(startMark);
  const end = source.indexOf(endMark, start + 1);
  ok(start >= 0 && end > start, `trecho não encontrado: ${startMark}`);
  return source.slice(start, end);
}

// ---------- lógica pura extraída do app.js ----------
const helpers = slice("const NAV_FREQ_TYPES =", "function AirportInfoCard(");
const firHelpers = slice("const airportFirCache =", "function renderAirportCard(");
const context = {
  pad3: (n) => String(n).padStart(3, "0"),
  meteoSunTimes: () => ({
    sunrise: new Date("2026-11-24T01:47:00Z"),
    sunset: new Date("2026-11-24T11:28:00Z"),
  }),
};
vm.runInNewContext(
  helpers + "\n" + firHelpers + "\n;globalThis.__f = { airportSurfaceLabel, airportTrueHeading, airportMagHeading, airportRunwayClosed, airportLargestRunway, airportSunTimes, airportFacilities, airportFirRingContains, airportFirGeometryContains };",
  context
);
const {
  airportSurfaceLabel, airportTrueHeading, airportMagHeading, airportRunwayClosed, airportLargestRunway,
  airportSunTimes, airportFacilities, airportFirRingContains,
  airportFirGeometryContains,
} = context.__f;

ok(airportSurfaceLabel("CON") === "cimento", "CON deveria virar cimento");
ok(airportSurfaceLabel("ASP") === "asfalto", "ASP deveria virar asfalto");
ok(airportTrueHeading(42.8) === "043°T", "proa verdadeira deveria ser 043°T");
ok(airportTrueHeading(-1) === "359°T", "proa negativa deveria normalizar para 359°T");
ok(airportMagHeading(142.2) === "142°M", "proa magnética deveria ser 142°M");
ok(airportMagHeading(-1) === "359°M", "proa magnética negativa deveria normalizar para 359°M");
ok(airportRunwayClosed("0") === false && airportRunwayClosed("1") === true,
  "closed string do OurAirports precisa ser interpretado corretamente");

const largest = airportLargestRunway([
  { length_ft: 4000, width_ft: 100, surface: "ASP", le_heading_degT: 90, he_heading_degT: 270, closed: "0" },
  { length_ft: 8202, width_ft: 148, surface: "CON", le_heading_degT: 42.8, he_heading_degT: 222.8,
    le_heading_degM: 22.9, he_heading_degM: 202.9, closed: "0" },
  { length_ft: 7000, width_ft: 148, surface: "ASP", closed: "1" },
]);
ok(largest && largest.length_ft === 8202, "maior pista deveria ignorar pista fechada");
ok(largest.le_heading === "043°T" && largest.he_heading === "223°T", "proas da maior pista");
ok(largest.le_heading_mag === "023°M" && largest.he_heading_mag === "203°M",
  "proas magnéticas da maior pista");

const sun = airportSunTimes(52.194982, 77.073088);
ok(sun.sunrise === "01:47" && sun.sunset === "11:28", "nascer/pôr em UTC");

const facilities = airportFacilities(
  {
    frequencies: [{ type: "TWR" }, { type: "ILS" }, { type: "ATIS" }],
    runways: [{ length_ft: 8202, surface: "CON", lighted: "1" }],
    ground: {
      parking_positions: 19,
      parking_sizes: { medium: 19 },
      parking_types: { tie_down: 19 },
      taxiway_nodes: 1,
      taxiway_segments: 116,
      lighting_elements: 288,
    },
  },
  [{ type: "APDC" }, { type: "STAR" }]
);
const labels = facilities.map((f) => f.label);
ok(labels.includes("Torre") && labels.includes("ATIS") && labels.includes("ILS"),
  "facilidades de frequência");
ok(labels.includes("Iluminação") && !labels.includes("Pista iluminada"),
  "iluminação deve unir OurAirports e apt.dat sem duplicar chip");
ok(labels.includes("Superfície pavimentada"), "superfície pavimentada");
ok(labels.includes("Estacionamento 19") && labels.includes("Taxiways 116"),
  "contadores de solo do apt.dat");
ok(labels.includes("Diagrama de taxiway") && labels.includes("Procedimentos publicados"),
  "facilidades derivadas de cartas");
const fuel = facilities.find((f) => f.label.startsWith("Combustível"));
ok(fuel && /AVGAS/.test(fuel.title) && /JET A1/.test(fuel.title) && /confirme/i.test(fuel.title),
  "combustível precisa ser proxy com aviso explícito");
const parking = facilities.find((f) => f.label === "Estacionamento 19");
ok(parking && /maior capacidade: média/.test(parking.title) && /pátio \(19\)/.test(parking.title),
  "tooltip do estacionamento com maior posição e tipo");
const taxi = facilities.find((f) => f.label === "Taxiways 116");
ok(taxi && /116 trechos e 1 nó no cadastro local/.test(taxi.title), "tooltip dos taxiways");

const square = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
const hole = [[3, 3], [7, 3], [7, 7], [3, 7], [3, 3]];
ok(airportFirRingContains(5, 5, square), "point-in-polygon dentro do anel");
ok(!airportFirRingContains(20, 5, square), "point-in-polygon fora do anel");
ok(airportFirGeometryContains({ type: "Polygon", coordinates: [square] }, 5, 5), "Polygon sem buraco");
ok(!airportFirGeometryContains({ type: "Polygon", coordinates: [square, hole] }, 5, 5), "buraco do Polygon");
ok(airportFirGeometryContains(
  { type: "MultiPolygon", coordinates: [[square], [[[20, 20], [30, 20], [30, 30], [20, 30], [20, 20]]]] },
  25, 25
), "MultiPolygon");

// ---------- contrato da interface ----------
const cardFn = slice("function AirportInfoCard(", "function CategoryPills(");
for (const label of [
  "FIR (estimada)", "limites simplificados", "Nascer / pôr", "data real",
  "Maior pista:", "Comunicações", "Navegação", "Facilidades",
  'title="${escHtml(f.title)}"', "sem facilidades comprovadas na base local",
]) {
  ok(cardFn.includes(label), `rótulo ausente no card: ${label}`);
}
ok(cardFn.includes("airportMagHeading") && cardFn.includes("le_heading_degM") &&
   cardFn.includes("he_heading_degM") && cardFn.includes("ap-rwy-mag") &&
   cardFn.includes("Proa magnética calculada com"),
  "o card das pistas precisa mostrar a proa magnética e a origem do cálculo");
for (const label of ["Combustível", "Estacionamento ", "Taxiways ", "Iluminação"]) {
  ok(helpers.includes(label), `rótulo ausente nas facilidades: ${label}`);
}
for (const invented of [
  "Declinação magnética", "Altitude de transição", "GA Ramp",
  "PAPI4", "Fontes de dados", "SkyVector", "AirNav",
  "ChartFox", "FlightAware", "FltPlan", "OpenNav",
]) {
  ok(!cardFn.includes(invented), `campo não deveria existir no card: ${invented}`);
}
ok(cardFn.includes("const facilities = compact ? [] : airportFacilities(data, o.charts)"),
  "facilidades precisam ficar fora da variante compacta do plano");
for (const label of ["Vento", "Pista sugerida", "Categoria VMC", "QNH", "METAR", "TAF"]) {
  ok(cardFn.includes(`<label>${label}</label>`), `o card da Pesquisar perdeu ${label}`);
}
ok(!cardFn.includes("hideWeather") && !app.includes("hideWeather"),
  "o card da Pesquisar não pode esconder vento, pista sugerida, METAR ou TAF");
ok(app.includes("AirportInfoCard(info, { ids: true, icao: icao, charts: charts || [] })"),
  "a Pesquisar precisa chamar o card exatamente como antes");
ok(cardFn.includes("const symbol = airportInfoSymbol(data);") &&
   cardFn.includes('class="ap-kind-icon"') &&
   cardFn.includes("assets/airport-icons/${symbol.icon}-color.svg") &&
   cardFn.includes('class="ap-title ap-title--kind"') &&
   css.includes(".ap-kind-icon {") && css.includes("width: 26px; height: 26px"),
  "o card de detalhe precisa mostrar o mesmo ícone vetorial do mapa, inclusive no acordeão compacto");
for (const id of ["ap-fir-val", "ap-sun-val", "ap-largest-rw", "ap-facilities", "ap-navfreqs"]) {
  ok(cardFn.includes(`"${id}"`) || cardFn.includes(`'${id}'`), `ID ausente no card: ${id}`);
  ok(html.includes(`id="${id}"`), `ID ausente no HTML: ${id}`);
}
ok(app.includes('fetch("data/fir-uir.json")'), "FIR precisa reusar o GeoJSON local");
ok(app.includes("fillAirportFir(icao, lat, lon);"), "renderAirportCard precisa disparar a FIR");
ok(app.includes("airportFirGeometryContains(feature.geometry, x, y)"), "FIR por point-in-polygon");
ok(app.includes("const ground = data.ground || (data.local || {}).ground || {}"),
  "ground precisa vir da API sem depender do LittleNavMap");
ok(!/little_navmap/i.test(app) && !/little_navmap/i.test(html),
  "a Pesquisar não pode depender do banco do LittleNavMap");
for (const source of ["apt.dat", "X-Plane", "MSFS"]) {
  ok(!helpers.includes(source) && !cardFn.includes(source),
    `a interface não deve expor a fonte: ${source}`);
}
ok(css.includes(".ap-box__note") && css.includes(".ap-largest") &&
   css.includes(".ap-rw-diagram") && css.includes(".chip[title]"),
  "estilos novos ausentes");
ok(!cardFn.includes("ap-facilities-note") && !helpers.includes("Combustível: estimado") &&
   !css.includes(".ap-facilities-note"),
  "o aviso estimado de combustível deve sair da área visível");
for (const cls of [
  "ap-layout", "ap-col--ident", "ap-col--weather", "ap-col--ops", "ap-stats",
  "ap-cat-badge--vfr", "ap-cat-badge--mvfr", "ap-cat-badge--ifr",
]) {
  ok(cardFn.includes(cls) || css.includes(cls), `coluna/badge ausente: ${cls}`);
}
ok(css.includes("#airport-card .ap-layout") && css.includes("ap-cat-badge--lifr") &&
   css.includes("max-width: none"),
  "estilos das três colunas, do badge ou da largura total ausentes");
ok(html.includes("ap-col--ident") && html.includes("ap-col--weather") &&
   html.includes("ap-col--ops") && html.includes('id="ap-largest-rw"'),
  "HTML estático do card não acompanha as três colunas");
ok(!cardFn.includes("ap-quad") && !css.includes("ap-quad") && !html.includes("ap-quad"),
  "os quadrantes antigos não podem permanecer na Pesquisar");
ok(app.includes("function airportRunwayDiagram(") && app.includes("rotate(-90)") &&
   cardFn.includes("airportRunwayDiagram(runwaysAll)") && css.includes(".ap-rw-diagram"),
  "desenho horizontal da pista com cabeceiras e dimensões ausente");
ok(cardFn.includes("const closedRunways") && cardFn.includes("runwaysAll") &&
   cardFn.includes("FECHADA") && cardFn.includes("ap-rwy-note") &&
   cardFn.includes("airportLargestRunway(openRunways)"),
  "pistas fechadas precisam aparecer com selo sem entrar na sugestão/maior pista");
ok(css.includes("place-items: center") && css.includes("max-height: none") &&
   css.includes(".ap-show-map"),
  "METAR flexível/centralizado ou botão de mapa no título ausentes");
const diagramFn = slice("function airportRunwayDiagram(", "function airportSunTimes(");
ok(diagramFn.includes('width="30" height="3"') && diagramFn.includes("const sy = Y1 + 5 + i * 7"),
  "as listras das cabeceiras precisam ficar horizontais");
const rwStyle = css.slice(css.indexOf("#airport-card .ap-rw-diagram {"),
  css.indexOf("#airport-card .ap-rw-item {"));
ok(rwStyle.includes("flex-wrap: wrap") && rwStyle.includes("justify-content: center") &&
   !rwStyle.includes("overflow-x") && css.includes("flex: 0 1 clamp(220px, 24%, 420px)") &&
   css.includes("#airport-card .ap-col--runways { grid-column: 1 / -1; }"),
  "as pistas precisam preencher a linha e cair centralizadas na seguinte");
ok(diagramFn.includes("const W = 420, Y1 = 10, Y2 = 58, H = Y2 + Y1") &&
   diagramFn.includes('viewBox="0 0 ${W} ${H}"'),
  "a borda do desenho precisa acompanhar a pista, sem margem vertical sobrando");
ok(!diagramFn.includes("seenDims") && !diagramFn.includes("showDims") &&
   diagramFn.includes('const dimText = `<text x="${W / 2}" y="${MID - 3}"'),
  "toda pista precisa mostrar suas dimensões, inclusive quando iguais a outra");
ok(css.includes(".ap-col--runways .ap-section { margin-top: 18px; padding: 12px; }"),
  "o card das pistas precisa aproveitar o espaço ao redor do desenho");
ok(cardFn.includes('<section class="ap-col ap-col--runways">${runwaysHtml}</section>') &&
   !cardFn.includes("${headHtml}${gridHtml}${runwaysHtml}"),
  "o card de pistas precisa ocupar uma faixa própria, alinhada à esquerda");
ok(html.includes('id="ap-rw-diagram"') && html.includes("&amp;pesq50") && !html.includes("&amp;pesq39") &&
   app.includes('categoryClass'),
  "placeholder do desenho, cache-bust ou categoria VMC ausente");
ok(css.includes("padding: 0 4px") && css.includes("font-size: 10px !important") &&
   css.includes("border-radius: 5px") && css.includes("justify-self: end"),
  "o badge da categoria VMC precisa ficar pequeno, colado ao texto e à direita");
ok(css.includes("#airport-card .ap-col--runways .ap-largest { text-align: center; }") &&
   css.includes("#airport-card .ap-col--runways .chip-list { justify-content: center; }"),
  "a maior pista e os chips precisam ficar centralizados com os desenhos");
ok(html.includes('id="chart-section"') && html.includes("<label>Cartas</label>") &&
   css.includes("max-width: 900px") && css.includes("text-align: center") &&
   css.includes("flex-wrap: nowrap") && css.includes("margin: 4px auto 12px") &&
   css.includes("margin: 6px 0 8px") && css.includes("padding: 10px 14px"),
  "o card de Cartas precisa subir e ficar próximo das pistas, com categorias em uma linha");
ok(html.indexOf('id="ap-freqs"') < html.indexOf('id="ap-runways"'),
  "o HTML estático precisa manter as pistas depois das comunicações");
ok(css.includes("#view-charts.active { display: flex") && css.includes("min-height: 100%"),
  "a página de Pesquisar precisa ocupar toda a altura até a conexão");
ok(html.includes("?v=20261125painel30") && app.includes('build: "painel30"'),
  "build/cache bust deveria ser painel30");
ok(app.includes('data-ap-weather="metar"') && app.includes("METAR decodificado") &&
   app.includes("assets/icons/clima.svg?v=icones2") && app.includes("openMeteoFromSearch"),
  "o card da Pesquisar precisa abrir o METAR decodificado com o ICAO consultado");
ok(app.includes('data-ap-weather="wind"') && app.includes("openWindyFromSearch") &&
   app.includes("assets/icons/wind.svg?v=wind2"),
  "o card da Pesquisar precisa abrir o Windy no aeródromo");
ok(app.includes("METEO_OVERLAYS_MORE") && app.includes('{id:"icing", label:"Gelo"}') &&
   app.includes('data-more="1"') && html.includes('id="meteo-windy-more"'),
  "o Windy precisa do botão Mais camadas com as camadas extras gratuitas");
ok(app.includes("meteoState.pending") && app.includes('meteoState.origin === "pesquisar"'),
  "o METAR/Windy deve abrir direto e voltar para a Pesquisar");
ok(css.includes(".ap-weather-actions") && css.includes(".ap-weather-btn"),
  "os atalhos de clima precisam de estilos no card da Pesquisar");
ok(!html.includes('data-route="#/clima"'),
  "o clima não deve ter ícone próprio na navegação");

console.log(`${checks} checks OK`);
