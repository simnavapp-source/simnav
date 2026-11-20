// Etapa 1: seletor de mapa base compartilhado, fontes gratuitas e mira de follow.
//   node tests/basemap_selector.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const cfg = fs.readFileSync(path.join(root, "simnav", "config.py"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

// Registro executável: garante fallback e metadados de cada fonte.
const start = app.indexOf("const OSM_ATTRIBUTION = ");
const end = app.indexOf("function normalizeAircraftModel(id)");
ok(start > 0 && end > start, "registro de mapas base não encontrado");
const context = {};
vm.runInNewContext(
  app.slice(start, end) + "\n;globalThis.__basemaps = { BASEMAPS, DEFAULT_BASEMAP, normalizeBasemap };",
  context
);
const { BASEMAPS, DEFAULT_BASEMAP, normalizeBasemap } = context.__basemaps;

const expected = ["osm", "osm_dark", "topo", "satellite", "satellite_labels"];
ok(DEFAULT_BASEMAP === "osm", "padrão deve ser uma fonte sem chave");
ok(Object.keys(BASEMAPS).join(",") === expected.join(","), "lista de mapas base inesperada");
expected.forEach((id) => {
  const def = BASEMAPS[id];
  ok(def && def.name && def.detail && def.url && def.attribution && def.thumb,
    `metadados incompletos em ${id}`);
  ok(def.maxZoom >= 14 && def.maxNativeZoom >= 14 && def.maxNativeZoom <= def.maxZoom,
    `maxZoom/maxNativeZoom inválidos em ${id}`);
  ok(def.attribution.length > 12, `atribuição ausente em ${id}`);
});
ok(["", null, undefined, "inexistente", "esri", "carto"].every((v) => normalizeBasemap(v) === "osm"),
  "id desconhecido deve cair no padrão");
ok(expected.every((id) => normalizeBasemap(id) === id), "id válido não pode ser alterado");

// Licenças/termos: nenhuma fonte com chave, cartão ou uso proibido.
const allUrls = expected.map((id) => BASEMAPS[id].url + (BASEMAPS[id].labels ? BASEMAPS[id].labels.url : "")).join(" ");
ok(!/arcgis|cartocdn|mapbox|googleapis|api_key|access_token|subscription/i.test(allUrls),
  "fonte que exige chave entrou no registro");
ok(allUrls.includes("tile.openstreetmap.org") && allUrls.includes("tile.opentopomap.org") &&
  allUrls.includes("tiles.maps.eox.at"), "fontes gratuitas esperadas ausentes");
ok(BASEMAPS.satellite.url.includes("{z}/{y}/{x}") && BASEMAPS.satellite_labels.labels.url.includes("{z}/{y}/{x}"),
  "WMTS da EOX usa ordem z/y/x (linha/coluna), diferente do XYZ");
ok(BASEMAPS.satellite.attribution.includes("EOX IT Services GmbH") &&
  BASEMAPS.satellite.attribution.includes("Copernicus Sentinel data 2025"),
  "atribuição exata da EOX ausente");
ok(BASEMAPS.topo.attribution.includes("OpenTopoMap") && BASEMAPS.topo.attribution.includes("OpenStreetMap"),
  "atribuição do OpenTopoMap incompleta");
ok(BASEMAPS.osm.attribution === BASEMAPS.osm_dark.attribution, "o modo escuro usa os mesmos dados/attribution");
ok(BASEMAPS.topo.maxZoom === 17 && BASEMAPS.satellite.maxNativeZoom === 18 &&
  BASEMAPS.satellite_labels.labels.maxZoom === 14,
  "tetos de detalhe divergentes da licença/cobertura das fontes");
ok(cfg.includes('"basemap": "osm"'), "default de mapa base ausente no config.py");

// Troca isolada da camada de tiles: overlays, rota e aeronave permanecem.
const apply = app.slice(app.indexOf("function applyBasemap(map, id)"), app.indexOf("function setBasemap(id"));
ok(apply.includes("map.removeLayer(prev.layer)") && apply.includes("map.removeLayer(prev.labelLayer)"),
  "a troca precisa remover apenas as camadas do mapa base anterior");
ok(!apply.includes("map.remove()") && !apply.includes("map.eachLayer"),
  "a troca não pode desmontar o mapa nem os overlays");
ok(apply.includes('map.createPane("simnavLabelsPane")') && apply.includes('labelsPane.style.zIndex = "250"'),
  "rótulos do satélite precisam de pane próprio acima dos tiles");
ok(apply.includes('container.querySelector(".leaflet-tile-pane")') &&
  apply.includes('tilePane.style.filter = def.filter || ""'),
  "contraste automático deve atingir só os tiles");
ok(apply.includes("map.setMaxZoom(def.maxZoom)"), "maxZoom do mapa não acompanha a fonte");
ok(apply.includes("layer.on(\"tileerror\"") && apply.includes("errors >= 3") &&
  apply.includes("setBasemap(DEFAULT_BASEMAP, false)"), "fallback ao padrão ausente");
ok(app.includes("state.mapRegistry.forEach((m) => applyBasemap(m, key))"),
  "a preferência precisa valer para Mapa, Plano e demais mapas montados");
ok(app.includes("basemap: normalizeBasemap(state.basemap)") &&
  app.includes("state.basemap = normalizeBasemap(mp.basemap)"),
  "preferência de mapa base não é lida/gravada");

// Popover com miniaturas, nome e seleção destacada.
ok(html.includes('id="basemap-btn-map"') && html.includes('data-basemap-anchor="map"') &&
  html.includes('data-basemap-anchor="plan"'), "mesmo componente não está nos dois mapas");
ok(html.includes('data-pm-panel="map"') && html.includes('data-pm-panel="layers"'),
  "botões azuis do Plano de Voo foram removidos");
ok(app.includes('pop.className = "basemap-popover hidden"') &&
  app.includes('<div class="basemap-popover__head">Mapa base</div>'), "popover do seletor ausente");
ok(app.includes('class="basemap-item__thumb"') && app.includes("basemap-item__labels") &&
  app.includes("basemap-item__meta") && app.includes("basemap-item__check"),
  "miniaturas/nome/seleção do seletor ausentes");
ok(app.includes('class="basemap-item${selected ? " selected" : ""}"') &&
  app.includes('aria-pressed="${selected}"'), "item selecionado não está destacado");
ok(app.includes('uiIcon("check", 14)'), "marca de seleção do item ausente");
ok(app.includes("document.addEventListener(\"pointerdown\", onBasemapOutside, true)") &&
  app.includes('if (ev.key === "Escape") closeBasemapSelector()'),
  "fechar por clique fora/Escape ausente");
ok(app.includes("if (btn.hasAttribute(\"data-basemap-anchor\"))") &&
  app.includes("openBasemapSelector(btn, routeMap)") && app.includes("this.showWeatherPanel(false)"),
  "botão superior azul não abre o seletor preservando o painel de clima");
ok(css.includes(".basemap-popover") && css.includes(".basemap-item.selected") &&
  css.includes(".basemap-item__thumb") && css.includes(".basemap-btn"),
  "CSS do seletor/miniaturas ausente");

// Mira compacta de follow: junto ao zoom, abaixo do "−".
const zoomBlock = app.slice(
  app.indexOf('L.control.zoom({ position: controlPosition }).addTo(map);'),
  app.indexOf("if (opts.fullscreen) {")
);
ok(zoomBlock.includes("pm-crosshair-btn") && zoomBlock.includes("data-follow-crosshair"),
  "mira não foi adicionada logo após o controle de zoom");
ok(zoomBlock.includes("opts.crosshair !== false") &&
  app.includes("mountRouteMap(mapDiv, { interactive: true, crosshair: false })"),
  "Monitor não deve ganhar a mira");
ok(app.includes('btn.title = !hasAircraft ? "Aeronave não conectada"') &&
  app.includes('"Centralizar na aeronave"') && app.includes("btn.disabled = !hasAircraft"),
  "tooltip/desabilite da mira sem aeronave ausente");
ok(app.includes("L.DomEvent.disableClickPropagation(btn)") &&
  /followAircraft\(d, true, map\)/.test(app), "clique da mira não centraliza/ativa follow");
ok(!/zoom(end)?[^\n]*setFollowAircraft\(false\)/.test(app) &&
  app.includes('state.map.on("dragstart", () => setFollowAircraft(false))'),
  "zoom não pode desligar follow; drag deve desligar");
ok(!html.includes('id="follow-aircraft"') && !html.includes("Seguir aeronave") &&
  !css.includes(".follow-btn"), "botão grande antigo ainda existe");

console.log(`${checks} checks OK`);
