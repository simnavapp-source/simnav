// Contrato dos símbolos WAC do mapa do Plano de Voo (etapas 56–62).
// Cinco aeroportos vetorizados dos PNGs do usuário, na cor #68358C, mais
// VOR/NDB com ícones SVG convertidos. Legenda no modo de escolha de aeroportos.
// Roda sem Playwright: `node tests/plan_map_symbols.test.js`.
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

const start = app.indexOf("const PLAN_AIRPORT_COLOR =");
const end = app.indexOf("// ---------- Measuring Tape");
ok(start > 0 && end > start, "bloco declarativo dos símbolos WAC não encontrado");
const context = {
  _haversineNm: (lat1, lon1, lat2, lon2) =>
    Math.abs(lon2 - lon1) * 60 * Math.cos(lat1 * Math.PI / 180),
};
vm.runInNewContext(
  app.slice(start, end) +
  "\n;globalThis.__sym = { PLAN_AIRPORT_COLOR, PLAN_AIRPORT_SYMBOLS," +
  " PLAN_AIRPORT_ICON_BASE, PLAN_VOR_COLOR, PLAN_NDB_COLOR," +
  " PLAN_AIRPORT_ICON_SIZE, PLAN_NAVAID_ICON_SIZE," +
  " AIRPORT_ICON_SCALE_START_NM, AIRPORT_ICON_GROWTH_END_NM," +
  " AIRPORT_ICON_MIN_SIZE, AIRPORT_ICON_MAX_SIZE, AIRPORT_ICON_SCALE_STOPS," +
  " mapScaleNm, mapMetersPerPixel, airportIconSizeForScale," +
  " planAirportIcon, refreshAirportIconSizes, attachScaleReadout," +
  " planFarmAirportName, planAirportSymbol, airportInfoSymbol," +
  " airportVisibleInFilter, airportMarker, navaidMarker };",
  context
);
const sym = context.__sym;

ok(sym.PLAN_AIRPORT_COLOR === "#68358C", "a cor padrão dos aeroportos precisa ser #68358C");
ok(sym.PLAN_AIRPORT_SYMBOLS.length === 5, "a WAC do plano precisa de cinco modelos de aeroporto");
ok(["principal", "secundario", "terciario", "fazenda", "heliporto"].every((id) =>
  sym.PLAN_AIRPORT_SYMBOLS.some((s) => s.id === id)), "modelo de aeroporto ausente");
ok(sym.PLAN_AIRPORT_SYMBOLS.every((s) => s.color === undefined && s.icon && s.size),
  "os modelos precisam apontar para o SVG vetorial, não para círculos coloringidos");
ok(new Set(sym.PLAN_AIRPORT_SYMBOLS.map((s) => s.icon)).size === 5,
  "cada categoria precisa do seu próprio desenho");
ok(sym.PLAN_AIRPORT_SYMBOLS.map((s) => s.label).join("|") ===
  "Aeroporto primário|Aeroporto de serviço comercial|Aeroporto de aviação geral|Aeródromo privado (AD PRIV)|Heliporto",
  "os rótulos precisam usar a terminologia ANAC/DECEA, mantendo os cinco desenhos entregues");
ok(sym.PLAN_AIRPORT_ICON_SIZE === 14 && sym.PLAN_NAVAID_ICON_SIZE === 12 &&
   sym.PLAN_AIRPORT_SYMBOLS.every((s) => s.size[0] === 14 && s.size[1] === 14),
  "a base dos SVGs da legenda continua em 14 px; o teto dinâmico do mapa é 34 px e VOR/NDB seguem em 12 px");

ok(sym.AIRPORT_ICON_SCALE_START_NM === 2000 && sym.AIRPORT_ICON_GROWTH_END_NM === 4 &&
   sym.AIRPORT_ICON_MIN_SIZE === 6.375 && sym.AIRPORT_ICON_MAX_SIZE === 34 &&
   sym.AIRPORT_ICON_SCALE_STOPS.map((s) => s.join("/")).join(",") ===
     "2000/6.375,1000/8.5,800/10.625,400/12.75,200/14.875,100/17,40/21.25,20/25.5,10/29.75,4/34,2/34",
  "a rampa precisa ser a antiga multiplicada por 34/16: 2.000 NM/6,375 px até 4 NM/34 px");

const sizeAt = (nm) => sym.airportIconSizeForScale(nm);
ok(sizeAt(2001) === 6.375 && sizeAt(4000) === 6.375 &&
   sizeAt(NaN) === 6.375 && sizeAt(undefined) === 6.375,
  "nenhuma escala pode esconder os aeroportos: acima de 2.000 NM o tamanho permanece 6,375 px");
ok(sizeAt(2000) === 6.375 && sizeAt(1000) === 8.5 && sizeAt(800) === 10.625 &&
   sizeAt(400) === 12.75 && sizeAt(200) === 14.875 && sizeAt(100) === 17 &&
   sizeAt(40) === 21.25 && sizeAt(20) === 25.5 && sizeAt(10) === 29.75 &&
   sizeAt(4) === 34 && sizeAt(2) === 34 && sizeAt(1) === 34 && sizeAt(0.5) === 34,
  "tamanhos exatos nas paradas e teto inalterado em 2 NM, 1 NM e abaixo");
const ramp = [2000, 1000, 800, 400, 200, 100, 40, 20, 10, 4, 2, 1].map(sizeAt);
ok(ramp.every((v, i) => i === 0 || v > ramp[i - 1] || (v === 34 && ramp[i - 1] === 34)),
  "o crescimento precisa ser monotônico até o teto");
ok(sizeAt(1500) > 6.375 && sizeAt(1500) < 8.5 && sizeAt(900) > 8.5 && sizeAt(900) < 10.625 &&
   sizeAt(300) > 12.75 && sizeAt(300) < 14.875 &&
   sizeAt(60) > 17 && sizeAt(60) < 21.25 && sizeAt(8) >= 29.75 && sizeAt(8) < 34,
  "entre as paradas o tamanho precisa ser interpolado, sem degraus bruscos");

ok(app.includes("function mapMetersPerPixel(map)") &&
   app.includes("const EARTH_EQUATORIAL_METERS = 40075016.686;") &&
   app.includes("return EARTH_EQUATORIAL_METERS * Math.cos(lat) / worldPx;") &&
   app.includes("function mapScaleNm(map)") &&
   app.includes("return isFinite(mPerPx) ? mPerPx * size.x * NM_PER_METER : NaN;") &&
   !sym.mapScaleNm.toString().includes("getWest") &&
   !sym.mapScaleNm.toString().includes("getEast"),
  "a escala precisa vir da resolução real em m/px, de forma monotônica, não de bounds que podem oscilar");
const fakeMap = (z) => ({ getZoom: () => z, getSize: () => ({ x: 1000, y: 800 }), getCenter: () => ({ lat: 0, lng: 0 }) });
ok(sym.mapScaleNm(fakeMap(5)) === sym.mapScaleNm(fakeMap(6)) * 2 &&
   sym.mapScaleNm(fakeMap(6)) === sym.mapScaleNm(fakeMap(7)) * 2 &&
   sym.airportIconSizeForScale(sym.mapScaleNm(fakeMap(5))) <
     sym.airportIconSizeForScale(sym.mapScaleNm(fakeMap(7))),
  "cada passo de aproximação precisa reduzir a escala pela metade e aumentar o ícone");
ok(Math.abs(sym.mapMetersPerPixel(fakeMap(5)) / sym.mapMetersPerPixel(fakeMap(6)) - 2) < 1e-9 &&
   Math.abs(sym.mapScaleNm(fakeMap(7)) * 1852 /
     (40075016.686 / (256 * Math.pow(2, 7)) * 1000) - 1) < 1e-9,
  "m/px deve dobrar a cada passo e casar com a circunferência equatorial do Web Mercator");
ok(app.includes("function airportIconSizeForScale(nm)") &&
   app.includes("if (!isFinite(scale) || scale > AIRPORT_ICON_SCALE_START_NM) return AIRPORT_ICON_MIN_SIZE;") &&
   app.includes("if (scale <= AIRPORT_ICON_GROWTH_END_NM) return AIRPORT_ICON_MAX_SIZE;") &&
   app.includes("Math.log2(scale)") &&
   app.includes("return hiSize + (loSize - hiSize) * t;") &&
   !app.includes("Math.round((hiSize + (loSize - hiSize) * t) * 2) / 2") &&
   !app.includes("AIRPORT_ICON_HIDE_NM") &&
   !app.includes("setOpacity(hidden") && !app.includes("interactive: !!size"),
  "a rampa nunca pode esconder marcadores, vai a 34 px em 4 NM e interpola de forma contínua");
ok(app.includes("function refreshAirportIconSizes(map)") &&
   app.includes("map.getContainer().style.setProperty(\"--airport-icon-scale\"") &&
   !app.includes("marker.setIcon(") &&
   !app.includes("marker._planAirportHidden") &&
   app.includes('state.map.on("zoom", onAirportScale)') &&
   app.includes('state.map.on("zoomend", onAirportScale)') &&
   app.includes('["zoom", onZoomScale]') &&
   app.includes("airportMarker(f)") && app.includes("const m = airportMarker(f).marker;"),
  "os dois mapas precisam recalcular o tamanho durante o zoom em O(1), sem recriar marcadores");
ok(app.includes("L.divIcon({") &&
   app.includes("className: `plan-airport-anchor plan-airport-anchor--${symbol.icon}`") &&
   app.includes('html: `<img class="plan-airport-icon plan-airport-icon--${symbol.icon}"') &&
   !app.includes("iconUrl: `${PLAN_AIRPORT_ICON_BASE}${symbol.icon}-color.svg`"),
  "o scale() precisa ficar no <img> interno: o Leaflet sobrescreve o transform do wrapper com translate3d");
ok(app.includes("const SHOW_SCALE_READOUT = true;") &&
   app.includes("showScaleReadout: SHOW_SCALE_READOUT,") &&
   app.includes("if (!state.showScaleReadout || !map || !map.getContainer || map._simnavScaleReadout) return null;") &&
   app.includes("function attachScaleReadout(map)") &&
   app.includes('el.className = "simnav-scale-readout";') &&
   app.includes('row.textContent = `ZOOM ${fmt(z, z % 1 ? 1 : 0)} · ${fmt(nm, 0)} NM viewport · ` +') &&
   app.includes('`ÍCONE ${fmt(px, px % 1 ? 1 : 0)} px · ×${fmt(px / AIRPORT_ICON_MAX_SIZE, 2)}`') &&
   app.includes("legend.textContent = `${fmt(mPerPx, mPerPx < 10 ? 2 : 1)} m/px · régua ${BAR_PX} px ≈ ${fmt(barNm, barNm < 10 ? 1 : 0)} NM`;") &&
   app.includes('map.on("zoom", update);') && app.includes('map.on("zoomend", update);') &&
   app.includes('map.on("moveend", update);') &&
   css.includes(".simnav-scale-readout {") && css.includes("pointer-events: none;") &&
   css.includes(".simnav-scale-readout__bar {") &&
   css.includes("repeating-linear-gradient(90deg, currentColor 0 1px, transparent 1px 12px)"),
  "a régua diagnóstica (ZOOM / NM / m por pixel) precisa estar visível no mapa por padrão");
ok(app.includes("function setScaleReadoutVisible(enabled, persist = true) {") &&
   app.includes('el.classList.toggle("hidden", !state.showScaleReadout);') &&
   app.includes('const cb = $("cfg-zoom-readout");') &&
   app.includes("if (persist) persistMapConfig();") &&
   app.includes('zoomReadout: $("cfg-zoom-readout") ? $("cfg-zoom-readout").checked : !!state.showScaleReadout,') &&
   app.includes("setScaleReadoutVisible(mp.zoom_readout !== false, false);") &&
   app.includes("zoom_readout: !!v.zoomReadout") &&
   app.includes("setScaleReadoutVisible(v.zoomReadout, false);") &&
   app.includes('zr.onchange = () => setScaleReadoutVisible(zr.checked);') &&
   html.includes('id="cfg-zoom-readout"') &&
   html.includes("Régua de zoom: mostrar ZOOM, escala e tamanho do ícone no mapa"),
  "a régua de zoom é opcional em Configurações e a preferência é salva no mapa");

ok(sym.planFarmAirportName("Fazenda Vitória") &&
   sym.planFarmAirportName("FAZENDA VITÓRIA") &&
   sym.planFarmAirportName("Agropecuária São José") &&
   sym.planFarmAirportName("Sítio do Mato") &&
   sym.planFarmAirportName("Green Farm"),
  "fazendas e agropecuárias precisam ser reconhecidas pelo nome");
ok(!sym.planFarmAirportName("Campo de Marte") && !sym.planFarmAirportName("SBGR"),
  "aeromódulos comuns não podem ser classificados como fazenda");

const byId = (feature) => sym.planAirportSymbol(feature).id;
ok(byId({ name: "Fazenda Vitória", importance: 74, type: "airport" }) === "fazenda",
  "SDNK/Fazenda Vitória precisa usar o círculo simples");
ok(byId({ name: "São Paulo Guarulhos", importance: 114, type: "airport" }) === "principal",
  "aeroporto de grande porte precisa do desenho preenchido");
ok(byId({ name: "Campo de Marte", importance: 96, type: "airport" }) === "principal",
  "aeroporto de médio porte precisa do desenho preenchido");
ok(byId({ name: "Aeroporto Municipal", importance: 74, type: "airport" }) === "secundario",
  "aeroporto comum precisa do desenho com pista");
ok(byId({ name: "Base de hidroaviões", importance: 59, type: "seaplane" }) === "terciario",
  "aeródromo de menor porte precisa do desenho terciário");
ok(byId({ name: "Heliporto Central", importance: 115, type: "heliport" }) === "heliporto" &&
   byId({ name: "Base militar", importance: 120, type: "HELIPORT" }) === "heliporto",
  "heliporto precisa ser classificado antes da importância, qualquer que seja o nome");

ok(sym.airportInfoSymbol({ ident: "SBGR", type: "large_airport", runways: [{}, {}] }).id === "principal" &&
   sym.airportInfoSymbol({ ident: "SBMT", type: "small_airport", runways: [{}] }).id === "secundario" &&
   sym.airportInfoSymbol({ ident: "SDNK", name: "Fazenda Vitória", type: "small_airport" }).id === "fazenda" &&
   sym.airportInfoSymbol({ ident: "SPHX", type: "heliport" }).id === "heliporto",
  "o card de detalhe precisa reconstruir a mesma categoria do mapa");

ok(app.includes("function planAirportIcon(kind)") &&
   app.includes("html: `<img class=\"plan-airport-icon plan-airport-icon--${symbol.icon}\"") &&
   app.includes("iconSize: size") &&
   app.includes("iconAnchor: [size[0] / 2, size[1] / 2]") &&
   app.includes("const size = [AIRPORT_ICON_MAX_SIZE, AIRPORT_ICON_MAX_SIZE];"),
  "os aeroportos precisam usar divIcon com o SVG colorido no interior e âncora central em 34 px");
ok(app.includes("function airportMarker(feature)") &&
   app.includes("icon: planAirportIcon(symbol.icon)") &&
   app.includes("opacity: 1,") && app.includes("interactive: true,") &&
   app.includes("group.addLayer(airportMarker(f).marker)") &&
   app.includes("const m = airportMarker(f).marker;") &&
   app.includes("<br>${symbol.label}") &&
   !app.includes('radius: 6, color: "#35e0c0"') &&
   !app.includes("radius: symbol.radius") &&
   !app.includes("planDashHalfDeg("),
  "mapa principal e Plano precisam usar o mesmo criador de marcador, sempre visível e no lugar dos círculos");
ok(app.includes("const PLAN_AIRPORT_ICON_CACHE = new Map()") &&
   app.includes("PLAN_AIRPORT_ICON_CACHE.get(symbol.icon)") &&
   app.includes("PLAN_AIRPORT_ICON_CACHE.set(symbol.icon, icon)") &&
   !app.includes("const cacheKey = `${symbol.icon}|${px}`;") &&
   app.includes("const PLAN_NAVAID_ICON_CACHE = new Map()"),
  "um único divIcon por categoria precisa ser reutilizado em todos os marcadores, sem cache por tamanho");
ok(app.includes("function airportVisibleInFilter(feature)") &&
   app.includes("state.airportFilter.includes(planAirportSymbol(feature).id)") &&
   app.includes(".filter(airportVisibleInFilter)") &&
   app.includes("if (!airportVisibleInFilter(f)) return;") &&
   app.includes('const AIRPORT_FILTER_IDS = ["principal", "secundario", "terciario", "fazenda", "heliporto"]'),
  "o filtro por categoria precisa valer no mapa principal e no mapa do Plano");
ok(app.includes("bbox=${viewportBbox(state.map.getBounds())}") &&
   !app.includes("paddedGeoBounds") && !app.includes("boundsFor(map, ratio") &&
   !app.includes("renderedBounds") && !app.includes("geoRenderedBounds") &&
   app.includes("bboxFor(map) {") && app.includes("const b = map.getBounds();"),
  "sem moldura ampliada: a consulta usa exatamente a viewport, como no comportamento anterior");
ok(html.includes('id="map-airport-filter-gear"') && html.includes("data-airport-filter-gear") &&
   html.includes('<path d="M3 5h18l-7 8v5l-4 2v-7z"/>') &&
   app.includes('querySelector("#map-layers [data-airport-filter-gear]")') &&
   app.includes("planLayerManager.toggleAirportFilterPopover(mapGear)") &&
   app.includes("planLayerManager.toggleAirportFilterPopover(gear)") &&
   app.includes('${pmIcon("filter", 14)}') &&
   app.includes("input[data-airport-type]") &&
   app.includes("assets/airport-icons/${symbol.icon}-color.svg") &&
   app.includes('if (value === "principal") return ["principal"];') &&
   app.includes("setAirportFilter(allOn ? [] : AIRPORT_FILTER_IDS.slice())") &&
   css.includes(".airport-gear-btn") && css.includes(".airport-filter-pop__item") &&
   !app.includes('principal: "Principais"') && !css.includes(".pm-select--airports"),
  "os dois botões de filtro precisam usar o ícone de funil e abrir o mesmo filtro de cinco categorias");

ok(app.includes('data-awy-filter') &&
   app.includes('popoverForAirwayFilter()') && app.includes('toggleAirwayFilterPopover(anchor)') &&
   app.includes('input[data-awy-type]') && app.includes('data-awy-filter-all') &&
   app.includes('const next = checked.length === 2 || checked.length === 0 ? "all" : checked[0];') &&
   app.includes('this.syncAirwayFilterButton();') && app.includes('this.syncAirwayFilterPopover();') &&
   app.includes('this.closeAirwayFilterPopover();') &&
   !app.includes('data-plan-filter') && !app.includes('pmIcon("gear"') &&
   css.includes('.airport-filter-pop__icon svg'),
  "o filtro de aerovias precisa ter o mesmo padrão de botão com funil e caixas de seleção do filtro de aeroportos");

ok(sym.PLAN_VOR_COLOR === "#e879f9" && sym.PLAN_NDB_COLOR === "#8a5a2b",
  "VOR precisa de cor de destaque e NDB deve manter a cor aprovada");
ok(app.includes("function planNavaidIcon(kind)") &&
   app.includes("const size = [PLAN_NAVAID_ICON_SIZE, PLAN_NAVAID_ICON_SIZE];") &&
   app.includes('iconUrl: `assets/navaid-icons/${PLAN_NAVAID_ICON_FILES[kind]}`') &&
   app.includes('className: `plan-nav-icon plan-nav-icon--${kind}`') &&
   css.includes(".plan-nav-icon { width: 12px; height: 12px; }"),
  "VOR e NDB precisam ser bem pequenos, com L.icon e os SVGs coloridos");
ok(app.includes("function navaidMarker(feature)") &&
   app.includes("const m = navaidMarker(f);") && app.includes("group.addLayer(navaidMarker(f));"),
  "os dois mapas precisam usar o mesmo marcador de navaid, sem os antigos círculos");
ok(!app.includes("radius: 5, color: PLAN_VOR_COLOR") &&
   !app.includes("radius: 5, color: PLAN_NDB_COLOR") &&
   !app.includes('fillColor: "#dbeafe", fillOpacity: 0.5, renderer'),
  "os antigos círculos de 5 px não podem continuar no mapa");

ok(html.includes('id="plan-map-legend"') && html.includes('class="plan-wac-legend hidden"'),
  "a legenda da WAC precisa existir e começar oculta");
["principal", "secundario", "terciario", "fazenda", "heliporto", "vor", "ndb"].forEach((id) => {
  ok(html.includes(`plan-wac-legend__sym--${id}`), `legenda sem o símbolo ${id}`);
});
ok(html.includes("Simbologia WAC · aeroportos e navaids"),
  "a legenda precisa usar o título da simbologia WAC");
ok(!html.includes('class="pm-legend hidden"'),
  "a legenda da WAC não pode conflitar com .pm-legend das camadas de clima");
ok(html.includes("Aeródromo privado (AD PRIV)") && html.includes("Aeroporto primário") &&
   html.includes("Aeroporto de serviço comercial") && html.includes("Aeroporto de aviação geral") &&
   html.includes(">Heliporto<"),
  "a legenda precisa usar os nomes oficiais ANAC/DECEA para as cinco categorias");
ok(!html.includes("Fazenda / agropecuária") &&
   !sym.PLAN_AIRPORT_SYMBOLS.some((s) => /fazenda|agropecu[áa]ria/i.test(s.label)),
  "a categoria não pode ser chamada de fazenda/agropecuária na legenda");

ok(css.includes(".plan-wac-legend.hidden { display: none; }") &&
   css.includes("bottom: calc(var(--drawer-h) + 12px)") &&
   css.includes(".pm-legend-panel.hidden { display: none; }"),
  "a legenda precisa respeitar a gaveta do plano sem mexer na legenda de clima");
ok(css.includes("background-color: #68358c") &&
   css.includes("--principal") && css.includes("--secundario") &&
   css.includes("--terciario") && css.includes("--fazenda") && css.includes("--heliporto"),
  "a legenda precisa aplicar a cor #68358C nos cinco símbolos");
["principal", "secundario", "terciario", "fazenda", "heliporto"].forEach((id) => {
  ok(css.includes(`-webkit-mask-image: url("assets/airport-icons/${id}.svg")`) &&
     css.includes(`mask-image: url("assets/airport-icons/${id}.svg")`),
    `a legenda precisa mascarar o SVG ${id}`);
});
ok(css.includes(".plan-airport-icon,") && css.includes(".plan-nav-icon {") &&
   css.includes("background: none") && css.includes("drop-shadow"),
  "o próprio <img> do L.icon precisa ter fundo limpo e sombra leve para leitura");
ok(css.includes(".leaflet-container { --airport-icon-scale: 0.1875; }") &&
   css.includes("width: 34px; height: 34px;") &&
   css.includes("transform: scale(var(--airport-icon-scale));") &&
   css.includes("transform-origin: center center;") &&
   css.includes("opacity: 1 !important; visibility: visible !important;") &&
   css.includes(".plan-nav-icon { width: 12px; height: 12px; }"),
  "a imagem interna começa em 34 px e é escalada por CSS; o wrapper do Leaflet fica intocado");

// Ícones de aeroporto gerados por tools/build_airport_icons.py a partir dos
// cinco PNGs do usuário. Os neutros servem de máscara; os coloridos, de mapa.
const assetDir = path.join(root, "simnav", "static", "assets", "airport-icons");
const manifest = JSON.parse(fs.readFileSync(path.join(assetDir, "manifest.json"), "utf8"));
const conversion = JSON.parse(fs.readFileSync(path.join(assetDir, "conversion.json"), "utf8"));
ok(manifest.schema === 1 && manifest.color === "#68358C" &&
   manifest.legend.join(",") === "principal,secundario,terciario,fazenda,heliporto",
  "o manifesto precisa marcar os cinco aeroportos como ícones da legenda");
ok(manifest.icons.length === 5 &&
   ["principal", "secundario", "terciario", "fazenda", "heliporto"].every((id) =>
     manifest.icons.some((i) => i.id === id)),
  "os cinco desenhos do usuário precisam estar convertidos");
["principal", "secundario", "terciario", "fazenda", "heliporto"].forEach((id) => {
  const svg = fs.readFileSync(path.join(assetDir, `${id}.svg`), "utf8");
  const webp = fs.readFileSync(path.join(assetDir, `${id}.webp`));
  ok(svg.includes("<svg") && svg.includes("viewBox=") &&
     svg.includes('fill-rule="evenodd"') && svg.includes("<path") &&
     svg.includes('fill="currentColor"'),
    `${id}.svg precisa ser um path vetorial neutro com buracos preservados`);
  ok(webp.length > 1000 && webp.subarray(0, 4).toString("ascii") === "RIFF" &&
     webp.subarray(8, 12).toString("ascii") === "WEBP",
    `${id}.webp precisa ser um WebP válido`);
});
manifest.icons.forEach((icon) => {
  const colored = fs.readFileSync(path.join(assetDir, icon.svgColor), "utf8");
  ok(icon.svgColor.endsWith("-color.svg") && colored.includes(`fill="${icon.color}"`) &&
     colored.includes('fill-rule="evenodd"'),
    `${icon.svgColor} precisa ser a versão colorida do ícone para o mapa`);
});
ok(Object.keys(conversion).length === 5 &&
   Object.values(conversion).every((s) => typeof s.alpha_mae_0_255 === "number" &&
     s.alpha_mae_0_255 < 12 && s.points > 30),
  "a conversão precisa preservar o alfa e gerar paths com detalhe suficiente");

// Ícones de navaid gerados por tools/build_navaid_icons.py a partir dos PNGs
// do usuário. O backend só tem VOR/NDB; VOR-DME e VORTAC ficam como assets
// prontos para a melhoria seguinte, sem aparecer na legenda ainda.
const navDir = path.join(root, "simnav", "static", "assets", "navaid-icons");
const navManifest = JSON.parse(fs.readFileSync(path.join(navDir, "manifest.json"), "utf8"));
const navConversion = JSON.parse(fs.readFileSync(path.join(navDir, "conversion.json"), "utf8"));
ok(navManifest.schema === 1 && navManifest.legend.join(",") === "vor,ndb",
  "o manifesto de navaids precisa marcar somente VOR e NDB como ícones da legenda");
ok(navManifest.icons.length === 4 &&
   ["vor", "vor-dme", "vortac", "ndb"].every((id) => navManifest.icons.some((i) => i.id === id)),
  "os quatro desenhos de navaid do usuário precisam estar convertidos");
["VOR", "VOR-DME", "VORTAC", "NDB"].forEach((name) => {
  const svg = fs.readFileSync(path.join(navDir, `${name}.svg`), "utf8");
  const webp = fs.readFileSync(path.join(navDir, `${name}.webp`));
  ok(svg.includes("<svg") && svg.includes("viewBox=") &&
     svg.includes('fill-rule="evenodd"') && svg.includes("<path") &&
     svg.includes('fill="currentColor"'),
    `${name}.svg precisa ser um path vetorial neutro com buracos preservados`);
  ok(webp.length > 1000 && webp.subarray(0, 4).toString("ascii") === "RIFF" &&
     webp.subarray(8, 12).toString("ascii") === "WEBP",
    `${name}.webp precisa ser um WebP válido`);
});
navManifest.icons.forEach((icon) => {
  const colored = fs.readFileSync(path.join(navDir, icon.svgColor), "utf8");
  ok(icon.svgColor.endsWith("-color.svg") && colored.includes(`fill="${icon.color}"`) &&
     colored.includes('fill-rule="evenodd"'),
    `${icon.svgColor} precisa ser a versão colorida do ícone para mapa/chip`);
});
ok(app.includes("vor: '<image href=\"assets/navaid-icons/VOR-color.svg\"") &&
   app.includes("ndb: '<image href=\"assets/navaid-icons/NDB-color.svg\"") &&
   app.includes('preserveAspectRatio="xMidYMid meet"'),
  "os chips VOR/NDB da barra precisam usar os ícones criados, não os glifos genéricos");
ok(Object.keys(navConversion).length === 4 &&
   Object.values(navConversion).every((s) => typeof s.alpha_mae_0_255 === "number" &&
     s.alpha_mae_0_255 < 12 && s.points > 30),
  "a conversão de navaids precisa preservar o alfa e gerar paths com detalhe suficiente");
ok(css.includes('-webkit-mask-image: url("assets/navaid-icons/VOR.svg")') &&
   css.includes('mask-image: url("assets/navaid-icons/VOR.svg")') &&
   css.includes('-webkit-mask-image: url("assets/navaid-icons/NDB.svg")') &&
   css.includes('mask-image: url("assets/navaid-icons/NDB.svg")') &&
   css.includes("mask-size: contain"),
  "a legenda precisa aplicar os SVGs de navaid como máscara, mantendo as cores do mapa");
ok(css.includes(".plan-wac-legend__sym--vor {") &&
   css.includes("width: 26px; height: 22px;") &&
   css.includes(".plan-wac-legend__sym--ndb {") &&
   css.includes("width: 22px; height: 22px;") &&
   !css.includes(".plan-wac-legend__sym--vor { border: 2.5px solid"),
  "os ícones precisam ser proporcionais aos 22 px dos símbolos de aeroporto");

ok(app.includes("function planPickModeActive()") && app.includes("function updatePlanMapLegend()") &&
   app.includes('const el = document.getElementById("plan-map-legend");') &&
   app.includes("el.classList.toggle(\"hidden\", !planPickModeActive() || measuring)"),
  "a legenda precisa aparecer somente na escolha de aeroportos, sem medição ativa");
ok(app.includes("updatePlanMapLegend();"), "a legenda precisa ser sincronizada ao armar e desarmar a escolha");
ok(html.includes("&amp;pesq50") && !html.includes("&amp;pesq16") &&
   !html.includes("&amp;pesq17") && !html.includes("&amp;pesq18") && !html.includes("&amp;pesq19") &&
   !html.includes("&amp;pesq20") && !html.includes("&amp;pesq21") && !html.includes("&amp;pesq22") &&
   !html.includes("&amp;pesq23") && !html.includes("&amp;pesq24") && !html.includes("&amp;pesq25") &&
   !html.includes("&amp;pesq26") && !html.includes("&amp;pesq27") && !html.includes("&amp;pesq28") &&
   !html.includes("&amp;pesq29") && !html.includes("&amp;pesq30") &&
   !html.includes("&amp;pesq31") && !html.includes("&amp;pesq32") && !html.includes("&amp;pesq33") &&
   !html.includes("&amp;pesq34") && !html.includes("&amp;pesq35") &&
   !html.includes("&amp;pesq36") && !html.includes("&amp;pesq37") && !html.includes("&amp;pesq38") &&
   !html.includes("&amp;pesq39"),
  "o cache-bust da etapa 81 ausente");

ok(app.includes("function airportMarker(feature)") &&
   !app.includes("${f.rwys || 0} pista(s)") &&
   app.includes("${symbol.label} · ${fmt(f.elev, 0)} ft"),
  "o popup do aeroporto não pode mostrar a quantidade de pistas");

console.log(`OK: ${checks} checks OK — símbolos WAC do Plano de Voo.`);
