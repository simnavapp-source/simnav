// Etapa 2: modo 3D com MapLibre GL + AWS Terrain Tiles (Terrarium).
//   node tests/3d_mode.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const routeStyle = fs.readFileSync(path.join(root, "simnav", "static", "route-style.js"), "utf8");
const vendor = path.join(root, "simnav", "static", "vendor");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

// Biblioteca livre, versionada localmente (sem CDN/chave).
ok(fs.existsSync(path.join(vendor, "maplibre-gl.js")), "maplibre-gl.js não está versionado");
ok(fs.existsSync(path.join(vendor, "maplibre-gl.css")), "maplibre-gl.css não está versionado");
const license = fs.readFileSync(path.join(vendor, "LICENSE.txt"), "utf8");
ok(/MapLibre contributors/i.test(license) &&
  /Redistribution and use in source and binary forms/.test(license) &&
  /Neither the name of MapLibre GL JS/.test(license),
  "licença BSD-3-Clause da MapLibre ausente");
ok(html.includes('vendor/maplibre-gl.css?v=') && html.includes('vendor/maplibre-gl.js?v='),
  "includes da MapLibre não estão versionados");
ok(app.includes('typeof maplibregl === "undefined" || typeof maplibregl.Map !== "function"'),
  "presença da MapLibre não é verificada antes de entrar no 3D");
ok(!app.includes("maplibregl.supported"), "API removida maplibregl.supported() ainda em uso (v5)");
ok(app.includes("canvas.getContext(\"webgl2\")") && app.includes("canvas.getContext(\"webgl\")"),
  "verificação de WebGL ausente");
ok(app.includes("catch (e) {") && app.includes('toastMessage("3D indisponível: falha ao iniciar WebGL.")'),
  "falha ao criar o mapa 3D não é tratada");

// Terreno gratuito: AWS Terrain Tiles/Terrarium com CORS e atribuição dos DEMs.
ok(app.includes("https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"),
  "URL dos Terrarium tiles ausente");
ok(app.includes('encoding: "terrarium"'), "codificação Terrarium do raster-dem não foi configurada");
ok(app.includes('type: "raster-dem"') && app.includes('maxzoom: 15'),
  "fonte raster-dem de terreno ausente ou com teto incorreto");
ok(app.includes("TERRAIN_ATTRIBUTION") && app.includes("Mapzen/AWS Terrain Tiles") &&
  app.includes("EU-DEM Copernicus") && app.includes("NOAA"),
  "atribuição dos produtores de DEM (joerd) ausente");
ok(app.includes("tiles: [BASEMAPS.satellite.url]") && app.includes("maxzoom: BASEMAPS.satellite.maxNativeZoom"),
  "satélite EOX não é a base do modo 3D");
ok(app.includes('terrain: { source: "terrarium", exaggeration: this.exaggeration }'),
  "terreno não está ligado ao estilo");
ok(app.includes("exaggeration: 1.0"), "exagero padrão não é 1.0");

// Controles de câmera, norte e exagero.
ok(app.includes('data-3d="pitch-up"') && app.includes('data-3d="pitch-down"') &&
  app.includes('data-3d="north"') && app.includes("resetNorth({ duration: 400 })"),
  "controles de inclinação/retorno ao norte ausentes");
ok(app.includes('data-3d="exaggeration"') && app.includes("<option value=\"1\" selected>1.0</option>") &&
  app.includes('this.map.setTerrain({ source: "terrarium", exaggeration: this.exaggeration })'),
  "controle de exagero do terreno ausente");
ok(app.includes('data-3d="exit"') && app.includes("if (action === \"exit\") this.exit()"),
  "botão de sair do 3D ausente");
ok(app.includes("this.map.addControl(new maplibregl.NavigationControl") &&
  app.includes("maxPitch: 85") && app.includes("pitch: this.pitch") && app.includes("bearing: this.bearing"),
  "pitch/bearing não estão habilitados");
ok(app.includes("arraste com o botão direito para inclinar/girar"),
  "instrução de gesto 3D ausente");
ok(app.includes("Camadas meteorológicas desativadas"), "aviso de camadas pesadas ausente");

// Camadas pesadas desativadas com aviso e restauradas ao sair.
const heavy = app.slice(app.indexOf("disableHeavyLayers() {"), app.indexOf("controls() {"));
ok(heavy.includes("planLayerManager.setEnabled(id, false)") &&
  heavy.includes("def.group === \"active\"") && heavy.includes("this.restoredLayers = previous"),
  "camadas meteorológicas ativas não são desativadas com registro para restauração");
ok(app.includes("restoreHeavyLayers()") && app.includes("planLayerManager.setEnabled(id, true)"),
  "camadas meteorológicas não são restauradas ao sair");
ok(app.includes("if (name !== \"map\" && simnav3D.active)") &&
  app.includes("simnav3D.exit()"),
  "3D não é desmontado ao trocar de tela");

// Centro/zoom preservados na entrada/saída; follow lido ao vivo.
const enter = app.slice(app.indexOf("  enter(leafletMap, host) {"), app.indexOf("  exit() {"));
ok(enter.includes("this.center = [center.lat, center.lng]") && enter.includes("this.zoom = leafletMap.getZoom()") &&
  enter.includes("center: [this.center[1], this.center[0]]") && enter.includes("zoom: this.zoom"),
  "centro/zoom do Leaflet não são transferidos para o MapLibre");
const exit = app.slice(app.indexOf("  exit() {"), app.indexOf("  toggle(leafletMap, host) {"));
ok(exit.includes("clearInterval(this.timer)") && exit.includes("this.map.remove()") &&
  exit.includes("this.leafletMap.setView(this.center, this.zoom, { animate: false })"),
  "saída não restaura centro/zoom nem libera o WebGL/timer");
ok(app.includes("if (state.follow && d)") && app.includes("map.easeTo({ center: [d.lon, d.lat], duration: 300 })"),
  "seguimento da aeronave no 3D não usa state.follow ao vivo");
ok(app.includes("setInterval(() => this.syncOverlays(), 400)"), "sincronização de overlays não é periódica");

// Aeronave, rota e aeroportos também existem no 3D.
ok(app.includes('"simnav-route"') && app.includes('"simnav-airports"') && app.includes('"simnav-aircraft"'),
  "fonte GeoJSON de rota/aeroportos/aeronave ausente no 3D");
ok(app.includes('type: "LineString"') && app.includes('type: "Point"') &&
  app.includes("this.destination(d.lat, d.lon, d.heading || 0, 1.1)"),
  "geometria da aeronave (proa) ou dos aeroportos ausente no 3D");
ok(app.includes("...RouteStyle.mapLibreLayers()") &&
  routeStyle.includes('"simnav-route-line"') && routeStyle.includes('"#e8575a"') &&
  app.includes('"simnav-aircraft-hdg"'),
  "estilo da rota magenta/indicador de proa ausente no 3D");
ok(app.includes('id: "satellite", type: "raster", source: "satellite"'), "camada de satélite ausente no 3D");

// UI e CSS do botão/overlay.
ok(html.includes('id="map-3d-btn"') && html.includes("data-3d-toggle") &&
  html.includes('aria-pressed="false"'), "botão de alternar 3D ausente na tela Mapa");
ok(app.includes('const threeD = document.querySelector("[data-3d-toggle]")') &&
  app.includes("simnav3D.toggle(state.map, el)"), "botão 3D não está ligado ao mapa principal");
ok(app.includes("function update3DButtons()") && app.includes('btn.classList.toggle("on", simnav3D.active)'),
  "estado do botão 3D não é atualizado");
ok(css.includes(".simnav-3d") && css.includes(".simnav-3d-controls") &&
  css.includes(".simnav-3d-exag") && css.includes("#map.has-3d .leaflet-control-container"),
  "CSS do modo 3D ausente");

console.log(`${checks} checks OK`);
