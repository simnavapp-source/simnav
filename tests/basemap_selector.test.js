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
const sw = fs.readFileSync(path.join(root, "simnav", "static", "sw-wms.js"), "utf8");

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
  app.slice(start, end) + "\n;globalThis.__basemaps = { BASEMAPS, DEFAULT_BASEMAP, normalizeBasemap, AISWEB_WMS, " +
    "AISWEB_WAC_LAYERS, AISWEB_ARC_LAYERS, AISWEB_ENRC_L_LAYERS, AISWEB_ENRC_H_LAYERS, " +
    "AISWEB_CCV_REA_LAYERS, AISWEB_CCV_REH_LAYERS, aiswebCorredorLayers, " +
    "AISWEB_LAYER_BBOXES, aiswebFilterLayers };",
  context
);
const {
  BASEMAPS, DEFAULT_BASEMAP, normalizeBasemap, AISWEB_WMS,
  AISWEB_WAC_LAYERS, AISWEB_ARC_LAYERS, AISWEB_ENRC_L_LAYERS, AISWEB_ENRC_H_LAYERS,
  AISWEB_CCV_REA_LAYERS, AISWEB_CCV_REH_LAYERS, aiswebCorredorLayers,
  AISWEB_LAYER_BBOXES, aiswebFilterLayers,
} = context.__basemaps;

const expected = [
  "osm", "osm_dark", "topo", "satellite", "satellite_labels",
  "chart_wac", "chart_arc", "chart_enrc_l", "chart_enrc_h", "chart_corredores",
  "chart_us_vfr", "chart_us_vfr_terminal", "chart_us_ifr_low", "chart_us_ifr_high",
  "chart_ofm", "chart_es_ais",
];
ok(DEFAULT_BASEMAP === "osm", "padrão deve ser uma fonte sem chave");
ok(Object.keys(BASEMAPS).join(",") === expected.join(","), "lista de mapas base inesperada");
expected.forEach((id) => {
  const def = BASEMAPS[id];
  ok(def && def.name && def.detail && def.url && def.attribution && def.thumb,
    `metadados incompletos em ${id}`);
  // Fontes WMS são renderizadas sob demanda: não têm zoom nativo fixo.
  // A WAC usa cache local próprio e para no z11 (sem upscale com artefatos).
  // Tiles já cacheados (FAA) têm faixa nativa própria e podem ser ampliados.
  const minMaxZoom = id === "chart_wac" ? 11 : 14;
  const nativeOk = def.wms
    ? (def.maxNativeZoom == null ||
        (def.maxNativeZoom >= 14 && def.maxNativeZoom <= def.maxZoom))
    : (def.maxNativeZoom == null || def.maxNativeZoom <= def.maxZoom);
  ok(def.maxZoom >= minMaxZoom && nativeOk,
    `maxZoom/maxNativeZoom inválidos em ${id}`);
  ok(def.attribution.length > 12, `atribuição ausente em ${id}`);
});
ok(["", null, undefined, "inexistente", "esri", "carto", "aisweb_corredor"]
  .every((v) => normalizeBasemap(v) === "osm"),
  "id desconhecido (inclusive o legado do config.json) deve cair no padrão");
// Temas escuros e satélite saíram da seleção: só OSM e OpenTopoMap entre os
// mapas básicos. As cartas aeronáuticas continuam disponíveis.
const hidden = ["osm_dark", "satellite", "satellite_labels"];
const visible = expected.filter((id) => hidden.indexOf(id) === -1);
ok(visible.every((id) => normalizeBasemap(id) === id), "id válido não pode ser alterado");
ok(hidden.every((id) => normalizeBasemap(id) === "osm"),
  "mapa fora da seleção não pode ser restaurado pelo config antigo");
ok(app.includes("HIDDEN_BASEMAPS.has(key)"), "o seletor precisa esconder os mapas fora da seleção");

// Cartas AISWEB: WMS oficial, sem PDF convertido e sem credenciais.
const aiswebIds = ["chart_wac", "chart_arc", "chart_enrc_l", "chart_enrc_h", "chart_corredores"];
context.activeAircraftTypeForBasemap = () => "asa-fixa";
aiswebIds.forEach((id) => {
  const def = BASEMAPS[id];
  const thumbSrc = typeof def.thumb === "function" ? def.thumb() : def.thumb;
  ok(def.wms === true && def.url === "https://geoaisweb.decea.mil.br/geoserver/ows",
    `${id} deve usar o WMS público do GeoAISWEB`);
  ok(def.attribution.includes("AISWEB") && thumbSrc.includes("service=WMS&version=1.1.1"),
    `atribuição/miniatura WMS ausente em ${id}`);
  const esperadoMaxZoom = id === "chart_wac" ? 11 : 18;
  ok(def.maxZoom === esperadoMaxZoom && def.maxNativeZoom == null,
    `WMS não pode fixar zoom nativo (upscale duplo) em ${id}`);
});

// FAA: tiles oficiais e públicos, sem proxy e sem chave.
const faaIds = ["chart_us_vfr", "chart_us_vfr_terminal", "chart_us_ifr_low", "chart_us_ifr_high"];
faaIds.forEach((id) => {
  const def = BASEMAPS[id];
  ok(def.url.startsWith(
    "https://tiles.arcgis.com/tiles/ssFJjBXIUyZDrSYZ/arcgis/rest/services/"
  ) && def.url.endsWith("/MapServer/tile/{z}/{y}/{x}"),
    `${id} deve usar o serviço de tiles oficial da FAA (z/y/x)`);
  ok(def.coverage && def.coverage.countries.join(",") === "US" &&
    def.coverage.label === "EUA",
    `${id} precisa declarar cobertura EUA`);
  ok(def.group === "América do Norte", `${id} precisa ficar no grupo da América do Norte`);
  ok(def.thumb.includes("/MapServer/tile/"), `${id} precisa de miniatura de tile real`);
  ok(def.attribution.includes("FAA"), `${id} precisa atribuir a FAA`);
});

// open flightmaps: sobreposição VFR europeia sob licença pública (OFMA).
const ofm = BASEMAPS.chart_ofm;
ok(ofm.url === "https://nwy-tiles-api.prod.newaydata.com/tiles/{z}/{x}/{y}.png?path=latest/aero/latest",
  "OFM deve usar o serviço XYZ público da open flightmaps");
ok(ofm.underlay === true && ofm.minZoom >= 7,
  "OFM é sobreposição transparente e precisa do OSM por baixo");
ok(ofm.coverage && ofm.coverage.countries.includes("DE") &&
  ofm.coverage.countries.includes("FR") && ofm.coverage.countries.includes("IT") &&
  ofm.coverage.label.includes("Europa"),
  "OFM precisa declarar a cobertura europeia");
ok(ofm.group === "Europa", "OFM precisa ficar no grupo Europa");
ok(ofm.attribution.includes("open flightmaps"),
  "OFM precisa atribuir a base OFMA");
ok(ofm.maxNativeZoom === 12 && ofm.maxZoom >= 14,
  "OFM tem detalhe nativo até z12 e pode ser ampliado");

// ENAIRE: WMS oficial do AIS espanhol, também como sobreposição.
const es = BASEMAPS.chart_es_ais;
ok(es.url === "https://servais.enaire.es/insignia/services/INSIGNIA_SRV/Aero_SRV_AIRAC_V1/MapServer/WMSServer",
  "Espanha deve usar o WMS público da ENAIRE");
ok(es.wmsOverlay === true && es.underlay === true && es.layers.includes("20"),
  "Insignia VFR é WMS sobreposto ao OSM e inclui as rotas VFR");
ok(es.coverage && es.coverage.countries.join(",") === "ES" && es.coverage.label === "Espanha",
  "Insignia VFR precisa declarar cobertura Espanha");
ok(es.group === "Europa", "Insignia VFR precisa ficar no grupo Europa");
ok(es.attribution.includes("ENAIRE"), "Insignia VFR precisa atribuir a ENAIRE");
ok(es.thumb.includes("REQUEST=GetMap") && es.thumb.includes("LAYERS=7,9,19,20,22,26"),
  "miniatura da ENAIRE precisa ser um GetMap real");
ok(app.includes("if (def.wms || def.wmsOverlay || def.underlay) {"),
  "sobreposições transparentes precisam manter o OSM por baixo");
ok(app.includes("} else if (def.wmsOverlay) {"),
  "WMS genérico (ENAIRE) precisa de ramo próprio, sem o pré-processamento do GeoAISWEB");

// Catálogo global: os sete agrupamentos continentais e as camadas realmente
// implementadas precisam estar registrados, mesmo quando não há fonte pública.
const catalog = JSON.parse(
  fs.readFileSync(path.join(root, "catalog", "map_layers.json"), "utf8")
);
ok(catalog.continents.length === 7,
  "catálogo precisa cobrir os sete agrupamentos continentais");
["chart_wac", "chart_us_vfr", "chart_ofm", "chart_es_ais"].forEach((id) => {
  ok(catalog.implemented_layers.some((layer) => layer.id === id),
    `camada ${id} ausente do catálogo global`);
});
ok(app.includes('navigator.serviceWorker.register("./sw-wms.js?v=20261212cartas1", { scope: "./" })') &&
  app.includes("function registerAiswebWmsCache()"),
  "o cache de tiles precisa ser registrado no service worker do navegador");
ok(!app.includes("/api/wms/") && !app.includes("AISWEB_WMS_PROXY"),
  "o cache não pode virar backend novo: o WMS oficial continua sendo a fonte");
ok(sw.includes('const CACHE = "simnav-wms-cartas1"') &&
  sw.includes('WMS_HOST = "geoaisweb.decea.mil.br"') &&
  sw.includes('response.type === "opaque"') && sw.includes("cache.put(request, response.clone())") &&
  sw.includes("event.respondWith(pending)") && sw.includes("event.waitUntil(pending)"),
  "service worker precisa cachear respostas opacas do GetMap sob a mesma origem");
const wmsDefSrc = app.slice(
  app.indexOf("function aiswebWmsDef("), app.indexOf("function aiswebCorredorLayers()")
);
ok(wmsDefSrc.length > 0 && !wmsDefSrc.includes("maxNativeZoom:"),
  "definição WMS não pode fixar maxNativeZoom: o Leaflet esticaria o tile de z14 até z18");
ok(AISWEB_WAC_LAYERS.length === 46 && AISWEB_WAC_LAYERS.every((n) => /^ICA:WAC_/.test(n)),
  "as 46 folhas WAC precisam estar registradas");
ok(AISWEB_ARC_LAYERS.length === 18 && AISWEB_ARC_LAYERS.every((n) => /^ICA:ARC_/.test(n)),
  "as 18 folhas ARC precisam estar registradas");
ok(AISWEB_ENRC_L_LAYERS.length === 9 && AISWEB_ENRC_L_LAYERS.join(",") ===
  Array.from({ length: 9 }, (_, i) => `ICA:ENRC_L${i + 1}`).join(","), "ENRC L1–L9 incompletas");
ok(AISWEB_ENRC_H_LAYERS.length === 9 && AISWEB_ENRC_H_LAYERS.join(",") ===
  Array.from({ length: 9 }, (_, i) => `ICA:ENRC_H${i + 1}`).join(","), "ENRC H1–H9 incompletas");
ok(BASEMAPS.chart_enrc_l.wmsLayers === AISWEB_ENRC_L_LAYERS &&
  BASEMAPS.chart_enrc_h.wmsLayers === AISWEB_ENRC_H_LAYERS &&
  BASEMAPS.chart_wac.wmsLayers === AISWEB_WAC_LAYERS &&
  BASEMAPS.chart_arc.wmsLayers === AISWEB_ARC_LAYERS &&
  !app.includes("wmsAutoZoom") && !app.includes("entry.zoomHandler"),
  "ENRC L/H, WAC e ARC precisam ser opções separadas com suas próprias folhas");
ok(AISWEB_CCV_REA_LAYERS.length === 23 && AISWEB_CCV_REA_LAYERS.every((n) => /^ICA:CCV_REA_/.test(n)),
  "corredores visuais REA incompletos");
ok(AISWEB_CCV_REH_LAYERS.length === 9 && AISWEB_CCV_REH_LAYERS.every((n) => /^ICA:CCV_REH_/.test(n)),
  "corredores visuais REH incompletos");
context.activeAircraftTypeForBasemap = () => "asa-fixa";
ok(aiswebCorredorLayers() === AISWEB_CCV_REA_LAYERS, "asa fixa deve usar corredores REA");
context.activeAircraftTypeForBasemap = () => "asa-rotativa";
ok(aiswebCorredorLayers() === AISWEB_CCV_REH_LAYERS, "asa rotativa deve usar corredores REH");
ok(app.includes("function activeAircraftTypeForBasemap()") &&
  app.includes("activeProfileForPlan(plan)") && app.includes("cfgState.perfis"),
  "o filtro de corredores precisa consultar o perfil ativo");
ok(app.includes("function refreshAiswebCorridorBasemap()") && app.includes("planStore.subscribe") &&
  app.includes("refreshAiswebCorridorBasemap();"),
  "trocar o perfil precisa atualizar a camada de corredores e o seletor");

// Desempenho: tile de 1024 px mantém a resolução por pixel de 256 px com 1/4
// das requisições; prévia progressiva + fila centrípeta evitam espera longa.
ok(app.includes("const AISWEB_TILE_SIZE = 1024;") &&
  app.includes("const AISWEB_PREVIEW_MAX = 512;") &&
  app.includes("const AISWEB_PREVIEW_PANE = \"simnavAiswebPreview\";"),
  "tile AISWEB de 1024 px com prévia limitada ausente");
ok(app.includes("function installAiswebTileScheduler(") &&
  app.includes("const LIMIT = layer._simnavTileLimit || 4;") &&
  app.includes("queue.sort((a, b) => a.order - b.order)") &&
  app.includes("Promise.resolve().then(pump)"),
  "fila centrípeta de tiles WMS ausente");
ok(app.includes("function aiswebPreviewUrl(") && app.includes("function showAiswebPreview(") &&
  app.includes("function hideAiswebPreview(") && app.includes("L.imageOverlay(url"),
  "prévia progressiva da carta ausente");

// Filtro por extensão aplicado à prévia: a imagem da viewport inteira com as 9
// folhas ENRC demorava o mesmo que os tiles e competia com eles no servidor.
ok(Object.keys(AISWEB_LAYER_BBOXES).length === 114, "as 114 extensões de folhas precisam estar registradas");
ok(AISWEB_ARC_LAYERS.every((name) => Array.isArray(AISWEB_LAYER_BBOXES[name]) &&
  AISWEB_LAYER_BBOXES[name].length === 4), "toda folha ARC precisa ter extensão CRS:84 registrada");
ok([...AISWEB_WAC_LAYERS, ...AISWEB_ENRC_L_LAYERS, ...AISWEB_ENRC_H_LAYERS,
  ...AISWEB_CCV_REA_LAYERS, ...AISWEB_CCV_REH_LAYERS]
  .every((name) => Array.isArray(AISWEB_LAYER_BBOXES[name]) && AISWEB_LAYER_BBOXES[name].length === 4),
  "toda camada WMS usada precisa ter extensão CRS:84 conhecida");
ok(AISWEB_LAYER_BBOXES["ICA:ENRC_H5"].join(",") === "-61.802436,-25.147654,-45.244863,-14.690158",
  "extensão da ENRC H5 divergente do GetCapabilities");
ok(aiswebFilterLayers(AISWEB_ENRC_H_LAYERS, -48.1641, -15.2842, -47.8125, -14.9448).join(",") ===
  "ICA:ENRC_H5,ICA:ENRC_H6", "viewport no encontro de SP/RJ deve pedir H5 e H6");
ok(aiswebFilterLayers(AISWEB_WAC_LAYERS, -47.5, -23.5, -46.5, -22.5).join(",") ===
  "ICA:WAC_3262_SAO_PAULO", "viewport sobre SP deve pedir só a WAC de São Paulo");
ok(aiswebFilterLayers(AISWEB_WAC_LAYERS, 10, 40, 11, 41).length === AISWEB_WAC_LAYERS.length,
  "fora da cobertura o filtro precisa manter a lista (nunca layers vazio)");
ok(aiswebFilterLayers(["ICA:FOLHA_NOVA"], -47, -23, -46, -22).join(",") === "ICA:FOLHA_NOVA",
  "folha ainda não registrada não pode ser descartada");
ok(app.includes("aiswebFilterLayers(layers, b.getWest()"),
  "a prévia precisa pedir só as folhas que cruzam a viewport");
ok(app.includes("if (map.getZoom() < 14) { hideAiswebPreview(map); return; }"),
  "prévia precisa ser suprimida em zoom baixo para não disputar servidor com os tiles");

// Licenças/termos: nenhuma fonte com chave, cartão ou uso proibido.
const allUrls = expected.map((id) => BASEMAPS[id].url + (BASEMAPS[id].labels ? BASEMAPS[id].labels.url : "")).join(" ");
// O ArcGIS Online da FAA é o único "arcgis" permitido: serviço público do
// próprio órgão, sem chave nem token. Qualquer outro item ArcGIS seria suspeito.
const semFaa = allUrls.replace(
  /https:\/\/tiles\.arcgis\.com\/tiles\/ssFJjBXIUyZDrSYZ\/arcgis\/rest\/services\/\S*/g, ""
);
ok(!/arcgis|cartocdn|mapbox|googleapis|api_key|access_token|subscription/i.test(semFaa),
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
ok(apply.includes("map.removeLayer(prev.layer)") && apply.includes("map.removeLayer(prev.baseLayer)") &&
  apply.includes("map.removeLayer(prev.labelLayer)"),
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
ok(apply.includes("L.tileLayer.wms(def.url") && apply.includes("layers: wmsLayers") &&
  apply.includes('srs: "EPSG:4326"') && apply.includes("transparent: true"),
  "o WMS da AISWEB precisa virar camada de tiles com bbox em graus (EPSG:4326)");
ok(apply.includes("tileSize: AISWEB_TILE_SIZE") &&
  apply.includes("updateWhenZooming: false") && apply.includes("updateWhenIdle: true"),
  "WMS precisa pedir menos tiles e não requisitar durante a animação de zoom");
ok(apply.includes("baseLayer = L.tileLayer(BASEMAPS.osm.url") &&
  apply.includes("baseLayer.addTo(map)") &&
  apply.includes("maxNativeZoom: BASEMAPS.osm.maxNativeZoom"),
  "cartas AISWEB precisam de fundo OSM para continuar onde a folha REA/REH termina");
ok(apply.includes("aiswebWmsTileUrl(coords, wmsLayers, px)") &&
  apply.includes("AISWEB_TILE_SIZE * 2") && apply.includes("coords.z >= 15"),
  "o dobro de pixels deve ser pedido em telas densas e em zoom alto, sem custo nas repetições");
ok(apply.includes("installAiswebTileScheduler(layer, map)") &&
  apply.includes('layer.on("loading"') && apply.includes('layer.on("load"') &&
  apply.includes("showAiswebPreview(map, entry)") && apply.includes("hideAiswebPreview(map)"),
  "fila centrípeta e prévia progressiva precisam estar ligadas à camada WMS");
ok(apply.includes("layer._simnavTileLimit = 8") &&
  apply.includes("if (localGroup && layer)") &&
  app.includes("const LIMIT = layer._simnavTileLimit || 4"),
  "os tiles locais precisam de fila mais larga que a do GetMap ao vivo");
ok(apply.includes("prev.previewTimer") && apply.includes("entry.previewTimer = setTimeout"),
  "temporizador da prévia precisa ser cancelado ao trocar de mapa base");
ok(apply.includes('typeof def.wmsLayers === "function" ? def.wmsLayers() : def.wmsLayers'),
  "camadas dinâmicas dos corredores precisam ser resolvidas ao aplicar o mapa");
ok(app.includes('typeof def.thumb === "function" ? def.thumb() : def.thumb'),
  "a miniatura dos corredores precisa acompanhar o perfil ativo");

// O cache local precisa escolher o centro da folha de referência como
// miniatura; o primeiro tile do manifesto costuma ser um canto vazio.
const localStart = app.indexOf("const AISWEB_LOCAL_ROOT = ");
const localEnd = app.indexOf("function showAiswebPreview(");
ok(localStart > 0 && localEnd > localStart, "helpers do cache local ausentes");
// O fallback e a prévia precisam pedir bbox em graus: a AISWEB devolve PNG
// transparente quando recebe bbox em metros com srs=EPSG:3857.
ok(app.includes("const AISWEB_TILE_VERSION = ") &&
  app.includes('const AISWEB_ARC_TILE_VERSION = "20261212webp2"') &&
  app.includes('group === "arc" ? AISWEB_ARC_TILE_VERSION : AISWEB_TILE_VERSION') &&
  app.includes("aiswebLocalTileUrl(localGroup, key)") &&
  app.includes("return aiswebLocalTileUrl(group, key);"),
  "os PNGs locais precisam de query de versão; a ARC regenerada usa versão própria");
const localCtx = {
  AISWEB_LAYER_BBOXES,
  AISWEB_PREVIEW_MAX: 512,
  AISWEB_WMS,
  aiswebFilterLayers,
  window: {
    SIMNAV_CHART_TILES: {
      groups: {
        rea: { tiles: { "3/2/4": 1, "6/23/36": 1 } },
        arc: { tiles: { "6/23/34": 1 } },
      },
    },
  },
};
vm.runInNewContext(
  app.slice(localStart, localEnd) +
    "\n;globalThis.__local = {" +
    "thumb: aiswebLocalThumb('rea')," +
    "arcThumb: aiswebLocalThumb('arc')," +
    "wms: aiswebWmsTileUrl({z:11,x:758,y:1161}, ['ICA:WAC_3262_SAO_PAULO'])," +
    "preview: aiswebPreviewUrl(" +
    "{getBounds:()=>({pad:()=>({getWest:()=>-47.2,getSouth:()=>-23.6," +
    "getEast:()=>-46.5,getNorth:()=>-22.5})}),getSize:()=>({x:800,y:600})," +
    "options:{crs:{project:(p)=>p}}}, ['ICA:WAC_3262_SAO_PAULO'])};",
  localCtx
);
ok(localCtx.__local.thumb === "./chart_tiles/rea/6/23/36.png?v=20261212webp2",
  "miniatura REA local deve usar o centro da folha XP1/São Paulo com cache-bust");
ok(AISWEB_LAYER_BBOXES["ICA:ARC_ANAPOLIS"] &&
  localCtx.__local.arcThumb === "./chart_tiles/arc/6/23/34.png?v=20261212webp2",
  "miniatura ARC local deve usar o centro da folha ANAPOLIS com cache-bust da regeneração");
// O pacote embutido no instalador é WebP; o manifesto escolhe a extensão.
const webpCtx = {
  window: {
    SIMNAV_CHART_TILES: {
      format: "webp",
      version: "webp-abc123",
      groups: { rea: { tiles: { "6/23/36": 1 } } },
    },
  },
};
vm.runInNewContext(
  app.slice(localStart, localEnd) +
    "\n;globalThis.__url = aiswebLocalTileUrl('rea', '6/23/36');",
  webpCtx
);
ok(webpCtx.__url === "./chart_tiles/rea/6/23/36.webp?v=webp-abc123",
  "pacote do instalador em WebP precisa usar a extensão .webp e o token do manifesto");
ok(localCtx.__local.wms.includes("srs=EPSG%3A4326") &&
  localCtx.__local.wms.includes("width=256&height=256") &&
  localCtx.__local.wms.includes("bbox=-46.") && !localCtx.__local.wms.includes("3857"),
  "fallback WMS de tile deve usar bbox geográfico em EPSG:4326");
ok(localCtx.__local.preview.includes("srs=EPSG%3A4326") &&
  localCtx.__local.preview.includes("bbox=-47.200000,-23.600000,-46.500000,-22.500000") &&
  !localCtx.__local.preview.includes("3857"),
  "prévia WMS deve usar bbox geográfico em EPSG:4326");
ok(html.includes("app.js?v=20261212cartas1&amp;tiles17&amp;dir2&amp;wxgif3&amp;heli1&amp;wind1&amp;nodots1&amp;card1&amp;onewin4&amp;cand8&amp;cartas7&amp;arc1"),
  "o script do app precisa ser recarregado após a regeneração da ARC");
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
  app.includes("followAircraft(shown, true, map)") &&
  app.includes("setFollowAircraft(true)"),
  "clique da mira não centraliza/ativa follow");
ok(!/zoom(end)?[^\n]*setFollowAircraft\(false\)/.test(app) &&
  app.includes('state.map.on("dragstart", () => setFollowAircraft(false))'),
  "zoom não pode desligar follow; drag deve desligar");
ok(zoomBlock.includes('map.on("dragstart", () => setFollowAircraft(false))'),
  "arrastar o mapa do Plano também precisa soltar o follow da aeronave virtual");
ok(!html.includes('id="follow-aircraft"') && !html.includes("Seguir aeronave") &&
  !css.includes(".follow-btn"), "botão grande antigo ainda existe");

console.log(`${checks} checks OK`);
