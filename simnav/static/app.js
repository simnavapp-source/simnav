const SB_TABLE = {
  "AMSAN": {dist: 21, trk: 274},
  "ETEBO": {dist: 9, trk: 266},
  "RKN": {dist: 4, trk: 266},
  "TENLI": {dist: 20, trk: 291},
  "FLEVO": {dist: 25, trk: 290},
  "OMORU": {dist: 12, trk: 261},
  "PAM": {dist: 7, trk: 261},
  "EKROS": {dist: 18, trk: 252},
  "VALKO": {dist: 30, trk: 251},
  "IDRID": {dist: 13, trk: 250},
  "NOGRO": {dist: 12, trk: 261},
  "LUSOR": {dist: 19, trk: 264},
  "RINIS": {dist: 13, trk: 263},
  "IDESI": {dist: 16, trk: 267},
  "SABER": {dist: 37, trk: 251},
  "EGLL": {dist: 54, trk: 255},
};

const API = "";

// Usado por planProfileChip/effectiveManualTas durante a restauração de um
// plano manual salvo. Declarado cedo para evitar TDZ nesse caminho.
const MANUAL_DEFAULT_TAS_KT = 250; // mesmo fallback de flight/route.py

// Registro único dos modelos de aeronave. Os PNGs são gerados por
// tools/build_aircraft_icons.py a partir de source_manifest.json; pivotX/pivotY
// são frações do canvas e coincidem com a âncora do marcador no mapa.
// As silhuetas são chatas: uma cor sólida aplicada ao canal alfa, sem halo,
// contorno, sombra ou acentos escuros.
const AIRCRAFT_MODELS = [
  { id: "monomotor", name: "Monomotor", file: "MONOMOTOR", path: "/assets/aircraft-icons/base/monomotor.png", baseSize: 48, pivotX: 0.5000, pivotY: 0.4025, aliases: ["mono"] },
  { id: "instrucao", name: "Instrução", file: "INSTRUÇÃO", path: "/assets/aircraft-icons/base/instrucao.png", baseSize: 48, pivotX: 0.5004, pivotY: 0.3654, aliases: ["instrução", "instrucao"] },
  { id: "bimotor", name: "Bimotor", file: "BIMOTOR", path: "/assets/aircraft-icons/base/bimotor.png", baseSize: 48, pivotX: 0.5012, pivotY: 0.3865, aliases: ["twin"] },
  { id: "regional", name: "Regional (turboélice)", file: "COMERCIAL REGIONAL", path: "/assets/aircraft-icons/base/regional.png", baseSize: 48, pivotX: 0.4995, pivotY: 0.4383, aliases: ["comercial", "comercial_regional", "turboélice", "turboelice", "jet"] },
  { id: "executiva", name: "Jato executivo", file: "JATO EXEC 1", path: "/assets/aircraft-icons/base/executiva.png", baseSize: 48, pivotX: 0.5000, pivotY: 0.4663, aliases: ["executivo", "exec", "jato executivo"] },
  { id: "executiva2", name: "Exec. leve", file: "JATO EXEC 2", path: "/assets/aircraft-icons/base/executiva2.png", baseSize: 48, pivotX: 0.5000, pivotY: 0.4860, aliases: ["executivo 2", "executiva 2", "jato exec 2", "exec2", "exec leve"] },
  { id: "linha_aerea", name: "Linha aérea", file: "LINHA AEREA", path: "/assets/aircraft-icons/base/linha_aerea.png", baseSize: 48, pivotX: 0.5010, pivotY: 0.5121, aliases: ["linha aérea", "airliner"] },
  { id: "heavy", name: "Jato pesado", file: "HEAVY", path: "/assets/aircraft-icons/base/heavy.png", baseSize: 48, pivotX: 0.5005, pivotY: 0.4642, aliases: ["widebody", "pesado"] },
  { id: "helicoptero", name: "Helicóptero", file: "ASA ROTATIVA", path: "/assets/aircraft-icons/base/helicoptero.png", baseSize: 48, pivotX: 0.5015, pivotY: 0.5025, aliases: ["heli", "asa rotativa", "asa_rotativa"] },
];
const AIRCRAFT_COLORS = [
  { value: "#dc2626", label: "Vermelho" },
  { value: "#16a34a", label: "Verde" },
  { value: "#38bdf8", label: "Azul claro" },
  { value: "#1e3a8a", label: "Azul escuro" },
  { value: "#db2777", label: "Rosa/magenta" },
  { value: "#111827", label: "Preto" },
  { value: "#facc15", label: "Amarelo" },
  { value: "#35e0c0", label: "Ciano/turquesa" },
];
const AIRCRAFT_DEFAULT_COLOR = "#35e0c0";
const AIRCRAFT_SIZE_MIN = 24;
const AIRCRAFT_SIZE_MAX = 96;
const AIRCRAFT_SIZE_DEFAULT = 48;

// Registro único dos mapas base. Só entram fontes sem chave, com licença
// verificada e atribuição obrigatória; id desconhecido cai no padrão.
const OSM_ATTRIBUTION = "&copy; Colaboradores do OpenStreetMap";
const S2_ATTRIBUTION = "Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2025)";
const TERRAIN_ANALYSIS_ATTRIBUTION =
  "Relevo: Mapzen/AWS Terrain Tiles — ArcticDEM/DigitalGlobe/NSF, Geoscience Australia 2017, " +
  "offene Daten Österreichs, Open Government Licence – Canada, EU-DEM/Copernicus, ETOPO1 NOAA, " +
  "INEGI 2016, NZ LINZ/Crown, Kartverket, Environment Agency 2015, " +
  "3DEP/GMTED2010/SRTM courtesy USGS; fallback Open-Meteo Elevation (CC BY 4.0)";
const DEFAULT_BASEMAP = "osm";
const BASEMAPS = {
  osm: {
    name: "OpenStreetMap",
    detail: "Claro · sem chave",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    maxZoom: 19, maxNativeZoom: 19,
    attribution: OSM_ATTRIBUTION,
    filter: "",
    thumb: "https://tile.openstreetmap.org/5/15/12.png",
  },
  osm_dark: {
    name: "OpenStreetMap escuro",
    detail: "Mesmo mapa, com contraste invertido",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    maxZoom: 19, maxNativeZoom: 19,
    attribution: OSM_ATTRIBUTION,
    filter: "invert(1) hue-rotate(180deg) brightness(.86) contrast(.92) saturate(.7)",
    thumb: "https://tile.openstreetmap.org/5/15/12.png",
    thumbFilter: "invert(1) hue-rotate(180deg) brightness(.86) contrast(.92) saturate(.7)",
  },
  topo: {
    name: "OpenTopoMap",
    detail: "Topográfico · detalhe até z17",
    url: "https://tile.opentopomap.org/{z}/{x}/{y}.png",
    maxZoom: 17, maxNativeZoom: 17,
    attribution: "Mapa: &copy; OpenTopoMap (CC BY-SA 3.0) · Dados: © OpenStreetMap contributors",
    filter: "",
    thumb: "https://tile.opentopomap.org/5/15/12.png",
  },
  satellite: {
    name: "Satélite EOX",
    detail: "Sentinel-2 cloudless 2025",
    url: "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/g/{z}/{y}/{x}.jpg",
    maxZoom: 19, maxNativeZoom: 18,
    attribution: S2_ATTRIBUTION,
    filter: "brightness(.78) saturate(.9)",
    thumb: "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/g/5/12/15.jpg",
  },
  satellite_labels: {
    name: "Satélite + nomes",
    detail: "EOX + rótulos (até z14)",
    url: "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/g/{z}/{y}/{x}.jpg",
    maxZoom: 19, maxNativeZoom: 18,
    attribution: S2_ATTRIBUTION,
    filter: "brightness(.78) saturate(.9)",
    thumb: "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/g/5/12/15.jpg",
    labels: {
      url: "https://tiles.maps.eox.at/wmts/1.0.0/overlay_bright_3857/default/g/{z}/{y}/{x}.png",
      maxZoom: 14, maxNativeZoom: 14,
      attribution: "Rótulos: EOX::Maps",
      thumb: "https://tiles.maps.eox.at/wmts/1.0.0/overlay_bright_3857/default/g/5/12/15.png",
    },
  },
};

function normalizeBasemap(id) {
  return Object.prototype.hasOwnProperty.call(BASEMAPS, String(id || "")) ? String(id) : DEFAULT_BASEMAP;
}

// ---------- modo 3D (MapLibre GL + terrarium), camadas pesadas desligadas ----------
const TERRAIN_ATTRIBUTION = "Terreno: Mapzen/AWS Terrain Tiles — SRTM/GMTED2010/3DEP courtesy USGS, " +
  "EU-DEM Copernicus, ArcticDEM, Geoscience Australia, Kartverket, LINZ, INEGI e NOAA";
// AWS Terrain Tiles responde com CORS em GET; consumo direto evita proxy e
// mantém o cache do navegador. A atribuição dos produtores de DEM é obrigatória.
const TERRAIN_TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png";
const simnav3D = {
  active: false,
  map: null,
  overlay: null,
  leafletMap: null,
  host: null,
  center: null,
  zoom: 5,
  bearing: 0,
  pitch: 55,
  exaggeration: 1.0,
  timer: 0,
  restoredLayers: null,

  style() {
    return {
      version: 8,
      sources: {
        satellite: {
          type: "raster",
          tiles: [BASEMAPS.satellite.url],
          tileSize: 256,
          maxzoom: BASEMAPS.satellite.maxNativeZoom,
          attribution: S2_ATTRIBUTION,
        },
        terrarium: {
          type: "raster-dem",
          tiles: [TERRAIN_TILES],
          tileSize: 256,
          maxzoom: 15,
          encoding: "terrarium",
          attribution: TERRAIN_ATTRIBUTION,
        },
      },
      layers: [{ id: "satellite", type: "raster", source: "satellite" }],
      terrain: { source: "terrarium", exaggeration: this.exaggeration },
    };
  },

  destination(lat, lon, heading, km) {
    const r = Math.PI / 180;
    const d = km / 6371;
    const b = heading * r;
    const p1 = lat * r;
    const l1 = lon * r;
    const p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b));
    const l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
    return [l2 / r, p2 / r];
  },

  syncOverlays() {
    if (!this.active || !this.map || !this.map.isStyleLoaded()) return;
    const map = this.map;
    const d = state.aircraftDisplay;
    const route = { type: "FeatureCollection", features: [] };
    if (state.routePoints && state.routePoints.length > 1) {
      route.features.push({
        type: "Feature",
        properties: {},
        geometry: {
          type: "LineString",
          coordinates: state.routePoints.map((p) => [Number(p.lon), Number(p.lat)]),
        },
      });
    }
    const airports = { type: "FeatureCollection", features: [] };
    try {
      (state.navLayers.airports ? state.navLayers.airports.getLayers() : []).forEach((m) => {
        const ll = m.getLatLng && m.getLatLng();
        if (!ll) return;
        airports.features.push({
          type: "Feature",
          properties: { id: (m.options && m.options.icao) || "" },
          geometry: { type: "Point", coordinates: [ll.lng, ll.lat] },
        });
      });
    } catch (e) {}
    const aircraft = { type: "FeatureCollection", features: [] };
    if (d) {
      const nose = this.destination(d.lat, d.lon, d.heading || 0, 1.1);
      aircraft.features.push({
        type: "Feature",
        properties: {},
        geometry: {
          type: "LineString",
          coordinates: [[d.lon, d.lat], nose],
        },
      });
    }
    const sources = { "simnav-route": route, "simnav-airports": airports, "simnav-aircraft": aircraft };
    Object.keys(sources).forEach((id) => {
      const src = map.getSource(id);
      if (src) src.setData(sources[id]);
      else map.addSource(id, { type: "geojson", data: sources[id] });
    });
    // A paleta 3D vem do mesmo módulo usado pelo Leaflet (plano, SimBrief,
    // Monitor e espelho), para a rota não trocar de cor/espessura entre modos.
    const layers = [
      {
        id: "simnav-airports-pt", type: "circle", source: "simnav-airports",
        paint: {
          "circle-radius": 4, "circle-color": "#35e0c0",
          "circle-stroke-width": 1, "circle-stroke-color": "#08131d",
        },
      },
      ...RouteStyle.mapLibreLayers(),
      {
        id: "simnav-aircraft-pt", type: "circle", source: "simnav-aircraft",
        paint: {
          "circle-radius": 6, "circle-color": "#38bdf8",
          "circle-stroke-width": 2, "circle-stroke-color": "#ffffff",
        },
      },
      {
        id: "simnav-aircraft-hdg", type: "line", source: "simnav-aircraft",
        paint: { "line-color": "#38bdf8", "line-width": 2 },
      },
    ];
    layers.forEach((layer) => { if (!map.getLayer(layer.id)) map.addLayer(layer); });
    // state.follow é lido a cada ciclo: a mira pode ligar/desligar o follow
    // enquanto o modo 3D está ativo, sem precisar reentrar.
    if (state.follow && d) {
      map.easeTo({ center: [d.lon, d.lat], duration: 300 });
    }
  },

  disableHeavyLayers() {
    this.restoredLayers = null;
    try {
      if (typeof planLayerManager === "undefined" || !planLayerManager.prefs) return;
      const ids = (PLAN_WEATHER_DEFS || []).filter((def) => def.group === "active").map((def) => def.id);
      const previous = {};
      ids.forEach((id) => {
        if (planLayerManager.prefs.layers[id]) {
          previous[id] = true;
          planLayerManager.setEnabled(id, false);
        }
      });
      this.restoredLayers = previous;
    } catch (e) {}
  },

  restoreHeavyLayers() {
    if (!this.restoredLayers) return;
    Object.keys(this.restoredLayers).forEach((id) => {
      try { planLayerManager.setEnabled(id, true); } catch (e) {}
    });
    this.restoredLayers = null;
  },

  controls() {
    const box = document.createElement("div");
    box.className = "simnav-3d-controls";
    box.innerHTML = '<div class="simnav-3d-note">Modo 3D · arraste com o botão direito para inclinar/girar. ' +
      'Camadas meteorológicas desativadas.</div>' +
      '<button type="button" data-3d="pitch-up" title="Inclinar mais" aria-label="Inclinar mais">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg></button>' +
      '<button type="button" data-3d="pitch-down" title="Inclinar menos" aria-label="Inclinar menos">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>' +
      '<button type="button" data-3d="north" title="Voltar ao norte" aria-label="Voltar ao norte">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" aria-hidden="true"><path d="M12 3v18M6 9l6-6 6 6"/></svg></button>' +
      '<label class="simnav-3d-exag">Exagero <select data-3d="exaggeration" aria-label="Exagero do terreno">' +
      '<option value="0.5">0.5</option><option value="1" selected>1.0</option>' +
      '<option value="2">2.0</option></select></label>' +
      '<button type="button" data-3d="exit" title="Sair do modo 3D" aria-label="Sair do modo 3D">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>';
    box.addEventListener("click", (ev) => {
      const btn = ev.target && ev.target.closest ? ev.target.closest("[data-3d]") : null;
      if (!btn) return;
      const action = btn.getAttribute("data-3d");
      if (action === "pitch-up") this.map && this.map.setPitch(Math.min(85, this.map.getPitch() + 10));
      if (action === "pitch-down") this.map && this.map.setPitch(Math.max(0, this.map.getPitch() - 10));
      if (action === "north") this.map && this.map.resetNorth({ duration: 400 });
      if (action === "exit") this.exit();
    });
    box.addEventListener("change", (ev) => {
      if (!ev.target || ev.target.getAttribute("data-3d") !== "exaggeration") return;
      this.exaggeration = Number(ev.target.value) || 1.0;
      if (this.map && this.map.getSource("terrarium")) {
        this.map.setTerrain({ source: "terrarium", exaggeration: this.exaggeration });
      }
    });
    return box;
  },

  // MapLibre 5.x removeu o helper de suporte; teste WebGL diretamente e
  // deixe o construtor do Map falhar com erro tratado se o contexto não existir.
  webglAvailable() {
    try {
      const canvas = document.createElement("canvas");
      return !!(canvas.getContext("webgl2") || canvas.getContext("webgl"));
    } catch (e) { return false; }
  },

  enter(leafletMap, host) {
    if (this.active || !leafletMap || !host) return false;
    if (typeof maplibregl === "undefined" || typeof maplibregl.Map !== "function" || !this.webglAvailable()) {
      if (typeof toastMessage === "function") toastMessage("3D indisponível: WebGL não suportado neste navegador.");
      return false;
    }
    const center = leafletMap.getCenter();
    this.leafletMap = leafletMap;
    this.host = host;
    this.center = [center.lat, center.lng];
    this.zoom = leafletMap.getZoom();
    this.bearing = 0;
    this.pitch = 55;
    this.exaggeration = 1.0;
    this.disableHeavyLayers();

    const overlay = document.createElement("div");
    overlay.className = "simnav-3d";
    host.appendChild(overlay);
    this.overlay = overlay;
    try {
      this.map = new maplibregl.Map({
        container: overlay,
        style: this.style(),
        center: [this.center[1], this.center[0]],
        zoom: this.zoom,
        pitch: this.pitch,
        bearing: this.bearing,
        maxPitch: 85,
        antialias: true,
        attributionControl: { compact: true },
      });
    } catch (e) {
      console.error("3D:", e);
      if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
      this.overlay = null;
      this.restoreHeavyLayers();
      if (typeof toastMessage === "function") toastMessage("3D indisponível: falha ao iniciar WebGL.");
      return false;
    }
    this.map.addControl(new maplibregl.NavigationControl({ showCompass: true, showZoom: true }), "bottom-right");
    overlay.appendChild(this.controls());
    this.map.on("load", () => this.syncOverlays());
    this.map.on("error", (ev) => console.warn("3D:", ev && ev.error && ev.error.message));
    this.active = true;
    host.classList.add("has-3d");
    // 400 ms mantém a aeronave fluida sem reconstruir GeoJSON a cada amostra.
    this.timer = setInterval(() => this.syncOverlays(), 400);
    update3DButtons();
    return true;
  },

  exit() {
    if (!this.active) return false;
    clearInterval(this.timer);
    this.timer = 0;
    try { if (this.map) this.map.remove(); } catch (e) {}
    if (this.overlay && this.overlay.parentNode) this.overlay.parentNode.removeChild(this.overlay);
    if (this.host) this.host.classList.remove("has-3d");
    this.map = null;
    this.overlay = null;
    this.active = false;
    this.restoreHeavyLayers();
    if (this.leafletMap && this.center) {
      try { this.leafletMap.setView(this.center, this.zoom, { animate: false }); } catch (e) {}
    }
    this.leafletMap = null;
    this.host = null;
    update3DButtons();
    return true;
  },

  toggle(leafletMap, host) {
    if (this.active) return this.exit();
    return this.enter(leafletMap, host);
  },
};

function update3DButtons() {
  document.querySelectorAll("[data-3d-toggle]").forEach((btn) => {
    btn.classList.toggle("on", simnav3D.active);
    btn.setAttribute("aria-pressed", simnav3D.active ? "true" : "false");
    btn.setAttribute("title", simnav3D.active ? "Sair do modo 3D" : "Modo 3D com terreno");
  });
}

function normalizeAircraftModel(id) {
  const key = String(id || "").trim().toLowerCase();
  const found = AIRCRAFT_MODELS.find((m) => m.id === key || m.aliases.includes(key) ||
    m.file.toLowerCase() === key);
  return found ? found.id : "monomotor";
}
function aircraftModel(id) {
  return AIRCRAFT_MODELS.find((m) => m.id === normalizeAircraftModel(id)) || AIRCRAFT_MODELS[0];
}
function normalizeAircraftColor(value) {
  const color = String(value || "").trim();
  return /^#[0-9a-f]{6}$/i.test(color) ? color.toLowerCase() : AIRCRAFT_DEFAULT_COLOR;
}
function normalizeAircraftSize(value, fallback = AIRCRAFT_SIZE_DEFAULT) {
  const size = Number(value);
  if (!Number.isFinite(size)) return fallback;
  return Math.max(AIRCRAFT_SIZE_MIN, Math.min(AIRCRAFT_SIZE_MAX, Math.round(size)));
}
// Cada modelo guarda sua própria cor; valores ausentes/inválidos caem no padrão.
function normalizeAircraftColorMap(value) {
  const out = {};
  if (value && typeof value === "object" && !Array.isArray(value)) {
    AIRCRAFT_MODELS.forEach((model) => {
      const raw = value[model.id];
      if (typeof raw !== "string") return;
      const color = raw.trim();
      if (/^#[0-9a-f]{6}$/i.test(color)) out[model.id] = color.toLowerCase();
    });
  }
  return out;
}
function aircraftColorFor(id) {
  const model = aircraftModel(id);
  const saved = state.aircraftColorByModel && state.aircraftColorByModel[model.id];
  return normalizeAircraftColor(saved || AIRCRAFT_DEFAULT_COLOR);
}
function setAircraftColorFor(id, color) {
  const model = aircraftModel(id);
  if (!state.aircraftColorByModel) state.aircraftColorByModel = {};
  state.aircraftColorByModel[model.id] = normalizeAircraftColor(color);
}
function normalizeHeading(deg) {
  const n = Number(deg);
  if (!Number.isFinite(n)) return 0;
  return ((n % 360) + 360) % 360;
}
function shortestArcDeg(from, to) {
  // Sempre pelo menor arco: 359° → 1° avança 2°, não 358°.
  const delta = ((normalizeHeading(to) - normalizeHeading(from)) % 360 + 540) % 360 - 180;
  return delta === -180 && normalizeHeading(to) - normalizeHeading(from) > 0 ? 180 : delta;
}
function interpolateAircraftSample(from, to, t) {
  const k = Math.max(0, Math.min(1, Number(t) || 0));
  return {
    lat: Number(from.lat) + (Number(to.lat) - Number(from.lat)) * k,
    lon: Number(from.lon) + (Number(to.lon) - Number(from.lon)) * k,
    heading: normalizeHeading(Number(from.heading) + shortestArcDeg(from.heading, to.heading) * k),
  };
}
function firstFinite(...values) {
  for (const value of values) {
    // String vazia de telemetria não pode virar 0° (norte).
    if (value === null || value === undefined || (typeof value === "string" && !value.trim())) continue;
    const n = Number(value);
    if (Number.isFinite(n)) return n;
  }
  return null;
}
function aircraftPrefsFromConfig(cfg) {
  const mp = (cfg && cfg.map) || {};
  const icon = normalizeAircraftModel(mp.aircraft_icon);
  const colorByModel = normalizeAircraftColorMap(mp.aircraft_colors);
  // Config antigas tinham só uma cor global: ela passa a ser a cor do modelo
  // ativo naquele momento. Um mapa por modelo explícito tem prioridade.
  if (mp.aircraft_color && colorByModel[icon] === undefined) {
    colorByModel[icon] = normalizeAircraftColor(mp.aircraft_color);
  }
  return {
    icon,
    color: colorByModel[icon] || AIRCRAFT_DEFAULT_COLOR,
    colorByModel,
    size: normalizeAircraftSize(mp.aircraft_size, aircraftModel(mp.aircraft_icon).baseSize),
    simulateTrack: !!mp.simulate_track,
  };
}
function distanceNm(a, b) {
  const r = 3440.065;
  const p1 = Number(a.lat) * Math.PI / 180;
  const p2 = Number(b.lat) * Math.PI / 180;
  const dp = p2 - p1;
  const dl = (Number(b.lon) - Number(a.lon)) * Math.PI / 180;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * r * Math.asin(Math.min(1, Math.sqrt(h)));
}
function trackCumulative(points) {
  const cumulative = [0];
  for (let i = 1; i < points.length; i += 1) {
    cumulative.push(cumulative[i - 1] + distanceNm(points[i - 1], points[i]));
  }
  return cumulative;
}
function pointOnTrack(points, cumulative, distance) {
  if (!points.length) return null;
  if (points.length === 1) return { lat: points[0].lat, lon: points[0].lon, heading: 0 };
  const total = cumulative[cumulative.length - 1];
  if (!(total > 0)) return { lat: points[0].lat, lon: points[0].lon, heading: bearing(points[0].lat, points[0].lon, points[1].lat, points[1].lon) };
  const d = ((Number(distance) % total) + total) % total;
  let i = 0;
  while (i < cumulative.length - 2 && cumulative[i + 1] < d) i += 1;
  const a = points[i], b = points[i + 1];
  const span = Math.max(1e-9, cumulative[i + 1] - cumulative[i]);
  const f = Math.max(0, Math.min(1, (d - cumulative[i]) / span));
  return {
    lat: Number(a.lat) + (Number(b.lat) - Number(a.lat)) * f,
    lon: Number(a.lon) + (Number(b.lon) - Number(a.lon)) * f,
    heading: normalizeHeading(bearing(Number(a.lat), Number(a.lon), Number(b.lat), Number(b.lon))),
  };
}

const state = {
  ws: null,
  wsReconnectTimer: 0,
  wsAttempt: 0,
  telemetrySeenAt: 0,
  followLastPanAt: 0,
  followCenteredOnce: false,
  followExtraMaps: new Set(),
  mapRegistry: new Set(),
  basemap: DEFAULT_BASEMAP,
  debugLog: [],
  debugTimer: 0,
  map: null,
  aircraft: null,
  routeLayer: null,
  routePoints: [],
  follow: true,
  lastPos: null,
  pdf: null,
  mapFitted: false,
  pdfPage: 1,
  pdfScale: 1.2,
  currentChart: null,
  charts: [],
  chartType: null,
  chartRunway: null,
  runwayRoles: {},
  rwIcao: null,
  rwRoles: {},
  rwRunways: [],
  mapMode: "north",
  mapLayers: { airports: true, navaids: true, fixes: true, airways: true },
  navLayers: {},
  terrain: {
    result: null,
    requestId: 0,
    pending: false,
    signature: "",
    legMapIndexes: [],
    profileLegs: [],
    corridorNm: 10,
    clearanceFt: 1000,
    highClearanceFt: 2000,
    highThresholdFt: 5000,
    enabled: true,
  },
  aircraftIcon: "monomotor",
  aircraftColorByModel: {},
  aircraftSize: AIRCRAFT_SIZE_DEFAULT,
  aircraftDisplay: null,
  aircraftFrom: null,
  aircraftTarget: null,
  aircraftAnim: null,
  aircraftRaf: 0,
  aircraftLastSampleAt: 0,
  planAircraft: null,
  aircraftStale: false,
  simTrack: { enabled: false, raf: 0, lastAt: 0, distance: 0, points: [], cumulative: [], speedKt: 260 },
  headingDeg: 0,
  trackDeg: null,
  geoTimer: null,
  geoSeq: 0,
  currentPlan: null,
};

const MAP_MODES = ["north", "hdg", "trk"];
const MODE_LABELS = { north: "N", hdg: "PROA", trk: "TRK" };

// Ícones de navegação usados na renderização inicial, antes de registrar as
// camadas do mapa. Ficam no topo para evitar acesso a constantes em TDZ.
const UI_ICON_PATHS = {
  back: '<path d="m14 5-7 7 7 7"/>',
  up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  external: '<path d="M13 5h6v6M19 5l-8 8M18 13v5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
};
function uiIcon(name, size = 12) {
  const path = UI_ICON_PATHS[name] || UI_ICON_PATHS.back;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" ` +
    `stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
}

// Fallback usado apenas se os PNGs pré-processados não carregarem.
const AIRCRAFT_FALLBACK_URL = "/assets/aircraft-icons/fallback.png";
const aircraftLayerCache = new Map();  // id -> Promise<HTMLImageElement> (silhueta branca)
const aircraftTintCache = new Map();   // "id|#cor" -> dataURL
const aircraftTintPending = new Map(); // "id|#cor" -> Promise<dataURL>
const aircraftNeutralCache = new Map();  // id -> dataURL neutro das miniaturas
const aircraftNeutralPending = new Map(); // id -> Promise<dataURL>
const AIRCRAFT_TINT_CACHE_MAX = 64;
let aircraftRedrawScheduled = false;

function bearing(lat1, lon1, lat2, lon2) {
  const dlon = ((lon2 - lon1) * Math.PI) / 180;
  const p1 = (lat1 * Math.PI) / 180;
  const p2 = (lat2 * Math.PI) / 180;
  const y = Math.sin(dlon) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dlon);
  return (Math.atan2(y, x) * 180) / Math.PI;
}

// Um redesenho por microtask: a telemetria nunca reprocessa os PNGs.
function scheduleAircraftRedraw() {
  if (aircraftRedrawScheduled) return;
  aircraftRedrawScheduled = true;
  Promise.resolve().then(() => {
    aircraftRedrawScheduled = false;
    if (typeof applyAircraftIcon === "function") applyAircraftIcon();
  });
}

function aircraftTintKey(id, color) {
  return `${id}|${normalizeAircraftColor(color)}`;
}

function aircraftHexRgb(color) {
  const hex = normalizeAircraftColor(color).slice(1);
  return [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

function loadAircraftImage(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.decoding = "async";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`falha ao carregar ${url}`));
    img.src = url;
  });
}

async function loadAircraftLayers(id) {
  const model = aircraftModel(id);
  if (aircraftLayerCache.has(model.id)) return aircraftLayerCache.get(model.id);
  const job = loadAircraftImage(`/assets/aircraft-icons/base/${model.id}.png`).catch((e) => {
    aircraftLayerCache.delete(model.id);
    throw e;
  });
  aircraftLayerCache.set(model.id, job);
  return job;
}

// Miniatura neutra e fixa: contorno azul-escuro + miolo claro, gerado a partir
// do alfa da arte HD. É independente da cor da paleta — nenhuma miniatura é
// recolorida quando o usuário escolhe uma cor para o modelo ativo.
function aircraftBaseUrl(id) {
  return `/assets/aircraft-icons/base/${aircraftModel(id).id}.png`;
}
function refreshAircraftThumbs() {
  document.querySelectorAll("[data-aircraft-thumb]").forEach((img) => {
    const id = normalizeAircraftModel(img.dataset.aircraftThumb);
    const url = aircraftNeutralCache.get(id);
    if (url && img.getAttribute("src") !== url) img.setAttribute("src", url);
  });
}
async function neutralAircraftUrl(id) {
  const model = aircraftModel(id);
  if (aircraftNeutralCache.has(model.id)) return aircraftNeutralCache.get(model.id);
  if (aircraftNeutralPending.has(model.id)) return aircraftNeutralPending.get(model.id);
  const job = (async () => {
    const base = await loadAircraftLayers(model.id);
    const size = base.naturalWidth || 256;
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("canvas 2D indisponível");
    ctx.drawImage(base, 0, 0, size, size);
    const src = ctx.getImageData(0, 0, size, size);
    const out = ctx.createImageData(size, size);
    const alphaAt = (x, y) => (x < 0 || y < 0 || x >= size || y >= size)
      ? 0 : src.data[(y * size + x) * 4 + 3];
    const radius = Math.max(2, Math.round(size / 48));
    const r2 = radius * radius;
    const outline = [23, 50, 77];
    const fill = [220, 232, 244];
    for (let y = 0; y < size; y += 1) {
      for (let x = 0; x < size; x += 1) {
        const i = (y * size + x) * 4;
        const a = alphaAt(x, y);
        if (a > 8) {
          out.data[i] = fill[0];
          out.data[i + 1] = fill[1];
          out.data[i + 2] = fill[2];
          out.data[i + 3] = a;
          continue;
        }
        let near = false;
        for (let dy = -radius; dy <= radius && !near; dy += 1) {
          for (let dx = -radius; dx <= radius; dx += 1) {
            if (dx * dx + dy * dy > r2) continue;
            if (alphaAt(x + dx, y + dy) > 40) { near = true; break; }
          }
        }
        if (!near) continue;
        out.data[i] = outline[0];
        out.data[i + 1] = outline[1];
        out.data[i + 2] = outline[2];
        out.data[i + 3] = 255;
      }
    }
    ctx.putImageData(out, 0, 0);
    const url = canvas.toDataURL("image/png");
    aircraftNeutralCache.set(model.id, url);
    return url;
  })().catch((e) => {
    console.warn(`[aircraft-thumb] fallback (${model.id}):`, e && e.message ? e.message : e);
    return aircraftBaseUrl(model.id);
  }).finally(() => {
    aircraftNeutralPending.delete(model.id);
    refreshAircraftThumbs();
  });
  aircraftNeutralPending.set(model.id, job);
  return job;
}

// Pré-render por (modelo, cor): a silhueta é plana, então basta substituir o
// RGB dos pixels opacos pela cor escolhida, preservando o alfa (anti-alias).
// Não há halo, contorno, sombra, gradiente nem acentos escuros. O resultado é
// cacheado como dataURL; a telemetria só troca o src do <img>.
async function tintedAircraftUrl(id, color) {
  const model = aircraftModel(id);
  const chosen = normalizeAircraftColor(color);
  const key = aircraftTintKey(model.id, chosen);
  if (aircraftTintCache.has(key)) return aircraftTintCache.get(key);
  if (aircraftTintPending.has(key)) return aircraftTintPending.get(key);
  const job = (async () => {
    const base = await loadAircraftLayers(model.id);
    const size = base.naturalWidth || 256;
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("canvas 2D indisponível");
    ctx.drawImage(base, 0, 0, size, size);
    const out = ctx.getImageData(0, 0, size, size);

    const rgb = aircraftHexRgb(chosen);
    const data = out.data;
    for (let i = 0; i < data.length; i += 4) {
      if (!data[i + 3]) continue;
      data[i] = rgb[0];
      data[i + 1] = rgb[1];
      data[i + 2] = rgb[2];
    }
    ctx.putImageData(out, 0, 0);
    const url = canvas.toDataURL("image/png");
    aircraftTintCache.set(key, url);
    if (aircraftTintCache.size > AIRCRAFT_TINT_CACHE_MAX) {
      aircraftTintCache.delete(aircraftTintCache.keys().next().value);
    }
    return url;
  })().catch((e) => {
    console.warn(`[aircraft-icon] fallback (${model.id}, ${chosen}):`, e && e.message ? e.message : e);
    return AIRCRAFT_FALLBACK_URL;
  }).finally(() => {
    aircraftTintPending.delete(key);
    scheduleAircraftRedraw();
  });
  aircraftTintPending.set(key, job);
  return job;
}

async function ensureAircraftSvg(id) {
  const url = await tintedAircraftUrl(id, aircraftColorFor(id));
  return url !== AIRCRAFT_FALLBACK_URL;
}

// As miniaturas usam arte neutra pré-gerada e não dependem da cor escolhida.
// Só o modelo ativo precisa da silhueta colorida para prévia e marcador.
async function ensureAircraftIcons() {
  await Promise.allSettled([
    ...AIRCRAFT_MODELS.map((m) => neutralAircraftUrl(m.id)),
    ensureAircraftSvg(state.aircraftIcon),
  ]);
  applyAircraftIcon();
}
const ensureAllAircraftSvgs = ensureAircraftIcons;

function aircraftIconHtml(id, color, size) {
  const model = aircraftModel(id);
  const px = normalizeAircraftSize(size, model.baseSize);
  const chosen = normalizeAircraftColor(color);
  const key = aircraftTintKey(model.id, chosen);
  const url = aircraftTintCache.get(key) || AIRCRAFT_FALLBACK_URL;
  if (!aircraftTintPending.has(key) && !aircraftTintCache.has(key)) {
    tintedAircraftUrl(model.id, chosen);
  }
  const pxX = (Number(model.pivotX) || 0.5) * 100;
  const pxY = (Number(model.pivotY) || 0.5) * 100;
  return `<div class="aircraft-marker" style="color:${chosen};width:${px}px;height:${px}px;` +
    `--pivot-x:${pxX.toFixed(2)}%;--pivot-y:${pxY.toFixed(2)}%">` +
    `<img src="${url}" alt="" draggable="false" data-aircraft-id="${model.id}"></div>`;
}

function ensureAircraftPane(map) {
  if (!map || map.getPane("simnavAircraftPane")) return;
  const pane = map.createPane("simnavAircraftPane");
  pane.style.zIndex = "900";
  pane.style.pointerEvents = "none";
}

function aircraftDivIcon() {
  const size = normalizeAircraftSize(state.aircraftSize, AIRCRAFT_SIZE_DEFAULT);
  const model = aircraftModel(state.aircraftIcon);
  return L.divIcon({
    className: "simnav-aircraft-icon",
    html: aircraftIconHtml(state.aircraftIcon, aircraftColorFor(state.aircraftIcon), size),
    iconSize: [size, size],
    // A âncora é o mesmo ponto usado como transform-origin: girar o ícone
    // mantém exatamente esse pixel na coordenada lat/lon da telemetria.
    iconAnchor: [size * (Number(model.pivotX) || 0.5), size * (Number(model.pivotY) || 0.5)],
    pane: "simnavAircraftPane",
  });
}

function ensureAircraftMarkers() {
  if (typeof L === "undefined") return;
  if (state.map && !state.aircraft) {
    ensureAircraftPane(state.map);
    state.aircraft = L.marker([0, 0], { icon: aircraftDivIcon(), interactive: false, keyboard: false, pane: "simnavAircraftPane" }).addTo(state.map);
  }
  if (typeof routeMap !== "undefined" && routeMap && !state.planAircraft) {
    ensureAircraftPane(routeMap);
    state.planAircraft = L.marker([0, 0], { icon: aircraftDivIcon(), interactive: false, keyboard: false, pane: "simnavAircraftPane" }).addTo(routeMap);
  }
  applyAircraftIcon();
  // Um mapa aberto depois que a telemetria já chegou cria o marcador em [0,0].
  // Posicione imediatamente para não depender da próxima amostra.
  if (state.aircraftDisplay) applyAircraftDisplay();
}

function setAircraftMarkerState(marker, visible) {
  const el = marker && marker.getElement ? marker.getElement() : null;
  if (!el) return;
  el.classList.toggle("is-hidden", !visible);
  el.classList.toggle("is-stale", !!state.aircraftStale);
}

function setMarkerRotation(marker, deg) {
  const el = marker && marker.getElement ? marker.getElement() : null;
  const inner = el ? el.querySelector(".aircraft-marker") : null;
  if (inner) inner.style.transform = `rotate(${normalizeHeading(deg)}deg)`;
}

function updateAircraftIconRotation() {
  const heading = state.aircraftDisplay ? state.aircraftDisplay.heading : state.headingDeg;
  // O contêiner do mapa já é girado em -modeAngle() em applyMapRotation();
  // girar o SVG também por esse ângulo deslocaria a proa (dupla rotação).
  // Mantemos o nariz no heading verdadeiro: a rotação da cena faz o resto.
  setMarkerRotation(state.aircraft, heading);
  setMarkerRotation(state.planAircraft, heading);
}

function applyAircraftIcon() {
  const icon = typeof L !== "undefined" ? aircraftDivIcon() : null;
  if (icon) {
    if (state.aircraft) state.aircraft.setIcon(icon);
    if (state.planAircraft) state.planAircraft.setIcon(L.divIcon({
      className: icon.options.className, html: icon.options.html,
      iconSize: icon.options.iconSize, iconAnchor: icon.options.iconAnchor,
      pane: "simnavAircraftPane",
    }));
  }
  const visible = !!state.aircraftDisplay || state.simTrack.enabled;
  if (state.aircraft) setAircraftMarkerState(state.aircraft, visible);
  if (state.planAircraft) setAircraftMarkerState(state.planAircraft, visible);
  updateAircraftIconRotation();
  updateFollowButton();
  if (typeof renderAircraftPicker === "function") renderAircraftPicker();
}

function updateFollowButton() {
  const hasAircraft = !!state.aircraftDisplay;
  document.querySelectorAll("[data-follow-crosshair]").forEach((btn) => {
    const active = !!state.follow && hasAircraft;
    btn.classList.toggle("on", active);
    btn.setAttribute("aria-pressed", active ? "true" : "false");
    btn.disabled = !hasAircraft;
    btn.title = !hasAircraft ? "Aeronave não conectada"
      : (state.follow ? "Seguindo a aeronave — arraste o mapa para soltar" : "Centralizar na aeronave");
  });
}

function setFollowAircraft(enabled) {
  state.follow = !!enabled;
  if (!state.follow) {
    state.followLastPanAt = 0;
    state.followExtraMaps.clear();
  }
  updateFollowButton();
}

function followAircraft(sample, force, extraMap) {
  if (!state.follow || !sample) return;
  if (extraMap && extraMap !== state.map) state.followExtraMaps.add(extraMap);
  const now = Date.now();
  if (!force && now - state.followLastPanAt < 220) return;
  state.followLastPanAt = now;
  const center = [sample.lat, sample.lon];
  if (state.map) {
    if (force || !state.followCenteredOnce) {
      // Primeiro enquadramento/recentralização manual preserva o zoom atual.
      state.map.setView(center, state.map.getZoom(), { animate: true, duration: 0.4 });
      state.followCenteredOnce = true;
    } else {
      state.map.panTo(center, { animate: true, duration: 0.4 });
    }
  }
  // A mira do Plano de Voo também passa a acompanhar quando é acionada.
  state.followExtraMaps.forEach((m) => {
    try { m.setView(center, m.getZoom(), { animate: true, duration: 0.4 }); } catch (e) {}
  });
}

function applyAircraftDisplay() {
  const d = state.aircraftDisplay;
  if (!d) return;
  if (state.aircraft) state.aircraft.setLatLng([d.lat, d.lon]);
  if (state.planAircraft) state.planAircraft.setLatLng([d.lat, d.lon]);
  updateAircraftIconRotation();
  updateFollowButton();
  followAircraft(d, false);
}

function animateAircraft(now) {
  state.aircraftRaf = 0;
  const anim = state.aircraftAnim;
  if (!anim || !state.aircraftFrom || !state.aircraftTarget) return;
  const t = Math.max(0, Math.min(1, (now - anim.start) / anim.duration));
  const eased = t * t * (3 - 2 * t);
  state.aircraftDisplay = interpolateAircraftSample(state.aircraftFrom, state.aircraftTarget, eased);
  applyAircraftDisplay();
  if (t < 1) state.aircraftRaf = requestAnimationFrame(animateAircraft);
  else state.aircraftAnim = null;
}

function setAircraftSample(lat, lon, heading, durationMs) {
  const hValue = firstFinite(heading,
    state.aircraftDisplay ? state.aircraftDisplay.heading : null, state.headingDeg);
  const la = Number(lat);
  const lo = Number(lon);
  if (hValue === null || !Number.isFinite(la) || !Number.isFinite(lo)) return;
  const sample = { lat: la, lon: lo, heading: normalizeHeading(hValue) };
  const now = typeof performance !== "undefined" ? performance.now() : Date.now();
  if (!state.aircraftDisplay) {
    state.aircraftDisplay = sample;
    state.aircraftFrom = { ...sample };
    state.aircraftTarget = { ...sample };
    state.aircraftAnim = null;
    applyAircraftDisplay();
    return;
  }
  state.aircraftFrom = { ...state.aircraftDisplay };
  state.aircraftTarget = sample;
  state.aircraftAnim = {
    start: now,
    duration: Math.max(80, Math.min(1000, Number(durationMs) || 300)),
  };
  if (!state.aircraftRaf && !state.simTrack.enabled) state.aircraftRaf = requestAnimationFrame(animateAircraft);
}

function setAircraftStale(stale) {
  state.aircraftStale = !!stale;
  if (state.aircraft) setAircraftMarkerState(state.aircraft, !!state.aircraftDisplay || state.simTrack.enabled);
  if (state.planAircraft) setAircraftMarkerState(state.planAircraft, !!state.aircraftDisplay || state.simTrack.enabled);
}

// ---------------- Modo de teste: aeronave virtual sobre o plano de voo -------
function simTrackReset(points) {
  const pts = (points || (state.currentPlan ? routePointsBasicFromPlan(state.currentPlan) : []))
    .filter((p) => p && Number.isFinite(Number(p.lat)) && Number.isFinite(Number(p.lon)));
  state.simTrack.points = pts;
  state.simTrack.cumulative = trackCumulative(pts);
  state.simTrack.distance = 0;
  state.simTrack.lastAt = 0;
}

function simTrackTick(now) {
  if (!state.simTrack.enabled) return;
  const last = state.simTrack.lastAt || now;
  const dt = Math.max(0, Math.min(300, now - last));
  state.simTrack.lastAt = now;
  const pts = state.simTrack.points;
  if (pts.length >= 2) {
    const speed = Number(state.simTrack.speedKt) || 260;
    state.simTrack.distance += (speed / 3600000) * dt;
    const sample = pointOnTrack(pts, state.simTrack.cumulative, state.simTrack.distance);
    if (sample) {
      // Mesmo no modo de teste a virada entre trechos usa o menor arco.
      const previous = state.aircraftDisplay;
      const heading = previous
        ? normalizeHeading(previous.heading + shortestArcDeg(previous.heading, sample.heading) * 0.25)
        : sample.heading;
      state.aircraftDisplay = { lat: sample.lat, lon: sample.lon, heading };
      state.aircraftFrom = { ...state.aircraftDisplay };
      state.aircraftTarget = { ...state.aircraftDisplay };
      state.aircraftAnim = null;
      state.headingDeg = heading;
      applyAircraftDisplay();
      applyMapRotation();
    }
  }
  state.simTrack.raf = requestAnimationFrame(simTrackTick);
}

function setSimTrack(enabled, points, clearDisplay = true) {
  state.simTrack.enabled = !!enabled;
  if (state.aircraftRaf) { cancelAnimationFrame(state.aircraftRaf); state.aircraftRaf = 0; }
  state.aircraftAnim = null;
  if (state.simTrack.raf) { cancelAnimationFrame(state.simTrack.raf); state.simTrack.raf = 0; }
  if (!state.simTrack.enabled) {
    if (clearDisplay) state.aircraftDisplay = null;
    setAircraftStale(false);
    updateFollowButton();
    return;
  }
  simTrackReset(points);
  ensureAircraftMarkers();
  setAircraftStale(false);
  updateFollowButton();
  state.simTrack.raf = requestAnimationFrame(simTrackTick);
  if (state.currentPlan && state.follow && state.simTrack.points.length) {
    const first = state.simTrack.points[0];
    if (state.map) state.map.setView([first.lat, first.lon]);
  }
}

if (window.pdfjsLib) {
  pdfjsLib.GlobalWorkerOptions.workerSrc =
    "vendor/pdf.worker.min.js";
}

function $(id) { return document.getElementById(id); }
function setText(id, value) {
  const el = $(id);
  if (el) el.textContent = value;
}
function setHtml(id, value) {
  const el = $(id);
  if (el) el.innerHTML = value;
}

// Recursos opcionais nunca podem impedir a montagem do mapa, da tabela ou da
// gaveta. Cada falha é registrada com detalhes e vira um aviso discreto.
const featureWarnings = new Map();
function setFeatureWarning(key, message) {
  featureWarnings.set(key, message);
  const host = $("plan-map-area");
  if (!host) return;
  let el = $("plan-feature-warning");
  if (!el) {
    el = document.createElement("div");
    el.id = "plan-feature-warning";
    el.className = "plan-feature-warning";
    el.setAttribute("role", "status");
    host.appendChild(el);
  }
  el.textContent = [...featureWarnings.values()].join(" · ");
  el.hidden = false;
}
function clearFeatureWarning(key) {
  if (!featureWarnings.delete(key)) return;
  const el = $("plan-feature-warning");
  if (!el) return;
  if (featureWarnings.size) el.textContent = [...featureWarnings.values()].join(" · ");
  else { el.textContent = ""; el.hidden = true; }
}
function safeFeature(name, fallback, fn, message) {
  try {
    const out = fn();
    clearFeatureWarning(name);
    return out;
  } catch (e) {
    if (!featureWarnings.has(name)) {
      console.error(`[SimNav][${name}] ${message || "Recurso indisponível"}`, {
        error: e && e.message ? e.message : String(e),
        stack: e && e.stack ? e.stack : null,
      });
    }
    setFeatureWarning(name, message || `${name} indisponível`);
    return typeof fallback === "function" ? fallback(e) : fallback;
  }
}
async function safeFeatureAsync(name, fallback, fn, message) {
  try {
    const out = await fn();
    clearFeatureWarning(name);
    return out;
  } catch (e) {
    if (!featureWarnings.has(name)) {
      console.error(`[SimNav][${name}] ${message || "Recurso indisponível"}`, {
        error: e && e.message ? e.message : String(e),
        stack: e && e.stack ? e.stack : null,
      });
    }
    setFeatureWarning(name, message || `${name} indisponível`);
    return typeof fallback === "function" ? fallback(e) : fallback;
  }
}

function normIcaoCode(value) {
  return String(value == null ? "" : value).trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
}

function fmt(value, digits = 0, suffix = "") {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return Number(value).toFixed(digits) + suffix;
}

// VS abaixo de 50 ft/min é ruído de arredondamento: mostrar 0, nunca -0.
function fmtVerticalSpeed(value) {
  const v = Number(value);
  if (!Number.isFinite(v)) return "--";
  const rounded = Math.round(v);
  if (Math.abs(rounded) < 50) return "0";
  return String(rounded);
}

function setTab(name) {
  // O overlay 3D vive dentro de #map: ao sair da tela, desmonta para parar o
  // timer e liberar o WebGL (e restaurar as camadas meteorológicas).
  if (name !== "map" && simnav3D.active) {
    try { simnav3D.exit(); } catch (e) {}
  }
  document.querySelectorAll(".rail-btn").forEach((t) => {
    const active = t.dataset.view === name;
    t.classList.toggle("active", active);
    t.setAttribute("aria-current", active ? "page" : "false");
  });
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + name));
  const tb = document.querySelector(".topbar");
  if (tb) tb.style.display = (name === "launcher") ? "none" : "";
  document.body.classList.toggle("launcher-active", name === "launcher");
  if (name === "instr") { try { monitorShow(); } catch (e) { console.error(e); } }
  if (name === "route") {
    try { initRouteView(); } catch (e) { console.error(e); }
    const showRouteMap = () => {
      if (!routeMapInitialized) initRouteMap();
      if (routeMap) {
        try { routeMap.invalidateSize(); } catch (e) {}
        drawRouteOnRouteMap();
      }
    };
    requestAnimationFrame(showRouteMap);
    // Fallback: some embedded browsers do not fire rAF immediately after a hash change.
    setTimeout(showRouteMap, 250);
  } else if (routeMap) {
    try { routeMap.invalidateSize(); } catch (e) {}
  }
  if (name === "map") {
    if (!state.map) {
      try { initMap(); } catch (e) { console.error("initMap failed:", e); }
    }
    if (state.map) {
      // A view acabou de ficar visível; o ResizeObserver da fábrica cuida
      // dos redimensionamentos seguintes.
      requestAnimationFrame(() => { try { state.map.invalidateSize(); } catch (e) {} });
    }
  }
}

function initTabs() {
  document.querySelectorAll(".side-btn").forEach((tab) => {
    tab.addEventListener("click", () => setTab(tab.dataset.view));
  });
  document.querySelectorAll(".tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      if (tile.dataset.action === "airport") {
        setTab("charts");
        const input = $("chart-icao");
        if (input) setTimeout(() => input.focus(), 80);
      } else if (tile.dataset.view) {
        setTab(tile.dataset.view);
      }
    });
  });
}

function initMap() {
  if (typeof L === "undefined") return;
  const el = $("map");
  if (!el || state.mapMount) return;
  // Reutiliza a mesma fábrica do Plano de Voo/Monitor: centro, basemap,
  // controles e ResizeObserver idênticos. Aqui os controles ficam no topo
  // esquerdo para não colidir com os chips do canto superior direito.
  const mount = mountRouteMap(el, {
    interactive: true,
    zoomPosition: "topleft",
    minZoom: 3,
    maxZoom: 19,
  });
  if (!mount) return;
  state.mapMount = mount;
  state.map = mount.map;
  state.map.setView([-15.78, -47.93], 5);

  ensureAircraftMarkers();
  setAircraftMarkerState(state.aircraft, !!state.aircraftDisplay || state.simTrack.enabled);
  state.routeLayer = L.layerGroup().addTo(state.map);
  ["airports", "navaids", "fixes", "airways"].forEach((name) => {
    state.navLayers[name] = L.layerGroup().addTo(state.map);
  });
  state.map.on("dragstart", () => setFollowAircraft(false));
  state.map.on("moveend", scheduleGeoRefresh);
  state.map.on("zoomend", scheduleGeoRefresh);

  const baseAnchor = document.querySelector('[data-basemap-anchor="map"]');
  if (baseAnchor) mountBasemapSelector(baseAnchor, state.map);
  updateBasemapAnchors();
  updateFollowButton();
  const threeD = document.querySelector("[data-3d-toggle]");
  if (threeD) threeD.onclick = () => simnav3D.toggle(state.map, el);
  update3DButtons();

  document.querySelectorAll("#map-layers .chip[data-layer]").forEach((btn) => {
    btn.onclick = () => {
      const name = btn.dataset.layer;
      state.mapLayers[name] = !state.mapLayers[name];
      btn.classList.toggle("on", state.mapLayers[name]);
      if (!state.mapLayers[name]) {
        if (state.navLayers[name]) state.navLayers[name].clearLayers();
      } else {
        refreshGeo();
      }
      persistMapConfig();
    };
  });
  const modeBtn = $("map-mode");
  if (modeBtn) modeBtn.onclick = cycleMapMode;
}

function applyMapRotation() {
  // O contêiner do Leaflet NÃO é girado mais: rotate() nele distorcia os tiles,
  // criava scroll e desabilitava pan/zoom. A referência de proa agora afeta
  // apenas o rótulo do modo e a leitura do ícone, sincronizada aqui.
  updateAircraftIconRotation();
}

function setMapMode(mode) {
  state.mapMode = MAP_MODES.includes(mode) ? mode : "north";
  const btn = $("map-mode");
  if (btn) btn.textContent = MODE_LABELS[state.mapMode];
  // Modos HDG/TRK continuam disponíveis, mas nunca desligam drag/zoom.
  applyMapRotation();
}

function cycleMapMode() {
  const next = MAP_MODES[(MAP_MODES.indexOf(state.mapMode) + 1) % MAP_MODES.length];
  setMapMode(next);
  persistMapConfig();
}

function persistMapConfig() {
  api("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      map: {
        orientation: state.mapMode,
        basemap: normalizeBasemap(state.basemap),
        aircraft_icon: normalizeAircraftModel(state.aircraftIcon),
        aircraft_color: aircraftColorFor(state.aircraftIcon),
        aircraft_colors: normalizeAircraftColorMap(state.aircraftColorByModel),
        aircraft_size: normalizeAircraftSize(state.aircraftSize),
        simulate_track: state.simTrack.enabled,
        layers: state.mapLayers,
      },
    }),
  }).catch(() => {});
}

function scheduleGeoRefresh() {
  clearTimeout(state.geoTimer);
  state.geoTimer = setTimeout(refreshGeo, 250);
}

async function refreshGeo() {
  if (!state.map) return;
  const active = Object.keys(state.mapLayers).filter((k) => state.mapLayers[k]);
  Object.keys(state.mapLayers).forEach((name) => {
    if (state.navLayers[name] && !state.mapLayers[name]) state.navLayers[name].clearLayers();
  });
  if (!active.length) return;
  const seq = ++state.geoSeq;
  const b = state.map.getBounds();
  const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
    .map((n) => n.toFixed(4))
    .join(",");
  try {
    const data = await api(
      `/api/navdata/geo?bbox=${bbox}&zoom=${state.map.getZoom()}&layers=${active.join(",")}`
    );
    if (seq !== state.geoSeq) return;
    renderGeo(data);
  } catch (e) { /* ignore */ }
}

function pad3(n) {
  return String(n ?? 0).padStart(3, "0");
}

function renderGeo(data) {
  const layers = data.layers || {};
  Object.keys(state.mapLayers).forEach((name) => {
    const group = state.navLayers[name];
    if (!group) return;
    group.clearLayers();
    if (!state.mapLayers[name]) return;
    const layer = layers[name];
    if (!layer || layer.gated) return;
    layer.features.forEach((f) => {
      if (name === "airports") {
        const m = L.circleMarker([f.lat, f.lon], {
          radius: 6,
          color: "#35e0c0",
          weight: 2,
          fillColor: "#35e0c0",
          fillOpacity: 0.3,
        });
        m.bindPopup(
          `<b>${f.id}</b>${f.name ? "<br>" + f.name : ""}<br>` +
            `${fmt(f.elev, 0)} ft · ${f.rwys || 0} pista(s)`
        );
        group.addLayer(m);
      } else if (name === "navaids") {
        const color = f.type === "NDB" ? "#ff8f5a" : "#ffd166";
        const m = L.circleMarker([f.lat, f.lon], {
          radius: 4,
          color,
          weight: 2,
          fillColor: color,
          fillOpacity: 0.2,
        });
        m.bindPopup(
          `<b>${f.type} ${f.id}</b>` +
            `${f.name ? "<br>" + f.name : ""}` +
            `${f.freq ? "<br>" + f.freq : ""}`
        );
        group.addLayer(m);
      } else if (name === "fixes") {
        const m = L.circleMarker([f.lat, f.lon], {
          radius: 2.5,
          color: "#cfd8dc",
          weight: 1,
          fillColor: "#cfd8dc",
          fillOpacity: 0.6,
        });
        m.bindPopup(`<b>FIX ${f.id}</b>${f.name && f.name !== f.id ? "<br>" + f.name : ""}`);
        group.addLayer(m);
      } else if (name === "airways") {
        const color = f.high ? "#5ad1ff" : "#ffd166";
        const line = L.polyline(
          [
            [f.lat1, f.lon1],
            [f.lat2, f.lon2],
          ],
          { color, weight: f.high ? 2 : 1.4, opacity: 0.85 }
        );
        line.bindPopup(
          `<b>${f.airway}</b><br>FL${pad3(f.min_fl)}–FL${pad3(f.max_fl)}` +
            `${f.high ? " · alta" : " · baixa"}`
        );
        group.addLayer(line);
      }
    });
  });
}


function updateAircraft(lat, lon, heading, track, iconHeading) {
  // No modo de teste a aeronave virtual tem prioridade: um pacote de
  // telemetria não pode reposicionar o ícone sobre a rota simulada.
  if (!state.map || state.simTrack.enabled || lat === null || lon === null) return;
  if (!validTelemetryPosition({ latitude: lat, longitude: lon })) return;
  if (
    state.lastPos &&
    (Math.abs(state.lastPos[0] - lat) > 2e-5 || Math.abs(state.lastPos[1] - lon) > 2e-5)
  ) {
    const t = bearing(state.lastPos[0], state.lastPos[1], lat, lon);
    if (Number.isFinite(t)) state.trackDeg = (t + 360) % 360;
  }
  state.lastPos = [lat, lon];
  // `heading` continua magnético para o modo de rotação do mapa; o ícone usa
  // o verdadeiro (ver updateTelemetry) para apontar para o norte verdadeiro.
  if (heading !== null && heading !== undefined && !Number.isNaN(Number(heading))) {
    state.headingDeg = Number(heading);
  } else if (track !== null && track !== undefined && !Number.isNaN(Number(track))) {
    state.headingDeg = Number(track);
  }
  const lastHeading = state.aircraftDisplay ? state.aircraftDisplay.heading : state.headingDeg;
  const chosen = firstFinite(iconHeading, track, heading, lastHeading);
  const now = typeof performance !== "undefined" ? performance.now() : Date.now();
  const interval = state.aircraftLastSampleAt ? now - state.aircraftLastSampleAt : 300;
  state.aircraftLastSampleAt = now;
  setAircraftSample(lat, lon, chosen, interval);
  applyMapRotation();
}

function validTelemetryPosition(s) {
  if (!s) return false;
  const lat = Number(s.latitude);
  const lon = Number(s.longitude);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return false;
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) return false;
  if (Math.abs(lat) < 1e-4 && Math.abs(lon) < 1e-4) return false;
  return true;
}

function validTelemetryHeading(value) {
  if (value === null || value === undefined) return null;
  const n = Number(value);
  if (!Number.isFinite(n) || n < -0.5 || n > 360.5) return null;
  return ((n % 360) + 360) % 360;
}

function telemetryDebug(message) {
  const stamp = new Date().toLocaleTimeString("pt-BR", { hour12: false });
  state.debugLog.push(`${stamp} ${message}`);
  if (state.debugLog.length > 120) state.debugLog.shift();
  if ($("telemetry-debug-log")) renderTelemetryDebug();
}

function renderTelemetryDebug() {
  const box = $("telemetry-debug-log");
  if (box) box.textContent = state.debugLog.join("\n") || "Sem eventos ainda.";
}

const TELEMETRY_DEBUG_LABELS = {
  latitude: "Latitude",
  longitude: "Longitude",
  true_psi: "Heading verdadeiro",
  mag_psi: "Heading magnético",
  elevation_m: "Elevação",
  y_agl_m: "AGL",
  gs_ms: "Ground speed",
  tas_ms: "True airspeed",
  vvi_ms: "Vertical speed",
  local_x_m: "local_x (só debug)",
  local_y_m: "local_y (só debug)",
  local_z_m: "local_z (só debug)",
  lat_ref_deg: "lat_ref (só debug)",
  lon_ref_deg: "lon_ref (só debug)",
};

function debugNum(value) {
  if (value === null || value === undefined || value === "") return "—";
  const number = Number(value);
  if (!Number.isFinite(number)) return String(value);
  if (Number.isInteger(number)) return String(number);
  return number.toFixed(6).replace(/0+$/, "").replace(/\.$/, "");
}

function debugTime(value) {
  const number = Number(value);
  if (!Number.isFinite(number) || number <= 0) return "—";
  return new Date(number * 1000).toLocaleTimeString("pt-BR", { hour12: false });
}

function renderVectorBlock(diagnostics) {
  const box = $("telemetry-debug-vectors");
  if (!box) return;
  const vectors = (diagnostics && diagnostics.vectors) || {};
  const line = (key, tag) => {
    const v = vectors[key];
    if (!v || !v.available) return `<div>${tag}: indisponível</div>`;
    if (key === "A") return `<div><strong>${escHtml(tag)}</strong> ${debugNum(v.lat)}, ${debugNum(v.lon)} · origem dos vetores</div>`;
    return `<div><strong>${escHtml(tag)}</strong> ${debugNum(v.lat)}, ${debugNum(v.lon)}` +
      ` · A→${tag}: <strong>${debugNum(v.distance_m)} m / ${debugNum(v.bearing_deg)}° (${escHtml(v.direction || "—")})</strong>` +
      ` · ícone: ${escHtml(v.icon_relation || "—")} de ${tag}</div>`;
  };
  const parts = [
    line("A", "A telemetria"),
    line("B", "B referência GA 30 (histórica)"),
    line("C", "C OSM (polígono que contém A)"),
    line("C_named", "C2 OSM (nomeado Pátio 1)"),
    line("E", "E ARP/círculo ciano"),
  ];
  const d = vectors.D;
  if (d && d.available) {
    parts.push(
      `<div class="vec-warn">D eixo ${escHtml(d.runway || "—")}: distância lateral ` +
      `<strong>${debugNum(d.lateral_m)} m</strong> (${escHtml(d.side_of_track || "—")} do rumo ${debugNum(d.track_deg)}°) · ` +
      `${debugNum(d.along_from_threshold_m)} m da cabeceira · esperado poucos metros no eixo.</div>`
    );
  } else {
    parts.push('<div class="vec-warn">D eixo da pista: indisponível</div>');
  }
  setHtml("telemetry-debug-vectors", parts.join(""));

  // Preenche o formulário de registro; o usuário pode editar antes de salvar.
  const setIfEmpty = (id, value) => {
    const el = $(id);
    if (el && !el.value && value !== null && value !== undefined) el.value = String(value);
  };
  setIfEmpty("dbg-measure-icao", "SBGO");
  setIfEmpty("dbg-measure-b-m", vectors.B && vectors.B.distance_m);
  setIfEmpty("dbg-measure-b-brg", vectors.B && vectors.B.bearing_deg);
  setIfEmpty("dbg-measure-c-m", vectors.C && vectors.C.distance_m);
  setIfEmpty("dbg-measure-c-brg", vectors.C && vectors.C.bearing_deg);
  setIfEmpty("dbg-measure-d-m", d && d.lateral_m);
}

const MEASURE_KEY = "simnav.telemetry.debug.measurements";

function loadDebugMeasurements() {
  try {
    const raw = localStorage.getItem(MEASURE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch (e) {
    return [];
  }
}

function saveDebugMeasurements(rows) {
  try { localStorage.setItem(MEASURE_KEY, JSON.stringify(rows)); } catch (e) {}
}

function renderDebugMeasurements() {
  const body = $("dbg-measure-rows");
  if (!body) return;
  const rows = loadDebugMeasurements();
  body.innerHTML = rows.map((row, i) => {
    const b = `${debugNum(row.b_m)} m / ${debugNum(row.b_brg)}°`;
    const c = `${debugNum(row.c_m)} m / ${debugNum(row.c_brg)}°`;
    return `<tr>` +
      `<td>${escHtml(row.icao || "—")}</td>` +
      `<td class="num">${escHtml(b)}</td>` +
      `<td class="num">${escHtml(c)}</td>` +
      `<td class="num">${debugNum(row.d_m)}</td>` +
      `<td>${escHtml(row.note || "")}</td>` +
      `<td>${escHtml(debugTime(row.at))}</td>` +
      `<td><button class="btn small" type="button" data-measure-del="${i}" aria-label="Remover registro">×</button></td>` +
      `</tr>`;
  }).join("") || '<tr><td colspan="7">Nenhuma medição registrada.</td></tr>';
  body.querySelectorAll("[data-measure-del]").forEach((btn) => {
    btn.onclick = () => {
      const next = loadDebugMeasurements();
      next.splice(Number(btn.dataset.measureDel), 1);
      saveDebugMeasurements(next);
      renderDebugMeasurements();
    };
  });
}

function addDebugMeasurement() {
  const icao = ($("dbg-measure-icao") && $("dbg-measure-icao").value || "").trim().toUpperCase();
  if (!icao) return;
  const rows = loadDebugMeasurements();
  rows.push({
    icao,
    b_m: ($("dbg-measure-b-m") || {}).value,
    b_brg: ($("dbg-measure-b-brg") || {}).value,
    c_m: ($("dbg-measure-c-m") || {}).value,
    c_brg: ($("dbg-measure-c-brg") || {}).value,
    d_m: ($("dbg-measure-d-m") || {}).value,
    note: ($("dbg-measure-note") || {}).value || "",
    at: Date.now() / 1000,
  });
  saveDebugMeasurements(rows);
  renderDebugMeasurements();
  const note = $("dbg-measure-note");
  if (note) note.value = "";
}

function renderTelemetrySnapshot(snapshot, parking, diagnostics) {
  const panel = $("telemetry-debug-panel");
  if (!panel) return;
  const enabled = $("cfg-telemetry-debug") && $("cfg-telemetry-debug").checked;
  panel.classList.toggle("hidden", !enabled || !snapshot);
  if (!enabled || !snapshot) return;

  const telemetry = snapshot.telemetry || {};
  const invalid = !!telemetry.telemetry_invalid;
  const reasons = Array.isArray(telemetry.telemetry_invalid_reasons)
    ? telemetry.telemetry_invalid_reasons.join("; ")
    : "";
  const meta = [
    `Fonte: ${snapshot.source || "—"}${snapshot.transport ? " · " + snapshot.transport : ""}`,
    `Porta: ${snapshot.port || "—"}`,
    `IDs resolvidos: ${debugTime(snapshot.resolved_at)} · geração ${snapshot.session_generation || 0} · revalidação ${snapshot.rediscover_seconds || 5}s`,
    `Última atualização: ${debugTime(snapshot.last_update_at)}`,
    `Conectado: ${snapshot.connected ? "sim" : "não"}${snapshot.error ? " · erro: " + snapshot.error : ""}`,
    invalid ? `⚠ TELEMETRIA INVÁLIDA: ${reasons || "motivo não informado"}` : "Telemetria consistente",
  ];
  setHtml("telemetry-debug-meta", meta.map((line) => escHtml(line)).join("<br>"));

  const parkBox = $("telemetry-debug-parking");
  if (parkBox) {
    if (parking && parking.available && parking.nearest) {
      const near = parking.nearest;
      const ref = near.reference ? ` · ${near.reference}` : "";
      setHtml("telemetry-debug-parking",
        `<strong>SBGO · referência histórica</strong> · ${parking.record || "GA 30"}` +
        `<br>Mais próxima: ${escHtml(near.name || "—")} (${debugNum(near.lat)}, ${debugNum(near.lon)})` +
        ` · proa ${debugNum(near.heading_true_deg)}° · <strong>${debugNum(near.distance_m)} m</strong>${escHtml(ref)}`
      );
    } else {
      setHtml("telemetry-debug-parking",
        `<strong>SBGO · referência histórica</strong> · ${parking && parking.error ? escHtml(parking.error) : "sem posição válida"}`
      );
    }
  }

  renderVectorBlock(diagnostics);

  const rows = Array.isArray(snapshot.datarefs) ? snapshot.datarefs : [];
  const body = rows.map((row) => {
    const converted = row.converted === null || row.converted === undefined
      ? "—" : `${debugNum(row.converted)}${row.unit ? " " + escHtml(row.unit) : ""}`;
    const label = TELEMETRY_DEBUG_LABELS[row.key] || row.key;
    const dref = row.dataref_id
      ? `${escHtml(row.dataref || "")}<br>ID ${escHtml(row.dataref_id)}`
      : escHtml(row.dataref || "—");
    const rawClass = row.raw !== null && row.raw !== undefined && Number(row.raw) < -10 ? " bad" : "";
    return `<tr class="${row.diagnostic_only ? "diagnostic" : ""}">` +
      `<td>${escHtml(label)}</td>` +
      `<td>${dref}</td>` +
      `<td class="num${rawClass}">${debugNum(row.raw)}</td>` +
      `<td class="num">${converted}</td>` +
      `<td>${escHtml(row.source || "—")}</td>` +
      `<td>${debugTime(row.observed_at)}</td>` +
      `</tr>`;
  }).join("");
  setHtml("telemetry-debug-rows", body || '<tr><td colspan="6">Sem datarefs disponíveis.</td></tr>');
}

async function refreshTelemetryDebug() {
  try {
    const info = await api("/api/telemetry/debug");
    if (info && Array.isArray(info.entries)) {
      state.debugLog = info.entries.map((entry) => {
        const stamp = entry.at
          ? new Date(Number(entry.at) * 1000).toLocaleTimeString("pt-BR", { hour12: false })
          : "";
        return `${stamp} ${entry.message}`.trim();
      });
      renderTelemetryDebug();
    }
    if (info) renderTelemetrySnapshot(info.snapshot || null, info.parking || null, info);
  } catch (e) {
    telemetryDebug("não foi possível ler o diagnóstico: " + (e && e.message ? e.message : e));
  }
}

function initTelemetryDebug() {
  const btn = $("telemetry-debug-refresh");
  if (btn && !btn.dataset.bound) {
    btn.dataset.bound = "1";
    btn.onclick = refreshTelemetryDebug;
  }
  const add = $("dbg-measure-add");
  if (add && !add.dataset.bound) {
    add.dataset.bound = "1";
    add.onclick = addDebugMeasurement;
  }
  const clear = $("dbg-measure-clear");
  if (clear && !clear.dataset.bound) {
    clear.dataset.bound = "1";
    clear.onclick = () => {
      saveDebugMeasurements([]);
      renderDebugMeasurements();
    };
  }
  renderDebugMeasurements();
  const toggle = $("cfg-telemetry-debug");
  if (toggle && !toggle.dataset.bound) {
    toggle.dataset.bound = "1";
    toggle.addEventListener("change", () => {
      const panel = $("telemetry-debug-panel");
      if (panel) panel.classList.toggle("hidden", !toggle.checked);
      if (toggle.checked) refreshTelemetryDebug();
    });
  }
  if (!state.debugTimer) {
    state.debugTimer = setInterval(() => {
      const view = $("view-settings");
      const enabled = $("cfg-telemetry-debug");
      if (view && view.classList.contains("active") && enabled && enabled.checked) {
        refreshTelemetryDebug();
      }
    }, 2000);
  }
}

function connectionLabel(s, phase) {
  const source = String(s.source || s.active_source || "");
  if (phase === "conectado") {
    if (source.includes("msfs")) return "Conectado ao MSFS";
    if (source.includes("mock")) return "Simulador interno ativo";
    return "Conectado ao X-Plane";
  }
  if (phase === "sem sinal") return "Sem sinal / desconectado";
  return "Procurando simulador…";
}

function connectionTooltip(s, phase) {
  const source = s.source_detail || s.transport || s.source || "automática";
  const endpoint = s.endpoint || (s.port ? `${s.host || "127.0.0.1"}:${s.port}` : "varredura local");
  const age = s.last_update_at
    ? `${Math.max(0, Math.round(Date.now() / 1000 - Number(s.last_update_at)))} s`
    : "—";
  const rate = Number(s.update_rate_hz) > 0 ? `${Number(s.update_rate_hz).toFixed(1)} Hz` : "—";
  return `Fonte: ${source}\nEndereço: ${endpoint}\nÚltima atualização: ${age}\nTaxa: ${rate}\nEstado: ${phase}`;
}

function initConnIndicator() {
  const btn = $("conn-indicator");
  if (!btn || btn.dataset.bound) return;
  btn.dataset.bound = "1";
  btn.addEventListener("click", () => {
    const box = $("conn-details");
    if (!box) return;
    const hidden = box.classList.toggle("hidden");
    btn.setAttribute("aria-expanded", hidden ? "false" : "true");
    if (!hidden) updateConnDetails(state.lastTelemetry || null);
  });
}

function updateConnDetails(s) {
  const box = $("conn-details");
  if (!box || box.classList.contains("hidden")) return;
  const phase = (s && s.connection_phase) || "procurando";
  setHtml("conn-detail-source", escHtml(connectionTooltip(s || {}, phase)).replace(/\n/g, "<br>"));
}

function updateConnectionIndicator(s) {
  const phase = s.connection_phase || (s.connected ? "conectado" : "procurando");
  const label = connectionLabel(s, phase);
  const dot = $("conn-dot");
  if (dot) {
    dot.classList.toggle("on", phase === "conectado");
    dot.classList.toggle("searching", phase === "procurando");
    dot.classList.toggle("offline", phase === "sem sinal");
  }
  // Texto compacto dentro da sidebar; o tooltip mantém fonte/porta/tempo.
  setText("conn-text", phase === "conectado" ? "Conectado"
    : phase === "sem sinal" ? "Sem sinal" : "Procurando…");
  const btn = $("conn-indicator");
  if (btn) btn.title = label + "\n" + connectionTooltip(s, phase);
  updateConnDetails(s);
  if (state._lastConnPhase !== phase) {
    telemetryDebug(`estado da conexão: ${phase} (${s.source_detail || s.source || "?"})`);
    state._lastConnPhase = phase;
  }
}

function updateInvalidTelemetryBanner(s) {
  const invalid = !!s.telemetry_invalid;
  const reasons = Array.isArray(s.telemetry_invalid_reasons)
    ? s.telemetry_invalid_reasons.join("; ")
    : "";
  const message = invalid
    ? (reasons || "Valores de telemetria fisicamente inconsistentes")
    : "";
  for (const id of ["hud-invalid", "instr-invalid"]) {
    const el = $(id);
    if (!el) continue;
    el.classList.toggle("hidden", !invalid);
    if (invalid) el.title = message;
  }
  const banner = $("telemetry-invalid-banner");
  if (banner) {
    banner.classList.toggle("hidden", !invalid);
    if (invalid) banner.textContent = "⚠ TELEMETRIA INVÁLIDA: " + message;
  }
  if (invalid && !state._lastInvalidReason) telemetryDebug("telemetria inválida: " + message);
  state._lastInvalidReason = invalid ? message : "";
}

function updateTelemetry(s) {
  if (!s || typeof s !== "object") return;
  const connected = !!s.connected && validTelemetryPosition(s);
  if (connected && !state._wasConnected) checkAirac(false);
  state._wasConnected = connected;
  state.lastTelemetry = s;
  if (connected) state.telemetrySeenAt = Date.now();
  updateConnectionIndicator(s);
  updateInvalidTelemetryBanner(s);
  if (typeof monitorRefreshDataWidgets === "function") {
    monitorRefreshDataWidgets(["telemetria", "pfd", "combustivel", "sistemas"]);
  }

  setText("hud-alt", fmt(s.altitude_msl_ft, 0));
  setText("hud-agl", fmt(s.altitude_agl_ft, 0));
  setText("hud-gs", fmt(s.groundspeed_kt, 0));
  setText("hud-hdg", fmt(s.heading_mag_deg, 0));
  setText("hud-vs", fmtVerticalSpeed(s.vertical_speed_fpm));

  setText("i-alt", fmt(s.altitude_msl_ft, 0) + " ft");
  setText("i-agl", "AGL " + fmt(s.altitude_agl_ft, 0) + " ft");
  setText("i-ias", fmt(s.indicated_airspeed_kt, 0) + " kt");
  setText("i-mach", "M " + fmt(s.mach, 3));
  setText("i-gs", fmt(s.groundspeed_kt, 0) + " kt");
  setText("i-tas", "TAS " + fmt(s.true_airspeed_kt, 0) + " kt");
  setText("i-hdg", fmt(s.heading_mag_deg, 0) + "°");
  setText("i-trk", "TRK " + fmt(s.track_deg, 0) + "°");
  setText("i-vs", fmt(s.vertical_speed_fpm, 0) + " fpm");
  setText("i-fuel", fmt(s.fuel_total_kg, 0) + " kg");
  setText("i-flow", "FF " + fmt(s.fuel_flow_kg_h, 0) + " kg/h");
  setText("i-wind", s.wind_speed_kt === null ? "--" : fmt(s.wind_direction_deg, 0) + "° / " + fmt(s.wind_speed_kt, 0) + " kt");
  setText("i-oat", fmt(s.outside_temp_c, 0) + " °C");
  setText("i-qnh", fmt(s.qnh_hpa, 0) + " hPa");
  setText("i-g", fmt(s.g_force, 1) + " G");
  setText("i-pos", validTelemetryPosition(s)
    ? `${Number(s.latitude).toFixed(5)}, ${Number(s.longitude).toFixed(5)}`
    : "--");
  setText("h-alt", fmt(s.altitude_msl_ft, 0));
  setText("h-ias", fmt(s.indicated_airspeed_kt, 0));
  setText("h-gs", fmt(s.groundspeed_kt, 0));
  setText("h-hdg", fmt(s.heading_mag_deg, 0));
  setText("h-vs", fmt(s.vertical_speed_fpm, 0));
  setText("h-fuel", fmt(s.fuel_total_kg, 0) + " kg");
  setText("h-flow", fmt(s.fuel_flow_kg_h, 0) + " kg/h");
  setText("h-endur", fmt(s.endurance_min, 0) + " min");
  setText("h-wind", s.wind_speed_kt === null ? "--" : fmt(s.wind_direction_deg, 0) + "/" + fmt(s.wind_speed_kt, 0));

  if (state.currentPlan) {
    const p = state.currentPlan;
    setHtml("h-route", `<b>${escHtml(p.dep || "?")} → ${escHtml(p.arr || "?")}</b> · ${escHtml(p.flight_number || "")}<br>${escHtml(p.route || "")}`);
    setText("h-metar", p.origin_metar || p.destination_metar || "--");
  }
  setText("i-phase", s.on_ground === null ? "--" : (s.on_ground ? "No solo" : "Em voo"));

  updateEndurance(s);
  // Rotação do ícone: heading verdadeiro → ground track → heading magnético.
  // Campo X-Plane: sim/flightmodel/position/true_psi (heading_true_deg);
  // MSFS: PLANE_HEADING_DEGREES_TRUE.
  const iconHeading = validTelemetryHeading(
    firstFinite(s.heading_true_deg, s.track_deg, s.heading_mag_deg)
  );
  updateAircraft(
    s.latitude,
    s.longitude,
    validTelemetryHeading(s.heading_mag_deg ?? s.heading_true_deg),
    validTelemetryHeading(s.track_deg),
    iconHeading
  );
  if (!state.simTrack.enabled) setAircraftStale(!connected);
}

function updateEndurance(s) {
  const fuel = s.fuel_total_kg;
  const ff = s.fuel_flow_kg_h;
  const gs = s.groundspeed_kt;
  const hasFuel = fuel !== null && fuel !== undefined && !Number.isNaN(Number(fuel));
  const hasFF = ff !== null && ff !== undefined && Number(ff) > 0;
  let minutes = null;
  let range = null;
  if (hasFuel && hasFF) {
    minutes = (Number(fuel) / Number(ff)) * 60;
    if (gs && Number(gs) > 0) range = (minutes / 60) * Number(gs);
  }
  setText("i-endur", minutes === null ? "--" : fmt(minutes, 0) + " min");
  setText("i-range", range ? "Alcance " + fmt(range, 0) + " nm" : "Alcance --");

  const hhmm = minutes === null ? "--"
    : `${Math.floor(minutes / 60)}h ${String(Math.round(minutes % 60)).padStart(2, "0")}m`;
  const box = $("endurance-box");
  if (box) {
    box.innerHTML = `
      <div class="item"><label>Combustível a bordo</label><span>${hasFuel ? fmt(fuel, 0) + " kg" : "--"}</span></div>
      <div class="item"><label>Consumo atual</label><span>${hasFF ? fmt(ff, 0) + " kg/h" : "--"}</span></div>
      <div class="item"><label>Autonomia</label><span>${minutes === null ? "--" : fmt(minutes, 0) + " min"}</span></div>
      <div class="item"><label>Tempo remanescente</label><span>${hhmm}</span></div>
      <div class="item"><label>Alcance pela GS</label><span>${range ? fmt(range, 0) + " nm" : "--"}</span></div>
      <div class="item total"><label>Fonte</label><span>Telemetria ao vivo</span></div>`;
  }
}

function connectWS() {
  if (state.wsReconnectTimer) {
    clearTimeout(state.wsReconnectTimer);
    state.wsReconnectTimer = 0;
  }
  if (state.ws && (state.ws.readyState === WebSocket.CONNECTING || state.ws.readyState === WebSocket.OPEN)) {
    return;
  }
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws/telemetry`);
  state.ws = ws;
  const delays = [500, 1000, 2000, 5000];

  const scheduleReconnect = () => {
    if (state.ws !== ws) return;
    const wait = delays[Math.min(state.wsAttempt, delays.length - 1)];
    state.wsAttempt += 1;
    telemetryDebug(`WebSocket fechado; reconectando em ${wait} ms`);
    state.wsReconnectTimer = setTimeout(() => {
      state.wsReconnectTimer = 0;
      connectWS();
    }, wait);
  };

  ws.onopen = () => {
    state.wsAttempt = 0;
    telemetryDebug("WebSocket de telemetria conectado");
  };
  ws.onmessage = (event) => {
    try {
      updateTelemetry(JSON.parse(event.data));
    } catch (e) {
      telemetryDebug("erro ao processar telemetria: " + (e && e.message ? e.message : e));
    }
  };
  ws.onerror = () => telemetryDebug("erro no WebSocket de telemetria");
  ws.onclose = scheduleReconnect;
}

function stopTelemetryWS() {
  if (state.wsReconnectTimer) {
    clearTimeout(state.wsReconnectTimer);
    state.wsReconnectTimer = 0;
  }
  if (state.debugTimer) {
    clearInterval(state.debugTimer);
    state.debugTimer = 0;
  }
  if (state.ws) {
    const ws = state.ws;
    state.ws = null;
    try { ws.close(); } catch (e) { /* já fechado */ }
  }
}

async function api(path, options) {
  const response = await fetch(API + path, options);
  if (!response.ok) {
    let message = `${response.status}`;
    try {
      const body = await response.json();
      if (body && (body.detail || body.error)) message = body.detail || body.error;
    } catch (e) { /* mantem o status */ }
    throw new Error(message);
  }
  return response.json();
}

let simbriefCfgPromise = null;
function invalidateSimbriefConfig() { simbriefCfgPromise = null; }
async function getSimbriefConfig() {
  if (!simbriefCfgPromise) {
    simbriefCfgPromise = api("/api/config").then((c) => c || {}).catch(() => ({}));
  }
  return simbriefCfgPromise;
}
async function getSimbriefId() {
  const cfg = await getSimbriefConfig();
  const sb = cfg.simbrief || {};
  return String(sb.userid || sb.username || "").trim();
}

function debounce(fn, delay) {
  let handle;
  return (...args) => {
    clearTimeout(handle);
    handle = setTimeout(() => fn(...args), delay);
  };
}

// ---------- FASE 2: pontos do usuário + busca global ----------
// Catálogo local separado dos planos. Um ponto salvo entra na rota como waypoint
// comum (ident + lat + lon); nenhum campo novo é acrescentado ao FlightPlan.
const USER_POINTS_STORAGE_KEY = "simnav.userPoints.v1";
const USER_POINTS_VERSION = 1;
const GLOBAL_SEARCH_DEBOUNCE_MS = 250;
const GLOBAL_SEARCH_GROUP_LIMIT = 8;
let userPointsCache = null;
let globalSearchSeq = 0;
let globalSearchAbort = null;
let globalSearchItems = [];
let globalSearchActive = -1;
let globalSearchLastQuery = "";
let globalSearchRetry = null;
let userPointDialogTarget = null;
let userPointReturnFocus = null;

function newUserPointId() {
  return "usr_" + Math.floor(Math.random() * 0xffffffff).toString(16).padStart(8, "0");
}

function normalizeUserPoint(raw) {
  if (!raw || typeof raw !== "object") return null;
  const ident = String(raw.ident || "").trim().toUpperCase().replace(/\s+/g, "");
  if (!/^[A-Z0-9]{2,8}$/.test(ident)) return null;
  const lat = Number(raw.lat), lon = Number(raw.lon);
  if (!isFiniteCoord(lat, lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) return null;
  const name = String(raw.name || "").trim().slice(0, 80) || ident;
  return {
    id: String(raw.id || "").startsWith("usr_") ? String(raw.id) : newUserPointId(),
    ident, name, lat, lon,
    createdAt: raw.createdAt || new Date().toISOString(),
    updatedAt: raw.updatedAt || new Date().toISOString(),
  };
}

function loadUserPoints() {
  if (Array.isArray(userPointsCache)) return userPointsCache;
  let raw = null;
  try { raw = localStorage.getItem(USER_POINTS_STORAGE_KEY); } catch (e) { raw = null; }
  let parsed = null;
  if (raw) {
    try { parsed = JSON.parse(raw); } catch (e) {
      console.warn("[SimNav] Catálogo de pontos inválido; iniciando vazio.");
      showActionToast("Catálogo de pontos inválido; reiniciado.", null, { duration: 3000 });
    }
  }
  if (parsed && parsed.version !== USER_POINTS_VERSION) {
    console.warn("[SimNav] Versão incompatível do catálogo de pontos; iniciando vazio.");
    showActionToast("Catálogo de pontos incompatível; reiniciado.", null, { duration: 3000 });
    parsed = null;
  }
  const seen = new Set();
  const points = [];
  (parsed && Array.isArray(parsed.points) ? parsed.points : []).forEach((item) => {
    const point = normalizeUserPoint(item);
    if (!point || seen.has(point.ident)) return;
    seen.add(point.ident);
    points.push(point);
  });
  userPointsCache = points;
  return points;
}

function saveUserPoints(points) {
  userPointsCache = points.slice();
  try {
    localStorage.setItem(USER_POINTS_STORAGE_KEY,
      JSON.stringify({ version: USER_POINTS_VERSION, points: userPointsCache }));
    return true;
  } catch (e) {
    console.warn("[SimNav] Não foi possível salvar os pontos localmente.", e);
    showActionToast("Não foi possível salvar localmente", null, { duration: 2400 });
    return false;
  }
}

function setGlobalStatus(text) {
  const el = $("search-status");
  if (el) el.textContent = text;
}

function normalizeGlobalResult(raw, source) {
  if (!raw || typeof raw !== "object") return null;
  const ident = String(raw.ident || raw.icao || "").trim().toUpperCase();
  if (!ident) return null;
  const lat = Number(raw.lat), lon = Number(raw.lon);
  const insertable = isFiniteCoord(lat, lon) && lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180;
  const prefix = source === "user" ? "usr:" : source === "airport" ? "apt:" : "nav:";
  return {
    id: prefix + String(raw.id || ident),
    ident,
    name: String(raw.name || raw.city || "").trim(),
    lat: insertable ? lat : null,
    lon: insertable ? lon : null,
    source,
    kind: source === "user" ? "Meu ponto"
      : source === "airport" ? "Aeroporto"
      : String(raw.type || "Navdata"),
    city: String(raw.city || ""),
    insertable,
  };
}

function searchUserPoints(query) {
  const q = query.trim().toUpperCase();
  return loadUserPoints()
    .filter((p) => p.ident.includes(q) || p.name.toUpperCase().includes(q))
    .map((p) => normalizeGlobalResult({ ...p, id: p.id }, "user"));
}

function renderGlobalResults(items, partial) {
  const results = $("search-results");
  const input = $("wp-search");
  globalSearchItems = items;
  globalSearchActive = -1;
  if (!results || !input) return;
  if (!items.length) {
    results.innerHTML = "";
    results.classList.add("hidden");
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    setGlobalStatus(`Nenhum resultado para “${globalSearchLastQuery}”.`);
    updateSavePointButton();
    return;
  }
  const groups = [["user", "Pontos salvos"], ["airport", "Aeroportos"], ["navdata", "Navdata"]];
  let index = 0;
  results.innerHTML = groups.map(([source, label]) => {
    const group = items.filter((item) => item.source === source);
    if (!group.length) return "";
    const options = group.map((item) => {
      const i = index++;
      const coords = item.insertable ? fmtCoord(item.lat, item.lon) : "Coordenadas indisponíveis";
      const disabled = item.insertable ? "" : 'aria-disabled="true" title="Coordenadas indisponíveis"';
      return `<button type="button" class="gs-option" role="option" id="search-opt-${i}"
        data-index="${i}" aria-selected="false" ${disabled}>
        <span class="gs-opt-ident">${escHtml(item.ident)}</span>
        <span class="gs-opt-name">${escHtml(item.name || "")}</span>
        <span class="gs-opt-kind">${escHtml(item.kind)}</span>
        <span class="gs-opt-coord">${escHtml(coords)}</span>
      </button>`;
    }).join("");
    return `<div class="gs-group" role="group" aria-label="${escHtml(label)}">
      <div class="gs-group__label">${escHtml(label)}</div>${options}</div>`;
  }).join("");
  results.classList.remove("hidden");
  input.setAttribute("aria-expanded", "true");
  input.removeAttribute("aria-activedescendant");
  results.querySelectorAll(".gs-option").forEach((opt) => {
    opt.addEventListener("click", () => insertGlobalResult(Number(opt.dataset.index)));
  });
  setGlobalStatus(`${items.length} resultado(s).${partial ? " Algumas fontes não responderam." : ""}`);
  const retry = $("search-retry");
  if (retry) {
    if (partial) {
      globalSearchRetry = () => runGlobalSearch(globalSearchLastQuery);
      retry.classList.remove("hidden");
    } else {
      globalSearchRetry = null;
      retry.classList.add("hidden");
    }
  }
  updateSavePointButton();
}

function setGlobalActive(index) {
  const options = Array.from(document.querySelectorAll("#search-results .gs-option"));
  if (!options.length) return;
  globalSearchActive = (index + options.length) % options.length;
  options.forEach((opt, i) => {
    const active = i === globalSearchActive;
    opt.setAttribute("aria-selected", active ? "true" : "false");
    opt.classList.toggle("active", active);
    if (active) { try { opt.scrollIntoView({ block: "nearest" }); } catch (e) {} }
  });
  const input = $("wp-search");
  if (input) input.setAttribute("aria-activedescendant", options[globalSearchActive].id);
  updateSavePointButton();
}

function updateSavePointButton() {
  const btn = $("wp-search-save");
  if (!btn) return;
  const item = globalSearchItems[globalSearchActive] ||
    globalSearchItems.find((i) => i.insertable);
  const can = !!(item && item.insertable &&
    !loadUserPoints().some((p) => p.ident === item.ident));
  btn.disabled = !can;
  btn.title = item && !item.insertable ? "Coordenadas indisponíveis"
    : can ? "Salvar o resultado ativo como ponto" : "Nenhum ponto novo para salvar";
}

async function runGlobalSearch(query) {
  const seq = ++globalSearchSeq;
  globalSearchLastQuery = query;
  if (globalSearchAbort) { try { globalSearchAbort.abort(); } catch (e) {} }
  const controller = new AbortController();
  globalSearchAbort = controller;
  const results = $("search-results");
  const retry = $("search-retry");
  if (results) results.setAttribute("aria-busy", "true");
  if (retry) retry.classList.add("hidden");
  globalSearchRetry = null;
  setGlobalStatus("Buscando…");

  const [nav, apt] = await Promise.allSettled([
    api(`/api/navdata/search?q=${encodeURIComponent(query)}&limit=25`, { signal: controller.signal }),
    api(`/api/airports/search?q=${encodeURIComponent(query)}&limit=25`, { signal: controller.signal }),
  ]);
  if (seq !== globalSearchSeq) return;
  globalSearchAbort = null;
  if (results) results.setAttribute("aria-busy", "false");

  if (nav.status === "rejected" && apt.status === "rejected") {
    if (results) { results.innerHTML = ""; results.classList.add("hidden"); }
    const input = $("wp-search");
    if (input) { input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); }
    globalSearchItems = [];
    globalSearchActive = -1;
    setGlobalStatus("Não foi possível buscar.");
    globalSearchRetry = () => runGlobalSearch(query);
    if (retry) retry.classList.remove("hidden");
    updateSavePointButton();
    return;
  }

  const seen = new Set();
  const merged = [];
  const add = (item) => {
    if (!item || seen.has(item.ident)) return;
    seen.add(item.ident);
    merged.push(item);
  };
  searchUserPoints(query).forEach(add);
  if (apt.status === "fulfilled") {
    ((apt.value && apt.value.results) || []).forEach((r) => add(normalizeGlobalResult(r, "airport")));
  }
  if (nav.status === "fulfilled") {
    ((nav.value && nav.value.results) || []).forEach((r) => add(normalizeGlobalResult(r, "navdata")));
  }
  const limited = [];
  ["user", "airport", "navdata"].forEach((source) => {
    merged.filter((i) => i.source === source)
      .sort((a, b) => a.ident.localeCompare(b.ident, "pt-BR"))
      .slice(0, GLOBAL_SEARCH_GROUP_LIMIT)
      .forEach((i) => limited.push(i));
  });
  renderGlobalResults(limited, nav.status === "rejected" || apt.status === "rejected");
}

function clearGlobalSearch(announce) {
  ++globalSearchSeq;
  if (globalSearchAbort) { try { globalSearchAbort.abort(); } catch (e) {} }
  globalSearchAbort = null;
  globalSearchItems = [];
  globalSearchActive = -1;
  const results = $("search-results");
  const input = $("wp-search");
  if (results) { results.innerHTML = ""; results.classList.add("hidden"); results.setAttribute("aria-busy", "false"); }
  if (input) { input.value = ""; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); }
  const retry = $("search-retry");
  if (retry) retry.classList.add("hidden");
  globalSearchRetry = null;
  if (announce) setGlobalStatus("");
  updateSavePointButton();
}

function insertWaypointFromSearch(ident, lat, lon, source) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") {
    setGlobalStatus("Abra um plano manual para inserir pontos.");
    return false;
  }
  if ((plan.waypoints || []).some((w) => String(w.ident || "").toUpperCase() === ident)) {
    setGlobalStatus("Ponto já está na rota.");
    return false;
  }
  const before = editorSnapshot(plan);
  const entry = { ident, lat: Number(lat), lon: Number(lon), via: "DCT" };
  if (source === "user") entry.type = "USER";
  plan.waypoints = [...(plan.waypoints || []), entry];
  editorCommit(plan, { before, route: planToRouteText(plan), toast: "Ponto inserido" });
  setGlobalStatus("Ponto inserido na rota.");
  return true;
}

function insertGlobalResult(index) {
  const item = globalSearchItems[index];
  if (!item) return;
  if (!item.insertable) { setGlobalStatus("Coordenadas indisponíveis."); return; }
  if (!insertWaypointFromSearch(item.ident, item.lat, item.lon, item.source)) return;
  clearGlobalSearch(false);
  const input = $("wp-search");
  if (input) input.focus();
}

function saveActiveGlobalResult() {
  const item = globalSearchItems[globalSearchActive] ||
    globalSearchItems.find((i) => i.insertable);
  if (!item || !item.insertable) return;
  if (loadUserPoints().some((p) => p.ident === item.ident)) {
    setGlobalStatus("Ponto já salvo.");
    return;
  }
  const now = new Date().toISOString();
  const point = normalizeUserPoint({
    ident: item.ident, name: item.name || item.ident, lat: item.lat, lon: item.lon,
    createdAt: now, updatedAt: now,
  });
  if (!point) { setGlobalStatus("Ponto inválido."); return; }
  saveUserPoints([...loadUserPoints(), point]);
  renderUserPoints();
  updateSavePointButton();
  setGlobalStatus("Ponto salvo.");
  showActionToast("Ponto salvo", null, { duration: 1600 });
}

function addUserPointToRoute(id) {
  const point = loadUserPoints().find((p) => p.id === id);
  if (!point) return;
  insertWaypointFromSearch(point.ident, point.lat, point.lon, "user");
}

function removeUserPoint(id) {
  saveUserPoints(loadUserPoints().filter((p) => p.id !== id));
  renderUserPoints();
  updateSavePointButton();
  setGlobalStatus("Ponto removido.");
}

function renderUserPoints() {
  const list = $("user-points-list");
  const count = $("user-points-count");
  if (!list) return;
  const points = loadUserPoints();
  if (count) count.textContent = String(points.length);
  if (!points.length) {
    list.innerHTML = '<p class="up-empty">Você ainda não tem pontos salvos.</p>';
    return;
  }
  list.innerHTML = points.map((p) => `<div class="up-row" data-id="${escHtml(p.id)}">
    <button type="button" class="up-add" data-add="${escHtml(p.id)}" aria-label="Adicionar ${escHtml(p.ident)} à rota" title="Adicionar à rota">+</button>
    <span class="up-ident">${escHtml(p.ident)}</span>
    <span class="up-name">${escHtml(p.name)}</span>
    <span class="up-coord">${escHtml(fmtCoord(p.lat, p.lon))}</span>
    <button type="button" class="up-edit" data-edit="${escHtml(p.id)}" aria-label="Editar ${escHtml(p.ident)}">Editar</button>
    <button type="button" class="up-remove" data-remove="${escHtml(p.id)}" aria-label="Remover ${escHtml(p.ident)}">Remover</button>
  </div>`).join("");
  list.querySelectorAll("[data-add]").forEach((btn) => {
    btn.addEventListener("click", () => addUserPointToRoute(btn.dataset.add));
  });
  list.querySelectorAll("[data-edit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const point = loadUserPoints().find((p) => p.id === btn.dataset.edit);
      if (point) openUserPointDialog(point, null);
    });
  });
  list.querySelectorAll("[data-remove]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.dataset.confirm !== "1") {
        btn.dataset.confirm = "1";
        btn.textContent = "Confirmar";
        return;
      }
      removeUserPoint(btn.dataset.remove);
    });
  });
}

function openUserPointDialog(point, latlng) {
  const dialog = $("up-dialog");
  if (!dialog) return;
  userPointDialogTarget = point || null;
  userPointReturnFocus = document.activeElement;
  $("up-ident").value = point ? point.ident : "";
  $("up-name").value = point ? point.name : "";
  $("up-lat").value = point ? point.lat : (latlng ? Number(latlng[0]).toFixed(4) : "");
  $("up-lon").value = point ? point.lon : (latlng ? Number(latlng[1]).toFixed(4) : "");
  $("up-error").textContent = "";
  $("up-dialog-title").textContent = point ? "Editar ponto" : "Salvar ponto";
  dialog.classList.remove("hidden");
  $("up-ident").focus();
}

function closeUserPointDialog() {
  const dialog = $("up-dialog");
  if (!dialog) return;
  dialog.classList.add("hidden");
  userPointDialogTarget = null;
  if (userPointReturnFocus && userPointReturnFocus.focus) userPointReturnFocus.focus();
  userPointReturnFocus = null;
}

function submitUserPointDialog(ev) {
  if (ev) ev.preventDefault();
  const ident = String($("up-ident").value || "").trim().toUpperCase().replace(/\s+/g, "");
  const name = String($("up-name").value || "").trim();
  const lat = Number($("up-lat").value);
  const lon = Number($("up-lon").value);
  let error = "";
  if (!/^[A-Z0-9]{2,8}$/.test(ident)) error = "Ident deve ter 2 a 8 letras ou números.";
  else if (loadUserPoints().some((p) => p.ident === ident &&
    (!userPointDialogTarget || p.id !== userPointDialogTarget.id))) error = "Já existe um ponto com esse ident.";
  else if (!isFinite(lat) || lat < -90 || lat > 90) error = "Latitude deve estar entre -90 e 90.";
  else if (!isFinite(lon) || lon < -180 || lon > 180) error = "Longitude deve estar entre -180 e 180.";
  if (error) { $("up-error").textContent = error; return; }
  const now = new Date().toISOString();
  const point = normalizeUserPoint({
    id: userPointDialogTarget ? userPointDialogTarget.id : newUserPointId(),
    ident, name: name || ident, lat, lon,
    createdAt: userPointDialogTarget ? userPointDialogTarget.createdAt : now,
    updatedAt: now,
  });
  const points = loadUserPoints().filter((p) => p.id !== point.id);
  points.push(point);
  saveUserPoints(points);
  renderUserPoints();
  updateSavePointButton();
  closeUserPointDialog();
  setGlobalStatus("Ponto salvo.");
  showActionToast("Ponto salvo", null, { duration: 1600 });
}

function bindGlobalSearch() {
  const input = $("wp-search");
  const results = $("search-results");
  if (!input || !results || input.dataset.bound) return;
  input.dataset.bound = "1";

  renderUserPoints();
  updateSavePointButton();
  setGlobalStatus("Digite ao menos 2 caracteres.");

  const debounced = debounce(() => {
    const query = input.value.trim();
    if (query.length < 2) {
      clearGlobalSearch(false);
      setGlobalStatus("Digite ao menos 2 caracteres.");
      return;
    }
    runGlobalSearch(query);
  }, GLOBAL_SEARCH_DEBOUNCE_MS);
  input.addEventListener("input", debounced);

  input.addEventListener("keydown", (ev) => {
    const open = !results.classList.contains("hidden");
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      if (!open) return;
      ev.preventDefault();
      setGlobalActive(globalSearchActive + (ev.key === "ArrowDown" ? 1 : -1));
    } else if (ev.key === "Home" || ev.key === "End") {
      if (!open) return;
      ev.preventDefault();
      setGlobalActive(ev.key === "Home" ? 0 : globalSearchItems.length - 1);
    } else if (ev.key === "Enter" && open && globalSearchActive >= 0) {
      ev.preventDefault();
      insertGlobalResult(globalSearchActive);
    } else if (ev.key === "Escape") {
      if (!open && !input.value) return;
      ev.preventDefault();
      ev.stopPropagation();
      clearGlobalSearch(true);
    }
  });

  const toggle = $("user-points-toggle");
  if (toggle && !toggle.dataset.bound) {
    toggle.dataset.bound = "1";
    toggle.addEventListener("click", () => {
      const body = $("user-points-body");
      if (!body) return;
      const open = body.classList.contains("hidden");
      body.classList.toggle("hidden", !open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (open) renderUserPoints();
    });
  }
  const userNew = $("user-points-new");
  if (userNew && !userNew.dataset.bound) {
    userNew.dataset.bound = "1";
    userNew.addEventListener("click", () => openUserPointDialog(null, null));
  }
  const saveBtn = $("wp-search-save");
  if (saveBtn && !saveBtn.dataset.bound) {
    saveBtn.dataset.bound = "1";
    saveBtn.addEventListener("click", saveActiveGlobalResult);
  }
  const retry = $("search-retry");
  if (retry && !retry.dataset.bound) {
    retry.dataset.bound = "1";
    retry.addEventListener("click", () => {
      retry.classList.add("hidden");
      if (globalSearchRetry) globalSearchRetry();
    });
  }
  const dialog = $("up-dialog");
  if (dialog && !dialog.dataset.bound) {
    dialog.dataset.bound = "1";
    $("up-form").addEventListener("submit", submitUserPointDialog);
    $("up-cancel").addEventListener("click", closeUserPointDialog);
    $("up-dialog-close").addEventListener("click", closeUserPointDialog);
    dialog.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); closeUserPointDialog(); }
    });
  }
  document.addEventListener("pointerdown", (ev) => {
    if (results.classList.contains("hidden")) return;
    if (input.contains(ev.target) || results.contains(ev.target)) return;
    const save = $("wp-search-save");
    const retryBtn = $("search-retry");
    if (save && save.contains(ev.target)) return;
    if (retryBtn && retryBtn.contains(ev.target)) return;
    results.classList.add("hidden");
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    globalSearchActive = -1;
  });
  window.addEventListener("storage", (ev) => {
    if (ev.key !== USER_POINTS_STORAGE_KEY) return;
    userPointsCache = null;
    renderUserPoints();
    updateSavePointButton();
  });
}

function initSearch() { bindGlobalSearch(); }

async function planRoute(pointsOverride = null, options = {}) {
  let points;
  if (Array.isArray(pointsOverride) && pointsOverride.length) {
    points = pointsOverride;
  } else {
    const raw = $("route-input").value;
    points = raw.split(/[\s,;]+/).map((s) => s.trim()).filter(Boolean);
  }
  if (!points.length) return;
  try {
    const perf = options.perf || await currentPerf();
    const result = await api("/api/route/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ points, perf }),
    });
    if (!options.silent) renderRoute(result);
    if (!options.noDraw) {
      try { if (typeof drawRouteOnRouteMap === "function") drawRouteOnRouteMap(); } catch (e) {}
    }
    return result;
  } catch (e) {
    $("route-summary").innerHTML = "<b>Erro ao calcular a rota.</b>";
  }
}

async function currentPerf() {
  const cfg = await api("/api/config");
  return {
    ...cfg.aircraft,
  };
}

function renderRoute(result) {
  const missing = result.missing || [];
  const summary = $("route-summary");
  summary.innerHTML =
    `Distância total: <b>${fmt(result.total_distance_nm, 1)} nm</b> &nbsp;|&nbsp; ` +
    `Tempo estimado: <b>${fmt(result.ete_hours, 2)} h</b> (${fmt(result.ete_min, 0)} min)`;
  if (missing.length) summary.innerHTML += `<br><span style="color:var(--warn)">Não encontrados: ${missing.join(", ")}</span>`;
  if ((result.airways || []).length) summary.innerHTML += `<br><span style="color:var(--muted)">${result.note || ""}</span>`;

  const table = $("legs");
  let html = "<tr><th>De</th><th>Para</th><th>Proa</th><th>Dist</th><th>ETE</th></tr>";
  result.legs.forEach((leg) => {
    html += `<tr><td>${leg.from}</td><td>${leg.to}</td>` +
      `<td class="num">${fmt(leg.bearing_deg, 0)}° (${leg.bearing_label})</td>` +
      `<td class="num">${fmt(leg.distance_nm, 1)} nm</td>` +
      `<td class="num">${fmt(leg.ete_min, 0)} min</td></tr>`;
  });
  table.innerHTML = html;

  // Airway summary line + note (below the table).
  const awSummary = $("route-airways");
  if (awSummary) {
    const runs = [];
    let cur = null, start = null;
    for (let i = 1; i < result.points.length; i++) {
      const aw = (result.points[i] && result.points[i].via) ? String(result.points[i].via).trim().toUpperCase() : "DCT";
      if (aw !== cur) {
        if (cur) runs.push({ aw: cur, from: result.points[start].ident, to: result.points[i - 1].ident });
        cur = aw; start = i;
      }
    }
    if (cur) runs.push({ aw: cur, from: result.points[start].ident, to: result.points[result.points.length - 1].ident });
    const parts = runs.map((r) => {
      const label = r.aw === "DCT" ? (r.from === result.points[0].ident ? "SID" : "STAR") : r.aw;
      return `<b>${label}</b> (${r.from}→${r.to})`;
    });
    awSummary.innerHTML = "Aerovias: " + parts.join(" · ") + "<br><span style=\"color:var(--muted);font-size:11px\">Tracks are magnetic, distances are in nautical miles.</span>";
  }

  setTab("map");
  if (!state.map) { try { initMap(); } catch (e) { console.error(e); } }
  drawRoute(result.points);
}


// ---------- Route drawing (Little Navmap style) ----------
function _fmtDist(n) {
  if (n == null || !isFinite(n)) return "";
  if (Math.abs(n - Math.round(n)) < 0.05) return Math.round(n) + "NM";
  return n.toFixed(1) + "NM";
}

function _makeDivIcon(html, className, size) {
  return L.divIcon({ className: className || "", html: html, iconSize: size || [0, 0], iconAnchor: [0, 0] });
}

const AIRWAY_COLORS = {
  "L980": "#c026d3",
  "L602": "#2563eb",
  "M40": "#ea580c",
  "DCT": "#6b7280",
};
function airwayColor(aw) {
  return AIRWAY_COLORS[aw] || "#6b7280";
}

function _haversineNm(lat1, lon1, lat2, lon2) {
  const r = Math.PI / 180;
  const dLat = (lat2 - lat1) * r;
  const dLon = (lon2 - lon1) * r;
  const a = Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
  return 3440.065 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function _bearingDeg(lat1, lon1, lat2, lon2) {
  const r = Math.PI / 180;
  const p1 = lat1 * r, p2 = lat2 * r;
  const dl = (lon2 - lon1) * r;
  const y = Math.sin(dl) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return (Math.atan2(y, x) / r + 360) % 360;
}

// Pontos intermediários de um arco de círculo máximo (DCT) para desenho.
// Não entram na lista editável: servem apenas para curvar a linha magenta.
function greatCircleIntermediate(a, b, stepNm = 60) {
  const la1 = Number(a && a.lat), lo1 = Number(a && a.lon);
  const la2 = Number(b && b.lat), lo2 = Number(b && b.lon);
  if (!isFiniteCoord(la1, lo1) || !isFiniteCoord(la2, lo2)) return [];
  const totalNm = _haversineNm(la1, lo1, la2, lo2);
  if (!(totalNm > 0)) return [];
  const count = Math.max(0, Math.ceil(totalNm / stepNm) - 1);
  if (count < 1) return [];
  const r = Math.PI / 180;
  const p1 = la1 * r, l1 = lo1 * r, p2 = la2 * r, l2 = lo2 * r;
  const d = totalNm / 3440.065;
  const sinD = Math.sin(d);
  const out = [];
  for (let i = 1; i <= count; i++) {
    const f = i / (count + 1);
    if (Math.abs(sinD) < 1e-9) {
      out.push([la1 + (la2 - la1) * f, lo1 + (lo2 - lo1) * f]);
      continue;
    }
    const A = Math.sin((1 - f) * d) / sinD;
    const B = Math.sin(f * d) / sinD;
    const x = A * Math.cos(p1) * Math.cos(l1) + B * Math.cos(p2) * Math.cos(l2);
    const y = A * Math.cos(p1) * Math.sin(l1) + B * Math.cos(p2) * Math.sin(l2);
    const z = A * Math.sin(p1) + B * Math.sin(p2);
    out.push([Math.atan2(z, Math.hypot(x, y)) / r, Math.atan2(y, x) / r]);
  }
  return out;
}

function planLabelOverlaps(a, b) {
  const r1 = a && a.rect ? a.rect : a, r2 = b && b.rect ? b.rect : b;
  if (!r1 || !r2) return false;
  return !(r1.right < r2.left || r2.right < r1.left || r1.bottom < r2.top || r2.bottom < r1.top);
}

// Usado pelo rótulo do procedimento desenhado na camada de overlays. A lista
// de retângulos é preenchida por drawRoute() para a mesma anti-colisão.
function placeOverlayLabel(marker, html, candidates, className, priority) {
  if (!marker || !html || !candidates || !candidates.length) return;
  const placed = (flightCharts.mapPlacedRects || []).slice();
  let chosen = candidates[0], rect = null;
  for (const cand of candidates) {
    try {
      marker.bindTooltip(html, {
        permanent: true, direction: cand.dir, offset: cand.offset,
        className: className, opacity: 1,
      });
      marker.openTooltip();
      const el = marker.getTooltip()._container;
      const r = el ? el.getBoundingClientRect() : null;
      marker.closeTooltip();
      if (!r) { chosen = cand; break; }
      if (!placed.some((p) => planLabelOverlaps(p, r))) { chosen = cand; rect = r; break; }
    } catch (e) { /* tenta o próximo candidato */ }
  }
  marker.unbindTooltip();
  marker.bindTooltip(html, {
    permanent: true, direction: chosen.dir, offset: chosen.offset,
    className: className, opacity: 1,
  });
  if (rect) {
    placed.push({ rect, priority });
    flightCharts.mapPlacedRects = placed;
  }
}

function drawRoute(points, options) {
  const ctxMap = (options && options.map) || state.map;
  const ctxLayer = (options && options.layer) || state.routeLayer;
  const ctxPlan = options && Object.prototype.hasOwnProperty.call(options, "plan")
    ? options.plan : state.currentPlan;
  const fitOpts = options && options.fit;
  const ctxFitted = options && Object.prototype.hasOwnProperty.call(options, "fit")
    ? true : state.mapFitted;
  if (!ctxMap || !ctxLayer) return;
  ctxMap.invalidateSize();
  ctxLayer.clearLayers();

  // Um único módulo define o visual em todas as telas (plano, SimBrief,
  // Monitor e espelho). planStyle mantém os recursos refinados do mapa do
  // plano; o Monitor agora usa exatamente o mesmo algoritmo e a mesma paleta.
  const planStyle = !!(options && (options.planStyle || options.variant === "plan"));
  // DCT no mapa do plano é arco de círculo máximo. Os pontos derivados não
  // viram marcadores nem rótulos: apenas curvam casing/linha magenta.
  const latlngs = [];
  for (let i = 0; i < points.length; i++) {
    const p = points[i];
    if (!isFiniteCoord(p.lat, p.lon)) continue;
    if (!latlngs.length || !latlngs[latlngs.length - 1] ||
        latlngs[latlngs.length - 1][0] !== Number(p.lat) ||
        latlngs[latlngs.length - 1][1] !== Number(p.lon)) {
      latlngs.push([Number(p.lat), Number(p.lon)]);
    }
    const next = points[i + 1];
    if (planStyle && next && isFiniteCoord(next.lat, next.lon) &&
        String(next.via || "DCT").trim().toUpperCase() === "DCT") {
      greatCircleIntermediate(p, next).forEach((ll) => latlngs.push(ll));
    }
  }
  if (latlngs.length < 2) return;
  const style = RouteStyle.palette;
  const casingColor = style.casing.color;
  const casingWeight = style.casing.weight;
  const casingOpacity = style.casing.opacity;
  const lineColor = style.line.color;
  const lineWeight = style.line.weight;
  const lineOpacity = style.line.opacity;
  const fixMarkerColor = style.fix.color;
  const fixLabelClass = style.fix.tipClass;
  const airportLabelClass = style.labels.airport;
  const routePane = RouteStyle.ensurePane(ctxMap);
  // Os rótulos do plano usam a mesma fonte da tabela inferior (ofp.navlog),
  // sem reimplementar o cálculo de rumo/distância/aerovia.
  const rowByPoint = {};
  if (planStyle) {
    (routeTableRows(ctxPlan || {}) || []).forEach((r) => {
      const key = normIdent(r && r.ident);
      if (key && !r.alternate && !r.special && !rowByPoint[key]) rowByPoint[key] = r;
    });
  }

  // 1) Casing atrás da linha.
  L.polyline(latlngs, { pane: routePane, color: casingColor, weight: casingWeight, opacity: casingOpacity, lineCap: "round", lineJoin: "round" })
    .addTo(ctxLayer);

  // 2) Linha magenta sólida.
  L.polyline(latlngs, { pane: routePane, color: lineColor, weight: lineWeight, opacity: lineOpacity, lineCap: "round", lineJoin: "round" })
    .addTo(ctxLayer);

  // 2b) Perna direta de um procedimento que não liga: tracejado magenta por cima.
  for (let i = 0; i < points.length - 1; i++) {
    if (!points[i + 1] || !points[i + 1].procDashed) continue;
    const seg = [[Number(points[i].lat), Number(points[i].lon)], [Number(points[i + 1].lat), Number(points[i + 1].lon)]];
    L.polyline(seg, { pane: routePane, color: "#ffffff", weight: 7, opacity: 0.85, dashArray: "5 6", lineCap: "round" }).addTo(ctxLayer);
    L.polyline(seg, { pane: routePane, color: "#d100b8", weight: 3, dashArray: "5 6", opacity: 0.95, lineCap: "round" }).addTo(ctxLayer);
  }

  // 3) Distance + bearing labels at segment midpoints.
  const airwayRuns = [];
  let runStart = 0;
  const segAw = [];
  for (let i = 0; i < points.length - 1; i++) {
    const aw = (points[i + 1] && points[i + 1].via) ? String(points[i + 1].via).trim().toUpperCase() : "DCT";
    segAw.push(aw || "DCT");
  }
  for (let i = 1; i <= segAw.length; i++) {
    if (i === segAw.length || segAw[i] !== segAw[runStart]) {
      airwayRuns.push({ start: runStart, end: i, airway: segAw[runStart] });
      runStart = i;
    }
  }

  // Per-segment labels (distance + bearing), rotated box, with collision avoidance.
  const segLabels = [];
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i], b = points[i + 1];
    const la = Number(a.lat), lo = Number(a.lon), lb = Number(b.lat), lob = Number(b.lon);
    if (!isFinite(la) || !isFinite(lo) || !isFinite(lb) || !isFinite(lob)) continue;
    const midLat = (la + lb) / 2;
    const midLon = (lo + lob) / 2;
    const row = rowByPoint[normIdent(b.ident)] || null;
    const rowDist = row && row.distance ? String(row.distance) : "";
    const rowBrg = row && row.track_mag ? String(row.track_mag) : "";
    const bearing = (b.track_mag != null) ? Number(b.track_mag) : ((a.track_mag != null) ? Number(a.track_mag) : null);
    // Pernas inseridas usam sempre a geometria (com ≈); as demais mantêm o OFP.
    const isProcLeg = !!b.procApprox;
    const tbl = isProcLeg ? null : (SB_TABLE[b.ident] || null);
    let dist = rowDist ? parseApprox(rowDist)
      : ((tbl && tbl.dist != null) ? tbl.dist : ((b.distance != null) ? Number(b.distance) : null));
    if (dist == null || !isFinite(dist)) dist = _haversineNm(la, lo, lb, lob);
    const numericRowBrg = Number(rowBrg.replace(/[^\d.]/g, ""));
    let brg = isFinite(numericRowBrg) ? numericRowBrg : ((tbl && tbl.trk != null) ? tbl.trk : bearing);
    if (isProcLeg && b.track_mag != null) brg = Number(b.track_mag);
    if (brg == null || !isFinite(brg)) brg = _bearingDeg(la, lo, lb, lob);
    const aw = (row && row.airway ? String(row.airway) : (segAw[i] || "DCT")).trim().toUpperCase() || "DCT";
    let distText = (dist != null && isFinite(dist))
      ? (rowDist ? rowDist + "NM" : (isProcLeg ? "≈" : "") + _fmtDist(dist)) : "";
    const bearingText = rowBrg || ((brg != null && isFinite(brg)) ? String(Math.round(brg)).padStart(3, "0") + "\u00b0M" : "");
    // Pernas de procedimento usam o formato do OFP: "≈17NM / 251°M".
    const shownBearing = isProcLeg ? "" : bearingText;
    if (isProcLeg && distText && bearingText) distText += " / " + bearingText;
    if (!distText && !shownBearing && !(planStyle && aw)) continue;

    // Só o mapa do plano mostra a aerovia no rótulo; o Monitor mantém o
    // formato original de duas linhas (distância + proa).
    const html = '<div class="seg-label-inner">' +
      (planStyle ? '<div class="seg-aw"></div>' : '') +
      '<div class="seg-dist"></div><div class="seg-brg">' + shownBearing + '</div></div>';
    const icon = L.divIcon({
      className: "seg-label-wrap",
      html: html,
      iconSize: [0, 0],
      iconAnchor: [0, 0],
    });
    const marker = L.marker([midLat, midLon], { icon, interactive: false, zIndexOffset: 620 }).addTo(ctxLayer);
    const distEl = marker._icon ? marker._icon.querySelector(".seg-dist") : null;
    if (distEl) distEl.textContent = distText;
    const awEl = marker._icon ? marker._icon.querySelector(".seg-aw") : null;
    if (awEl) awEl.textContent = aw;
    segLabels.push({ marker, la, lo, lb, lob, midLat, midLon, dist, bearing, distText, bearingText, aw });
  }

  function refreshSegLabels() {
    if (!ctxMap) return;
    const placed = [];
    function overlaps(r1, r2) {
      return !(r1.right < r2.left || r2.right < r1.left || r1.bottom < r2.top || r2.bottom < r1.top);
    }
    const zoom = ctxMap.getZoom();
    // Declutter por zoom é exclusivo do mapa do plano; o Monitor continua
    // sempre com distância/proa e o limite original de 70 px.
    const detailed = !planStyle || zoom >= 8;
    const minLen = planStyle ? (detailed ? 70 : 45) : 70;
    const fixRects = [];
    ctxLayer.eachLayer((layer) => {
      if (layer.getTooltip && layer.getTooltip()) {
        const tip = layer.getTooltip();
        if (tip && tip._container) {
          try { fixRects.push(tip._container.getBoundingClientRect()); } catch (e) {}
        }
      }
    });
    // Aerovias do fundo e rótulos de run: nunca desenhar um rótulo de trecho
    // em cima deles.
    const mapEl = ctxMap.getContainer();
    if (planStyle && mapEl) {
      mapEl.querySelectorAll(".plan-aw-rot span, .plan-aw-label span").forEach((el) => {
        try { fixRects.push(el.getBoundingClientRect()); } catch (e) {}
      });
    }

    segLabels.forEach((sl) => {
      const container = sl.marker._icon;
      if (!container) return;
      const inner = container.querySelector(".seg-label-inner");
      if (!inner) return;
      const pA = ctxMap.latLngToContainerPoint([sl.la, sl.lo]);
      const pB = ctxMap.latLngToContainerPoint([sl.lb, sl.lob]);
      const dx = pB.x - pA.x;
      const dy = pB.y - pA.y;
      const segLen = Math.hypot(dx, dy);
      if (segLen < minLen) {
        container.style.display = "none";
        return;
      }
      container.style.display = "";
      let ang = Math.atan2(dy, dx) * 180 / Math.PI;
      let flipped = false;
      if (ang > 90 || ang < -90) { ang += 180; flipped = true; }
      if (ang > 180) ang -= 360;
      const arrow = flipped ? PLAN_ICON_ARROW_LEFT : PLAN_ICON_ARROW_RIGHT;
      const distEl = inner.querySelector(".seg-dist");
      if (distEl) {
        distEl.style.display = detailed ? "" : "none";
        if (detailed) distEl.innerHTML = arrow + " " + escHtml(sl.distText);
      }
      const brgEl = inner.querySelector(".seg-brg");
      if (brgEl) brgEl.style.display = detailed ? "" : "none";
      const awEl = inner.querySelector(".seg-aw");
      if (awEl) awEl.textContent = sl.aw;
      inner.style.transform = "rotate(" + ang + "deg) translateY(-14px)";
      const rect = container.getBoundingClientRect();
      const collides = fixRects.some((r) => overlaps(r, rect)) || placed.some((r) => overlaps(r, rect));
      if (collides) {
        container.style.display = "none";
      } else {
        placed.push(rect);
      }
    });
  }

  refreshSegLabels();
  // Um mapa pode ser redesenhado várias vezes (principal, plano, 4 widgets do
  // Monitor). Remove o handler anterior antes de registrar o novo.
  if (ctxMap._simnavSegLabelHandler) {
    ctxMap.off("zoomend", ctxMap._simnavSegLabelHandler);
    ctxMap.off("moveend", ctxMap._simnavSegLabelHandler);
  }
  ctxMap._simnavSegLabelHandler = refreshSegLabels;
  ctxMap.on("zoomend", refreshSegLabels);
  ctxMap.on("moveend", refreshSegLabels);

  // Airway labels at run midpoints. No plano cada trecho já mostra a aerovia
  // no próprio rótulo; o Monitor mantém o rótulo por sequência contínua.
  if (!planStyle) airwayRuns.forEach((run) => {
    const aw = run.airway;
    if (!aw || aw === "DCT") return;
    const a = latlngs[run.start];
    const b = latlngs[run.end];
    const midLat = (a[0] + b[0]) / 2;
    const midLon = (a[1] + b[1]) / 2;
    const icon = L.divIcon({
      className: planStyle ? "plan-aw-label" : "aw-label",
      html: `<span>${aw}</span>`,
      iconSize: [0, 0],
      iconAnchor: [0, 0],
    });
    L.marker([midLat, midLon], { icon, interactive: false, zIndexOffset: 580 }).addTo(ctxLayer);
  });

  // Fix markers + permanent labels with alternating positions + collision avoidance.
  const placed = [];
  function overlaps(a, b) {
    const r1 = a && a.rect ? a.rect : a, r2 = b && b.rect ? b.rect : b;
    return !(r1.right < r2.left || r2.right < r1.left || r1.bottom < r2.top || r2.bottom < r1.top);
  }
  // Prioridade: 0 aeroportos > 1 fixos da rota > 2 TOC/TOD > 3 fixos de procedimento.
  const labelTasks = [];
  function addLabelTask(marker, html, candidates, className, priority, extraOpts) {
    if (!marker || !html) return;
    labelTasks.push({ marker, html, candidates, className, priority, extraOpts: extraOpts || {} });
  }
  function placeLabelTasks() {
    labelTasks.sort((a, b) => a.priority - b.priority);
    labelTasks.forEach((task) => {
      let chosen = task.candidates[0], rect = null;
      for (const cand of task.candidates) {
        try {
          task.marker.bindTooltip(task.html, Object.assign({
            permanent: true, direction: cand.dir, offset: cand.offset,
            className: task.className, opacity: 1,
          }, task.extraOpts));
          task.marker.openTooltip();
          const el = task.marker.getTooltip()._container;
          const r = el ? el.getBoundingClientRect() : null;
          task.marker.closeTooltip();
          if (!r) { chosen = cand; break; }
          if (!placed.some((p) => overlaps(p, r))) { chosen = cand; rect = r; break; }
        } catch (e) { /* segue para o próximo candidato */ }
      }
      if (!chosen) chosen = task.candidates[0];
      task.marker.unbindTooltip();
      task.marker.bindTooltip(task.html, Object.assign({
        permanent: true, direction: chosen.dir, offset: chosen.offset,
        className: task.className, opacity: 1,
      }, task.extraOpts));
      if (rect) placed.push({ rect, priority: task.priority });
    });
  }
  points.forEach((p, idx) => {
    if (!isFinite(p.lat) || !isFinite(p.lon)) return;
    const isProcFixPoint = !!p.procApprox;
    const nextPoint = points[idx + 1];
    // Quando o último fixo do procedimento é o primeiro fixo da rota, um só
    // marcador/rótulo deve existir (o do fixo da rota, com distância/airway).
    if (isProcFixPoint && nextPoint && normIdent(nextPoint.ident) === normIdent(p.ident)) return;
    const isEnd = (idx === 0 || idx === points.length - 1);
    // Marcador: triângulo magenta, como antes da melhoria das aerovias.
    const size = isEnd ? 14 : 10;
    const triHtml = `<svg width="${size}" height="${size}" viewBox="0 0 10 10" style="overflow:visible"><polygon points="5,1 9,9 1,9" fill="none" stroke="${fixMarkerColor}" stroke-width="2" /></svg>`;
    const icon = L.divIcon({
      className: "fix-tri",
      html: triHtml,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
    });
    const marker = L.marker([p.lat, p.lon], { icon, zIndexOffset: 700 }).addTo(ctxLayer);

    // frequency for radio nav fixes
    const freq = p.freq || p.frequency || null;
    const nameLine = p.ident;
    const freqLine = freq ? `<div class="fix-freq">${freq}</div>` : "";
    const labelHtml = `<div class="fix-label-box"><div class="fix-name">${nameLine}</div>${freqLine}</div>`;
    // Origin/destination already have the yellow airport label below. Avoid a
    // second permanent label for the same ICAO coming from the navlog fix.
    const planForFix = ctxPlan || {};
    const airportIds = [planForFix.dep, planForFix.arr]
      .filter(Boolean).map((x) => String(x).toUpperCase());
    const skipFixLabel = isEnd && airportIds.indexOf(String(p.ident || "").toUpperCase()) >= 0;

    // Fixos de procedimento: só o primeiro/último aparecem em zoom baixo;
    // os intermediários entram com zoom >= 9 e respeitam a mesma anti-colisão.
    const isProcFix = !!p.procApprox;
    const prevProc = idx > 0 && !!points[idx - 1].procApprox;
    const nextProc = idx < points.length - 1 && !!points[idx + 1].procApprox;
    const procBoundary = isProcFix && (!prevProc || !nextProc);
    const showLabel = !skipFixLabel && (!isProcFix || procBoundary || ctxMap.getZoom() >= 9);
    if (showLabel) {
      const candidates = [
        { dir: "top", offset: [0, -10] },
        { dir: "bottom", offset: [0, 10] },
        { dir: "left", offset: [-12, 0] },
        { dir: "right", offset: [12, 0] },
        { dir: "top", offset: [-8, -10] },
        { dir: "bottom", offset: [8, 10] },
      ];
      const defaultDir = (idx % 2 === 0) ? "top" : "bottom";
      const defCandidate = candidates.find((c) => c.dir === defaultDir);
      if (defCandidate) {
        candidates.splice(candidates.indexOf(defCandidate), 1);
        candidates.unshift(defCandidate);
      }
      addLabelTask(marker, labelHtml, candidates, fixLabelClass, isProcFix ? 3 : 1);
    }

    // Hover extra details.
    const detail = [p.ident, p.lat != null ? `lat ${Number(p.lat).toFixed(4)}` : "", p.lon != null ? `lon ${Number(p.lon).toFixed(4)}` : "", p.via ? `via ${p.via}` : "", p.freq ? p.freq : ""].filter(Boolean).join(" · ");
    marker.on("mouseover", () => { try { marker.getTooltip().setContent(detail); } catch (e) {} });
    marker.on("mouseout", () => { try { marker.getTooltip().setContent(labelHtml); } catch (e) {} });
  });

  // TOC / TOD markers use coordinates supplied by the OFP (or by a future
  // performance calculation). No position is interpolated here.
  const tocTod = (options && Array.isArray(options.tocTod)) ? options.tocTod : [];
  safeFeature("tocTodMarkers", undefined, () => {
    tocTod.forEach((t) => {
      const lat = Number(t && t.lat), lon = Number(t && t.lon);
      if (!isFinite(lat) || !isFinite(lon)) return;
      const m = L.circleMarker([lat, lon], {
        pane: routePane, radius: 6, color: "#facc15", weight: 2, fillColor: "#facc15", fillOpacity: 0.28,
      }).addTo(ctxLayer);
      addLabelTask(m, String((t && t.ident) || "TOC/TOD"), [
        { dir: "top", offset: [0, -6] }, { dir: "bottom", offset: [0, 6] },
      ], fixLabelClass, 2);
    });
  }, "Marcadores TOC/TOD indisponíveis");

  // Origin/destination larger markers + multi-line yellow box labels.
  const origin = points[0];
  const dest = points[points.length - 1];
  function airportLabel(p, name, role) {
    const plan = ctxPlan || {};
    const isOrigin = role === "saida";
    const chosen = isOrigin
      ? (plan.saida && plan.saida.pista)
      : (plan.chegada && plan.chegada.pista);
    const rwy = chosen || (isOrigin ? plan.origin_rwy : plan.destination_rwy);
    const elev = isOrigin ? plan.origin_elev : plan.destination_elev;
    const icao = isOrigin ? normIcao(plan.dep) : normIcao(plan.arr);
    const chip = rwy ? runwayChip(icao, rwy) : null;
    const aliases = chip ? chip.aliases.join(",") : rwy;
    const lines = [];
    if (name) lines.push(name);
    lines.push(p.ident);
    if (rwy) lines.push(`<button class="airport-label__rwy" type="button" data-fc-action="runway-label" data-role="${role}" data-rw="${escHtml(chip ? chip.ident : rwy)}" data-aliases="${escHtml(aliases || "")}">rwy ${escHtml(rwy)}</button>`);
    if (elev) lines.push("elev " + elev + "ft");
    lines.push(`<button class="airport-label__charts" type="button" data-fc-action="focus-airport" data-role="${role}" data-cat="${escHtml(defaultPlanCategory(role, icao))}">Cartas</button>`);
    return lines.join("<br>");
  }
  // O nome exibido deve seguir o ICAO do plano atual. Os antigos fallbacks
  // europeus (EGLL/EDDG) vazavam em rotas manuais brasileiras porque
  // `currentPlan.origin/destination` não é preenchido nesse fluxo.
  function plannedAirportName(icao, fallbackName) {
    const key = normIcao(icao);
    const api = (typeof flightCharts !== "undefined" && flightCharts.airports &&
      flightCharts.airports[key]) || {};
    return api.name || (api.local && api.local.name) || fallbackName || "";
  }
  const tooltipOpts = { className: airportLabelClass, interactive: true };
  const endpointColor = "#22c55e";
  const destColor = "#ef4444";
  const originMarker = L.circleMarker([origin.lat, origin.lon], { pane: routePane, radius: 9, color: "#ffffff", weight: 2, fillColor: endpointColor, fillOpacity: 1 }).addTo(ctxLayer);
  addLabelTask(originMarker,
    airportLabel(origin, plannedAirportName(
      (ctxPlan && ctxPlan.dep) || origin.ident,
      (ctxPlan && ctxPlan.origin) || ""), "saida"),
    [{ dir: "right", offset: [8, 0] }, { dir: "top", offset: [0, -8] }, { dir: "bottom", offset: [0, 8] }],
    tooltipOpts.className, 0, tooltipOpts);
  const destMarker = L.circleMarker([dest.lat, dest.lon], { pane: routePane, radius: 9, color: "#ffffff", weight: 2, fillColor: destColor, fillOpacity: 1 }).addTo(ctxLayer);
  addLabelTask(destMarker,
    airportLabel(dest, plannedAirportName(
      (ctxPlan && ctxPlan.arr) || dest.ident,
      (ctxPlan && ctxPlan.destination) || ""), "chegada"),
    [{ dir: "left", offset: [-8, 0] }, { dir: "top", offset: [0, -8] }, { dir: "bottom", offset: [0, 8] }],
    tooltipOpts.className, 0, tooltipOpts);
  const planAlt = ctxPlan && normIcao(ctxPlan.alt);
  const altCoords = planAlt ? airportCoords(planAlt) : null;
  if (planAlt && altCoords) {
    // Rota alternativa permanece cinza pontilhada, acima das aerovias.
    L.polyline([[dest.lat, dest.lon], [altCoords.lat, altCoords.lon]], {
      pane: routePane, color: "#7b8794", weight: 2, opacity: 0.85, dashArray: "4 5",
    }).addTo(ctxLayer);
    const altMarker = L.circleMarker([altCoords.lat, altCoords.lon], {
      pane: routePane, radius: 7, color: "#ffffff", weight: 2,
      fillColor: "#f59e0b", fillOpacity: 1,
    }).addTo(ctxLayer);
    addLabelTask(altMarker,
      airportLabel({ ident: planAlt }, (ctxPlan && (ctxPlan.alternate || (ctxPlan.alternates || [])[0] && (ctxPlan.alternates[0].name))) || "Alternativa", "alternativa"),
      [{ dir: "right", offset: [8, 0] }, { dir: "bottom", offset: [0, 8] }, { dir: "top", offset: [0, -8] }],
      tooltipOpts.className, 0, tooltipOpts);
  }

  placeLabelTasks();
  // Cada widget do Monitor calcula suas próprias colisões; apenas o mapa do
  // plano atualiza o retângulo global usado pela camada de aviação/tempo.
  if (!options || options.variant !== "monitor") {
    flightCharts.mapPlacedRects = placed.map((e) => (e && e.rect ? e.rect : e));
  }

  if (latlngs.length && fitOpts) {
    try { ctxMap.invalidateSize(); ctxMap.fitBounds(latlngs, fitOpts); } catch (e) {}
  } else if (latlngs.length && !ctxFitted) {
    const doFit = () => { try { ctxMap.invalidateSize(); ctxMap.fitBounds(latlngs, { paddingTopLeft: [90, 60], paddingBottomRight: [90, 60] }); } catch (e) {} };
    doFit();
    setTimeout(doFit, 100);
    setTimeout(doFit, 400);
  } else if (latlngs.length) {
    try { ctxMap.invalidateSize(); } catch (e) {}
  }
}

const TYPE_LABELS = {
  ADC: "ADC", VAC: "VAC", SID: "SID", STAR: "STAR", IAC: "APPROACH",
  AOC: "AOC", AGMC: "AGMC", PDC: "PDC", APDC: "APDC", MIN: "MIN", OTHER: "OUTRAS",
};
const TYPE_ORDER = ["ADC", "VAC", "SID", "STAR", "IAC", "AOC", "AGMC", "PDC", "APDC", "MIN", "OTHER"];

async function loadCharts() {
  const icao = $("chart-icao").value.trim().toUpperCase();
  if (!icao) return;
  $("chart-results").innerHTML = "";
  state.chartType = null;
  state.chartRunway = null;
  state.charts = [];
  $("airport-card").classList.add("hidden");
  $("chart-info").innerHTML = "Carregando...";
  $("chart-cats").innerHTML = "";
  $("chart-list").innerHTML = "";
  try {
    const [info, data] = await Promise.all([
      api(`/api/airports/${encodeURIComponent(icao)}`).catch(() => ({ found: false, ident: icao })),
      api(`/api/charts?icao=${encodeURIComponent(icao)}`),
    ]);
    renderAirportCard(icao, info);
    state.charts = (data && data.charts) || [];
    renderChartHeader(icao, data);
    renderChartCats();
    renderChartList();
    $("chart-links").innerHTML = ((data && data.links) || [])
      .map((l) => `<a href="${l.url}" target="_blank" rel="noopener">${l.label} ${uiIcon("external")}</a>`)
      .join("");
  } catch (e) {
    $("chart-info").innerHTML = "<b>Erro ao consultar as cartas.</b>";
  }
}

function renderAirportCard(icao, info) {
  const card = $("airport-card");
  info = info || {};
  const name = info.name || (info.local || {}).name || "";
  if (!info.found && !name) {
    card.classList.add("hidden");
    $("chart-info").innerHTML = `Aeroporto <b>${icao}</b> não encontrado no índice mundial.`;
    return;
  }
  card.classList.remove("hidden");
  card.innerHTML = AirportInfoCard(info, { ids: true, icao: icao });
}

const CHART_STATUS_LABELS = {
  available: "conector ativo",
  partial: "integracao parcial",
  cataloged: "portal catalogado",
  unavailable: "sem acesso gratuito",
  not_verified: "nao verificado",
};

function renderChartHeader(icao, data) {
  const charts = state.charts;
  const active = ((data && data.providers) || []).filter((p) => p.available);
  if (!charts.length) {
    let msg = `Nenhuma carta encontrada para <b>${icao}</b>.` +
      (active.length
        ? ` Fontes ativas: ${active.map((p) => p.label).join(", ")}.`
        : ` Nenhuma fonte de cartas ativa${data && data.links && data.links.length ? " - use os links ao final" : ""}.`);
    const c = data && data.country;
    if (c && c.portal) {
      msg += `<div class="country-src">` +
        `Fonte oficial: <b>${c.name}</b> — ${c.authority} · ` +
        `<a href="${c.portal}" target="_blank" rel="noopener">portal ${c.code} &#8599;</a>` +
        ` · <span>${CHART_STATUS_LABELS[c.status] || c.status}</span>` +
        (c.notes ? `<div class="cs-notes">${c.notes}</div>` : "") +
        `</div>`;
    }
    $("chart-info").innerHTML = msg;
  } else {
    const types = new Set(charts.map((c) => c.type));
    $("chart-info").innerHTML =
      `<b>${icao}</b> - ${charts.length} cartas em ${types.size} categorias. ` +
      `Escolha a categoria e depois a pista.`;
  }
}

function renderChartCats() {
  const cats = $("chart-cats");
  const groups = chartGroups(state.charts);
  const types = chartTypesOrdered(groups);
  cats.innerHTML = "";
  if (!types.length) return;
  if (!state.chartType || !groups[state.chartType]) state.chartType = types[0];
  cats.innerHTML = CategoryPills(groups, { types: types, active: state.chartType });
  cats.querySelectorAll("[data-cat]").forEach((btn) => {
    btn.onclick = () => { state.chartType = btn.dataset.cat; state.chartRunway = null; renderChartCats(); renderChartList(); };
  });
}

function renderChartList() {
  const list = $("chart-list");
  const charts = state.charts.filter((c) => c.type === state.chartType);
  list.innerHTML = ChartList(charts, { runway: state.chartRunway });
  const keys = chartRunwayKeys(charts);
  list.querySelectorAll("[data-rwkey]").forEach((btn) => {
    btn.onclick = () => { state.chartRunway = btn.dataset.rwkey; renderChartList(); };
  });
  const back = list.querySelector(".chart-back");
  if (back) back.onclick = () => { state.chartRunway = null; renderChartList(); };
  const visible = (keys.length === 1 || !keys.length) ? charts
    : (charts.filter((c) => (c.runway || "") === state.chartRunway));
  list.querySelectorAll(".chart-card").forEach((card, i) => {
    card.onclick = () => { if (visible[i]) openChart(visible[i]); };
  });
}

// -------------------------------------------------------------------------------------
// Componentes compartilhados entre "Pesquisar (ICAO)" e o painel do Plano de Voo.
// A variante compacta (compact: true) reusa as mesmas classes e estrutura da Pesquisar;
// apenas acomoda a largura de 380 a 460 px do painel. Nenhum estilo é duplicado.
// -------------------------------------------------------------------------------------
function chartGroups(charts) {
  const groups = {};
  (Array.isArray(charts) ? charts : []).forEach((c) => { (groups[c.type] = groups[c.type] || []).push(c); });
  return groups;
}

function chartTypesOrdered(groups) {
  return Object.keys(groups).sort((a, b) => {
    const ia = TYPE_ORDER.indexOf(a), ib = TYPE_ORDER.indexOf(b);
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
  });
}

function chartRunwayKeys(charts) {
  const groups = {};
  (Array.isArray(charts) ? charts : []).forEach((c) => { const k = c.runway || ""; (groups[k] = groups[k] || []).push(c); });
  return Object.keys(groups).sort((a, b) => (a === "" ? 1 : b === "" ? -1 : a.localeCompare(b, "pt")));
}

function AirportInfoCard(info, opts) {
  const o = opts || {};
  const ids = !!o.ids;
  const compact = !!o.compact;
  const attr = (n) => ids ? ` id="${n}"` : "";
  const data = info || {};
  const local = data.local || {};
  const name = data.name || local.name || "";
  const elev = data.elevation_ft != null ? data.elevation_ft : local.elevation_ft;
  const lat = data.lat != null ? data.lat : local.lat;
  const lon = data.lon != null ? data.lon : local.lon;
  const weather = data.weather || {};
  const metar = weather.metar || {};
  const taf = weather.taf || {};
  const dir = metar.wind_dir, kt = metar.wind_kt;
  const calm = kt !== null && kt !== undefined && Number(kt) === 0;
  let wind = "--";
  if (dir !== null && dir !== undefined && kt !== null && kt !== undefined) {
    wind = calm ? "Calmo" : `${String(dir).padStart(3, "0")} deg / ${kt} kt` +
      (metar.gust_kt ? ` (rajada ${metar.gust_kt})` : "");
  }
  const suggested = data.suggested_runway || [];
  const roleTag = (role) => compact ? "" : (role === "departure" ? " \u2191 dep" : role === "arrival" ? " \u2193 arr" : "");
  const rwyVal = suggested.length
    ? suggested.map((r) => `${r.runway}${roleTag(r.role)}`).join("  /  ") + (calm ? "  (vento calmo)" : "")
    : "--";
  const activeSet = new Set(suggested.map((r) => r.runway));
  const freqHtml = (data.frequencies || [])
    .map((f) => `<span class="chip"><b>${escHtml(f.type)}</b> ${escHtml(String(f.mhz))}${f.description ? " - " + escHtml(f.description) : ""}</span>`)
    .join("") || `<span class="chip muted">sem dados de frequencia</span>`;
  const rwyHtml = o.runwaysHtml || (data.runways || [])
    .map((r) => {
      const dims = r.length_ft ? `${Math.round(r.length_ft)}x${r.width_ft ? Math.round(r.width_ft) : "?"} ft` : "";
      const active = activeSet.has(r.le_ident) || activeSet.has(r.he_ident);
      const closed = r.closed ? " muted" : "";
      return `<span class="chip${active ? " best" : closed}">${escHtml(r.le_ident)}/${escHtml(r.he_ident)} - ${escHtml(dims)} - ${escHtml(r.surface || "")}</span>`;
    }).join("") || `<span class="chip muted">sem dados de pistas</span>`;
  const metarRaw = metar.raw || (weather.error ? `sem observacao (${weather.error})` : "--");
  const tafRaw = taf.raw || "--";
  const tools = (which) => {
    if (!compact) return "";
    return `<div class="ap-section__tools"><span class="ap-section__source">${escHtml(o.sourceLabel || "OFP")}</span>` +
      `<button class="ap-section__more" type="button" data-fc-action="metar-all" data-which="${which}">Ver tudo</button>` +
      `<button class="ap-section__refresh" type="button" data-fc-action="metar-refresh" data-role="${escHtml(o.role || "")}" title="Atualizar clima" aria-label="Atualizar clima">${PLAN_ICON_REFRESH}</button></div>`;
  };
  // No acordeão do Plano de Voo o ICAO/nome já estão no cabeçalho; aqui fica
  // apenas a linha cidade · país · tipo.
  const titleHtml = o.hideTitle ? "" :
    `<div class="ap-title"><b${attr("ap-ident")}>${escHtml(data.ident || data.icao || local.icao || o.icao || "")}</b> <span${attr("ap-name")}>${escHtml(name)}</span></div>`;
  return `<div class="ap-head">` +
      `<div>${titleHtml}` +
      `<div class="ap-meta"${attr("ap-meta")}>${escHtml([data.city, data.iso_country, (data.type || "").replace(/_/g, " ")].filter(Boolean).join(" \u00b7 "))}</div></div>` +
      `<div class="ap-wind"><label>Vento</label><span${attr("ap-wind-val")}>${escHtml(wind)}</span>` +
      `<label>Pista sugerida</label><span${attr("ap-rwy-val")}>${escHtml(rwyVal)}</span></div></div>` +
    `<div class="ap-grid">` +
      `<div class="ap-box"><label>Elevação</label><span${attr("ap-elev")}>${escHtml(elev != null ? fmt(elev, 0) + " ft" : "--")}</span></div>` +
      `<div class="ap-box"><label>Coordenadas</label><span${attr("ap-coord")}>${escHtml((lat != null && lon != null) ? fmt(lat, 4) + ", " + fmt(lon, 4) : "--")}</span></div>` +
      `<div class="ap-box"><label>Categoria VMC</label><span${attr("ap-cat")}>${escHtml(metar.flight_category || "--")}</span></div>` +
      `<div class="ap-box"><label>QNH</label><span${attr("ap-qnh")}>${escHtml(metar.qnh_hpa != null ? fmt(metar.qnh_hpa, 0) + " hPa" : "--")}</span></div>` +
    `</div>` +
    `<div class="ap-section${compact ? " ap-section--weather" : ""}"><label>METAR</label><pre${attr("ap-metar")} class="metar${compact ? " metar--clamp" : ""}">${escHtml(metarRaw)}</pre>${tools("metar")}</div>` +
    `<div class="ap-section${compact ? " ap-section--weather" : ""}"><label>TAF</label><pre${attr("ap-taf")} class="metar${compact ? " metar--clamp" : ""}">${escHtml(tafRaw)}</pre>${tools("taf")}</div>` +
    (compact
      ? `<button class="ap-freq-link" type="button" data-fc-action="frequencies" data-role="${escHtml(o.role || "")}" data-icao="${escHtml(o.icao || data.icao || "")}" aria-label="Frequências">` +
        `${PLAN_ICON_RADIO}<span>Frequências</span><span class="ap-freq-link__count">${(data.frequencies || []).length}</span>${PLAN_ICON_CHEVRON}</button>`
      : `<div class="ap-section"><label>Frequências</label><div${attr("ap-freqs")} class="chip-list">${freqHtml}</div></div>`) +
    `<div class="ap-section"><label>Pistas</label><div${attr("ap-runways")} class="chip-list">${rwyHtml}</div></div>`;
}

function CategoryPills(groups, opts) {
  const o = opts || {};
  const types = o.types || chartTypesOrdered(groups || {});
  const actionAttrs = o.compact
    ? ` data-fc-action="category" data-role="${escHtml(o.role || "")}" data-icao="${escHtml(o.icao || "")}"`
    : "";
  const inserted = o.inserted || {};
  return types.map((type) => {
    const g = groups[type] || [];
    const check = o.compact && inserted[type] ? PLAN_ICON_CHECK_GREEN : "";
    return `<button class="chart-cat${type === o.active ? " active" : ""}${inserted[type] ? " has-proc" : ""}" type="button" data-cat="${escHtml(type)}"${actionAttrs}` +
      ` aria-label="${escHtml(TYPE_LABELS[type] || type)}"><b>${escHtml(TYPE_LABELS[type] || type)}</b><span${o.compact ? ' class="chart-cat__count"' : ""}>${check}${g.length}</span></button>`;
  }).join("");
}

function ChartGrid(charts, opts) {
  const o = opts || {};
  const list = Array.isArray(charts) ? charts : [];
  const cards = list.map((chart) => {
    const key = chartKey(chart);
    const attrs = o.compact
      ? ` data-fc-action="chart" data-role="${escHtml(o.role || "")}" data-key="${escHtml(key)}" tabindex="0" role="button"`
      : "";
    const pin = (o.compact && o.withPin)
      ? `<button class="chart-pin${isChartPinned(planStore.get(), key) ? " pinned" : ""}" type="button" data-fc-action="pin" data-key="${escHtml(key)}" data-role="${escHtml(o.role || "")}" title="Fixar no voo" aria-label="Fixar no voo">${isChartPinned(planStore.get(), key) ? PLAN_ICON_PINNED : PLAN_ICON_PIN}</button>`
      : "";
    const inner = `<span class="c-name">${escHtml(chart.name || "")}</span><span class="c-src">${escHtml(chart.source || "")}</span>${pin}`;
    return o.compact ? `<div class="chart-card"${attrs}>${inner}</div>` : `<button class="chart-card"${attrs}>${inner}</button>`;
  }).join("");
  return `<div class="chart-grid">${cards}</div>`;
}

function ChartList(charts, opts) {
  const o = opts || {};
  const list = Array.isArray(charts) ? charts : [];
  if (!list.length) return `<div class="summary">${escHtml(o.emptyText || "Nenhuma carta nesta categoria.")}</div>`;
  const groups = {};
  list.forEach((c) => { const key = c.runway || ""; (groups[key] = groups[key] || []).push(c); });
  const keys = chartRunwayKeys(list);
  if (keys.length === 1) return ChartGrid(groups[keys[0]], o);
  if (!o.gridOnly && (o.runway === null || o.runway === undefined || !(o.runway in groups))) {
    return `<div class="chart-rwys">` + keys.map((key) =>
      `<button class="chart-rwy" type="button" data-rwkey="${escHtml(key)}"><b>${key ? "Pista " + escHtml(key) : "Todas as pistas"}</b><span>${groups[key].length}</span></button>`
    ).join("") + `</div>`;
  }
  const chosen = (o.runway in groups) ? o.runway : keys[0];
  const backLabel = o.backLabel || "\u2039 Pistas";
  return `<div class="chart-rwy-head"><button class="chart-back" type="button" data-fc-action="runway-back">${backLabel}</button>` +
    `<h4>${chosen ? "Pista " + escHtml(chosen) : "Todas as pistas"}</h4></div>` + ChartGrid(groups[chosen], o);
}

function initChartSearch() {
  const input = $("chart-icao");
  const results = $("chart-results");
  input.addEventListener("input", debounce(async () => {
    const q = input.value.trim();
    if (q.length < 2) { results.innerHTML = ""; return; }
    try {
      const data = await api(`/api/airports/search?q=${encodeURIComponent(q)}`);
      results.innerHTML = "";
      (data.results || []).slice(0, 8).forEach((item) => {
        const div = document.createElement("div");
        div.className = "result";
        div.innerHTML = `<span><b>${item.ident}</b> ${item.name || ""}${item.city ? " — " + item.city : ""}</span><span class="type">${item.iso_country || ""}</span>`;
        div.onclick = () => { input.value = item.ident; results.innerHTML = ""; loadCharts(); };
        results.appendChild(div);
      });
    } catch (e) { results.innerHTML = ""; }
  }, 300));
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") loadCharts(); });
}

function chartProxyUrl(url, page) {
  if (url && url.charAt(0) === "/") return url;
  let out = `/api/charts/proxy?url=${encodeURIComponent(url)}`;
  if (page && page > 1) out += `&page=${page}`;
  return out;
}

async function openChart(chart, opts) {
  const options = opts || {};
  const proxied = chartProxyUrl(chart.url, chart.page);
  if (!window.pdfjsLib) { window.open(proxied, "_blank"); return; }
  flightCharts.viewerContext = options.context || "charts";
  if (Array.isArray(options.list)) {
    flightCharts.list = options.list;
    flightCharts.viewerIndex = Math.max(0, Number(options.index) || 0);
  } else if (flightCharts.viewerContext !== "plan") {
    flightCharts.list = [];
    flightCharts.viewerIndex = 0;
  }
  setViewerHost(flightCharts.viewerContext);
  flightCharts.panX = 0;
  flightCharts.panY = 0;
  const canvasEl = $("v-canvas");
  if (canvasEl) canvasEl.style.transform = "";
  const title = options.title || `${chart.type} — ${chart.name}`;
  state.currentChart = chart;
  state.pdfPage = 1;
  flightCharts.hub.fromViewer = !!options.fromHub;
  const back = $("v-back");
  if (back) back.classList.toggle("hidden", !flightCharts.hub.fromViewer);
  $("viewer-title").textContent = `${title} (carregando...)`;
  $("v-open").href = proxied;
  $("viewer").classList.remove("hidden");
  try {
    const pdf = await pdfjsLib.getDocument({ url: proxied }).promise;
    state.pdf = pdf;
    const select = $("v-page");
    select.innerHTML = "";
    for (let i = 1; i <= pdf.numPages; i += 1) {
      const opt = document.createElement("option");
      opt.value = i;
      opt.textContent = `${i}/${pdf.numPages}`;
      select.appendChild(opt);
    }
    $("viewer-title").textContent = title;
    await renderPdfPage();
  } catch (e) {
    $("viewer-title").textContent = `${title} (falha ao abrir)`;
  }
}

async function renderPdfPage() {
  if (!state.pdf) return;
  const page = await state.pdf.getPage(state.pdfPage);
  const viewport = page.getViewport({ scale: state.pdfScale });
  const canvas = $("v-canvas");
  const ctx = canvas.getContext("2d");
  canvas.width = Math.floor(viewport.width);
  canvas.height = Math.floor(viewport.height);
  await page.render({ canvasContext: ctx, viewport }).promise;
  $("v-zoom").textContent = Math.round(state.pdfScale * 100) + "%";
  $("v-page").value = state.pdfPage;
}

function closeViewer() {
  $("viewer").classList.add("hidden");
  const back = $("v-back");
  if (back) back.classList.add("hidden");
  flightCharts.hub.fromViewer = false;
  if (state.pdf) { state.pdf.destroy(); state.pdf = null; }
}

function setupViewer() {
  $("v-close").onclick = closeViewer;
  $("v-zoom-in").onclick = async () => { state.pdfScale = Math.min(4, state.pdfScale + 0.2); await renderPdfPage(); };
  $("v-zoom-out").onclick = async () => { state.pdfScale = Math.max(0.4, state.pdfScale - 0.2); await renderPdfPage(); };
  $("v-page").onchange = async () => { state.pdfPage = Number($("v-page").value) || 1; await renderPdfPage(); };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeViewer(); });
  setupFlightViewerControls();
  bindFlightChartActions();
}

// ---------- Configurações: gravação única, perfis e AIRAC ----------
const PROFILE_STORAGE_KEY = "simnav.perfis-aeronave.v1";
const CFG_FIELDS = ["sb-id", "sb-name", "n-root", "n-custom", "n-apt", "cfg-prefer-toc", "cfg-airac-auto"];
const cfgState = {
  dirty: false,
  loaded: false,
  original: null,
  perfis: [],
  perfisCfg: { preferirTocTod: true },
  airacCfg: { auto: true },
  airac: { loaded: "", disk: "", status: "unknown", checkedAt: 0, info: null, note: "" },
  lastNavPaths: "",
  migrationReport: { reservaMinDescartados: 0, perfisIncompletos: 0 },
};

function cfgSetDirty(value) {
  cfgState.dirty = !!value;
  const st = $("cfg-save-state");
  if (st) {
    st.textContent = cfgState.dirty ? "Alterações não salvas" : "Tudo salvo";
    st.classList.toggle("dirty", cfgState.dirty);
  }
  const btn = $("cfg-save");
  if (btn) btn.disabled = !cfgState.loaded || !cfgState.dirty || !cfgValidate(false);
  return cfgState.dirty;
}

function cfgFieldValues() {
  return {
    source: $("source-select") ? $("source-select").value : "auto",
    userid: $("sb-id") ? $("sb-id").value.trim() : "",
    username: $("sb-name") ? $("sb-name").value.trim() : "",
    icon: normalizeAircraftModel(state.aircraftIcon),
    color: aircraftColorFor(state.aircraftIcon),
    colorByModel: JSON.stringify(normalizeAircraftColorMap(state.aircraftColorByModel)),
    size: normalizeAircraftSize(state.aircraftSize),
    simTrack: $("cfg-sim-track") ? $("cfg-sim-track").checked : false,
    telemetryDebug: $("cfg-telemetry-debug") ? $("cfg-telemetry-debug").checked : false,
    headUp: $("cfg-head-up") ? $("cfg-head-up").checked : false,
    xplane_root: $("n-root") ? $("n-root").value.trim() : "",
    custom_data_path: $("n-custom") ? $("n-custom").value.trim() : "",
    apt_dat_path: $("n-apt") ? $("n-apt").value.trim() : "",
    preferirTocTod: $("cfg-prefer-toc") ? $("cfg-prefer-toc").checked : true,
    airacAuto: $("cfg-airac-auto") ? $("cfg-airac-auto").checked : true,
    terrainEnabled: $("cfg-terrain-enabled") ? $("cfg-terrain-enabled").checked : true,
    terrainCorridor: [5, 10, 20].includes(Number($("cfg-terrain-corridor") && $("cfg-terrain-corridor").value))
      ? Number($("cfg-terrain-corridor").value) : 10,
    terrainClearance: Math.max(500, Number($("cfg-terrain-clearance") && $("cfg-terrain-clearance").value) || 1000),
    terrainHighClearance: Math.max(1000, Number($("cfg-terrain-high-clearance") && $("cfg-terrain-high-clearance").value) || 2000),
  };
}

function cfgValidate(showMessages) {
  let ok = true;
  const v = cfgFieldValues();
  const setErr = (field, msg) => {
    ok = false;
    if (showMessages) {
      document.querySelectorAll(`[data-error="${field}"]`).forEach((el) => { el.textContent = msg; });
    }
  };
  const clearErr = (field) => {
    if (showMessages) document.querySelectorAll(`[data-error="${field}"]`).forEach((el) => { el.textContent = ""; });
  };
  if (v.userid && !/^\d+$/.test(v.userid)) setErr("simbrief", "Pilot ID deve conter apenas números.");
  else clearErr("simbrief");
  if (!v.source) setErr("telemetria", "Escolha a fonte de telemetria.");
  else clearErr("telemetria");
  const btn = $("cfg-save");
  if (btn) btn.disabled = !cfgState.loaded || !cfgState.dirty || !ok;
  return ok;
}

// ---------------- Seletor visual do ícone nas Configurações -----------------
function initAircraftPicker() {
  const grid = $("aircraft-model-grid");
  if (grid) {
    grid.innerHTML = AIRCRAFT_MODELS.map((m) =>
      `<button type="button" class="aircraft-model" data-aircraft-model="${m.id}" ` +
      `title="${m.name}" aria-label="${m.name}" aria-pressed="false">` +
      `<span class="aircraft-model__thumb"><img src="${aircraftBaseUrl(m.id)}" alt="" ` +
      `draggable="false" data-aircraft-thumb="${m.id}"></span>` +
      `<span class="aircraft-model__name">${m.name}</span></button>`
    ).join("");
    grid.onclick = (e) => {
      const btn = e.target && e.target.closest ? e.target.closest("[data-aircraft-model]") : null;
      if (!btn) return;
      setAircraftPref({ icon: btn.dataset.aircraftModel });
      ensureAircraftSvg(btn.dataset.aircraftModel);
    };
  }
  const palette = $("aircraft-palette");
  if (palette) {
    palette.innerHTML = AIRCRAFT_COLORS.map((c) =>
      `<button type="button" class="aircraft-swatch" data-aircraft-color="${c.value}" ` +
      `style="--swatch:${c.value}" title="${c.label}" aria-label="${c.label}" aria-pressed="false">` +
      `<span class="aircraft-swatch__check"></span></button>`
    ).join("") +
      `<label class="aircraft-swatch aircraft-swatch--custom" title="Cor personalizada" aria-label="Cor personalizada">` +
      `<input id="m-color" type="color" value="${AIRCRAFT_DEFAULT_COLOR}"><span>+</span></label>`;
    palette.onclick = (e) => {
      const btn = e.target && e.target.closest ? e.target.closest("[data-aircraft-color]") : null;
      if (btn) setAircraftPref({ color: btn.dataset.aircraftColor });
    };
  }
  const color = $("m-color");
  if (color) color.oninput = (e) => setAircraftPref({ color: e.target.value });
  const size = $("m-size");
  if (size) size.oninput = (e) => setAircraftPref({ size: Number(e.target.value) });
  const spin = $("aircraft-spin");
  if (spin) spin.onclick = () => {
    state.aircraftPreviewSpin = !state.aircraftPreviewSpin;
    renderAircraftPicker();
  };
  const sim = $("cfg-sim-track");
  if (sim) sim.onchange = () => {
    setSimTrack(sim.checked);
    cfgValidate(true);
    cfgSetDirty(cfgCurrentDiffers());
  };
  renderAircraftPicker();
  ensureAircraftIcons();
}

function renderAircraftPicker() {
  document.querySelectorAll("[data-aircraft-model]").forEach((btn) => {
    const id = normalizeAircraftModel(btn.dataset.aircraftModel);
    const active = id === normalizeAircraftModel(state.aircraftIcon);
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
  const activeColor = aircraftColorFor(state.aircraftIcon);
  document.querySelectorAll("[data-aircraft-color]").forEach((btn) => {
    const active = String(btn.dataset.aircraftColor).toLowerCase() === activeColor;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
  if ($("m-color")) $("m-color").value = activeColor;
  if ($("m-size")) $("m-size").value = normalizeAircraftSize(state.aircraftSize);
  if ($("m-size-value")) $("m-size-value").textContent = `${normalizeAircraftSize(state.aircraftSize)} px`;
  const spin = $("aircraft-spin");
  if (spin) spin.textContent = state.aircraftPreviewSpin ? "Parar giro" : "Girar prévia";
  ["aircraft-preview-light", "aircraft-preview-dark"].forEach((id) => {
    const box = $(id);
    if (!box) return;
    box.innerHTML = aircraftIconHtml(state.aircraftIcon, activeColor, state.aircraftSize);
    box.classList.toggle("is-spinning", !!state.aircraftPreviewSpin);
  });
}

function setAircraftPref(partial, markDirty = true) {
  if (partial.icon) state.aircraftIcon = normalizeAircraftModel(partial.icon);
  if (partial.color) setAircraftColorFor(state.aircraftIcon, partial.color);
  if (partial.size !== undefined && partial.size !== null) state.aircraftSize = normalizeAircraftSize(partial.size);
  applyAircraftIcon();
  if (markDirty && typeof cfgSetDirty === "function") {
    cfgValidate(true);
    cfgSetDirty(cfgCurrentDiffers());
  }
}

function openAppDialog(opts) {
  const dlg = document.getElementById("app-dialog");
  if (!dlg) return Promise.resolve(null);
  const title = document.getElementById("app-dialog-title");
  const text = document.getElementById("app-dialog-text");
  const box = document.getElementById("app-dialog-actions");
  if (title) title.textContent = opts.title || "";
  if (text) text.textContent = opts.text || "";
  if (!box) return Promise.resolve(null);
  box.innerHTML = "";
  return new Promise((resolve) => {
    (opts.actions || []).forEach((a) => {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.dialog = a.id;
      b.textContent = a.label;
      b.onclick = () => { dlg.classList.add("hidden"); resolve(a.id); };
      box.appendChild(b);
    });
    dlg.classList.remove("hidden");
    const first = box.querySelector("button");
    if (first) first.focus();
  });
}

function cfgConfirmLeave(route) {
  openAppDialog({
    title: "Alterações não salvas",
    text: "Você tem alterações não salvas nas Configurações. O que deseja fazer?",
    actions: [
      { id: "save", label: "Salvar" },
      { id: "discard", label: "Descartar" },
      { id: "cancel", label: "Continuar editando" },
    ],
  }).then((action) => {
    if (action === "save") {
      saveConfig().then((ok) => { if (ok) navigate(route); });
    } else if (action === "discard") {
      loadConfig().then(() => { cfgSetDirty(false); navigate(route); });
    }
  });
}

function cfgCurrentDiffers() {
  if (!cfgState.original) return false;
  const now = cfgFieldValues();
  return Object.keys(now).some((k) => String(now[k]) !== String(cfgState.original[k]));
}

function bindConfigDirtyWatch() {
  document.querySelectorAll("#view-settings input, #view-settings select").forEach((el) => {
    if (el.id === "rail-labels") return; // salva sozinho
    el.addEventListener(el.tagName === "SELECT" ? "change" : "input", () => {
      cfgValidate(true);
      cfgSetDirty(cfgCurrentDiffers());
    });
  });
}

async function loadConfig() {
  try {
    const cfg = await getSimbriefConfig();
    const source = cfg.telemetry ? (cfg.telemetry.source || "auto") : "auto";
    if ($("source-select")) $("source-select").value = source;
    const nav = cfg.navdata || {};
    if ($("n-root")) $("n-root").value = nav.xplane_root || "";
    if ($("n-custom")) $("n-custom").value = nav.custom_data_path || "";
    if ($("n-apt")) $("n-apt").value = nav.apt_dat_path || "";
    const terrain = cfg.terrain || {};
    if ($("cfg-terrain-enabled")) $("cfg-terrain-enabled").checked = terrain.enabled !== false;
    if ($("cfg-terrain-corridor")) $("cfg-terrain-corridor").value = terrain.corridor_nm ?? 10;
    if ($("cfg-terrain-clearance")) $("cfg-terrain-clearance").value = terrain.clearance_ft ?? 1000;
    if ($("cfg-terrain-high-clearance")) $("cfg-terrain-high-clearance").value = terrain.high_clearance_ft ?? 2000;
    state.terrain.enabled = terrain.enabled !== false;
    state.terrain.corridorNm = [5, 10, 20].includes(Number(terrain.corridor_nm)) ? Number(terrain.corridor_nm) : 10;
    state.terrain.clearanceFt = Number(terrain.clearance_ft ?? 1000);
    state.terrain.highClearanceFt = Number(terrain.high_clearance_ft ?? 2000);
    state.terrain.highThresholdFt = Number(terrain.high_threshold_ft ?? 5000);
    const sb = cfg.simbrief || {};
    if ($("sb-id")) $("sb-id").value = sb.userid || "";
    if ($("sb-name")) $("sb-name").value = sb.username || "";
    if (typeof updateSimbriefHint === "function") updateSimbriefHint();
    const mp = cfg.map || {};
    state.basemap = normalizeBasemap(mp.basemap);
    setBasemap(state.basemap, false);
    state.mapLayers = Object.assign(
      { airports: false, navaids: false, fixes: false, airways: false },
      mp.layers || {}
    );
    const aircraft = aircraftPrefsFromConfig(cfg);
    state.aircraftIcon = aircraft.icon;
    state.aircraftColorByModel = aircraft.colorByModel;
    state.aircraftSize = aircraft.size;
    if ($("cfg-sim-track")) $("cfg-sim-track").checked = aircraft.simulateTrack;
    const debugToggle = $("cfg-telemetry-debug");
    if (debugToggle) {
      debugToggle.checked = !!cfg.telemetry && !!cfg.telemetry.debug;
      const debugPanel = $("telemetry-debug-panel");
      if (debugPanel) debugPanel.classList.toggle("hidden", !debugToggle.checked);
      if (debugToggle.checked) refreshTelemetryDebug();
    }
    if ($("cfg-head-up")) $("cfg-head-up").checked = mp.head_up === true;
    setSimTrack(aircraft.simulateTrack, undefined, false);
    document.querySelectorAll("#map-layers .chip[data-layer]").forEach((b) => {
      b.classList.toggle("on", !!state.mapLayers[b.dataset.layer]);
    });
    setMapMode(mp.head_up === true ? "hdg" : (mp.orientation || "north"));
    planLayerManager.applyPreferences(mp.plan || planMapPrefsFromStorage());
    ensureAircraftMarkers();
    applyAircraftIcon();
    ensureAircraftSvg(state.aircraftIcon);

    cfgState.perfis = normalizePerfis(cfg.perfis);
    if (!cfgState.perfis.length) cfgState.perfis = perfisCacheLoad();
    cfgState.perfis = migrateOldPerformance(cfgState.perfis, cfg.aircraft || {});
    cfgState.perfisCfg = Object.assign({ preferirTocTod: true }, cfg.perfisCfg || {});
    cfgState.airacCfg = Object.assign({ auto: true }, cfg.airac || {});
    if ($("cfg-prefer-toc")) $("cfg-prefer-toc").checked = cfgState.perfisCfg.preferirTocTod !== false;
    if ($("cfg-airac-auto")) $("cfg-airac-auto").checked = cfgState.airacCfg.auto !== false;
    perfisCacheSave(cfgState.perfis);
    updatePerfisCount();

    cfgState.lastNavPaths = navPathsKey(cfgFieldValues());
    cfgState.original = cfgFieldValues();
    cfgState.loaded = true;
    cfgSetDirty(false);
    cfgValidate(true);
    refreshAiracCard();
    if (ofpSheetMode === "perfis" || ofpSheetMode === "perfil-edit") renderPerfisSheet();
    return cfg;
  } catch (e) {
    console.error("loadConfig:", e);
    cfgState.loaded = true;
    cfgSetDirty(false);
  }
}

async function saveConfig() {
  if (!cfgValidate(true)) return false;
  const v = cfgFieldValues();
  const payload = {
    telemetry: { source: v.source, debug: v.telemetryDebug },
    simbrief: { userid: v.userid, username: v.username },
    map: {
      aircraft_icon: v.icon, aircraft_color: v.color,
      aircraft_colors: JSON.parse(v.colorByModel), aircraft_size: v.size,
      simulate_track: v.simTrack, head_up: v.headUp,
      basemap: normalizeBasemap(state.basemap), layers: state.mapLayers,
    },
    terrain: {
      enabled: v.terrainEnabled,
      corridor_nm: v.terrainCorridor,
      clearance_ft: v.terrainClearance,
      high_clearance_ft: v.terrainHighClearance,
    },
    perfis: cfgState.perfis,
    perfisCfg: { preferirTocTod: v.preferirTocTod },
    airac: { auto: v.airacAuto },
    navdata: {
      xplane_root: v.xplane_root || null,
      custom_data_path: v.custom_data_path || null,
      apt_dat_path: v.apt_dat_path || null,
    },
  };
  try {
    const prog = $("cfg-airac-progress");
    const pathsChanged = navPathsKey(v) !== cfgState.lastNavPaths;
    if (prog && pathsChanged) prog.classList.remove("hidden");
    await api("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    invalidateSimbriefConfig();
    state.terrain.enabled = v.terrainEnabled;
    state.terrain.corridorNm = v.terrainCorridor;
    state.terrain.clearanceFt = v.terrainClearance;
    state.terrain.highClearanceFt = v.terrainHighClearance;
    state.terrain.signature = "";
    const activePlan = planStore.value;
    if (!v.terrainEnabled) {
      cancelTerrainAnalysis();
      renderTerrainSummary(activePlan);
      renderTerrainProfile(activePlan);
      renderRouteDrawer(activePlan);
    } else if (activePlan && routeState === "c") {
      requestTerrainAnalysis(activePlan);
    }
    state.aircraftIcon = normalizeAircraftModel(v.icon);
    state.aircraftColorByModel = JSON.parse(v.colorByModel);
    state.aircraftSize = normalizeAircraftSize(v.size);
    if (state.simTrack.enabled !== !!v.simTrack) setSimTrack(!!v.simTrack, undefined, false);
    ensureAircraftSvg(state.aircraftIcon);
    applyAircraftIcon();
    cfgState.perfisCfg.preferirTocTod = v.preferirTocTod;
    cfgState.airacCfg.auto = v.airacAuto;
    cfgState.lastNavPaths = navPathsKey(v);
    cfgState.original = v;
    cfgSetDirty(false);
    showActionToast("Configurações salvas", null, { duration: 1800 });
    if (pathsChanged) {
      await reloadNavdata("paths");
    } else {
      await checkAirac(false);
      refreshActivePlanTocTod();
    }
    if (prog) prog.classList.add("hidden");
    return true;
  } catch (e) {
    const prog = $("cfg-airac-progress");
    if (prog) prog.classList.add("hidden");
    showActionToast("Erro ao salvar: " + e.message, null, { duration: 3500 });
    return false;
  }
}

function navPathsKey(v) {
  return [v.xplane_root, v.custom_data_path, v.apt_dat_path].join("|");
}

async function discardConfig() {
  await loadConfig();
  cfgSetDirty(false);
  refreshActivePlanTocTod();
}

async function changeSource() {
  const source = $("source-select").value;
  try {
    await api("/api/telemetry/source", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source }),
    });
    if (cfgState.original) cfgState.original.source = source;
    const v = cfgFieldValues();
    const rest = [v.userid, v.username, v.icon, v.color, v.xplane_root, v.custom_data_path,
      v.apt_dat_path, v.preferirTocTod, v.airacAuto].join("|");
    const orig = cfgState.original;
    const origRest = [orig.userid, orig.username, orig.icon, orig.color, orig.xplane_root,
      orig.custom_data_path, orig.apt_dat_path, orig.preferirTocTod, orig.airacAuto].join("|");
    if (rest === origRest) cfgSetDirty(false);
  } catch (e) { /* a fonte permanece a anterior */ }
}

// ---------- Perfis de aeronave ----------
function perfisCacheLoad() {
  try {
    const list = JSON.parse(localStorage.getItem(PROFILE_STORAGE_KEY) || "[]");
    return Array.isArray(list) ? list : [];
  } catch (e) { return []; }
}
function perfisCacheSave(list) {
  try { localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(list)); } catch (e) {}
}
// Formato atual do perfil (substitui 3.4 do prompt anterior):
// { id, nome, icao, padrao, unidade, tetoServicoFt,
//   combustivel:{reserva,taxi,extra,contingenciaPct},
//   subida:{ktas,fpm,consumoHora}, cruzeiro:{ktas,consumoHora},
//   descida:{ktas,fpm,consumoHora}, observacoes, iconeId:null }
function migratePerfilShape(p) {
  const novo = !!(p && p.combustivel && typeof p.combustivel === "object");
  const combustivel = novo ? (p.combustivel || {}) : {
    reserva: numOrNull(p.reserva),
    taxi: numOrNull(p.taxi),
    extra: numOrNull(p.extra),
    contingenciaPct: numOrNull(p.contingenciaPct),
  };
  const subida = p.subida || {}, cruzeiro = p.cruzeiro || {}, descida = p.descida || {};
  const fpmUp = numOrNull(subida.fpm);
  const fpmDownRaw = numOrNull(descida.fpm);
  const fpmDown = fpmDownRaw == null ? null : Math.abs(fpmDownRaw);
  const consumoHora = (bloco, chaveAntiga) => numOrNull(
    bloco && (bloco[chaveAntiga] != null ? bloco[chaveAntiga] : bloco.consumo)
  );
  const perfil = {
    id: String(p.id || newProfileId()),
    nome: String(p.nome || "").trim(),
    icao: String(p.icao || "").trim().toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4),
    padrao: !!p.padrao,
    incompleto: !!p.incompleto || !(fpmUp > 0) || !(fpmDown > 0),
    unidade: p.unidade === "lb" ? "lb" : "kg",
    tetoServicoFt: numOrNull(p.tetoServicoFt),
    combustivel: {
      reserva: numOrNull(combustivel.reserva),
      taxi: numOrNull(combustivel.taxi),
      extra: numOrNull(combustivel.extra),
      contingenciaPct: numOrNull(combustivel.contingenciaPct),
    },
    subida: { ktas: numOrNull(subida.ktas), fpm: fpmUp, consumoHora: consumoHora(subida, "consumoHora") },
    cruzeiro: { ktas: numOrNull(cruzeiro.ktas), consumoHora: consumoHora(cruzeiro, "consumoHora") },
    descida: { ktas: numOrNull(descida.ktas), fpm: fpmDown, consumoHora: consumoHora(descida, "consumoHora") },
    observacoes: String(p.observacoes || ""),
    iconeId: null,
  };
  return {
    perfil,
    // reservaMin era em minutos e não tem equivalente no formato novo.
    lostReservaMin: !novo && numOrNull(p.reservaMin) != null,
  };
}
function normalizePerfis(list) {
  if (!Array.isArray(list)) return [];
  let perdidas = 0, incompletos = 0;
  const out = list.filter((p) => p && typeof p === "object").map((p) => {
    const r = migratePerfilShape(p);
    if (r.lostReservaMin) perdidas++;
    if (r.perfil.incompleto) incompletos++;
    return r.perfil;
  });
  if (perdidas || incompletos) {
    cfgState.migrationReport = {
      reservaMinDescartados: (cfgState.migrationReport.reservaMinDescartados || 0) + perdidas,
      perfisIncompletos: incompletos,
    };
    if (typeof window !== "undefined") window.__simnavMigrationReport = cfgState.migrationReport;
  }
  return out;
}
function numOrNull(v) {
  if (v === null || v === undefined || v === "") return null;
  const n = Number(v);
  return isFinite(n) ? n : null;
}
function newProfileId() {
  return "pf_" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
}
function migrateOldPerformance(perfis, aircraft) {
  const keys = ["cruise_tas_kt", "cruise_fuel_flow_kg_h", "climb_fuel_kg", "taxi_fuel_kg",
    "reserve_minutes", "contingency_pct"];
  const hasValues = keys.some((k) => Number(aircraft[k] || 0) !== 0);
  if (!hasValues || perfis.some((p) => p.nome === "Migrado")) return perfis;
  perfis.push(normalizePerfis([{
    id: newProfileId(), nome: "Migrado", icao: "", padrao: false, unidade: "kg",
    subida: { ktas: aircraft.cruise_tas_kt || null, consumo: aircraft.climb_fuel_kg || aircraft.climb_fuel_flow_kg_h || null },
    cruzeiro: { ktas: aircraft.cruise_tas_kt || null, consumo: aircraft.cruise_fuel_flow_kg_h || null },
    descida: { ktas: null, consumo: null },
    taxi: aircraft.taxi_fuel_kg || null,
    reservaMin: aircraft.reserve_minutes || null,
    contingenciaPct: aircraft.contingency_pct || null,
  }])[0]);
  return perfis;
}
function updatePerfisCount() {
  const el = $("cfg-perfis-count");
  if (el) el.textContent = String(cfgState.perfis.length);
}
async function persistPerfis(message) {
  cfgState.perfis = normalizePerfis(cfgState.perfis);
  perfisCacheSave(cfgState.perfis);
  updatePerfisCount();
  try {
    await api("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ perfis: cfgState.perfis }),
    });
    if (message) showActionToast(message, null, { duration: 1800 });
    // Refaz o casamento assim que um perfil é criado/salvo, sem exigir reload.
    const plan = planStore.get();
    if (plan && (!plan.perfilManual || !cfgState.perfis.some((x) => x.id === plan.perfilId))) {
      autoSelectPlanProfile(plan);
      planStore.set(plan);
    }
    refreshActivePlanTocTod();
  } catch (e) {
    showActionToast("Erro ao gravar perfil: " + e.message, null, { duration: 3500 });
  }
}

const PROFILE_ICONS = {
  edit: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>',
  copy: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',
  trash: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/></svg>',
};

// ---------- Importação manual de arquivos .lnmperf do Little Navmap ----------
let lnmImportDraft = null;
const LNM_DENSITY_LB_GAL = { jet: 6.7, avgas: 6.0 };

function lnmNum(value) {
  if (value == null) return null;
  const s = String(value).trim().replace(/\s/g, "").replace(",", ".");
  if (!s) return null;
  const n = Number(s);
  return isFinite(n) ? n : null;
}

function lnmBool(value) {
  if (value == null) return null;
  const s = String(value).trim().toLowerCase();
  if (s === "1" || s === "true" || s === "yes") return true;
  if (s === "0" || s === "false" || s === "no") return false;
  return null;
}

function lnmDecodeXml(value) {
  return String(value == null ? "" : value)
    .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'").replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
    .replace(/&amp;/g, "&");
}

function lnmStripXmlComments(text) {
  return String(text || "").replace(/<!--[\s\S]*?-->/g, "");
}

function lnmBlock(xml, tag) {
  const m = new RegExp("<" + tag + "(?:\\s[^>]*)?>([\\s\\S]*?)<\\/" + tag + ">", "i").exec(xml || "");
  return m ? m[1] : "";
}

function lnmCollectTags(scope, prefix, out) {
  const re = /<([A-Za-z][\w.-]*)(?:\s[^>]*)?>([^<>]*)<\/\1>/g;
  let m;
  while ((m = re.exec(scope || "")) !== null) {
    const value = lnmDecodeXml(m[2].trim());
    if (value) out[prefix + m[1]] = value;
  }
}

function lnmParseIni(text) {
  const sections = {};
  let current = "";
  String(text || "").replace(/^\uFEFF/, "").split(/\r?\n/).forEach((raw) => {
    const line = raw.trim();
    if (!line || /^[;#]/.test(line)) return;
    const sec = /^\[([^\]]+)\]/.exec(line);
    if (sec) {
      current = sec[1].trim();
      sections[current] = sections[current] || {};
      return;
    }
    const eq = line.indexOf("=");
    if (eq < 0) return;
    sections[current] = sections[current] || {};
    sections[current][line.slice(0, eq).trim()] = line.slice(eq + 1).trim();
  });
  const chaves = {};
  Object.keys(sections).forEach((sec) => {
    Object.keys(sections[sec]).forEach((k) => { chaves[sec + "." + k] = sections[sec][k]; });
  });
  return { formato: "INI", chaves };
}

function lnmParseXml(text) {
  const clean = lnmStripXmlComments(text).replace(/<\?[\s\S]*?\?>/g, "");
  const chaves = {};
  lnmCollectTags(lnmBlock(clean, "Header"), "Header.", chaves);
  lnmCollectTags(lnmBlock(clean, "Options"), "Options.", chaves);
  let perfDirect = lnmBlock(clean, "Perf");
  ["Climb", "Cruise", "Descent", "Alternate"].forEach((sec) => {
    const bloco = lnmBlock(perfDirect, sec);
    if (!bloco) return;
    lnmCollectTags(bloco, "Perf." + sec + ".", chaves);
    perfDirect = perfDirect.replace(
      new RegExp("<" + sec + "(?:\\s[^>]*)?>[\\s\\S]*?<\\/" + sec + ">", "i"), ""
    );
  });
  lnmCollectTags(perfDirect, "Perf.", chaves);
  return { formato: "XML", chaves };
}

function fmtLnm(n) {
  if (n == null || !isFinite(Number(n))) return "—";
  return String((Math.round(Number(n) * 100) / 100).toFixed(2)).replace(".", ",");
}

function parseLnmPerf(text, fileName) {
  const raw = String(text || "").replace(/^\uFEFF/, "");
  const isXml = /^\s*(<\?xml|<LittleNavmap\b)/i.test(raw);
  const parsed = isXml ? lnmParseXml(raw) : lnmParseIni(raw);
  const get = (...keys) => {
    for (const k of keys) {
      const v = parsed.chaves[k];
      if (v != null && String(v).trim() !== "") return v;
    }
    return null;
  };
  const nome = String(get("Options.Name") || "").trim() || String(fileName || "").replace(/\.[^.]+$/, "");
  const icao = String(get("Options.AircraftType") || "").toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4);
  const asVolume = lnmBool(get("Options.FuelAsVolume"));
  const jetFuel = lnmBool(get("Options.JetFuel"));
  const densidade = jetFuel === false ? LNM_DENSITY_LB_GAL.avgas : LNM_DENSITY_LB_GAL.jet;
  const fator = asVolume === true ? densidade : 1;
  const rows = [];
  const avisos = [];
  const addRow = (chave, lido, conversao, destino) => rows.push({ chave, lido, conversao, destino });

  const foundKey = (chave, keys) => keys.find((k) => parsed.chaves[k] != null && String(parsed.chaves[k]).trim() !== "") || chave;
  const mark = (chave, destino, unidade, keys, transform) => {
    const rawValue = get(...keys);
    const n = lnmNum(rawValue);
    if (n == null) {
      addRow(foundKey(chave, keys), rawValue == null ? "não encontrado" : rawValue, "—", "—");
      return null;
    }
    const out = transform ? transform(n) : n;
    addRow(foundKey(chave, keys), fmtLnm(n) + " " + unidade, "sem conversão",
      destino + " = " + fmtLnm(out) + " " + unidade);
    return out;
  };
  const fuel = (chave, destino, keys, porHora) => {
    const rawValue = get(...keys);
    const n = lnmNum(rawValue);
    if (n == null) {
      addRow(foundKey(chave, keys), rawValue == null ? "não encontrado" : rawValue, "—", "—");
      return null;
    }
    const convertido = n * fator;
    const origemUnidade = asVolume === true
      ? (porHora ? "gal/h" : "gal")
      : (porHora ? "lb/h" : "lb");
    const destinoUnidade = porHora ? "lb/h" : "lb";
    const conversao = asVolume === true
      ? fmtLnm(n) + " " + origemUnidade + " x " + fmtLnm(densidade) + " lb/gal (" +
        (jetFuel === false ? "avgás" : "jet") + ") = " + fmtLnm(convertido) + " " + destinoUnidade
      : fmtLnm(n) + " " + origemUnidade + ", sem conversão";
    addRow(foundKey(chave, keys), fmtLnm(n) + " " + origemUnidade, conversao,
      destino + " = " + fmtLnm(convertido) + " " + destinoUnidade);
    return convertido;
  };

  const combustivel = {
    reserva: fuel("ReserveFuelLbsGal", "combustivel.reserva", ["Perf.ReserveFuelLbsGal"]),
    taxi: fuel("TaxiFuelLbsGal", "combustivel.taxi", ["Perf.TaxiFuelLbsGal"]),
    extra: fuel("ExtraFuelLbsGal", "combustivel.extra", ["Perf.ExtraFuelLbsGal"]),
    contingenciaPct: mark("ContingencyFuelPercent", "combustivel.contingenciaPct", "%",
      ["Perf.ContingencyFuelPercent"]),
  };
  const subida = {
    ktas: mark("ClimbSpeedKtsTAS", "subida.ktas", "kt",
      ["Perf.Climb.SpeedKtsTAS", "Perf.ClimbSpeedKtsTAS"]),
    fpm: mark("ClimbVertSpeedFtPerMin", "subida.fpm", "ft/min",
      ["Perf.Climb.VertSpeedFtPerMin", "Perf.ClimbVertSpeedFtPerMin"]),
    consumoHora: fuel("ClimbFuelFlowLbsGalPerHour", "subida.consumoHora",
      ["Perf.Climb.FuelFlowLbsGalPerHour", "Perf.ClimbFuelFlowLbsGalPerHour"], true),
  };
  const cruzeiro = {
    ktas: mark("CruiseSpeedKtsTAS", "cruzeiro.ktas", "kt",
      ["Perf.Cruise.SpeedKtsTAS", "Perf.CruiseSpeedKtsTAS"]),
    consumoHora: fuel("CruiseFuelFlowLbsGalPerHour", "cruzeiro.consumoHora",
      ["Perf.Cruise.FuelFlowLbsGalPerHour", "Perf.CruiseFuelFlowLbsGalPerHour"], true),
  };
  const descida = {
    ktas: mark("DescentSpeedKtsTAS", "descida.ktas", "kt",
      ["Perf.Descent.SpeedKtsTAS", "Perf.DescentSpeedKtsTAS"]),
    fpm: mark("DescentVertSpeedFtPerMin", "descida.fpm", "ft/min",
      ["Perf.Descent.VertSpeedFtPerMin", "Perf.DescentVertSpeedFtPerMin"], Math.abs),
    consumoHora: fuel("DescentFuelFlowLbsGalPerHour", "descida.consumoHora",
      ["Perf.Descent.FuelFlowLbsGalPerHour", "Perf.DescentFuelFlowLbsGalPerHour"], true),
  };

  const descricao = String(get("Options.Description") || "").trim();
  const observacoes = [
    "Importado de " + String(fileName || "arquivo .lnmperf") + " (" + parsed.formato + ").",
    descricao ? "Descrição do Little Navmap: " + descricao : "",
  ].filter(Boolean).join("\n");
  const perfil = migratePerfilShape({
    id: newProfileId(), nome, icao, padrao: false, unidade: "lb", tetoServicoFt: null,
    combustivel, subida, cruzeiro, descida, observacoes, iconeId: null,
  }).perfil;

  if (asVolume == null) avisos.push("FuelAsVolume não encontrado; números de combustível tratados como lb.");
  if (asVolume === true && jetFuel == null) {
    avisos.push("JetFuel não encontrado; usada densidade de jet A (" + fmtLnm(densidade) + " lb/gal).");
  }
  if (!icao) avisos.push("AircraftType ausente: preencha o ICAO depois de importar.");
  if (perfil.incompleto) {
    avisos.push("Faltam velocidades ou razões obrigatórias: o perfil será salvo como Incompleto.");
  }

  return { arquivo: String(fileName || ""), formato: parsed.formato, chaves: parsed.chaves,
    rows, avisos, perfil };
}

function lnmTruncate(value, max) {
  const s = String(value == null ? "" : value).replace(/\s+/g, " ").trim();
  return s.length > max ? s.slice(0, max - 3) + "..." : s;
}

function renderLnmImportPreview(imported) {
  const rowsHtml = imported.rows.map((r) => `<tr>
    <td>${escHtml(r.chave)}</td><td>${escHtml(r.lido)}</td>
    <td>${escHtml(r.conversao)}</td><td><b>${escHtml(r.destino)}</b></td></tr>`).join("");
  const keysHtml = Object.keys(imported.chaves).map((k) =>
    `<div class="lnm-key"><b>${escHtml(k)}</b> = ${escHtml(lnmTruncate(imported.chaves[k], 180))}</div>`
  ).join("") || '<div class="lnm-key">Nenhuma chave reconhecida.</div>';
  const avisosHtml = imported.avisos.length
    ? `<div class="lnm-avisos">${imported.avisos.map((a) => `<div>${escHtml(a)}</div>`).join("")}</div>`
    : "";
  const p = imported.perfil;
  return `<div class="lnm-preview">
    <div class="lnm-summary">
      <b>${escHtml(p.nome || "Sem nome")}</b>
      <span>ICAO: ${escHtml(p.icao || "—")} · unidade: ${escHtml(p.unidade)} · formato: ${escHtml(imported.formato)}</span>
      <span>Arquivo: ${escHtml(imported.arquivo)}</span>
    </div>
    ${avisosHtml}
    <h3>Conversões aplicadas</h3>
    <div class="lnm-table-wrap"><table class="lnm-table">
      <thead><tr><th>Chave lida</th><th>Valor original</th><th>Conversão</th><th>Destino no perfil</th></tr></thead>
      <tbody>${rowsHtml}</tbody></table></div>
    <h3>Chaves encontradas no arquivo</h3>
    <div class="lnm-keys">${keysHtml}</div>
    <div class="lnm-actions">
      <button class="btn" type="button" data-lnm-action="cancel">Cancelar</button>
      <button class="btn primary" type="button" data-lnm-action="save">Salvar perfil importado</button>
    </div>
  </div>`;
}

function saveImportedLnmProfile() {
  if (!lnmImportDraft) return;
  const p = lnmImportDraft.perfil;
  if (!cfgState.perfis.some((x) => x.id === p.id)) cfgState.perfis.push(p);
  lnmImportDraft = null;
  persistPerfis("Perfil importado do Little Navmap.").then(() => renderPerfisSheet());
}

function renderPerfisSheet() {
  const list = cfgState.perfis || [];
  const cards = list.length ? list.map((p) => {
    const cruise = Number(p.cruzeiro.ktas) ? `${fmtNumber(p.cruzeiro.ktas)} kt` : "—";
    const climb = Number(p.subida.fpm) ? `${fmtNumber(p.subida.fpm)} ft/min` : "—";
    const dupIcao = list.filter((x) => x.icao && x.icao === p.icao).length > 1;
    const tag = p.incompleto
      ? '<span class="prof-tag warn">Incompleto</span>'
      : (dupIcao && p.padrao ? '<span class="prof-tag">Padrão</span>' : "");
    return `<div class="prof-card">
      <span class="prof-badge">${escHtml(p.icao || "—")}</span>
      <div class="prof-main"><b>${escHtml(p.nome || "Sem nome")}</b>
        <span>Cruzeiro ${escHtml(cruise)} · Subida ${escHtml(climb)}</span></div>
      ${tag}
      <div class="prof-actions">
        <button type="button" data-pf-action="edit" data-pf-id="${escHtml(p.id)}" title="Editar" aria-label="Editar perfil">${PROFILE_ICONS.edit}</button>
        <button type="button" data-pf-action="dup" data-pf-id="${escHtml(p.id)}" title="Duplicar" aria-label="Duplicar perfil">${PROFILE_ICONS.copy}</button>
        <button type="button" class="danger" data-pf-action="del" data-pf-id="${escHtml(p.id)}" title="Excluir" aria-label="Excluir perfil">${PROFILE_ICONS.trash}</button>
      </div></div>`;
  }).join("") : '<div class="prof-empty">Nenhum perfil. Crie um por aeronave, usando o mesmo ICAO do SimBrief.</div>';
  const html = `<div class="prof-list">
    <div class="prof-toolbar">
      <button class="btn primary" type="button" data-pf-action="new">Novo perfil</button>
      <button class="btn" type="button" data-pf-action="lnm-import">Importar do Little Navmap</button>
      <button class="btn" type="button" data-pf-action="import">Importar JSON</button>
      <button class="btn" type="button" data-pf-action="export">Exportar</button>
    </div>${cards}</div>`;
  openSheet("perfis", "Perfis de aeronave", "", html);
}

// Seta de descida em SVG (nunca como caractere unicode).
PROFILE_ICONS.down = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v14M6 12l6 6 6-6"/></svg>';

function profileField(id, label, value, opts) {
  const o = opts || {};
  const prefix = o.prefixIcon ? `<span class="pf-prefix-icon">${o.prefixIcon}</span>` : "";
  const suffix = o.unit ? `<span class="pf-suffix">${escHtml(o.unit)}</span>` : "";
  const err = o.errorKey ? `<div class="cfg-error" data-pf-error="${escHtml(o.errorKey)}"></div>` : "";
  const warn = o.warnKey ? `<div class="prof-warn" data-pf-warn="${escHtml(o.warnKey)}"></div>` : "";
  const help = o.help ? `<p class="cfg-help">${escHtml(o.help)}</p>` : "";
  const labelText = o.required ? `<strong>${escHtml(label)}</strong>` : escHtml(label);
  return `<div class="pf-field${o.required ? " pf-required" : ""}${suffix || prefix ? " pf-input-wrap" : ""}">
    <label class="cfg-field" for="${id}">${labelText}</label>
    <div class="pf-control">${prefix}<input id="${id}" type="${o.type || "number"}" step="any" min="0"
      value="${value == null || value === "" ? "" : escHtml(value)}" placeholder="${escHtml(o.placeholder || "")}">${suffix}</div>
    ${help}${err}${warn}</div>`;
}

function fmt1(n) {
  if (n == null || !isFinite(Number(n))) return "—";
  return String(Number(n).toFixed(1)).replace(".", ",");
}

// Regra do Little Navmap: (KTAS / 60) / (fpm / 1000) = NM por 1.000 ft.
function descentRuleNmPer1000Ft(ktas, fpm) {
  const k = numOrNull(ktas), f = numOrNull(fpm);
  if (!(k > 0) || !(f > 0)) return null;
  return (k / 60) / (f / 1000);
}

function quickProfileLeg(ktas, fpm, altitudeFt) {
  const k = numOrNull(ktas), f = numOrNull(fpm), alt = numOrNull(altitudeFt);
  if (!(k > 0) || !(f > 0) || !(alt > 0)) return null;
  const minutos = alt / f;
  return { minutos, nm: k * minutos / 60 };
}

function updateProfileLive() {
  const readNum = (id) => numOrNull(($(id) || {}).value);
  const ktasDown = readNum("pf-des-ktas");
  const fpmDown = readNum("pf-des-fpm");
  const rule = descentRuleNmPer1000Ft(ktasDown, fpmDown == null ? null : Math.abs(fpmDown));
  const ruleEl = $("pf-des-rule");
  if (ruleEl) ruleEl.textContent = fmt1(rule);
  const alt = readNum("pf-test-alt");
  const climb = quickProfileLeg(readNum("pf-sub-ktas"), readNum("pf-sub-fpm"), alt);
  const desc = quickProfileLeg(ktasDown, fpmDown == null ? null : Math.abs(fpmDown), alt);
  const climbEl = $("pf-test-climb"), descEl = $("pf-test-desc"), minEl = $("pf-test-min");
  if (climbEl) climbEl.textContent = climb ? `${fmt1(climb.minutos)} min · ${fmt1(climb.nm)} NM` : "—";
  if (descEl) descEl.textContent = desc ? `${fmt1(desc.minutos)} min · ${fmt1(desc.nm)} NM (sem considerar elevação)` : "—";
  if (minEl) minEl.textContent = climb && desc ? fmt1(climb.nm + desc.nm) : "—";
}

function openProfileEditor(id, prefill) {
  const list = cfgState.perfis || [];
  const p = id ? list.find((x) => x.id === id) : null;
  const draft = p ? JSON.parse(JSON.stringify(p)) : normalizePerfis([{
    id: newProfileId(), nome: (prefill && prefill.nome) || "", icao: (prefill && prefill.icao) || "",
    unidade: "kg", subida: {}, cruzeiro: {}, descida: {}, combustivel: {},
  }])[0];
  const outrosIcao = list.filter((x) => x.icao && x.icao === draft.icao && x.id !== draft.id).length;
  const mostraPadrao = outrosIcao > 0 || (!id && !!draft.icao && list.some((x) => x.icao === draft.icao));
  const fuel = draft.unidade === "lb" ? "lb" : "kg";
  const flow = fuel + "/h";
  const c = draft.combustivel || {};
  const html = `<div class="prof-editor" data-profile-id="${escHtml(draft.id)}">
    <div class="pf-tabs" role="tablist" aria-label="Seções do perfil">
      <button class="pf-tab active" type="button" role="tab" data-pf-tab="aeronave" aria-selected="true">Aeronave</button>
      <button class="pf-tab" type="button" role="tab" data-pf-tab="desempenho" aria-selected="false">Desempenho</button>
      <button class="pf-tab" type="button" role="tab" data-pf-tab="observacoes" aria-selected="false">Observações</button>
    </div>

    <div class="pf-panel" data-pf-panel="aeronave" role="tabpanel">
      <div class="cfg-grid2">
        ${profileField("pf-nome", "Nome do perfil", draft.nome, { type: "text", required: true, placeholder: "ex.: Challenger 650", errorKey: "nome" })}
        ${profileField("pf-icao", "ICAO da aeronave", draft.icao, { type: "text", required: true, placeholder: "ex.: CL60", errorKey: "icao", help: "Mesmo código do tipo no SimBrief." })}
      </div>
      ${mostraPadrao ? `<label class="cfg-switch"><input type="checkbox" id="pf-padrao" ${draft.padrao ? "checked" : ""}> Padrão para este ICAO</label>` : ""}
      <div class="cfg-grid2">
        <div><label class="cfg-field" for="pf-unidade">Unidade de peso/combustível</label>
          <select id="pf-unidade"><option value="kg" ${draft.unidade === "kg" ? "selected" : ""}>kg</option><option value="lb" ${draft.unidade === "lb" ? "selected" : ""}>lb</option></select></div>
        ${profileField("pf-teto", "Teto de serviço", draft.tetoServicoFt, { unit: "ft", placeholder: "opcional" })}
      </div>
    </div>

    <div class="pf-panel" data-pf-panel="desempenho" role="tabpanel" hidden>
      <div class="pf-banner">Rótulos em negrito são necessários para calcular TOC/TOD. Os demais são opcionais.</div>
      <fieldset class="pf-group"><legend>COMBUSTÍVEL</legend>
        <div class="cfg-grid2">
          ${profileField("pf-reserva", "Reserva", c.reserva, { unit: fuel, placeholder: "opcional" })}
          ${profileField("pf-taxi", "Táxi", c.taxi, { unit: fuel, placeholder: "opcional" })}
          ${profileField("pf-extra", "Extra", c.extra, { unit: fuel, placeholder: "opcional" })}
          ${profileField("pf-cont", "Contingência", c.contingenciaPct, { unit: "%", placeholder: "opcional" })}
        </div>
      </fieldset>
      <fieldset class="pf-group"><legend>SUBIDA</legend>
        <div class="cfg-grid2">
          ${profileField("pf-sub-ktas", "Velocidade de subida média (TAS)", draft.subida.ktas, { unit: "kt", required: true, placeholder: "ex.: 300", errorKey: "sub-ktas", warnKey: "sub-ktas" })}
          ${profileField("pf-sub-fpm", "Velocidade vertical média", draft.subida.fpm, { unit: "ft/min", required: true, placeholder: "ex.: 2000", errorKey: "sub-fpm", warnKey: "sub-fpm" })}
          ${profileField("pf-sub-cons", "Fluxo médio de combustível na subida", draft.subida.consumoHora, { unit: flow, placeholder: "opcional" })}
        </div>
      </fieldset>
      <fieldset class="pf-group"><legend>CRUZEIRO</legend>
        <div class="cfg-grid2">
          ${profileField("pf-crz-ktas", "Velocidade de cruzeiro na altitude típica (TAS)", draft.cruzeiro.ktas, { unit: "kt", required: true, placeholder: "ex.: 440", errorKey: "crz-ktas", warnKey: "crz-ktas" })}
          ${profileField("pf-crz-cons", "Fluxo de combustível em cruzeiro", draft.cruzeiro.consumoHora, { unit: flow, placeholder: "opcional" })}
        </div>
      </fieldset>
      <fieldset class="pf-group"><legend>DESCIDA</legend>
        <div class="cfg-grid2">
          ${profileField("pf-des-ktas", "Velocidade de descida média (TAS)", draft.descida.ktas, { unit: "kt", required: true, placeholder: "ex.: 280", errorKey: "des-ktas", warnKey: "des-ktas" })}
          ${profileField("pf-des-fpm", "Velocidade vertical média de descida", draft.descida.fpm, { unit: "ft/min", required: true, placeholder: "ex.: 550", errorKey: "des-fpm", warnKey: "des-fpm", prefixIcon: PROFILE_ICONS.down })}
          ${profileField("pf-des-cons", "Fluxo médio de combustível na descida", draft.descida.consumoHora, { unit: flow, placeholder: "opcional" })}
        </div>
        <div class="pf-rule">Regra de descida: <b id="pf-des-rule">—</b> NM por 1.000 ft</div>
      </fieldset>
      <div class="pf-quick">
        <h4>TESTE RÁPIDO</h4>
        <p class="cfg-help">Cálculo ao vivo, sem salvar.</p>
        ${profileField("pf-test-alt", "Altitude de cruzeiro", 10000, { unit: "ft" })}
        <div class="pf-quick-row"><span>Subida:</span><b id="pf-test-climb">—</b></div>
        <div class="pf-quick-row"><span>Descida:</span><b id="pf-test-desc">—</b></div>
        <div class="pf-quick-row"><span>Distância mínima de rota para atingir o nível:</span><b id="pf-test-min">—</b> NM</div>
      </div>
    </div>

    <div class="pf-panel" data-pf-panel="observacoes" role="tabpanel" hidden>
      <label class="cfg-field" for="pf-observacoes">Observações</label>
      <textarea id="pf-observacoes" rows="7" placeholder="ex.: fonte dos números, configuração de peso e flaps">${escHtml(draft.observacoes || "")}</textarea>
      <p class="cfg-help">Salvo com o perfil. Não é usado em cálculos.</p>
    </div>
  </div>`;
  openSheet("perfil-edit", id ? "Editar perfil" : "Novo perfil", "", html);
  bindProfileEditor(draft);
}

function readProfileEditor(draft) {
  const val = (id) => { const el = $(id); return el ? el.value : ""; };
  const chk = (id) => { const el = $(id); return !!(el && el.checked); };
  const abs = (v) => { const n = numOrNull(v); return n == null ? null : Math.abs(n); };
  return {
    id: draft.id,
    nome: String(val("pf-nome")).trim(),
    icao: String(val("pf-icao")).toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4),
    padrao: chk("pf-padrao"),
    incompleto: false,
    unidade: val("pf-unidade") === "lb" ? "lb" : "kg",
    tetoServicoFt: numOrNull(val("pf-teto")),
    combustivel: {
      reserva: numOrNull(val("pf-reserva")), taxi: numOrNull(val("pf-taxi")),
      extra: numOrNull(val("pf-extra")), contingenciaPct: numOrNull(val("pf-cont")),
    },
    subida: { ktas: numOrNull(val("pf-sub-ktas")), fpm: numOrNull(val("pf-sub-fpm")), consumoHora: numOrNull(val("pf-sub-cons")) },
    cruzeiro: { ktas: numOrNull(val("pf-crz-ktas")), consumoHora: numOrNull(val("pf-crz-cons")) },
    descida: { ktas: numOrNull(val("pf-des-ktas")), fpm: abs(val("pf-des-fpm")), consumoHora: numOrNull(val("pf-des-cons")) },
    observacoes: String(val("pf-observacoes") || ""),
    iconeId: null,
  };
}

function validateProfileEditor(draft, show) {
  if (show) {
    document.querySelectorAll(".prof-editor [data-pf-error], .prof-editor [data-pf-warn]")
      .forEach((el) => { el.textContent = ""; });
    document.querySelectorAll(".prof-editor input.invalid").forEach((el) => el.classList.remove("invalid"));
  }
  const p = readProfileEditor(draft);
  const set = (k, msg) => {
    if (!show) return;
    const el = document.querySelector(`[data-pf-error="${k}"]`);
    if (el) el.textContent = msg;
    const input = $(`pf-${k}`);
    if (input) input.classList.add("invalid");
  };
  if (!p.nome) set("nome", "Informe o nome do perfil.");
  if (!p.icao) set("icao", "Informe o ICAO da aeronave.");
  else if (!/^[A-Z0-9]{2,4}$/.test(p.icao)) set("icao", "Use de 2 a 4 caracteres A-Z/0-9.");
  const req = [
    ["sub-ktas", p.subida.ktas], ["sub-fpm", p.subida.fpm], ["crz-ktas", p.cruzeiro.ktas],
    ["des-ktas", p.descida.ktas], ["des-fpm", p.descida.fpm],
  ];
  req.forEach(([k, v]) => { if (!(Number(v) > 0)) set(k, "Informe um número maior que zero."); });
  const ranges = [
    ["sub-fpm", p.subida.fpm, 100, 8000, "Fora da faixa usual (100–8000 ft/min)."],
    ["des-fpm", p.descida.fpm, 300, 6000, "Fora da faixa usual (300–6000 ft/min)."],
    ["sub-ktas", p.subida.ktas, 40, 700, "Fora da faixa usual (40–700 kt)."],
    ["crz-ktas", p.cruzeiro.ktas, 40, 700, "Fora da faixa usual (40–700 kt)."],
    ["des-ktas", p.descida.ktas, 40, 700, "Fora da faixa usual (40–700 kt)."],
  ];
  ranges.forEach(([k, v, lo, hi, msg]) => {
    const el = document.querySelector(`[data-pf-warn="${k}"]`);
    if (!el) return;
    const n = Number(v);
    el.textContent = isFinite(n) && n > 0 && (n < lo || n > hi) ? msg : "";
  });
  const ok = !!p.nome && /^[A-Z0-9]{2,4}$/.test(p.icao) && req.every(([, v]) => Number(v) > 0);
  const btn = $("pf-save");
  if (btn) btn.disabled = !ok;
  updateProfileLive();
  return { ok, profile: p };
}

function saveProfileFromEditor(draft) {
  const res = validateProfileEditor(draft, true);
  if (!res.ok) return false;
  const idx = cfgState.perfis.findIndex((x) => x.id === res.profile.id);
  const otherDefault = cfgState.perfis.some((x) => x.id !== res.profile.id && x.icao === res.profile.icao && x.padrao);
  if (res.profile.padrao && otherDefault) {
    cfgState.perfis.forEach((x) => {
      if (x.id !== res.profile.id && x.icao === res.profile.icao) x.padrao = false;
    });
  }
  if (idx >= 0) cfgState.perfis[idx] = res.profile; else cfgState.perfis.push(res.profile);
  const plan = planStore.get();
  if (plan && plan.perfilId === res.profile.id) plan.perfilId = res.profile.id;
  persistPerfis("Perfil salvo.").then(() => renderPerfisSheet());
  return true;
}

function bindProfileEditor(draft) {
  const icao = $("pf-icao");
  if (icao) icao.addEventListener("input", () => {
    const pos = icao.selectionStart;
    icao.value = icao.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4);
    try { icao.setSelectionRange(pos, pos); } catch (e) {}
    validateProfileEditor(draft, true);
  });
  document.querySelectorAll(".prof-editor input, .prof-editor textarea, .prof-editor select").forEach((el) => {
    el.addEventListener("input", () => validateProfileEditor(draft, true));
    el.addEventListener("change", () => validateProfileEditor(draft, true));
  });
  document.querySelectorAll(".prof-editor [data-pf-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
      const which = tab.dataset.pfTab;
      document.querySelectorAll(".prof-editor [data-pf-tab]").forEach((b) => {
        const on = b.dataset.pfTab === which;
        b.classList.toggle("active", on);
        b.setAttribute("aria-selected", on ? "true" : "false");
      });
      document.querySelectorAll(".prof-editor [data-pf-panel]").forEach((panel) => {
        panel.hidden = panel.dataset.pfPanel !== which;
      });
    });
  });
  const save = $("pf-save");
  if (save) save.onclick = () => saveProfileFromEditor(draft);
  validateProfileEditor(draft, false);
}

 async function handleProfileAction(action, id) {
  if (action === "new") { openProfileEditor(null); return; }
  if (action === "lnm-import") { const f = $("profile-lnm-import-file"); if (f) f.click(); return; }
  if (action === "import") { const f = $("profile-import-file"); if (f) f.click(); return; }
  if (action === "export") {
    const blob = new Blob([JSON.stringify(cfgState.perfis, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "simnav-perfis-aeronave.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    return;
  }
  const p = cfgState.perfis.find((x) => x.id === id);
  if (!p) return;
  if (action === "edit") { openProfileEditor(id); return; }
  if (action === "dup") {
    const copy = JSON.parse(JSON.stringify(p));
    copy.id = newProfileId();
    copy.nome = (p.nome || "Perfil") + " (cópia)";
    copy.padrao = false;
    cfgState.perfis.push(copy);
    await persistPerfis("Perfil duplicado.");
    renderPerfisSheet();
    return;
  }
  if (action === "del") {
    const choice = await openAppDialog({
      title: "Excluir perfil?",
      text: `Excluir "${p.nome}"? Essa ação não pode ser desfeita.`,
      actions: [
        { id: "cancel", label: "Cancelar" },
        { id: "delete", label: "Excluir" },
      ],
    });
    if (choice !== "delete") return;
    cfgState.perfis = cfgState.perfis.filter((x) => x.id !== id);
    const plan = planStore.get();
    if (plan && plan.perfilId === id) {
      plan.perfilId = null;
      autoSelectPlanProfile(plan);
    }
    await persistPerfis("Perfil excluído.");
    renderPerfisSheet();
  }
}

function bindProfileSheetActions() {
  const body = $("ofp-sheet-body");
  if (!body) return;
  body.addEventListener("click", (e) => {
    const lnm = e.target && e.target.closest ? e.target.closest("[data-lnm-action]") : null;
    if (lnm) {
      if (lnm.dataset.lnmAction === "cancel") { lnmImportDraft = null; renderPerfisSheet(); }
      else if (lnm.dataset.lnmAction === "save") saveImportedLnmProfile();
      return;
    }
    const b = e.target && e.target.closest ? e.target.closest("[data-pf-action]") : null;
    if (!b) return;
    handleProfileAction(b.dataset.pfAction, b.dataset.pfId);
  });
  const file = $("profile-import-file");
  if (file) file.addEventListener("change", async () => {
    const f = file.files && file.files[0];
    if (!f) return;
    try {
      const incoming = normalizePerfis(JSON.parse(await f.text()));
      if (!incoming.length) throw new Error("Arquivo sem perfis válidos.");
      incoming.forEach((p) => {
        p.id = cfgState.perfis.some((x) => x.id === p.id) ? newProfileId() : p.id;
        cfgState.perfis.push(p);
      });
      await persistPerfis(`${incoming.length} perfil(is) importado(s).`);
      renderPerfisSheet();
    } catch (err) {
      showActionToast("Falha ao importar: " + err.message, null, { duration: 3500 });
    }
    file.value = "";
  });
  const lnmFile = $("profile-lnm-import-file");
  if (lnmFile) lnmFile.addEventListener("change", async () => {
    const f = lnmFile.files && lnmFile.files[0];
    if (!f) return;
    try {
      const imported = parseLnmPerf(await f.text(), f.name);
      if (!imported.perfil) throw new Error("Não foi possível ler o perfil.");
      lnmImportDraft = imported;
      openSheet("lnm-import", "Prévia da importação",
        escHtml(f.name) + " · " + escHtml(imported.formato), renderLnmImportPreview(imported));
    } catch (err) {
      showActionToast("Falha ao importar .lnmperf: " + err.message, null, { duration: 3500 });
    }
    lnmFile.value = "";
  });
}

function planAircraftCodes(plan) {
  const p = plan || {};
  const info = ((p.ofp || {}).aircraft_info) || {};
  const codes = [
    info.icaocode, info.base_type, info.icao_code, info.list_type,
    info.type, p.aircraft, p.icao, p.tipo, p.aircraft_type,
  ].map(normIcaoCode).filter(Boolean);
  return [...new Set(codes)];
}

function profileCodes(profile) {
  const p = profile || {};
  return [p.icao, p.icaocode, p.icao_code, p.base_type, p.list_type, p.type]
    .map(normIcaoCode).filter(Boolean);
}

function profileMatchesPlan(profile, plan) {
  const codes = profileCodes(profile);
  if (!codes.length) return false;
  const planCodes = planAircraftCodes(plan);
  return codes.some((code) => planCodes.indexOf(code) >= 0);
}

function pickProfileForPlan(plan) {
  const codes = planAircraftCodes(plan);
  const list = Array.isArray(cfgState.perfis) ? cfgState.perfis : [];
  for (const code of codes) {
    const matches = list.filter((x) => profileCodes(x).indexOf(code) >= 0);
    const found = matches.find((x) => x.padrao) || matches[0] || null;
    if (found) return { found, code };
  }
  return { found: null, code: codes[0] || "" };
}

function activeProfileForPlan(plan) {
  const p = plan || {};
  const list = Array.isArray(cfgState.perfis) ? cfgState.perfis : [];
  const byId = list.find((x) => x.id === p.perfilId);
  if (byId) return byId;
  return pickProfileForPlan(p).found;
}

function autoSelectPlanProfile(plan) {
  if (!plan) return null;
  const codes = planAircraftCodes(plan);
  if (!codes.length) { plan.perfilId = null; plan.perfilBase = false; return null; }
  const { found, code } = pickProfileForPlan(plan);
  plan.perfilBase = !!found && code !== codes[0];
  plan.perfilId = found ? found.id : null;
  if (plan.perfilBase) showActionToast(`Usando o perfil do tipo base ${code}`, null, { duration: 3000 });
  return found;
}
// ---------- AIRAC: calendário, checagem e recarga ----------
const AIRAC_DAY_MS = 86400000;
const AIRAC_ANCHOR = new Date(2026, 0, 22); // 2601 vigente desde 22/01/2026

function fmtDateBR(d) {
  if (!d || isNaN(d.getTime())) return "";
  const p2 = (n) => String(n).padStart(2, "0");
  return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}`;
}

function airacForDate(date) {
  const d = date instanceof Date ? new Date(date.getTime()) : new Date(date);
  if (isNaN(d.getTime())) return null;
  d.setHours(0, 0, 0, 0);
  const index = Math.max(0, Math.floor((d - AIRAC_ANCHOR) / AIRAC_DAY_MS / 28));
  const start = new Date(AIRAC_ANCHOR.getTime() + index * 28 * AIRAC_DAY_MS);
  const next = new Date(start.getTime() + 28 * AIRAC_DAY_MS);
  const end = new Date(next.getTime() - AIRAC_DAY_MS);
  const yy = String(start.getFullYear()).slice(-2);
  const ordem = Math.floor((start - new Date(start.getFullYear(), 0, 1)) / AIRAC_DAY_MS / 28) + 1;
  return { cycle: yy + String(ordem).padStart(2, "0"), start, end, next };
}

function airacDatesForCycle(cycle) {
  const m = String(cycle || "").match(/^(\d{2})(\d{2})$/);
  if (!m) return null;
  const yy = 2000 + Number(m[1]);
  const ordem = Number(m[2]);
  const index = (yy - 2026) * 13 + (ordem - 1);
  const start = new Date(AIRAC_ANCHOR.getTime() + index * 28 * AIRAC_DAY_MS);
  const next = new Date(start.getTime() + 28 * AIRAC_DAY_MS);
  return { cycle: String(cycle), start, end: new Date(next.getTime() - AIRAC_DAY_MS), next };
}

class XPlaneLocalAiracProvider {
  // Ponto de extensão: getAvailableCycle()/install() ficam de fora de propósito.
  // O app não baixa dados nem guarda credenciais da Navigraph.
  constructor() { this.kind = "xplane-local"; }
  async getInstalledCycle() {
    const r = await api("/api/airac/check");
    return String((r && r.diskCycle) || "");
  }
}
const airacProvider = new XPlaneLocalAiracProvider();

function airacChipHtml(status, text) {
  const cls = status === "ok" ? "ok" : status === "missing" ? "err" : "warn";
  return `<span class="airac-chip ${cls}">${escHtml(text)}</span>`;
}

function refreshAiracCard(info) {
  const a = cfgState.airac;
  if (info) {
    a.loaded = String(info.loaded || "");
    a.disk = String(info.diskCycle || "");
    a.status = String(info.status || "unknown");
    a.info = info;
    a.checkedAt = Date.now();
  }
  const cycle = airacCycle(a.loaded) || a.disk || "";
  const dates = airacDatesForCycle(cycle);
  const main = $("cfg-airac-main");
  if (main) main.textContent = cycle ? "AIRAC " + cycle : "AIRAC --";
  const chip = $("cfg-airac-chip");
  const d = $("cfg-airac-dates");
  const src = $("cfg-airac-source");
  const note = $("cfg-airac-note");
  if (chip) {
    if (a.status === "missing" || !cycle) chip.innerHTML = airacChipHtml("missing", "Dados não encontrados");
    else if (a.status === "loading") chip.innerHTML = airacChipHtml("warn", "Novo ciclo encontrado: recarregando");
    else if (a.status === "mismatch") chip.innerHTML = airacChipHtml("warn", "Arquivos com ciclos diferentes");
    else if (a.status === "stale") chip.innerHTML = airacChipHtml("warn", `Dados vencidos (${a.disk})`);
    else if (a.status === "updated" || (a.disk && a.loaded && a.disk !== a.loaded)) chip.innerHTML = airacChipHtml("warn", `Novo ciclo encontrado: ${a.disk}`);
    else chip.innerHTML = airacChipHtml("ok", "Atualizado");
  }
  if (d) {
    d.textContent = dates
      ? `Vigente de ${fmtDateBR(dates.start)} a ${fmtDateBR(dates.end)} · próximo ciclo ${incrCycle(dates.cycle)} em ${fmtDateBR(dates.next)}`
      : "";
  }
  if (src) {
    const st = a.info && a.info.files ? a.info.files : null;
    const custom = st && st.fix ? st.fix.path : "";
    const root = custom ? custom.replace(/[\\/]Custom Data[\\/]?.*$/i, "") : "";
    const label = root ? "X-Plane 12 · Custom Data" : "caminho não configurado";
    const ago = a.checkedAt ? Math.max(0, Math.round((Date.now() - a.checkedAt) / 60000)) : 0;
    const load = "";
    src.textContent = `Lido de: ${label}${root ? " (" + root + ")" : ""} · verificado há ${ago} min${load}`;
  }
  if (note) {
    const f = (a.info && a.info.files) || {};
    const cyc = (k) => f[k] && f[k].cycle ? `${k} ${f[k].cycle}` : "";
    const list = ["fix", "nav", "awy"].map(cyc).filter(Boolean);
    const missing = Object.keys(f).filter((k) => f[k] && f[k].error);
    if (a.status === "mismatch" && list.length > 1) note.textContent = "Arquivos com ciclos diferentes: " + list.join(", ");
    else if (missing.length) note.textContent = "Arquivo ausente ou ilegível: " + f[missing[0]].path;
    else if (a.status === "stale") note.textContent = `Dados vencidos (${a.disk}); ciclo vigente ${airacForDate(new Date()).cycle}.`;
    else note.textContent = "";
  }
}

function incrCycle(cycle) {
  const m = String(cycle || "").match(/^(\d{2})(\d{2})$/);
  if (!m) return "";
  let yy = Number(m[1]), n = Number(m[2]) + 1;
  if (n > 13) { n = 1; yy += 1; }
  return String(yy).padStart(2, "0") + String(n).padStart(2, "0");
}

async function checkAirac(manual) {
  try {
    const info = await api("/api/airac/check");
    const a = cfgState.airac;
    const disk = String(info.diskCycle || "");
    const loaded = String(info.loaded || appAirac || "");
    let status = String(info.status || "unknown");
    const now = airacForDate(new Date());
    if (status === "ok" && disk && now && disk < now.cycle) status = "stale";
    if (status === "ok" && !disk) status = "missing";
    a.loaded = loaded;
    a.disk = disk;
    a.status = status;
    a.info = info;
    a.checkedAt = Date.now();
    refreshAiracCard();
    const tele = ((await api("/api/status").catch(() => ({}))) || {}).telemetry || {};
    const src = String(tele.source || "").toLowerCase();
    if (src === "msfs") {
      a.note = "O MSFS usa dados próprios; o app usa os dados do X-Plane configurados. Não é possível comparar com o MSFS.";
      const note = $("cfg-airac-note");
      if (note) note.textContent = a.note;
    }
    const shouldReload = disk && loaded && disk !== loaded &&
      (manual === true || cfgState.airacCfg.auto !== false);
    if (shouldReload) {
      await reloadNavdata("cycle", loaded, disk);
    }
    return info;
  } catch (e) {
    const a = cfgState.airac;
    a.status = "missing";
    a.checkedAt = Date.now();
    refreshAiracCard();
    return null;
  }
}

async function reloadNavdata(reason, fromCycle, toCycle) {
  const prog = $("cfg-airac-progress");
  if (prog) prog.classList.remove("hidden");
  cfgState.airac.status = "loading";
  refreshAiracCard();
  try {
    const before = fromCycle || cfgState.airac.loaded;
    await api("/api/navdata/load", { method: "POST" });
    await loadAppAirac();
    const info = await api("/api/airac/check");
    cfgState.airac.loaded = String(info.loaded || appAirac || toCycle || "");
    cfgState.airac.disk = String(info.diskCycle || toCycle || "");
    cfgState.airac.status = String(info.status || "ok");
    cfgState.airac.info = info;
    cfgState.airac.checkedAt = Date.now();
    refreshAiracCard();
    const after = cfgState.airac.loaded;
    if (toCycle || (before && after && before !== after)) {
      showActionToast(`AIRAC atualizado de ${before || "--"} para ${after || toCycle}`, null, { duration: 3500 });
    } else {
      showActionToast("Navdata recarregada", null, { duration: 2000 });
    }
    await safeFeatureAsync("revalidateAfterAirac", null,
      () => revalidatePlanAfterAirac(cfgState.airac.loaded),
      "Revalidação do plano após recarga AIRAC indisponível");
    safeFeature("refreshAfterAirac", undefined, () => refreshActivePlanTocTod(),
      "TOC/TOD indisponível após recarga AIRAC");
  } catch (e) {
    cfgState.airac.status = "missing";
    refreshAiracCard();
    showActionToast("Falha ao recarregar navdata: " + e.message, null, { duration: 3500 });
  } finally {
    if (prog) prog.classList.add("hidden");
  }
}

async function revalidatePlanAfterAirac(cycle) {
  const plan = planStore.get();
  if (!plan) return;
  const idents = [];
  const push = (v) => { const s = String(v || "").toUpperCase().replace(/[^A-Z0-9]/g, ""); if (s) idents.push(s); };
  (Array.isArray(plan.waypoints) ? plan.waypoints : []).forEach((w) => push(w && w.ident));
  ["saida", "chegada"].forEach((role) => {
    const r = plan[role] || {};
    push(r.proc && (r.proc.ident || r.proc.name));
    (Array.isArray(r.procedures) ? r.procedures : []).forEach((p) => push(p && (p.ident || p.name)));
  });
  if (!idents.length) { plan.airacMissing = null; return; }
  try {
    const res = await api("/api/navdata/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idents: [...new Set(idents)] }),
    });
    plan.airacMissing = (res && res.missing && res.missing.length)
      ? { cycle: airacCycle(cycle) || cycle, idents: res.missing } : null;
    planStore.set(plan);
    drawRouteOnRouteMap();
  } catch (e) { /* a revalidação não derruba o app */ }
}

// ---------- TOC/TOD pelo perfil de desempenho ----------
function pointAlongRoute(pts, cumulative, distance) {
  if (!pts || !pts.length) return null;
  if (distance <= 0) return { lat: Number(pts[0].lat), lon: Number(pts[0].lon) };
  for (let i = 1; i < cumulative.length; i++) {
    if (cumulative[i] >= distance) {
      const seg = cumulative[i] - cumulative[i - 1];
      const t = seg > 0 ? (distance - cumulative[i - 1]) / seg : 0;
      return {
        lat: Number(pts[i - 1].lat) + (Number(pts[i].lat) - Number(pts[i - 1].lat)) * t,
        lon: Number(pts[i - 1].lon) + (Number(pts[i].lon) - Number(pts[i - 1].lon)) * t,
      };
    }
  }
  const last = pts[pts.length - 1];
  return { lat: Number(last.lat), lon: Number(last.lon) };
}

function computeTocTod(plano, perfilAeronave) {
  const plan = plano || {};
  const perfil = perfilAeronave || activeProfileForPlan(plan);
  if (!perfil || perfil.incompleto) return null;
  const summary = ((plan.ofp || {}).summary) || {};
  const fl = numOrNull(plan.cruise_fl);
  const alt = numOrNull(summary.initial_altitude) ??
    numOrNull(plan.cruise_alt) ??
    (fl != null ? fl * 100 : null);
  const dep = plan.dep || ((plan.ofp || {}).origin || {}).icao_code || "";
  const arr = plan.arr || ((plan.ofp || {}).destination || {}).icao_code || "";
  const elevO = numOrNull(plan._elevOrigemFt) != null
    ? numOrNull(plan._elevOrigemFt)
    : numOrNull(((typeof flightCharts !== "undefined" && flightCharts.airports[dep]) || {}).elevation_ft);
  const elevD = numOrNull(plan._elevDestinoFt) != null
    ? numOrNull(plan._elevDestinoFt)
    : numOrNull(((typeof flightCharts !== "undefined" && flightCharts.airports[arr]) || {}).elevation_ft);
  const ktasUp = numOrNull(perfil.subida && perfil.subida.ktas);
  const fpmUp = numOrNull(perfil.subida && perfil.subida.fpm);
  const ktasDown = numOrNull(perfil.descida && perfil.descida.ktas);
  const fpmDown = numOrNull(perfil.descida && perfil.descida.fpm);
  const ktasCruise = numOrNull(perfil.cruzeiro && perfil.cruzeiro.ktas);
  // A elevação pode ser 0 ft (aeroportos abaixo do nível do mar); velocidades
  // e razões de subida/descida, ao contrário, precisam ser estritamente positivas.
  if (![alt, ktasUp, fpmUp, ktasDown, fpmDown, ktasCruise].every((n) => isFinite(n) && n > 0)) return null;
  if (![elevO, elevD].every((n) => isFinite(n) && n >= 0)) return null;
  const wind = numOrNull(summary.avg_wind_comp);
  const useWind = cfgState.perfisCfg.preferirTocTod !== false && isFinite(wind);
  const comp = useWind ? wind : 0; // negativo = proa
  const gsUp = Math.max(50, ktasUp + comp);
  const gsDown = Math.max(50, ktasDown + comp);
  const gsCruise = Math.max(50, ktasCruise + comp);
  const climbMin = Math.max(0, (alt - elevO) / fpmUp);
  const descentMin = Math.max(0, (alt - elevD) / fpmDown);
  const climbNm = gsUp * climbMin / 60;
  const descentNm = gsDown * descentMin / 60;
  const pts = routePointsFromPlan(plan);
  const cumulative = [0];
  for (let i = 1; i < pts.length; i++) {
    cumulative.push(cumulative[i - 1] + _haversineNm(pts[i - 1].lat, pts[i - 1].lon, pts[i].lat, pts[i].lon));
  }
  const total = cumulative[cumulative.length - 1] || 0;
  if (total <= 0) return null;
  if (climbNm + descentNm > total) {
    return {
      points: [],
      warning: `A rota não comporta subir até ${altitudeLabel(alt)} e descer com este perfil`,
      perfil, climbMin, descentMin, climbNm, descentNm, total,
    };
  }
  const tocAt = pointAlongRoute(pts, cumulative, climbNm);
  const todAt = pointAlongRoute(pts, cumulative, total - descentNm);
  const cruiseNm = Math.max(0, (total - descentNm) - climbNm);
  const cruiseMin = cruiseNm / gsCruise * 60;
  const sb = tocTodFromSimbrief(plan);
  const sbToc = sb.find((x) => x.ident === "TOC");
  const sbTod = sb.find((x) => x.ident === "TOD");
  const points = [
    { ident: "TOC", lat: tocAt.lat, lon: tocAt.lon, distance: climbNm, time: climbMin, kind: "calculated" },
    { ident: "TOD", lat: todAt.lat, lon: todAt.lon, distance: descentNm,
      time: climbMin + cruiseMin, kind: "calculated" },
  ];
  const simbriefTip = sbToc || sbTod
    ? "SimBrief: " + [sbToc ? `TOC ${fmtNumber(Math.round(Number(sbToc.distance) || 0))} NM da origem` : "",
        sbTod ? `TOD ${fmtNumber(Math.round(Number(sbTod.distance) || 0))} NM do destino` : ""].filter(Boolean).join(", ")
    : "";
  return { points, perfil, climbMin, descentMin, climbNm, descentNm, total, simbriefTip };
}

function refreshActivePlanTocTod() {
  const plan = planStore.get();
  if (!plan) return;
  planStore.set(plan);
  try { drawRouteOnRouteMap(); } catch (e) {}
}

// ---------- Ações do cartão de configuração ----------
// Lista de OFPs salvos no backend. Hoje a tela não exibe um seletor deles,
// mas o estado fica disponível para a folha de planos e não derruba o bootstrap.
async function loadSavedPlans() {
  try {
    const res = await api("/api/simbrief/plans");
    const plans = (res && Array.isArray(res.plans)) ? res.plans : [];
    state.savedPlans = plans;
    const sel = document.getElementById("sb-plans") || document.getElementById("saved-plans");
    if (sel) {
      sel.innerHTML = plans.map((p) => {
        const label = `${p.dep || "?"} → ${p.arr || "?"} · ${p.criado || p.id}`;
        return `<option value="${escHtml(p.id)}">${escHtml(label)}</option>`;
      }).join("");
    }
    return plans;
  } catch (e) {
    state.savedPlans = [];
    return [];
  }
}

async function importSimBrief() {
  const id = await getSimbriefId();
  if (!id) {
    const st = $("sb-status");
    if (st) st.innerHTML = '<span style="color:var(--warn)">Informe seu ID do SimBrief em Configurações.</span>';
    return;
  }
  const st = $("sb-status");
  if (st) st.textContent = "Consultando o SimBrief...";
  try {
    const cfg = await getSimbriefConfig();
    const sb = cfg.simbrief || {};
    const qs = sb.userid
      ? `userid=${encodeURIComponent(sb.userid)}`
      : `username=${encodeURIComponent(sb.username)}`;
    const res = await api(`/api/simbrief/import?${qs}`);
    await applyPlan(res.plan || {});
  } catch (e) {
    if (st) st.innerHTML =
      `<span style="color:var(--warn)">${e.message}. Verifique o ID e se há um OFP gerado.</span>`;
  }
}

async function applyPlan(plan) {
  plan = plan || {};
  normalizeFlightPlanShape(plan);
  plan.id = plan.id || ("sb_" + Date.now());
  plan.criado = plan.criado || new Date().toISOString();
  autoSelectPlanProfile(plan);
  // Preferir os waypoints detalhados do navlog à string de rota bruta, que
  // mistura aerovias (L980, M40, ...) com fixos de verdade.
  let routeText = "";
  if (Array.isArray(plan.waypoints) && plan.waypoints.length) {
    const ids = plan.waypoints
      .map((w) => (w && w.ident) ? String(w.ident).trim() : "")
      .filter((id) => id && !/^(TOC|TOD|TOPC|TOPD)$/i.test(id));
    const seq = [];
    if (plan.dep) seq.push(plan.dep);
    ids.forEach((id) => { if (!seq.length || seq[seq.length - 1] !== id) seq.push(id); });
    if (plan.arr && seq[seq.length - 1] !== plan.arr) seq.push(plan.arr);
    routeText = seq.join(" ");
  }
  if (!routeText) routeText = plan.route || `${plan.dep || ""} ${plan.arr || ""}`.trim();
  const input = $("route-input");
  if (input) input.value = routeText;
  const sbCard = $("sb-card");
  if (sbCard) {
    const s = (((plan.ofp || {}).summary) || {});
    const f = plan.fuel || {};
    const w = plan.weights || {};
    const t = plan.times || {};
    const fmtKg = (v) => (v == null ? "—" : fmtNumber(Math.round(Number(v))) + " kg");
    sbCard.innerHTML =
      `<div class="sb-row"><b>Rota</b> — ${escHtml(plan.dep || "?")} → ${escHtml(plan.arr || "?")}` +
      (s.route_distance ? ` · ${escHtml(s.route_distance)} NM` : "") + `</div>` +
      `<div class="sb-row"><b>Combustível</b> — block ${fmtKg(f.block_kg)} · trip ${fmtKg(f.trip_kg)} · reserva ${fmtKg(f.reserve_kg)}</div>` +
      (w.tow_kg != null ? `<div class="sb-row"><b>Pesos</b> — OEW ${fmtKg(w.oew_kg)} · TOW ${fmtKg(w.tow_kg)}</div>` : "") +
      (t.est_out || t.est_in ? `<div class="sb-row"><b>Tempos</b> — OUT ${escHtml(t.est_out || "—")} · IN ${escHtml(t.est_in || "—")}</div>` : "") +
      (plan.origin_rwy || plan.destination_rwy
        ? `<div class="sb-row"><b>Pistas</b> — origem ${escHtml(plan.origin_rwy || "—")} · destino ${escHtml(plan.destination_rwy || "—")}</div>` : "");
  }
  const saveBtn = $("sb-save");
  if (saveBtn) saveBtn.classList.remove("hidden");
  state.mapFitted = false;
  const previous = planStore.get();
  await preparePlanFlightInfo(plan);
  let removedByOfp = false;
  if (previous && previous.dep === plan.dep && previous.arr === plan.arr) {
    const sameFix = normIdent(departureFix(previous)) === normIdent(departureFix(plan));
    const keep = (role) => {
      const src = (previous[role] || {}).pista;
      if (!src) return true;
      const icao = normIcao(role === "saida" ? plan.dep : plan.arr);
      return !!runwayChip(icao, src);
    };
    const canKeep = sameFix && keep("saida") && keep("chegada");
    const hadInserted = !!(previous.saida && previous.saida.inserido) ||
      !!(previous.chegada && previous.chegada.inserido);
    plan.saida = { ...(previous.saida || plan.saida) };
    plan.chegada = { ...(previous.chegada || plan.chegada) };
    plan.cartasVoo = previous.cartasVoo || plan.cartasVoo;
    plan.cartasRemovidas = previous.cartasRemovidas || plan.cartasRemovidas;
    if (!canKeep) {
      if (hadInserted) removedByOfp = true;
      clearInsertedForRole(plan, "saida");
      clearInsertedForRole(plan, "chegada");
      ["saida", "chegada"].forEach((role) => {
        if (!keep(role)) {
          plan[role].pista = ofpRunway(plan, role);
          plan[role].pistaAliases = [plan[role].pista].filter(Boolean);
        }
      });
    }
  }
  planStore.set(plan);
  showRouteState("c");
  restorePlanRaw();
  if (removedByOfp) showActionToast("Procedimento removido: o OFP mudou", null);
  if (state.map) setTimeout(() => state.map.invalidateSize(), 150);
}

async function saveCurrentPlan() {
  if (!state.currentPlan) return;
  try {
    const exported = JSON.parse(JSON.stringify(state.currentPlan));
    delete exported.ui; // preferência local de UI: nunca vai na exportação
    await api("/api/simbrief/plans", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plan: exported }),
    });
    const status = $("sb-plans-status");
    if (status) status.innerHTML = "<b>OFP salvo</b>";
    setTimeout(() => { if (status) status.textContent = ""; }, 3000);
    showActionToast("OFP salvo", null, { duration: 1800 });
  } catch (e) {
    showActionToast("Erro ao salvar OFP: " + e.message, null, { duration: 3000 });
  }
}

function initActions() {
  const _pb = $("plan-btn"); if (_pb) _pb.onclick = null;
  if ($("clear-btn")) $("clear-btn").onclick = () => {
    $("route-input").value = ""; $("legs").innerHTML = ""; $("route-summary").innerHTML = "";
  };
  if ($("chart-btn")) $("chart-btn").onclick = loadCharts;
  const sbBtn = $("sb-btn"); if (sbBtn) sbBtn.onclick = importSimBrief;
  const sbSave = $("sb-save"); if (sbSave) sbSave.onclick = saveCurrentPlan;

  if ($("source-select")) $("source-select").onchange = changeSource;
  if ($("cfg-save")) $("cfg-save").onclick = saveConfig;
  if ($("cfg-discard")) $("cfg-discard").onclick = discardConfig;
  if ($("cfg-perfis-link")) $("cfg-perfis-link").onclick = renderPerfisSheet;
  if ($("cfg-airac-check")) $("cfg-airac-check").onclick = () => checkAirac(true);
  if ($("cfg-airac-reload")) $("cfg-airac-reload").onclick = () => reloadNavdata("manual");
  if ($("cfg-detect")) $("cfg-detect").onclick = async () => {
    const r = await api("/api/airac/discover");
    if (r && r.found) {
      if ($("n-root")) $("n-root").value = r.xplane_root || "";
      if ($("n-custom")) $("n-custom").value = r.custom_data_path || "";
      if ($("n-apt")) $("n-apt").value = r.apt_dat_path || "";
      cfgValidate(true);
      cfgSetDirty(true);
      showActionToast("Caminhos do X-Plane detectados", null, { duration: 2000 });
    } else {
      showActionToast("X-Plane 12 não encontrado automaticamente", null, { duration: 3000 });
    }
  };
  if ($("cfg-navigraph")) $("cfg-navigraph").onclick = () =>
    window.open("https://navigraph.com", "_blank", "noopener,noreferrer");
  if ($("cfg-copy-diag")) $("cfg-copy-diag").onclick = async () => {
    try {
      const st = await api("/api/status");
      const txt = JSON.stringify(st, null, 2);
      if (navigator.clipboard && navigator.clipboard.writeText) await navigator.clipboard.writeText(txt);
      else {
        const ta = document.createElement("textarea");
        ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); } catch (e) {}
        ta.remove();
      }
      showActionToast("Diagnóstico copiado", null, { duration: 1800 });
    } catch (e) { showActionToast("Não foi possível copiar o diagnóstico", null, { duration: 2500 }); }
  };

  const rl = $("rail-labels");
  if (rl) {
    try { rl.checked = (localStorage.getItem("railLabels") !== "0"); } catch (e) {}
    const apply = () => {
      const rail = document.querySelector(".rail");
      if (rail) rail.classList.toggle("compact", !rl.checked);
      try { localStorage.setItem("railLabels", rl.checked ? "1" : "0"); } catch (e) {}
    };
    rl.onchange = apply;
    apply();
  }

  initAircraftPicker();
  bindConfigDirtyWatch();
  bindProfileSheetActions();
  bindOfpSheetActions();

  // Saída da tela com alterações: diálogo do app ( nunca confirm() do navegador ).
  document.addEventListener("click", (e) => {
    if (!cfgState.dirty || routeFromHash() !== "settings") return;
    const el = e.target && e.target.closest
      ? e.target.closest(".rail-btn, .side-btn, .tile, .app-icon, .back-btn, #cfg-back, [data-route]") : null;
    if (!el || el.id === "cfg-perfis-link" || el.closest("#ofp-sheet") || el.closest("#app-dialog")) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    cfgConfirmLeave(el.dataset.route || el.getAttribute("href") || "#/");
  }, true);
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && String(e.key || "").toLowerCase() === "s") {
      e.preventDefault();
      e.stopImmediatePropagation();
      saveConfig();
      return;
    }
    if (e.key === "Escape" && cfgState.dirty && routeFromHash() === "settings" && !ofpSheetOpen) {
      e.preventDefault();
      e.stopImmediatePropagation();
      cfgConfirmLeave("#/");
    }
  }, true);
}

const ROUTE_MAP = {
  "#/": "launcher",
  "#/pesquisar": "charts",
  "#/plano-voo": "route",
  "#/dados-voo": "instr",
  "#/config": "settings",
  "#/mapa": "map",
};

function routeFromHash() {
  const h = (location.hash || "#/").toLowerCase();
  return ROUTE_MAP[h] || "launcher";
}

function navigate(route) {
  const doNav = () => { location.hash = route; setTab(routeFromHash()); };
  if (document.startViewTransition && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    try { document.startViewTransition(doNav); } catch (e) { doNav(); }
  } else {
    doNav();
  }
}

function initA11y() {
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (closePlanClearDialog()) { e.preventDefault(); return; }
      const ofpModal = document.getElementById("plan-ofp-modal");
      if (ofpModal && !ofpModal.classList.contains("hidden")) {
        ofpModal.classList.add("hidden");
        e.preventDefault();
        return;
      }
      const colMenu = document.getElementById("route-columns-menu");
      if (colMenu && !colMenu.classList.contains("hidden")) {
        colMenu.classList.add("hidden");
        e.preventDefault();
        return;
      }
      const planMenu = document.getElementById("plan-context-menu");
      if (planMenu && !planMenu.classList.contains("hidden")) {
        hidePlanContextMenu();
        e.preventDefault();
        return;
      }
      if (closePlanAirportLists()) { e.preventDefault(); return; }
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" ||
          (e.target && e.target.isContentEditable)) {
        e.preventDefault();
        e.target.blur();
        return;
      }
      // Esc nunca navega: use o botão Voltar da interface.
      return;
    }
    const rail = document.querySelector(".rail");
    if (!rail || getComputedStyle(rail).display === "none") return;
    const btns = Array.from(rail.querySelectorAll(".rail-btn"));
    const idx = btns.findIndex((b) => b === document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowRight") {
      if (idx >= 0) { e.preventDefault(); btns[(idx + 1) % btns.length].focus(); }
    } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
      if (idx >= 0) { e.preventDefault(); btns[(idx - 1 + btns.length) % btns.length].focus(); }
    }
  });
}

function initRouting() {
  document.querySelectorAll(".app-icon, .back-btn, .rail-btn").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      const r = el.dataset.route || el.getAttribute("href");
      if (r) navigate(r);
    });
  });
  window.addEventListener("hashchange", () => setTab(routeFromHash()));
  setTab(routeFromHash());
}

// ---------- Monitor (Etapa 3) ----------
const MONITOR_DEFAULT_PROFILE = {
  "perfilAtivo": "Cruzeiro",
  "perfis": {
    "Cruzeiro": {
      "layout": "2x2",
      "slots": [
        {"id":1,"paginas":["pfd","combustivel","sistemas"]},
        {"id":2,"paginas":["carta-aproximacao","carta-aeroporto"]},
        {"id":3,"paginas":["mapa","perfil-vertical"]},
        {"id":4,"paginas":["metar-origem","metar-destino","taf"]}
      ]
    }
  }
};

const MONITOR_WIDGETS = {
  "mapa": { id: "mapa", titulo: "MAPA", interactive: true, fundo: "#0a111c" },
  "carta-aproximacao": { id: "carta-aproximacao", titulo: "CARTA APROXIMAÇÃO", interactive: true, fundo: "#fff" },
  "carta-aeroporto": { id: "carta-aeroporto", titulo: "CARTA AEROPORTO", interactive: true, fundo: "#fff" },
  "pfd": { id: "pfd", titulo: "PFD", interactive: false, fundo: "#000" },
  "telemetria": { id: "telemetria", titulo: "TELEMETRIA", interactive: false, fundo: "#121b2a" },
  "combustivel": { id: "combustivel", titulo: "COMBUSTÍVEL", interactive: false, fundo: "#182335" },
  "sistemas": { id: "sistemas", titulo: "SISTEMAS", interactive: false, fundo: "#182335" },
  "perfil-vertical": { id: "perfil-vertical", titulo: "PERFIL VERTICAL", interactive: false, fundo: "#121b2a" },
  "metar-origem": { id: "metar-origem", titulo: "METAR ORIGEM", interactive: false, fundo: "#0d1b2a" },
  "metar-destino": { id: "metar-destino", titulo: "METAR DESTINO", interactive: false, fundo: "#0d1b2a" },
  "taf": { id: "taf", titulo: "TAF", interactive: false, fundo: "#0d1b2a" },
};

function monitorLoadProfile() {
  try {
    const raw = localStorage.getItem("simnav.monitor.v1");
    if (raw) {
      const p = JSON.parse(raw);
      if (p && p.perfis) return p;
    }
  } catch (e) {}
  const p = JSON.parse(JSON.stringify(MONITOR_DEFAULT_PROFILE));
  try { localStorage.setItem("simnav.monitor.v1", JSON.stringify(p)); } catch (e) {}
  return p;
}

const monitorState = {
  profile: null,
  slots: [],
  maps: {},
  observers: [],
  mounted: false,
  clockTimer: null,
};

function monitorWidgetDef(id) {
  return MONITOR_WIDGETS[id] || { id: id, titulo: String(id).toUpperCase(), interactive: false, fundo: "#182335" };
}

function monitorDataInstances(ids) {
  const want = !ids ? null : (ids instanceof Set ? ids : new Set([].concat(ids)));
  const out = [];
  (monitorState.slots || []).forEach((s) => {
    (s.pageEls || []).forEach((page) => {
      const inst = page && page._inst;
      if (!inst) return;
      if (want && !want.has(inst.id)) return;
      out.push(inst);
    });
  });
  return out;
}

function monitorNoData(text) {
  return `<div class="mw-placeholder-col"><div class="mw-ph-val">--</div><div class="mw-ph-msg">${escHtml(text || "sem dados")}</div></div>`;
}

function monitorRows(rows) {
  const body = (rows || []).map((r) => {
    if (r && r.pre) {
      return `<div class="mw-row mw-row--block"><span class="mw-row__label">${escHtml(r.label || "")}</span><pre class="mw-pre">${escHtml(r.value || "")}</pre></div>`;
    }
    return `<div class="mw-row"><span class="mw-row__label">${escHtml(r.label || "")}</span><span class="mw-row__value">${escHtml(r.value == null || r.value === "" ? "--" : String(r.value))}</span></div>`;
  }).join("");
  return `<div class="mw-rows">${body || monitorNoData("sem dados")}</div>`;
}

function monitorTelemetryAvailable() {
  const s = state.lastTelemetry;
  return !!(s && typeof s === "object" && state.telemetrySeenAt);
}

function monitorEnduranceFromTelemetry(s) {
  const fuel = s && s.fuel_total_kg;
  const ff = s && s.fuel_flow_kg_h;
  const gs = s && s.groundspeed_kt;
  const hasFuel = fuel !== null && fuel !== undefined && !Number.isNaN(Number(fuel));
  const hasFF = ff !== null && ff !== undefined && Number(ff) > 0;
  let minutes = null;
  let range = null;
  if (hasFuel && hasFF) {
    minutes = (Number(fuel) / Number(ff)) * 60;
    if (gs && Number(gs) > 0) range = (minutes / 60) * Number(gs);
  }
  return { minutes, range };
}

function monitorRenderTelemetryWidget(inst) {
  if (!monitorTelemetryAvailable()) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const s = state.lastTelemetry || {};
  const rows = [
    { label: "Altitude", value: s.altitude_msl_ft == null ? null : fmt(s.altitude_msl_ft, 0) + " ft" },
    { label: "Vel. solo", value: s.groundspeed_kt == null ? null : fmt(s.groundspeed_kt, 0) + " kt" },
    { label: "IAS", value: s.indicated_airspeed_kt == null ? null : fmt(s.indicated_airspeed_kt, 0) + " kt" },
    { label: "Proa mag.", value: s.heading_mag_deg == null ? null : fmt(s.heading_mag_deg, 0) + "°" },
    { label: "Rota", value: s.track_deg == null ? null : fmt(s.track_deg, 0) + "°" },
    { label: "VS", value: s.vertical_speed_fpm == null ? null : fmtVerticalSpeed(s.vertical_speed_fpm) + " ft/min" },
  ];
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderPfdWidget(inst) {
  if (!monitorTelemetryAvailable()) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const s = state.lastTelemetry || {};
  const rows = [
    { label: "IAS", value: s.indicated_airspeed_kt == null ? null : fmt(s.indicated_airspeed_kt, 0) + " kt" },
    { label: "Altitude", value: s.altitude_msl_ft == null ? null : fmt(s.altitude_msl_ft, 0) + " ft" },
    { label: "Proa", value: s.heading_mag_deg == null ? null : fmt(s.heading_mag_deg, 0) + "°" },
    { label: "VS", value: s.vertical_speed_fpm == null ? null : fmtVerticalSpeed(s.vertical_speed_fpm) + " ft/min" },
    { label: "GS", value: s.groundspeed_kt == null ? null : fmt(s.groundspeed_kt, 0) + " kt" },
  ];
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderCombustivelWidget(inst) {
  const s = state.lastTelemetry || {};
  const plan = planStore.get();
  const hasTel = monitorTelemetryAvailable();
  const ofpFuel = plan && plan.ofp && plan.ofp.fuel ? plan.ofp.fuel : null;
  const end = hasTel ? monitorEnduranceFromTelemetry(s) : { minutes: null, range: null };
  const rows = [];
  if (hasTel && s.fuel_total_kg != null) rows.push({ label: "A bordo", value: fmt(s.fuel_total_kg, 0) + " kg" });
  if (hasTel && s.fuel_flow_kg_h != null) rows.push({ label: "Consumo", value: fmt(s.fuel_flow_kg_h, 0) + " kg/h" });
  if (end.minutes != null) rows.push({ label: "Autonomia", value: fmt(end.minutes, 0) + " min" });
  if (end.range != null) rows.push({ label: "Alcance", value: fmt(end.range, 0) + " nm" });
  if (!rows.length && ofpFuel) {
    if (ofpFuel.plan_ramp != null) rows.push({ label: "Comb. rampa (OFP)", value: fmtNumber(ofpFuel.plan_ramp) });
    if (ofpFuel.plan_takeoff != null) rows.push({ label: "Comb. decol. (OFP)", value: fmtNumber(ofpFuel.plan_takeoff) });
    if (ofpFuel.enroute_burn != null) rows.push({ label: "Queima rota (OFP)", value: fmtNumber(ofpFuel.enroute_burn) });
  }
  if (!rows.length) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderSistemasWidget(inst) {
  if (!monitorTelemetryAvailable()) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const s = state.lastTelemetry || {};
  const rows = [
    { label: "Conexão", value: s.connected ? "Conectado" : "Desconectado" },
    { label: "Fase", value: s.on_ground == null ? null : (s.on_ground ? "No solo" : "Em voo") },
    { label: "OAT", value: s.outside_temp_c == null ? null : fmt(s.outside_temp_c, 0) + " °C" },
    { label: "QNH", value: s.qnh_hpa == null ? null : fmt(s.qnh_hpa, 0) + " hPa" },
  ];
  if (s.autopilot_master != null) rows.push({ label: "Piloto auto.", value: s.autopilot_master ? "Ativo" : "Inativo" });
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderMetarWidget(inst, role) {
  const plan = planStore.get();
  if (!plan) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const icao = planRoleIcao(plan, role);
  if (!icao) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const info = airportInfoFor(plan, role, icao);
  const raw = info && info.weather && info.weather.metar ? String(info.weather.metar.raw || "").trim() : "";
  if (!raw) { inst.body.innerHTML = monitorNoData("sem METAR"); return; }
  inst.body.innerHTML = `<div class="mw-rows"><div class="mw-row mw-row--block"><span class="mw-row__label">${escHtml(icao)}</span><pre class="mw-pre">${escHtml(raw)}</pre></div></div>`;
}

function monitorRenderTafWidget(inst) {
  const plan = planStore.get();
  if (!plan) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const parts = [
    { role: "saida", label: "Origem" },
    { role: "chegada", label: "Destino" },
    { role: "alternativa", label: "Alternativa" },
  ];
  const rows = [];
  parts.forEach((p) => {
    const icao = planRoleIcao(plan, p.role);
    if (!icao) return;
    const info = airportInfoFor(plan, p.role, icao);
    const raw = info && info.weather && info.weather.taf ? String(info.weather.taf.raw || "").trim() : "";
    if (raw) rows.push({ label: p.label + " " + icao, value: raw, pre: true });
  });
  if (!rows.length) { inst.body.innerHTML = monitorNoData("sem TAF"); return; }
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderPlanoResumoWidget(inst) {
  const plan = planStore.get();
  if (!plan) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const dep = String(plan.dep || (plan.ofp && plan.ofp.origin && plan.ofp.origin.icao) || "").toUpperCase();
  const arr = String(plan.arr || (plan.ofp && plan.ofp.destination && plan.ofp.destination.icao) || "").toUpperCase();
  if (!dep && !arr) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const s = (plan.ofp && plan.ofp.summary) || {};
  const fuel = (plan.ofp && plan.ofp.fuel) || {};
  const rows = [
    { label: "Rota", value: dep && arr ? dep + " → " + arr : (dep || arr) },
  ];
  if (plan.flight_number) rows.push({ label: "Voo", value: String(plan.flight_number) });
  if (plan.aircraft_icao || (plan.ofp && plan.ofp.aircraft && plan.ofp.aircraft.icao_code)) {
    rows.push({ label: "Aeronave", value: String(plan.aircraft_icao || (plan.ofp.aircraft && plan.ofp.aircraft.icao_code) || "") });
  }
  if (s.time_enroute) rows.push({ label: "Tempo", value: String(s.time_enroute) });
  if (s.route_distance) rows.push({ label: "Distância", value: String(s.route_distance) });
  if (fuel.plan_ramp != null) rows.push({ label: "Comb. rampa", value: fmtNumber(fuel.plan_ramp) });
  inst.body.innerHTML = monitorRows(rows);
}

function monitorRenderPerfilVerticalWidget(inst) {
  const plan = planStore.get();
  if (!plan) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const result = state.terrain && state.terrain.result;
  if (!state.terrain || !state.terrain.enabled || state.terrain.pending || !result || !result.available || !Array.isArray(result.legs) || !result.legs.length) {
    inst.body.innerHTML = monitorNoData(state.terrain && state.terrain.pending ? "analisando relevo..." : "sem dados");
    return;
  }
  const valid = result.legs.map((leg, i) => ({ ...leg, index: Number(leg.index ?? i) }))
    .filter((leg) => Number(leg.distance_nm) > 0 && leg.max_elev_ft != null && isFinite(Number(leg.max_elev_ft)));
  if (!valid.length) { inst.body.innerHTML = monitorNoData("sem dados"); return; }
  const W = 720, H = 140, left = 36, right = 12, top = 10, bottom = 22;
  let cum = 0;
  const legs = valid.map((leg) => { cum += Number(leg.distance_nm); return { ...leg, endNm: cum }; });
  const total = Math.max(cum, 1);
  const suggestedFt = result.suggested_fl ? Number(result.suggested_fl) * 100 : 0;
  const maxFt = Math.max(1000, suggestedFt, ...legs.map((leg) => Number(leg.max_elev_ft))) * 1.08;
  const x = (nm) => left + (nm / total) * (W - left - right);
  const y = (ft) => H - bottom - (Number(ft) / maxFt) * (H - top - bottom);
  const line = [[x(0), y(legs[0].max_elev_ft)]]
    .concat(legs.map((leg) => [x(leg.endNm), y(leg.max_elev_ft)]))
    .map((point) => point.map((n) => n.toFixed(1)).join(",")).join(" ");
  const area = `M ${x(0).toFixed(1)} ${(H - bottom).toFixed(1)} L ` +
    line.split(" ").join(" L ") + ` L ${x(total).toFixed(1)} ${(H - bottom).toFixed(1)} Z`;
  const grid = [0, maxFt / 2, maxFt].map((ft) =>
    `<line x1="${left}" y1="${y(ft).toFixed(1)}" x2="${W - right}" y2="${y(ft).toFixed(1)}" stroke="#243247" stroke-width="1"/>` +
    `<text x="${left - 4}" y="${(y(ft) + 3).toFixed(1)}" text-anchor="end" fill="#8a9bb3" font-size="9">${Math.round(ft / 100)}</text>`
  ).join("");
  const suggested = suggestedFt
    ? `<line x1="${left}" y1="${y(suggestedFt).toFixed(1)}" x2="${W - right}" y2="${y(suggestedFt).toFixed(1)}" stroke="#f87171" stroke-width="1.4" stroke-dasharray="5 4"/>`
    : "";
  const peaks = legs.map((leg) => `<circle cx="${x(leg.endNm).toFixed(1)}" cy="${y(leg.max_elev_ft).toFixed(1)}" r="2.5" fill="#fbbf24"/>`).join("");
  const svg = `<svg class="mw-profile-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" aria-label="Perfil vertical">${grid}<path d="${area}" fill="rgba(45,212,191,.13)"/><polyline points="${line}" fill="none" stroke="#2dd4bf" stroke-width="2"/>${peaks}${suggested}</svg>`;
  const note = result.suggested_fl ? `<div class="mw-profile-note">Sugestão FL${pad3(result.suggested_fl)}</div>` : "";
  inst.body.innerHTML = `<div class="mw-profile">${svg}${note}</div>`;
}

function monitorRenderRelogioWidget(inst) {
  const now = new Date();
  const p2 = (n) => String(n).padStart(2, "0");
  const utc = `${p2(now.getUTCHours())}:${p2(now.getUTCMinutes())}:${p2(now.getUTCSeconds())} UTC`;
  const loc = `${p2(now.getHours())}:${p2(now.getMinutes())}:${p2(now.getSeconds())} local`;
  inst.body.innerHTML = `<div class="mw-clock"><div class="mw-clock__utc">${escHtml(utc)}</div><div class="mw-clock__local">${escHtml(loc)}</div></div>`;
}

function monitorRenderDataWidget(inst) {
  if (!inst || !inst.body) return;
  switch (inst.id) {
    case "telemetria": return monitorRenderTelemetryWidget(inst);
    case "pfd": return monitorRenderPfdWidget(inst);
    case "combustivel": return monitorRenderCombustivelWidget(inst);
    case "sistemas": return monitorRenderSistemasWidget(inst);
    case "metar-origem": return monitorRenderMetarWidget(inst, "saida");
    case "metar-destino": return monitorRenderMetarWidget(inst, "chegada");
    case "taf": return monitorRenderTafWidget(inst);
    case "plano-resumo": return monitorRenderPlanoResumoWidget(inst);
    case "perfil-vertical": return monitorRenderPerfilVerticalWidget(inst);
    case "relogio": return monitorRenderRelogioWidget(inst);
    default: return;
  }
}

function monitorRefreshDataWidgets(ids) {
  monitorDataInstances(ids).forEach((inst) => {
    try { monitorRenderDataWidget(inst); } catch (e) { /* widget de dados */ }
  });
}

function monitorStartClock() {
  if (monitorState.clockTimer) return;
  monitorState.clockTimer = setInterval(() => {
    monitorRefreshDataWidgets(["relogio"]);
  }, 1000);
}

function monitorCreateWidget(widgetId, container) {
  const def = monitorWidgetDef(widgetId);
  container.style.background = def.fundo || "#121b2a";
  container.style.position = "relative";
  container.style.width = "100%";
  container.style.height = "100%";
  container.innerHTML = "";
  const title = document.createElement("div");
  title.className = "mw-title";
  title.textContent = def.titulo;
  container.appendChild(title);
  const body = document.createElement("div");
  body.className = "mw-body";
  container.appendChild(body);

  const inst = { id: widgetId, def, container, body, map: null, ro: null, mounted: true };

  if (widgetId === "carta-aproximacao" || widgetId === "carta-aeroporto") {
    renderMonitorChartWidget(inst);
  }

  if (widgetId === "mapa") {
    const mapDiv = document.createElement("div");
    mapDiv.className = "mw-map";
    mapDiv.style.width = "100%";
    mapDiv.style.height = "100%";
    body.appendChild(mapDiv);
    const mounted = mountRouteMap(mapDiv, { interactive: true, crosshair: false });
    if (mounted) {
      inst.map = mounted.map;
      inst.routeLayer = mounted.layer;
      inst.destroyMap = mounted.destroy;
      monitorState.maps[widgetId] = mounted.map;
      monitorDrawRoute(mounted.map, mounted.layer);
    } else {
      body.innerHTML = '<div class="mw-placeholder">Mapa indisponível</div>';
    }
  } else if (widgetId === "carta-aproximacao" || widgetId === "carta-aeroporto") {
    // Preenchido por renderMonitorChartWidget com a carta escolhida no plano.
  } else {
    monitorRenderDataWidget(inst);
  }

  if (typeof ResizeObserver !== "undefined") {
    const ro = new ResizeObserver(() => {
      if (inst.map) { try { inst.map.invalidateSize(); } catch (e) {} }
    });
    ro.observe(container);
    inst.ro = ro;
    monitorState.observers.push(ro);
  }
  return inst;
}

function monitorDrawRoute(m, rl) {
  if (!m || !rl) return;
  const plan = (typeof planStore !== "undefined" && planStore.get) ? planStore.get() : state.currentPlan;
  rl.clearLayers();
  if (!plan) {
    m.setView([50, 10], 5);
    return;
  }
  // O Monitor e o espelho usam o mesmo normalizador de pontos e o mesmo
  // algoritmo/paleta do plano manual e do plano SimBrief.
  const pts = RouteStyle.pointsFromPlan(plan, true);
  if (pts.length < 2) {
    m.setView([50, 10], 5);
    return;
  }
  drawRoute(pts, {
    map: m, layer: rl, plan, planStyle: true, variant: "monitor",
    tocTod: activeTocTod(plan).points,
    fit: RouteStyle.fitOptions.monitor,
  });
}

function monitorMount() {
  const container = document.getElementById("monitor");
  if (!container || monitorState.mounted) return;
  monitorState.mounted = true;
  monitorState.profile = monitorLoadProfile();
  const profile = monitorState.profile.perfis[monitorState.profile.perfilAtivo];
  const slots = (profile && profile.slots) || [];
  container.innerHTML = "";
  container.className = "monitor";
  monitorState.slots = [];

  slots.forEach((slot) => {
    const slotEl = document.createElement("div");
    slotEl.className = "monitor-slot";
    slotEl.dataset.slotId = slot.id;

    const header = document.createElement("div");
    header.className = "slot-header";
    const titlePill = document.createElement("div");
    titlePill.className = "slot-title";
    const firstPage = (slot.paginas || [])[0] || "";
    titlePill.textContent = monitorWidgetDef(firstPage).titulo;
    header.appendChild(titlePill);
    const expandBtn = document.createElement("button");
    expandBtn.className = "slot-expand";
    expandBtn.title = "Expandir";
    expandBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>';
    header.appendChild(expandBtn);
    slotEl.appendChild(header);

    const pager = document.createElement("div");
    pager.className = "pager";
    const pages = slot.paginas || [];
    const pageEls = [];
    pages.forEach((wid, pi) => {
      const page = document.createElement("div");
      page.className = "page";
      page.dataset.widget = wid;
      page.dataset.pageIndex = pi;
      if (pi === 0) {
        const inst = monitorCreateWidget(wid, page);
        page._inst = inst;
      }
      pager.appendChild(page);
      pageEls.push(page);
    });
    slotEl.appendChild(pager);

    const dots = document.createElement("div");
    dots.className = "slot-dots";
    if (pages.length > 1) {
      pages.forEach((wid, pi) => {
        const dot = document.createElement("button");
        dot.className = "slot-dot" + (pi === 0 ? " active" : "");
        dot.dataset.page = pi;
        dot.addEventListener("click", (e) => {
          e.stopPropagation();
          pager.scrollTo({ left: pi * pager.clientWidth, behavior: "smooth" });
        });
        dots.appendChild(dot);
      });
    }
    slotEl.appendChild(dots);

    const slotState = { id: slot.id, paginas: pages, currentPage: 0, expanded: false, expandBtn, titlePill, pager, dots, slotEl, pageEls };
    monitorState.slots.push(slotState);

    let scrollTimer = null;
    pager.addEventListener("scroll", () => {
      if (scrollTimer) return;
      scrollTimer = setTimeout(() => {
        scrollTimer = null;
        const idx = Math.round(pager.scrollLeft / Math.max(1, pager.clientWidth));
        if (idx !== slotState.currentPage && idx >= 0 && idx < pages.length) {
          slotState.currentPage = idx;
          titlePill.textContent = monitorWidgetDef(pages[idx]).titulo;
          dots.querySelectorAll(".slot-dot").forEach((d, i) => d.classList.toggle("active", i === idx));
          const page = pageEls[idx];
          if (page && !page._inst) {
            page._inst = monitorCreateWidget(pages[idx], page);
          }
          if (idx + 1 < pages.length && pageEls[idx + 1] && !pageEls[idx + 1]._inst) {
            pageEls[idx + 1]._inst = monitorCreateWidget(pages[idx + 1], pageEls[idx + 1]);
          }
        }
      }, 80);
    });

    function toggleExpand() {
      slotState.expanded = !slotState.expanded;
      if (slotState.expanded) {
        slotEl.classList.add("expanded");
        expandBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3H3v6M15 21h6v-6M3 3l7 7M21 21l-7-7"/></svg>'; expandBtn.title = "Recolher";
        monitorState.slots.forEach((s) => { if (s !== slotState) s.slotEl.classList.add("hidden-slot"); });
        const wid = pages[slotState.currentPage];
        const def = monitorWidgetDef(wid);
        if (def.interactive) {
          pager.style.overflowX = "hidden";
          monitorEnsureNavButtons(slotEl, pager, slotState);
        } else {
          pager.style.overflowX = "auto";
          monitorRemoveNavButtons(slotEl);
        }
        monitorSetInteractive(slotEl, true);
      } else {
        slotEl.classList.remove("expanded");
        expandBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>'; expandBtn.title = "Expandir";
        monitorState.slots.forEach((s) => s.slotEl.classList.remove("hidden-slot"));
        pager.style.overflowX = "auto";
        monitorRemoveNavButtons(slotEl);
        monitorSetInteractive(slotEl, false);
      }
      setTimeout(() => {
        monitorState.slots.forEach((s) => {
          s.pageEls.forEach((pg) => {
            if (pg._inst && pg._inst.map) try { pg._inst.map.invalidateSize(); } catch (e) {}
          });
        });
      }, 260);
    }

    let downX = 0, downY = 0, downT = 0, moved = false;
    slotEl.addEventListener("pointerdown", (e) => { downX = e.clientX; downY = e.clientY; downT = Date.now(); moved = false; });
    slotEl.addEventListener("pointermove", (e) => { if (Math.hypot(e.clientX - downX, e.clientY - downY) > 8) moved = true; });
    slotEl.addEventListener("pointerup", (e) => {
      const dur = Date.now() - downT;
      if (moved || dur > 400) return;
      if (e.target && e.target.closest && (e.target.closest("button") || e.target.closest(".pager"))) {
        if (e.target.classList && e.target.classList.contains("slot-dot")) return;
        if (e.target.closest(".slot-expand")) return;
        if (e.target.closest(".slot-nav")) return;
      }
      toggleExpand();
    });
    expandBtn.addEventListener("click", (e) => { e.stopPropagation(); toggleExpand(); });

    slotEl.tabIndex = 0;
    slotEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggleExpand(); }
      else if (e.key === "ArrowLeft") {
        if (slotState.currentPage > 0) pager.scrollTo({ left: (slotState.currentPage - 1) * pager.clientWidth, behavior: "smooth" });
      } else if (e.key === "ArrowRight") {
        if (slotState.currentPage < pages.length - 1) pager.scrollTo({ left: (slotState.currentPage + 1) * pager.clientWidth, behavior: "smooth" });
      }
    });

    container.appendChild(slotEl);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      monitorState.slots.forEach((s) => {
        if (s.expanded) {
          s.expanded = false;
          s.slotEl.classList.remove("expanded");
          s.expandBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>'; s.expandBtn.title = "Expandir";
          monitorState.slots.forEach((x) => x.slotEl.classList.remove("hidden-slot"));
          s.pager.style.overflowX = "auto";
          monitorRemoveNavButtons(s.slotEl);
          monitorSetInteractive(s.slotEl, false);
        }
      });
    }
  });

}

function monitorSetInteractive(slotEl, on) {
  const mapEl = slotEl.querySelector(".mw-map");
  if (mapEl) mapEl.style.pointerEvents = on ? "auto" : "none";
}

function monitorEnsureNavButtons(slotEl, pager, slotState) {
  if (slotEl.querySelector(".slot-nav")) return;
  const pages = slotState.paginas || [];
  if (pages.length <= 1) return;
  const left = document.createElement("button");
  left.className = "slot-nav slot-nav-left";
  left.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6"/></svg>';
  left.addEventListener("click", (e) => { e.stopPropagation(); if (slotState.currentPage > 0) pager.scrollTo({ left: (slotState.currentPage - 1) * pager.clientWidth, behavior: "smooth" }); });
  const right = document.createElement("button");
  right.className = "slot-nav slot-nav-right";
  right.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>';
  right.addEventListener("click", (e) => { e.stopPropagation(); if (slotState.currentPage < pages.length - 1) pager.scrollTo({ left: (slotState.currentPage + 1) * pager.clientWidth, behavior: "smooth" }); });
  slotEl.appendChild(left);
  slotEl.appendChild(right);
}

function monitorRemoveNavButtons(slotEl) {
  slotEl.querySelectorAll(".slot-nav").forEach((el) => el.remove());
}

function monitorShow() {
  if (!monitorState.mounted) monitorMount();
  monitorState.slots.forEach((s) => {
    const idx = s.currentPage || 0;
    const pages = s.pageEls || Array.from(s.pager.querySelectorAll(".page"));
    s.pageEls = pages;
    const page = pages[idx];
    if (page && !page._inst) page._inst = monitorCreateWidget(s.paginas[idx], page);
    if (page && page._inst && page._inst.map) try { page._inst.map.invalidateSize(); } catch (e) {}
  });
  monitorRefreshDataWidgets();
  monitorStartClock();
}

// ---------- Monitor Etapa 4 ----------
const MONITOR_WIDGET_CATALOG = [
  {id:"pfd", titulo:"PFD", desc:"Horizonte artificial e velocidades", interactive:false},
  {id:"telemetria", titulo:"Telemetria", desc:"Altitude, velocidade, rumo, VS", interactive:false},
  {id:"combustivel", titulo:"Combustível", desc:"Combustível e autonomia", interactive:false},
  {id:"sistemas", titulo:"Sistemas", desc:"Status dos sistemas", interactive:false},
  {id:"mapa", titulo:"Mapa", desc:"Mapa com rota", interactive:true},
  {id:"perfil-vertical", titulo:"Perfil vertical", desc:"Perfil da rota", interactive:false},
  {id:"carta-aproximacao", titulo:"Carta de aproximação", desc:"Carta IAC", interactive:true},
  {id:"carta-aeroporto", titulo:"Carta do aeroporto", desc:"Carta ADC", interactive:true},
  {id:"metar-origem", titulo:"METAR origem", desc:"METAR da origem", interactive:false},
  {id:"metar-destino", titulo:"METAR destino", desc:"METAR do destino", interactive:false},
  {id:"taf", titulo:"TAF", desc:"TAF", interactive:false},
  {id:"plano-resumo", titulo:"Resumo do plano", desc:"Resumo do plano de voo", interactive:false},
  {id:"relogio", titulo:"Relógio", desc:"Relógio", interactive:false},
];

if (!MONITOR_WIDGETS["plano-resumo"]) MONITOR_WIDGETS["plano-resumo"] = {id:"plano-resumo", titulo:"RESUMO DO PLANO", interactive:false, fundo:"#121b2a"};
if (!MONITOR_WIDGETS["relogio"]) MONITOR_WIDGETS["relogio"] = {id:"relogio", titulo:"RELÓGIO", interactive:false, fundo:"#121b2a"};

monitorState.editMode = false;
monitorState.selectedSlot = 0;
monitorState.saveTimer = null;

function monitorSave() {
  if (monitorState.saveTimer) clearTimeout(monitorState.saveTimer);
  monitorState.saveTimer = setTimeout(() => {
    try {
      const profile = monitorState.profile.perfis[monitorState.profile.perfilAtivo];
      // save slot page indices
      const stateKey = "simnav.monitor.estado.v1";
      const estado = {};
      try { Object.assign(estado, JSON.parse(localStorage.getItem(stateKey) || "{}")); } catch (e) {}
      estado[monitorState.profile.perfilAtivo] = {};
      monitorState.slots.forEach((s) => {
        estado[monitorState.profile.perfilAtivo][s.id] = s.currentPage || 0;
      });
      try { localStorage.setItem(stateKey, JSON.stringify(estado)); } catch (e) {}
      // save profile
      try { localStorage.setItem("simnav.monitor.v1", JSON.stringify(monitorState.profile)); } catch (e) {}
    } catch (e) {}
  }, 300);
}

function monitorValidateProfile(p) {
  if (!p || typeof p !== "object") return null;
  if (!p.perfis || typeof p.perfis !== "object") return null;
  // version check
  if (p.versao && p.versao !== 1) { /* migrate? just accept */ }
  p.versao = 1;
  if (!p.perfilAtivo || !p.perfis[p.perfilAtivo]) {
    const names = Object.keys(p.perfis);
    if (names.length) p.perfilAtivo = names[0];
    else return null;
  }
  const validLayouts = ["1x2", "2x2", "2x3"];
  for (const name of Object.keys(p.perfis)) {
    const prof = p.perfis[name];
    if (!prof || typeof prof !== "object") { delete p.perfis[name]; continue; }
    if (validLayouts.indexOf(prof.layout) === -1) prof.layout = "2x2";
    if (!Array.isArray(prof.slots)) prof.slots = [];
    prof.slots.forEach((sl) => {
      if (!sl || typeof sl !== "object") return;
      if (typeof sl.id !== "number") sl.id = 0;
      if (!Array.isArray(sl.paginas)) sl.paginas = [];
      if (sl.paginas.length === 0) sl.paginas = ["relogio"];
      // filter unknown widgets? keep as placeholder
    });
  }
  if (Object.keys(p.perfis).length === 0) return null;
  return p;
}

function monitorLoadProfileSafe() {
  try {
    const raw = localStorage.getItem("simnav.monitor.v1");
    if (raw) {
      let p;
      try { p = JSON.parse(raw); } catch (e) {
        // corrupted: backup and recreate
        try { localStorage.setItem("simnav.monitor.v1.bak", raw); } catch (e2) {}
        try { localStorage.removeItem("simnav.monitor.v1"); } catch (e2) {}
        monitorShowToast("Perfil corrompido. Perfis de fábrica restaurados.");
        p = null;
      }
      if (p) {
        const v = monitorValidateProfile(p);
        if (v) return v;
      }
    }
  } catch (e) {}
  // create default
  const p = JSON.parse(JSON.stringify(MONITOR_DEFAULT_PROFILE));
  p.versao = 1;
  try { localStorage.setItem("simnav.monitor.v1", JSON.stringify(p)); } catch (e) {}
  return p;
}

function monitorShowToast(msg) {
  let t = document.getElementById("monitor-toast");
  if (!t) {
    t = document.createElement("div");
    t.id = "monitor-toast";
    t.style.cssText = "position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#121b2a;color:#e8eef7;padding:10px 16px;border-radius:8px;border:1px solid #243247;z-index:9999;font-size:13px;";
    document.body.appendChild(t);
  }
  t.textContent = msg;
  t.style.display = "block";
  setTimeout(() => { t.style.display = "none"; }, 3000);
}

// Override monitorLoadProfile
monitorLoadProfile = monitorLoadProfileSafe;

function monitorSlotsForLayout(layout, existingSlots) {
  const counts = {"1x2": 2, "2x2": 4, "2x3": 6};
  const n = counts[layout] || 4;
  const slots = (existingSlots || []).slice(0, n);
  // create new slots if needed
  while (slots.length < n) {
    const idx = slots.length + 1;
    let pages = [];
    if (idx === 5) pages = ["relogio", "telemetria"];
    else if (idx === 6) pages = ["plano-resumo"];
    else pages = ["relogio"];
    slots.push({ id: idx, paginas: pages });
  }
  return slots;
}

function monitorApplyLayout(layout) {
  const profile = monitorState.profile.perfis[monitorState.profile.perfilAtivo];
  if (!profile) return;
  const oldSlots = profile.slots || [];
  profile.layout = layout;
  profile.slots = monitorSlotsForLayout(layout, oldSlots);
  // rebuild monitor
  monitorState.mounted = false;
  const container = document.getElementById("monitor");
  if (container) container.innerHTML = "";
  monitorMount();
  monitorSave();
}

function monitorEnterEdit(slotIdx) {
  monitorState.editMode = true;
  monitorState.selectedSlot = (slotIdx != null ? slotIdx : 0);
  const container = document.getElementById("monitor");
  if (container) container.classList.add("edit-mode");
  document.querySelectorAll(".monitor-slot").forEach((el, i) => {
    el.classList.add("editing");
    if (i === monitorState.selectedSlot) el.classList.add("selected");
    else el.classList.remove("selected");
  });
  // disable swipe/expand tap
  monitorRenderSidePanel();
  const panel = document.getElementById("monitor-sidepanel");
  if (panel) panel.classList.add("open");
  // hide toolbar
  const tb = document.querySelector(".monitor-toolbar");
  if (tb) tb.style.display = "none";
}

function monitorExitEdit() {
  monitorState.editMode = false;
  const container = document.getElementById("monitor");
  if (container) container.classList.remove("edit-mode");
  document.querySelectorAll(".monitor-slot").forEach((el) => {
    el.classList.remove("editing", "selected");
  });
  const panel = document.getElementById("monitor-sidepanel");
  if (panel) panel.classList.remove("open");
  const tb = document.querySelector(".monitor-toolbar");
  if (tb) tb.style.display = "";
  monitorSave();
}

function monitorRenderSidePanel() {
  const slots = monitorState.profile.perfis[monitorState.profile.perfilAtivo].slots;
  const slot = slots[monitorState.selectedSlot];
  if (!slot) return;
  // layout seg
  const layout = monitorState.profile.perfis[monitorState.profile.perfilAtivo].layout;
  document.querySelectorAll("#monitor-layout-seg button").forEach((b) => {
    b.classList.toggle("active", b.dataset.layout === layout);
  });
  // slot pages list
  const list = document.getElementById("monitor-slot-pages");
  if (list) {
    list.innerHTML = "";
    slot.paginas.forEach((wid, idx) => {
      const row = document.createElement("div");
      row.className = "msp-page-row";
      const name = document.createElement("span");
      name.textContent = monitorWidgetDef(wid).titulo;
      row.appendChild(name);
      // up button
      const upBtn = document.createElement("button");
      upBtn.className = "msp-icon-btn";
      upBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
      upBtn.title = "Subir";
      upBtn.disabled = idx === 0;
      upBtn.addEventListener("click", () => { if (idx > 0) { const t = slot.paginas[idx-1]; slot.paginas[idx-1] = slot.paginas[idx]; slot.paginas[idx] = t; monitorRenderSidePanel(); monitorRebuildSlot(slot); monitorSave(); } });
      row.appendChild(upBtn);
      // down button
      const downBtn = document.createElement("button");
      downBtn.className = "msp-icon-btn";
      downBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12l7 7 7-7"/></svg>';
      downBtn.title = "Descer";
      downBtn.disabled = idx === slot.paginas.length - 1;
      downBtn.addEventListener("click", () => { if (idx < slot.paginas.length - 1) { const t = slot.paginas[idx+1]; slot.paginas[idx+1] = slot.paginas[idx]; slot.paginas[idx] = t; monitorRenderSidePanel(); monitorRebuildSlot(slot); monitorSave(); } });
      row.appendChild(downBtn);
      // remove button
      const remBtn = document.createElement("button");
      remBtn.className = "msp-icon-btn";
      remBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6L6 18M6 6l12 12"/></svg>';
      remBtn.title = "Remover";
      remBtn.disabled = slot.paginas.length <= 1;
      remBtn.addEventListener("click", () => { if (slot.paginas.length > 1) { slot.paginas.splice(idx, 1); monitorRenderSidePanel(); monitorRebuildSlot(slot); monitorSave(); } });
      row.appendChild(remBtn);
      list.appendChild(row);
    });
  }
  // slot selector: click on slot to select
  document.querySelectorAll(".monitor-slot").forEach((el, i) => {
    el.onclick = () => {
      if (!monitorState.editMode) return;
      monitorState.selectedSlot = i;
      document.querySelectorAll(".monitor-slot").forEach((e, j) => e.classList.toggle("selected", j === i));
      monitorRenderSidePanel();
    };
  });
  // layout seg
  document.querySelectorAll("#monitor-layout-seg button").forEach((b) => {
    b.onclick = () => {
      monitorApplyLayout(b.dataset.layout);
      monitorRenderSidePanel();
    };
  });
  // add widget button
  const addBtn = document.getElementById("monitor-add-widget");
  if (addBtn) {
    addBtn.onclick = () => {
      const catalog = document.getElementById("monitor-widget-catalog");
      if (!catalog) return;
      catalog.classList.toggle("hidden");
      if (!catalog.classList.contains("hidden")) {
        catalog.innerHTML = "";
        MONITOR_WIDGET_CATALOG.forEach((w) => {
          const present = slot.paginas.indexOf(w.id) !== -1;
          const item = document.createElement("button");
          item.className = "msp-catalog-item" + (present ? " disabled" : "");
          item.disabled = present;
          item.innerHTML = "<b>" + w.titulo + "</b><br><small>" + w.desc + "</small>";
          item.addEventListener("click", () => {
            if (present) return;
            if (slot.paginas.length >= 6) return;
            slot.paginas.push(w.id);
            monitorRenderSidePanel();
            monitorRebuildSlot(slot);
            monitorSave();
            catalog.classList.add("hidden");
          });
          catalog.appendChild(item);
        });
      }
    };
  }
  // profile name input
  const nameInput = document.getElementById("monitor-profile-name-input");
  if (nameInput) {
    nameInput.value = monitorState.profile.perfilAtivo;
  }
  // profile buttons
  const newBtn = document.getElementById("monitor-new-profile");
  if (newBtn) newBtn.onclick = () => {
    const name = prompt("Nome do novo perfil:");
    if (!name) return;
    const n = name.trim();
    if (!n || n.length > 24) { monitorShowToast("Nome inválido (1-24 caracteres)"); return; }
    if (monitorState.profile.perfis[n]) { monitorShowToast("Perfil já existe"); return; }
    const cur = monitorState.profile.perfis[monitorState.profile.perfilAtivo];
    monitorState.profile.perfis[n] = JSON.parse(JSON.stringify(cur));
    monitorState.profile.perfilAtivo = n;
    monitorSwitchProfile(n);
  };
  const dupBtn = document.getElementById("monitor-dup-profile");
  if (dupBtn) dupBtn.onclick = () => {
    const curName = monitorState.profile.perfilAtivo;
    const base = curName + " (cópia)";
    let n = base;
    let i = 2;
    while (monitorState.profile.perfis[n]) { n = base + " " + i; i++; }
    const cur = monitorState.profile.perfis[curName];
    monitorState.profile.perfis[n] = JSON.parse(JSON.stringify(cur));
    monitorState.profile.perfilAtivo = n;
    monitorSwitchProfile(n);
  };
  const delBtn = document.getElementById("monitor-del-profile");
  if (delBtn) delBtn.onclick = () => {
    const names = Object.keys(monitorState.profile.perfis);
    if (names.length <= 1) { monitorShowToast("Não é possível excluir o último perfil"); return; }
    if (!confirm("Excluir perfil '" + monitorState.profile.perfilAtivo + "'?")) return;
    delete monitorState.profile.perfis[monitorState.profile.perfilAtivo];
    const remaining = Object.keys(monitorState.profile.perfis);
    monitorState.profile.perfilAtivo = remaining[0];
    monitorSwitchProfile(remaining[0]);
  };
  const restoreBtn = document.getElementById("monitor-restore-profiles");
  if (restoreBtn) restoreBtn.onclick = () => {
    if (!confirm("Restaurar perfis de fábrica?")) return;
    const factory = JSON.parse(JSON.stringify(MONITOR_DEFAULT_PROFILE));
    // keep user profiles
    const userProfiles = {};
    Object.keys(monitorState.profile.perfis).forEach((n) => {
      if (n !== "Cruzeiro" && n !== "Aproximação") userProfiles[n] = monitorState.profile.perfis[n];
    });
    monitorState.profile.perfis = Object.assign({}, factory.perfis, userProfiles);
    monitorSwitchProfile(monitorState.profile.perfilAtivo in monitorState.profile.perfis ? monitorState.profile.perfilAtivo : "Cruzeiro");
  };
  const exportBtn = document.getElementById("monitor-export-profile");
  if (exportBtn) exportBtn.onclick = () => {
    const prof = monitorState.profile.perfis[monitorState.profile.perfilAtivo];
    const json = JSON.stringify(prof, null, 2);
    if (navigator.clipboard) navigator.clipboard.writeText(json).then(() => monitorShowToast("Perfil copiado"));
    else monitorShowToast("Clipboard indisponível");
  };
  const importBtn = document.getElementById("monitor-import-profile");
  if (importBtn) importBtn.onclick = () => {
    const ta = document.getElementById("monitor-import-text");
    const conf = document.getElementById("monitor-import-confirm");
    if (ta) ta.classList.remove("hidden");
    if (conf) conf.classList.remove("hidden");
  };
  const importConf = document.getElementById("monitor-import-confirm");
  if (importConf) importConf.onclick = () => {
    const ta = document.getElementById("monitor-import-text");
    if (!ta) return;
    let p;
    try { p = JSON.parse(ta.value); } catch (e) { monitorShowToast("JSON inválido"); return; }
    if (!p || !Array.isArray(p.slots)) { monitorShowToast("Perfil inválido"); return; }
    const v = monitorValidateProfile({perfis: {x: p}, perfilAtivo: "x"});
    if (!v) { monitorShowToast("Perfil inválido"); return; }
    let name = "Importado";
    let i = 2;
    while (monitorState.profile.perfis[name]) { name = "Importado " + i; i++; }
    monitorState.profile.perfis[name] = p;
    monitorState.profile.perfilAtivo = name;
    monitorSwitchProfile(name);
    ta.classList.add("hidden");
    importConf.classList.add("hidden");
    ta.value = "";
  };
  // profile selector button
  const profBtn = document.getElementById("monitor-profile-btn");
  const profMenu = document.getElementById("monitor-profile-menu");
  if (profBtn && profMenu) {
    profBtn.onclick = (e) => { e.stopPropagation(); profMenu.classList.toggle("hidden"); renderProfileMenu(); };
    document.addEventListener("click", () => profMenu.classList.add("hidden"));
  }
  renderProfileMenu();
  updateProfileNameDisplay();
}

function renderProfileMenu() {
  const menu = document.getElementById("monitor-profile-menu");
  if (!menu) return;
  menu.innerHTML = "";
  const names = Object.keys(monitorState.profile.perfis);
  names.forEach((n) => {
    const item = document.createElement("button");
    item.className = "msp-profile-item" + (n === monitorState.profile.perfilAtivo ? " active" : "");
    item.textContent = n;
    item.addEventListener("click", (e) => { e.stopPropagation(); monitorSwitchProfile(n); menu.classList.add("hidden"); });
    menu.appendChild(item);
  });
}

function updateProfileNameDisplay() {
  const el = document.getElementById("monitor-profile-name");
  if (el) el.textContent = monitorState.profile.perfilAtivo;
  const input = document.getElementById("monitor-profile-name-input");
  if (input) input.value = monitorState.profile.perfilAtivo;
}

function monitorSwitchProfile(name) {
  if (!monitorState.profile.perfis[name]) return;
  monitorState.profile.perfilAtivo = name;
  monitorState.mounted = false;
  const container = document.getElementById("monitor");
  if (container) container.innerHTML = "";
  monitorMount();
  updateProfileNameDisplay();
  renderProfileMenu();
  monitorSave();
}

function monitorRebuildSlot(slot) {
  // find the slot element
  const slotEl = document.querySelector('.monitor-slot[data-slot-id="' + slot.id + '"]');
  if (!slotEl) return;
  const pager = slotEl.querySelector(".pager");
  if (!pager) return;
  // rebuild pages
  const oldPages = Array.from(pager.querySelectorAll(".page"));
  oldPages.forEach((p) => { if (p._inst && p._inst.ro) try { p._inst.ro.disconnect(); } catch (e) {} });
  pager.innerHTML = "";
  const dots = slotEl.querySelector(".slot-dots");
  if (dots) dots.innerHTML = "";
  slot.paginas.forEach((wid, pi) => {
    const page = document.createElement("div");
    page.className = "page";
    page.dataset.widget = wid;
    page.dataset.pageIndex = pi;
    if (pi === 0) page._inst = monitorCreateWidget(wid, page);
    pager.appendChild(page);
    if (dots && slot.paginas.length > 1) {
      const dot = document.createElement("button");
      dot.className = "slot-dot" + (pi === 0 ? " active" : "");
      dot.dataset.page = pi;
      dot.addEventListener("click", (e) => { e.stopPropagation(); pager.scrollTo({ left: pi * pager.clientWidth, behavior: "smooth" }); });
      dots.appendChild(dot);
    }
  });
  // update title pill
  const titlePill = slotEl.querySelector(".slot-title");
  if (titlePill) titlePill.textContent = monitorWidgetDef(slot.paginas[0] || "").titulo;
  // rebind scroll tracking by re-running monitorMount? Instead, just leave; simpler: reload page state
  // Re-attach scroll listener (new pager)
  // Find slotState
  const ss = monitorState.slots.find((s) => s.id === slot.id);
  if (ss) {
    ss.paginas = slot.paginas;
    ss.currentPage = 0;
    ss.pageEls = Array.from(pager.querySelectorAll(".page"));
    ss.pager = pager;
    ss.dots = dots;
  }
}

// Edit mode toggle
function monitorToggleEdit(force) {
  const enter = (force !== undefined) ? force : !monitorState.editMode;
  if (enter) monitorEnterEdit(monitorState.selectedSlot);
  else monitorExitEdit();
}

// Hook edit button
document.addEventListener("DOMContentLoaded", () => {
  const editBtn = document.getElementById("monitor-edit-btn");
  if (editBtn) editBtn.addEventListener("click", () => monitorToggleEdit(true));
  const closeBtn = document.getElementById("monitor-edit-close");
  if (closeBtn) closeBtn.addEventListener("click", () => monitorToggleEdit(false));
  // long-press on slot to enter edit mode
  document.addEventListener("pointerdown", (e) => {
    const slot = e.target && e.target.closest ? e.target.closest(".monitor-slot") : null;
    if (!slot || monitorState.editMode) return;
    const idx = monitorState.slots.findIndex((s) => s.slotEl === slot);
    if (idx < 0) return;
    const startX = e.clientX, startY = e.clientY;
    let moved = false;
    const onMove = (ev) => { if (Math.hypot(ev.clientX - startX, ev.clientY - startY) > 8) moved = true; };
    const onUp = () => {
      document.removeEventListener("pointermove", onMove);
      document.removeEventListener("pointerup", onUp);
    };
    document.addEventListener("pointermove", onMove);
    document.addEventListener("pointerup", onUp);
    setTimeout(() => {
      if (!moved && !monitorState.editMode) {
        monitorEnterEdit(idx);
      }
    }, 500);
  });
});

// Mirror route handling
function monitorIsMirror() {
  return location.hash.toLowerCase().startsWith("#/monitor");
}

// Override setTab to handle mirror
const _origSetTabMonitor2 = setTab;
// We'll patch setTab via monkey: actually setTab is already defined. Add mirror handling in initRouting? 
// Instead, handle in hashchange and initial load.
function monitorHandleRoute() {
  const h = location.hash.toLowerCase();
  if (h.startsWith("#/monitor")) {
    // hide rail, toolbar
    const rail = document.querySelector(".rail");
    if (rail) rail.style.display = "none";
    const tb = document.querySelector(".monitor-toolbar");
    if (tb) tb.style.display = "none";
    // parse profile param
    const params = new URLSearchParams(h.split("?")[1] || "");
    const profName = params.get("perfil");
    if (profName && monitorState.profile && monitorState.profile.perfis[profName]) {
      monitorState.profile.perfilAtivo = profName;
    }
    // mount monitor if needed
    if (!monitorState.mounted) {
      const container = document.getElementById("monitor");
      // mirror uses the same monitor container but in a full-screen view
    }
    // ensure monitor view active
    setTab("instr");
  } else {
    const rail = document.querySelector(".rail");
    if (rail) rail.style.display = "";
  }
}

// Add monitor to ROUTE_MAP
ROUTE_MAP["#/monitor"] = "instr";

// Wrap navigate to handle mirror
const _origNavigate = navigate;
navigate = function(route) {
  if (route.toLowerCase().startsWith("#/monitor")) {
    location.hash = route;
    monitorHandleRoute();
    return;
  }
  _origNavigate(route);
};

// On hashchange, handle mirror
window.addEventListener("hashchange", () => {
  if (location.hash.toLowerCase().startsWith("#/monitor")) monitorHandleRoute();
});

// Config section: add Monitor entries (already in HTML)
// Wire config buttons
document.addEventListener("DOMContentLoaded", () => {
  const editMon = document.getElementById("cfg-edit-monitor");
  if (editMon) editMon.addEventListener("click", () => { navigate("#/dados-voo"); setTimeout(() => monitorToggleEdit(true), 200); });
  const openMirror = document.getElementById("cfg-open-mirror");
  if (openMirror) openMirror.addEventListener("click", () => navigate("#/monitor"));
  const profSel = document.getElementById("cfg-monitor-profile");
  if (profSel) {
    profSel.addEventListener("change", () => {
      if (monitorState.profile && monitorState.profile.perfis[profSel.value]) {
        monitorState.profile.perfilAtivo = profSel.value;
        monitorSave();
      }
    });
  }
});

// Update profile selector in config when profile changes
function monitorUpdateConfigProfileSelector() {
  const sel = document.getElementById("cfg-monitor-profile");
  if (!sel || !monitorState.profile) return;
  sel.innerHTML = "";
  Object.keys(monitorState.profile.perfis).forEach((n) => {
    const opt = document.createElement("option");
    opt.value = n;
    opt.textContent = n;
    if (n === monitorState.profile.perfilAtivo) opt.selected = true;
    sel.appendChild(opt);
  });
}

// Call on monitor mount
const _origMonitorMount = monitorMount;
monitorMount = function() {
  _origMonitorMount();
  monitorUpdateConfigProfileSelector();
};

// Add Monitor section to config HTML via JS (since HTML already has placeholder)
// Actually, add the section to the settings view
(function addMonitorConfigSection() {
  const settings = document.getElementById("view-settings");
  if (!settings) return;
  const panel = settings.querySelector(".panel");
  if (!panel) return;
  if (document.getElementById("cfg-monitor-section")) return;
  const sec = document.createElement("div");
  sec.id = "cfg-monitor-section";
  sec.innerHTML = '<label class="lbl">Monitor</label>' +
    '<div class="grid2">' +
    '<label>Perfil ativo <select id="cfg-monitor-profile"></select></label>' +
    '</div>' +
    '<div class="row">' +
    '<button id="cfg-edit-monitor" class="btn">Editar monitor</button>' +
    '<button id="cfg-open-mirror" class="btn">Abrir espelho</button>' +
    '</div>';
  // insert before Diagnóstico
  const diagLabel = Array.from(panel.querySelectorAll("label.lbl")).find((l) => l.textContent.trim() === "Diagnóstico");
  if (diagLabel) panel.insertBefore(sec, diagLabel);
  else panel.appendChild(sec);
})();


document.addEventListener("DOMContentLoaded", () => {
  const profBtn = document.getElementById("monitor-profile-btn");
  const profMenu = document.getElementById("monitor-profile-menu");
  if (profBtn && profMenu) {
    profBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      profMenu.classList.toggle("hidden");
      // render menu
      profMenu.innerHTML = "";
      if (monitorState.profile) {
        Object.keys(monitorState.profile.perfis).forEach((n) => {
          const item = document.createElement("button");
          item.className = "msp-profile-item" + (n === monitorState.profile.perfilAtivo ? " active" : "");
          item.textContent = n;
          item.addEventListener("click", (e) => { e.stopPropagation(); profMenu.classList.add("hidden"); if (monitorState.profile.perfis[n]) { monitorState.profile.perfilAtivo = n; monitorSwitchProfile(n); } });
          profMenu.appendChild(item);
        });
      }
    });
    document.addEventListener("click", () => profMenu.classList.add("hidden"));
  }
  const editBtn = document.getElementById("monitor-edit-btn");
  if (editBtn) editBtn.addEventListener("click", () => monitorToggleEdit(true));
  const closeBtn = document.getElementById("monitor-edit-close");
  if (closeBtn) closeBtn.addEventListener("click", () => monitorToggleEdit(false));
});


// ---------- Plano de voo: store, persistência e OFP ----------
const PLAN_ICON_BACK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>';
const PLAN_ICON_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h16m0 0-5-5m5 5-5 5"/></svg>';
const PLAN_ICON_REFRESH = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5"/></svg>';
const PLAN_ICON_TRASH = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6"/></svg>';
const PLAN_ICON_EXPAND = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5"/></svg>';
const PLAN_ICON_MONITOR = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4h18v12H3zM8 20h8"/></svg>';
const PLAN_ICON_PDF = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m0 0 4-4m-4 4-4-4M5 21h14"/></svg>';

// Etapa 5B — ícones (SVG com width/height explícitos; nenhum unicode como ícone).
const PLAN_ICON_CHARTS = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v5h5M10 12h6M10 16h6"/></svg>';
const PLAN_ICON_DOC = '<svg class="chart-card__icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h4"/></svg>';
const PLAN_ICON_PIN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 17v5M9 3h6l-1 6 3 3v2H7v-2l3-3-1-6z"/></svg>';
const PLAN_ICON_PINNED = '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3h6l-1 6 3 3v2H7v-2l3-3-1-6zM12 17v5"/></svg>';
const PLAN_ICON_MAPCHART = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h4"/></svg>';
const CHECK_ICON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l4 4L19 6"/></svg>';
const PLAN_ICON_CHEVRON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>';
const PLAN_ICON_SEAL = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l2.4 5.1 5.6.7-4.1 3.9 1.1 5.5L12 15.6 7 18.2l1.1-5.5L4 8.8l5.6-.7z"/></svg>';
const PLAN_ICON_ADD = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
const PLAN_ICON_CHECK_GREEN = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l4 4L19 6"/></svg>';
const PLAN_ICON_ARROW_RIGHT = '<svg width="9" height="9" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 1l4 4-4 4"/></svg>';
const PLAN_ICON_ARROW_LEFT = '<svg width="9" height="9" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 1L3 5l4 4"/></svg>';
const PLAN_ICON_UNDO = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 14L4 9l5-5M4 9h9a7 7 0 0 1 0 14h-2"/></svg>';
const PLAN_ICON_RADIO = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20v-7M8.5 13a5 5 0 0 1 7 0M5.5 10a9 9 0 0 1 13 0M12 8.5v.01"/><circle cx="12" cy="20" r="1.6"/></svg>';
const PLAN_ICON_COPY = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 8h11v12H8zM16 8V4H5v12h3"/></svg>';

const flightCharts = {
  airports: {},
  procedures: {},
  charts: {},
  pending: {},
  overlay: null,
  list: [],
  viewerIndex: 0,
  viewerContext: "charts",
  night: false,
  generation: 0,
  open: { saida: true, chegada: true },
  otherOpen: { saida: false, chegada: false },
  // Etapa 5B (correção): hub de cartas, gaveta e tabela de procedimentos.
  hub: {
    open: false, host: "map", role: "saida", search: "",
    scroll: { saida: 0, chegada: 0, alternativa: 0 },
    collapsed: {}, fromViewer: false, focusGroup: "",
  },
  drawerTab: "plano",
  procUi: {
    icao: "", kind: "sid", runway: "", search: "", onlyLinked: false,
    expanded: {}, preview: null,
    // Etapa 5B (prévia × inserção): clique = prévia persistente; plan.* = inserido.
    selection: { saida: { sid: null, none: null }, chegada: { star: null, app: null, none: null } },
    highlightRunway: { saida: "", chegada: "" },
  },
  procToast: null,
  procLegend: null,
};
const PLAN_STORAGE_KEY = "simnav.planos.v1";
const ROUTE_COLUMNS = [
  { key: "ident", label: "Ident", isDefault: true },
  { key: "name", label: "Nome", isDefault: true },
  { key: "procedure", label: "Procedimento (SID/STAR/-)", short: "Proc.", isDefault: true },
  { key: "airway", label: "Aerovia", isDefault: true },
  { key: "type", label: "Tipo", isDefault: false },
  { key: "frequency", label: "Freq.", isDefault: false },
  { key: "track_mag", label: "Rumo magnético (°M)", short: "Rumo °M", numeric: true, isDefault: true },
  { key: "distance", label: "Distância do trecho (NM)", short: "Dist. (NM)", numeric: true, isDefault: true },
  { key: "remaining", label: "Restante até o destino (NM)", short: "Rest. (NM)", numeric: true, isDefault: true },
  { key: "time_leg", label: "Tempo do trecho", short: "Tempo", isDefault: true },
  { key: "time_total", label: "Hora (UTC)", short: "Hora UTC", isDefault: false },
  { key: "wind", label: "Vento", isDefault: false },
  { key: "altitude", label: "Altitude/FL", short: "Alt./FL", numeric: true, isDefault: true },
  { key: "terrainElev", label: "Elev. máx. (ft)", short: "Elev. máx.", numeric: true, isDefault: true },
  { key: "terrainSuggested", label: "Alt. mín. sugerida", short: "Alt. mín.", numeric: true, isDefault: true },
  { key: "fuel_remaining", label: "Combustível restante", short: "Comb. rest.", numeric: true, isDefault: false },
  { key: "fuel_used", label: "Combustível usado", short: "Comb. usado", numeric: true, isDefault: false },
];
let routeMap = null;
let routeMapInitialized = false;
let routeMapFitted = false;
let routeMapMount = null;
let routeOverlays = null;
let lastRoutePlanSignature = "";
let routeState = "a";
let routeDrawerHeight = "36%";
// v2 inclui as colunas de relevo por padrão sem apagar preferências antigas.
const ROUTE_COLUMNS_KEY = "simnav.route.columns.v2";
const EUROPA_CENTER = [50, 10];
const EUROPA_ZOOM = 5;
let appAirac = "";
let routeMapUnsubscribe = null;

function escHtml(value) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function readPlanData() {
  try {
    const raw = localStorage.getItem(PLAN_STORAGE_KEY);
    const data = raw ? JSON.parse(raw) : null;
    if (data && Array.isArray(data.planos)) return data;
  } catch (e) { /* storage indisponível */ }
  return { versao: 1, ativo: null, planos: [] };
}

function loadActivePlanSync() {
  const data = readPlanData();
  if (!data.ativo) return null;
  const entry = data.planos.find((p) => p && p.id === data.ativo);
  if (!entry) return null;
  const plan = entry.plan || entry;
  return plan && (plan.dep || plan.route) ? plan : null;
}

function idbOpen() {
  return new Promise((resolve, reject) => {
    if (!window.indexedDB) { reject(new Error("IndexedDB indisponível")); return; }
    const req = indexedDB.open("simnav", 2);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("ofp_raw")) db.createObjectStore("ofp_raw", { keyPath: "id" });
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("Falha ao abrir IndexedDB"));
  });
}

async function idbPutRaw(id, html) {
  if (!id || !html) return;
  try {
    const db = await idbOpen();
    await new Promise((resolve, reject) => {
      const tx = db.transaction("ofp_raw", "readwrite");
      tx.objectStore("ofp_raw").put({ id, html });
      tx.oncomplete = resolve;
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch (e) { /* segue sem o texto bruto */ }
}

async function idbGetRaw(id) {
  if (!id) return "";
  try {
    const db = await idbOpen();
    const html = await new Promise((resolve, reject) => {
      const tx = db.transaction("ofp_raw", "readonly");
      const req = tx.objectStore("ofp_raw").get(id);
      req.onsuccess = () => resolve(req.result && req.result.html ? req.result.html : "");
      req.onerror = () => reject(req.error);
    });
    db.close();
    return html;
  } catch (e) { return ""; }
}

async function idbDeleteRaw(id) {
  if (!id) return;
  try {
    const db = await idbOpen();
    await new Promise((resolve) => {
      const tx = db.transaction("ofp_raw", "readwrite");
      tx.objectStore("ofp_raw").delete(id);
      tx.oncomplete = resolve;
      tx.onerror = resolve;
    });
    db.close();
  } catch (e) { /* segue mesmo se falhar */ }
}

function persistPlan(plan) {
  if (!plan) return;
  try {
    const id = plan.id || ("plan_" + Date.now());
    plan.id = id;
    const data = readPlanData();
    const storedPlan = JSON.parse(JSON.stringify(plan));
    if (storedPlan.ofp) {
      storedPlan.ofp = { ...storedPlan.ofp };
      delete storedPlan.ofp.plan_html;
    }
    data.ativo = id;
    data.planos = (data.planos || []).filter((p) => !p || p.id !== id);
    data.planos.push({
      id,
      nome: (plan.dep || "?") + " - " + (plan.arr || "?"),
      origem: plan.origem || "simbrief",
      criado: plan.criado || new Date().toISOString(),
      plan: storedPlan,
    });
    localStorage.setItem(PLAN_STORAGE_KEY, JSON.stringify(data));
    if (plan.ofp && plan.ofp.plan_html) idbPutRaw(id, plan.ofp.plan_html);
  } catch (e) { /* segue sem persistir */ }
}

function clearPlanStorage(id) {
  try { localStorage.removeItem(PLAN_STORAGE_KEY); } catch (e) {}
  if (id) idbDeleteRaw(id);
}

// Estado da folha "Detalhes do OFP" e dos balões do resumo (declarado cedo
// porque o subscriber do plano renderiza o painel durante a inicialização).
let ofpSheetOpen = false, ofpSheetBound = false, planSummaryBound = false;
let ofpSheetHtml = "", ofpSheetMode = "";
const PLAN_AIRPORT_ROLES = [
  { role: "saida", label: "ORIGEM" },
  { role: "chegada", label: "DESTINO" },
  { role: "alternativa", label: "ALTERNATIVA" },
];
const PLAN_CHART_CATS = ["ADC", "VAC", "SID", "STAR", "IAC"];

const planStore = {
  value: loadActivePlanSync(),
  listeners: new Set(),
  get() { return this.value; },
  subscribe(fn) {
    if (typeof fn !== "function") return () => {};
    this.listeners.add(fn);
    try { fn(this.value); } catch (e) { console.error(e); }
    return () => this.listeners.delete(fn);
  },
  set(plan, options = {}) {
    this.value = plan || null;
    state.currentPlan = this.value;
    if (options.persist !== false && this.value) persistPlan(this.value);
    this._notify();
  },
  clear(options = {}) {
    const id = this.value && this.value.id;
    this.value = null;
    state.currentPlan = null;
    if (options.persist !== false) clearPlanStorage(id);
    this._notify();
  },
  _notify() {
    this.listeners.forEach((fn) => {
      try { fn(this.value); } catch (e) { console.error(e); }
    });
  },
};
state.currentPlan = planStore.value;

planStore.subscribe((plan) => {
  state.currentPlan = plan;
  renderPlanState(plan);
  drawRouteOnMonitorMaps();
  if (typeof refreshMonitorChartWidgets === "function") refreshMonitorChartWidgets();
  if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets();
});

async function restorePlanRaw() {
  const plan = planStore.value;
  if (!plan || !plan.id || !plan.ofp) return;
  const html = await idbGetRaw(plan.id);
  if (html && html !== plan.ofp.plan_html) {
    plan.ofp.plan_html = html;
    renderPlanState(planStore.value);
  }
}

async function loadAppAirac() {
  try {
    const st = await api("/api/status");
    appAirac = String(((st || {}).navdata || {}).cycle || "").trim();
  } catch (e) { appAirac = ""; }
}

function planUnit(plan) {
  const raw = String(((plan || {}).ofp || {}).units || "").toUpperCase();
  return raw.startsWith("LB") ? "LB" : "KG";
}

function planAmount(value, plan) {
  if (value === null || value === undefined || value === "") return "";
  return escHtml(value) + " " + planUnit(plan);
}

function formatGenerated(value) {
  if (!value) return "";
  const d = new Date(value);
  if (isNaN(d.getTime())) return escHtml(value);
  const months = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  const p2 = (n) => String(n).padStart(2, "0");
  return `${d.getUTCDate()} ${months[d.getUTCMonth()]} ${d.getUTCFullYear()} às ${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())} UTC`;
}

function formatAgo(value) {
  if (!value) return "";
  const d = new Date(value);
  if (isNaN(d.getTime())) return "";
  const mins = Math.max(0, Math.round((Date.now() - d.getTime()) / 60000));
  if (mins < 60) return `há ${mins} min`;
  if (mins < 1440) return `há ${Math.floor(mins / 60)} h`;
  return `há ${Math.floor(mins / 1440)} dias`;
}

function airacCycle(value) {
  const text = String(value === null || value === undefined ? "" : value);
  const match = text.match(/data cycle\s+(\d{4})/i);
  if (match) return match[1];
  const trimmed = text.trim();
  return /^\d{4}$/.test(trimmed) ? trimmed : "";
}

function fmtNumber(value) {
  const n = Number(value);
  return isFinite(n) ? n.toLocaleString("pt-BR") : "";
}

function planReading(value, unitLabel, negativeText, positiveText) {
  if (value === null || value === undefined || value === "") return "";
  const text = String(value).trim();
  const numeric = Number(text.replace(/^[MP]/i, ""));
  if (!isFinite(numeric)) return "";
  const negative = /^M/i.test(text) || numeric < 0;
  const sign = negative ? "\u2212" : "+";
  return `${sign}${Math.abs(numeric)} ${unitLabel} (${negative ? negativeText : positiveText})`;
}

function planKv(label, value) {
  if (value === null || value === undefined || value === "") return "";
  return `<div class="plan-kv"><label>${escHtml(label)}</label><span>${value}</span></div>`;
}

function planSection(title, body, open) {
  if (!body) return "";
  return `<details class="plan-section"${open ? " open" : ""}><summary><span>${escHtml(title)}</span>` +
    `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></summary>` +
    `<div class="plan-section__body">${body}</div></details>`;
}

function planBar(label, estimated, maximum, unit) {
  if (estimated === null || estimated === undefined || estimated === "" ||
      maximum === null || maximum === undefined || maximum === "") return "";
  const est = Number(estimated), max = Number(maximum);
  if (!isFinite(est) || !isFinite(max) || max <= 0) return "";
  const pct = Math.round((est / max) * 100);
  return `<div class="plan-bar-row"><label><span>${escHtml(label)}</span><span>${escHtml(est.toLocaleString("pt-BR"))} / ${escHtml(max.toLocaleString("pt-BR"))} ${escHtml(unit)} · ${pct}%</span></label>` +
    `<div class="plan-bar${pct > 100 ? " over" : ""}"><i style="width:${Math.min(100, pct)}%"></i></div></div>`;
}

function planGrid(items) {
  const html = items.map(([label, value]) => planKv(label, value)).join("");
  return html ? `<div class="plan-grid">${html}</div>` : "";
}

function renderPlanState(plan) {
  const content = document.getElementById("plan-content");
  if (!content) return;
  if (!plan) {
    content.innerHTML = "";
    cancelTerrainAnalysis();
    renderTerrainSummary(null);
    renderTerrainProfile(null);
    renderPlanHead(null);
    renderPlanFooter(null, false);
    renderRouteDrawer(null);
    updateRouteDrawerFoot(null);
    updateFlightViews();
    return;
  }

  const ofp = plan.ofp || {};
  const s = ofp.summary || {};
  const w = ofp.weights || {};
  const f = ofp.fuel || {};
  const t = ofp.times || {};
  const ac = ofp.aircraft_info || {};
  const org = ofp.origin || {};
  const dst = ofp.destination || {};
  const alt = ofp.alternate || {};
  const unit = planUnit(plan);
  const dep = plan.dep || org.icao_code || "?";
  const arr = plan.arr || dst.icao_code || "?";

  const appCycle = airacCycle(appAirac);
  const ofpCycle = airacCycle(ofp.airac);
  const appCycleText = appCycle
    ? "AIRAC " + escHtml(appCycle)
    : "dados de navegação de data desconhecida";
  const airacWarn = ofpCycle && airacCycle(appAirac)
    ? `<span class="plan-airac-chip" data-action="airac-tip">AIRAC ${escHtml(ofpCycle)} ≠ ${escHtml(airacCycle(appAirac))}</span>` +
      `<span class="plan-airac-tip">O OFP usa AIRAC ${escHtml(ofpCycle)}; o app usa ${escHtml(airacCycle(appAirac))}. Fixos e aerovias podem divergir.</span>`
    : "";

  const kpis = [
    ["Nível de cruzeiro", s.initial_altitude ? escHtml(Number(s.initial_altitude).toLocaleString("pt-BR")) + " ft" : ""],
    ["Distância", s.route_distance ? escHtml(s.route_distance) + " NM" : (plan.total_distance_nm ? escHtml(Number(plan.total_distance_nm).toFixed(0)) + " NM" : "")],
    ["Tempo de voo", escHtml(t.est_time_enroute || plan.block_time || "")],
    ["Combustível na rampa", planAmount(f.plan_ramp || (plan.fuel || {}).block_kg, plan)],
  ].filter((x) => x[1]).map(([label, value]) => `<div class="plan-kpi"><label>${escHtml(label)}</label><b>${value}</b></div>`).join("");

  // B) Informações do Voo
  const flightBody = planGrid([
    ["Número do voo", escHtml(ofp.callsign || s.flight_number || plan.flight_number || "")],
    ["Indicativo", escHtml(ofp.callsign || "")],
    ["Saída", escHtml([org.icao_code || dep, org.iata_code].filter(Boolean).join(" / "))],
    ["Chegada", escHtml([dst.icao_code || arr, dst.iata_code].filter(Boolean).join(" / "))],
    ["Alternativa", escHtml([alt.icao_code || plan.alt, alt.iata_code].filter(Boolean).join(" / "))],
    ["Aeronave", escHtml(ac.name || plan.aircraft || "")],
    ["Data de partida", escHtml((t.est_out || "").slice(0, 10))],
    ["Hora de partida (UTC)", escHtml((t.est_out || "").slice(11, 16))],
    ["Hora de chegada (UTC)", escHtml((t.est_in || "").slice(11, 16))],
    ["Tempo de voo", escHtml(t.est_time_enroute || "")],
    ["Tempo de bloco", escHtml(t.est_block || plan.block_time || "")],
    ["Matrícula", escHtml(ac.reg || "")],
  ]);

  // C) Resumo do Plano de Voo
  const wind = s.avg_wind_dir ? `${escHtml(s.avg_wind_dir)}/${escHtml(String(s.avg_wind_spd || "").padStart(3, "0"))}` : "";
  const summaryBody = planGrid([
    ["Altitude inicial", s.initial_altitude ? escHtml(Number(s.initial_altitude).toLocaleString("pt-BR")) + " ft" : ""],
    ["Perfil de cruzeiro", escHtml(s.cruise_profile || "")],
    ["Distância da rota", s.route_distance ? escHtml(s.route_distance) + " nm" : ""],
    ["Vento médio", wind],
    ["Componente de vento", escHtml(planReading(s.avg_wind_comp, "kt", "vento de proa", "vento de cauda"))],
    ["Desvio ISA", escHtml(planReading(s.avg_temp_dev, "°C", "mais frio que ISA", "mais quente que ISA"))],
    ["Número do release", escHtml(s.release || "")],
    ["Ciclo AIRAC", escHtml(ofp.airac || "")],
    ["Layout do OFP", escHtml(ofp.layout || "")],
    ["Unidades", escHtml(unit)],
    ["Navlog", (ofp.navlog || []).length ? "Sim" : ""],
    ["ETOPS", s.is_etops ? (String(s.is_etops) === "1" ? "Sim" : "Não") : ""],
  ]);

  // D) Ficha de Carga
  const maxTow = w.max_tow_struct || w.max_tow;
  const loadBody = planGrid([
    ["Consumo em rota", planAmount(f.enroute_burn, plan)],
    ["Passageiros", escHtml(w.pax_count || s.passengers || "")],
    ["Peso vazio (OEW)", planAmount(w.oew, plan)],
    ["ZFW estimado", planAmount(w.est_zfw, plan)],
    ["TOW estimado", planAmount(w.est_tow, plan)],
    ["LW estimado", planAmount(w.est_ldw, plan)],
    ["Combustível de bloco", planAmount(f.plan_ramp, plan)],
    ["Carga", planAmount(w.cargo, plan)],
    ["Payload", planAmount(w.payload, plan)],
    ["ZFW máx", planAmount(w.max_zfw, plan)],
    ["TOW máx", planAmount(maxTow, plan)],
    ["LW máx", planAmount(w.max_ldw, plan)],
  ]) +
    planBar("ZFW", w.est_zfw, w.max_zfw, unit) +
    planBar("TOW", w.est_tow, maxTow, unit) +
    planBar("LW", w.est_ldw, w.max_ldw, unit) +
    `<button class="plan-foot-btn plan-details-btn" type="button" data-action="fuel-details"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>Detalhes</button>` +
    `<div id="plan-fuel-details" class="hidden" style="margin-top:8px;">` + planGrid([
      ["Taxi", planAmount(f.taxi, plan)],
      ["Contingência", planAmount(f.contingency, plan)],
      ["Alternativa", planAmount(f.alternate_burn, plan)],
      ["Reserva", planAmount(f.reserve, plan)],
      ["Extra", planAmount(f.extra, plan)],
      ["Mínimo para decolagem", planAmount(f.min_takeoff, plan)],
      ["Rampa", planAmount(f.plan_ramp, plan)],
      ["Consumo médio", f.avg_fuel_flow ? escHtml(f.avg_fuel_flow) + " " + unit + "/h" : ""],
    ]) + `</div>`;

  // E) Horários
  const timesBody = planGrid([
    ["Saída (out)", escHtml(t.est_out || "")],
    ["Decolagem (off)", escHtml(t.est_off || "")],
    ["Pouso (on)", escHtml(t.est_on || "")],
    ["Chegada (in)", escHtml(t.est_in || "")],
    ["Tempo en route", escHtml(t.est_time_enroute || "")],
    ["Tempo de bloco", escHtml(t.est_block || "")],
  ]);

  // F) Rota
  const routeString = escHtml(s.route || plan.route || "").replace(/\b([A-Z]{2,3}\d{1,4})\b/g, "<b>$1</b>");
  const routeBody = (routeString ? `<div class="plan-route-string">${routeString}</div>` : "") + planGrid([
    ["SID", escHtml(s.sid_ident || "")],
    ["STAR", escHtml(s.star_ident || "")],
    ["Pista origem", escHtml(org.plan_rwy || plan.origin_rwy || "")],
    ["Pista destino", escHtml(dst.plan_rwy || plan.destination_rwy || "")],
    ["Step climbs", escHtml(s.stepclimb_string || "")],
    ["Índice de custo", escHtml(s.costindex || "")],
  ]);

  // G) Navlog
  const navlog = Array.isArray(ofp.navlog) ? ofp.navlog : [];
  const routeFixCount = navlog.filter((x) => !/^(TOC|TOD|TOPC|TOPD)$/i.test(String(x.ident || "")) && String(x.is_sid_star || "0") !== "1").length;
  let navlogBody = "";
  if (navlog.length) {
    const rows = navlog.map((x) => {
      const flightLevel = x.altitude_feet && Number(x.altitude_feet) >= 18000
        ? "FL" + String(Math.round(Number(x.altitude_feet) / 100)).padStart(3, "0")
        : (x.altitude_feet ? escHtml(x.altitude_feet) + " ft" : "");
      return `<tr data-lat="${escHtml(x.pos_lat || "")}" data-lon="${escHtml(x.pos_long || "")}">` +
        `<td>${escHtml(x.ident || "")}</td><td>${escHtml(x.via_airway || "")}</td><td>${flightLevel}</td>` +
        `<td>${escHtml(x.track_mag || "")}</td><td>${escHtml(x.distance || "")}</td><td>${escHtml(x.time_leg || "")}</td>` +
        `<td>${x.fuel_plan_onboard ? escHtml(x.fuel_plan_onboard) + " " + unit : ""}</td></tr>`;
    }).join("");
    navlogBody = `<div class="summary" style="font-size:12px;margin-bottom:8px;">${routeFixCount} fixos de rota</div>` +
      `<div class="plan-table-wrap"><table class="plan-table"><thead><tr><th>Fixo</th><th>Via</th><th>Altitude/FL</th><th>Rumo</th><th>Dist.</th><th>Tempo</th><th>Comb. restante</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  }

  // H) Clima
  const weatherBody = planGrid([
    ["METAR origem", escHtml(org.metar || "")],
    ["TAF origem", escHtml(org.taf || "")],
    ["METAR destino", escHtml(dst.metar || "")],
    ["TAF destino", escHtml(dst.taf || "")],
    ["METAR alternativa", escHtml(alt.metar || "")],
    ["TAF alternativa", escHtml(alt.taf || "")],
  ]);

  // I) Análise de pista
  let tlrBody = "";
  const tlr = ofp.tlr || {};
  if (tlr.takeoff || tlr.landing) {
    const to = tlr.takeoff || {}, ld = tlr.landing || {};
    const toRw = ((to.runways || [])[0]) || {};
    const ldRw = ((ld.runways || [])[0]) || {};
    tlrBody = planGrid([
      ["Pista decolagem", escHtml(toRw.identifier || to.conditions && to.conditions.planned_runway || "")],
      ["Flaps decolagem", escHtml(toRw.flap_setting || "")],
      ["V1 / VR / V2", escHtml([toRw.speeds_v1, toRw.speeds_vr, toRw.speeds_v2].filter(Boolean).join(" / "))],
      ["Peso planejado", escHtml(to.conditions && to.conditions.planned_weight || "")],
      ["Dist. requerida", escHtml(toRw.distance_continue || "")],
      ["Dist. disponível", escHtml(toRw.length_tora || "")],
      ["Pista pouso", escHtml(ldRw.identifier || "")],
      ["Peso máx. pouso", escHtml(ldRw.max_weight_dry || ldRw.max_weight_wet || "")],
      ["Dist. pouso disponível", escHtml(ldRw.length_lda || "")],
    ]);
  }

  // K) Notas
  const remarks = [].concat((ofp.remarks || {}).dispatch || [], (ofp.remarks || {}).system || []).filter(Boolean);
  const notesBody = remarks.length ? `<div class="plan-notes">${escHtml(remarks.join("\n"))}</div>` : "";

  // J) Prévia do briefing (as notas do OFP ficam aqui para a folha manter
  // exatamente as 9 seções pedidas, sem perder conteúdo).
  const hasHtml = !!ofp.plan_html;
  const previewBody =
    (hasHtml
      ? `<iframe id="plan-preview-frame" sandbox="" title="Prévia do OFP" style="width:100%;height:260px;border:1px solid #243247;border-radius:8px;background:#070b12;"></iframe>` +
        `<div class="plan-preview-actions">` +
        `<button class="plan-foot-btn" type="button" data-action="view-ofp"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v14H4zM8 9h8M8 13h5"/></svg>Ver em tela cheia</button>` +
        `<button class="plan-foot-btn" type="button" data-action="download-ofp">${PLAN_ICON_PDF}Baixar OFP</button>` +
        `</div>`
      : `<div class="summary" style="color:var(--muted)">Texto bruto do OFP indisponível para este plano.</div>`) +
    (notesBody ? `<div class="plan-preview-notes"><div class="proc-block__title">Notas</div>${notesBody}</div>` : "");

  const ofpSections =
    planSection("Informações do Voo", flightBody, true) +
    planSection("Resumo do Plano de Voo", summaryBody, false) +
    planSection("Ficha de Carga", loadBody, false) +
    planSection("Horários (UTC)", timesBody, false) +
    planSection("Rota", routeBody, false) +
    planSection("Navlog", navlogBody, false) +
    planSection("Clima", weatherBody, false) +
    planSection("Análise de Pista", tlrBody, false) +
    planSection("Prévia do Briefing", previewBody, false);

  const activeTt = activeTocTod(plan);
  const airacChip = safeFeature("planAiracChip",
    `<span class="plan-airac-chip warn">AIRAC indisponível</span>`,
    () => planAiracChip(plan), "Chip AIRAC indisponível");
  const profileChip = safeFeature("planProfileChip",
    `<span class="plan-profile-chip warn">Perfil indisponível</span>`,
    () => planProfileChip(plan, activeTt.calc), "Chip de perfil indisponível");
  const missing = plan && plan.airacMissing && plan.airacMissing.idents && plan.airacMissing.idents.length
    ? plan.airacMissing.idents.map((id) =>
        `<span class="plan-missing-chip">${escHtml(id)} não existe no AIRAC ${escHtml(plan.airacMissing.cycle)}</span>`).join("")
    : "";
  content.innerHTML =
    renderPlanSummaryCard(plan, airacChip, profileChip, missing) +
    `<section class="plan-block plan-airports"><div class="plan-block__title">AEROPORTOS</div>` +
    `<div id="plan-airport-cards"></div></section>` +
    `<button class="plan-details-ofp" type="button" data-action="ofp-sheet">` +
    PLAN_ICON_DOC + `<span>Detalhes do OFP</span></button>`;

  renderOfpSheet(ofpSections);
  renderPlanHead(plan);
  renderPlanFooter(plan, hasHtml);
  renderRouteDrawer(plan);
  updateRouteDrawerFoot(plan);
  renderAirportCards(plan);
  renderTerrainSummary(plan);
  renderTerrainProfile(plan);
  requestTerrainAnalysis(plan);

  const sheetBody = document.getElementById("ofp-sheet-body");
  const bindRoot = sheetBody || content;
  const preview = sheetBody && sheetBody.querySelector("#plan-preview-frame");
  if (preview) preview.srcdoc = ofp.plan_html;

  bindRoot.querySelectorAll("[data-action='view-ofp']").forEach((btn) => {
    btn.addEventListener("click", () => openOfpModal(ofp.plan_html));
  });
  bindRoot.querySelectorAll("[data-action='download-ofp']").forEach((btn) => {
    btn.addEventListener("click", () => downloadOfpHtml(plan));
  });
  bindRoot.querySelectorAll("tr[data-lat]").forEach((row) => {
    row.addEventListener("click", () => {
      const lat = Number(row.dataset.lat), lon = Number(row.dataset.lon);
      if (!isFinite(lat) || !isFinite(lon) || !routeMap) return;
      routeMap.flyTo([lat, lon], Math.max(routeMap.getZoom(), 8), { duration: 0.7 });
    });
  });
  const detailsBtn = bindRoot.querySelector('[data-action="fuel-details"]');
  if (detailsBtn) detailsBtn.addEventListener("click", () => {
    const box = document.getElementById("plan-fuel-details");
    if (box) box.classList.toggle("hidden");
  });
  const ofpBtn = content.querySelector('[data-action="ofp-sheet"]');
  if (ofpBtn) ofpBtn.addEventListener("click", openOfpSheet);
  bindPlanSummaryActions();
  bindOfpSheetActions();

  updateFlightViews();
}

// ---------- Painel reorganizado: resumo, sanfona de aeroportos e folha do OFP ----------
function planRoleIcao(plan, role) {
  if (!plan) return "";
  if (role === "saida") return normIcao(plan.dep);
  if (role === "chegada") return normIcao(plan.arr);
  return normIcao(plan.alt || ((plan.alternates || [])[0] || {}).icao);
}

function planRoleName(plan, role) {
  const ofp = (plan && plan.ofp) || {};
  if (role === "saida") return (plan && plan.origin) || (ofp.origin || {}).name || "";
  if (role === "chegada") return (plan && plan.destination) || (ofp.destination || {}).name || "";
  const alt = ofp.alternate || {};
  return (plan && plan.alternate) || (plan && (plan.alternates || [])[0] && plan.alternates[0].name) || alt.name || "";
}

function defaultPlanCategory(role, icao) {
  if (role === "saida") return "SID";
  if (role === "alternativa") return "APPROACH";
  const stars = ((flightCharts.procedures[icao] || {}).stars) || [];
  return stars.length ? "STAR" : "APPROACH";
}

function normalizePlanUi(plan) {
  if (!plan) return;
  const ui = plan.ui && typeof plan.ui === "object" ? plan.ui : {};
  ui.aeroportoAberto = ui.aeroportoAberto || "saida";
  ui.categoria = ui.categoria && typeof ui.categoria === "object" ? ui.categoria : {};
  ui.procExpand = ui.procExpand && typeof ui.procExpand === "object" ? ui.procExpand : {};
  ui.otherCharts = ui.otherCharts && typeof ui.otherCharts === "object" ? ui.otherCharts : {};
  PLAN_AIRPORT_ROLES.forEach((entry) => {
    const icao = planRoleIcao(plan, entry.role);
    if (icao && !ui.categoria[icao]) ui.categoria[icao] = defaultPlanCategory(entry.role, icao);
  });
  plan.ui = ui;
}

function currentPlanCategory(plan, role, icao) {
  const ui = (plan && plan.ui) || {};
  const raw = (ui.categoria || {})[icao] || defaultPlanCategory(role, icao);
  return raw === "APPROACH" ? "IAC" : raw;
}

function setPlanUi(plan, mutate, focusSel) {
  const scroller = document.getElementById("plan-scroll");
  const top = scroller ? scroller.scrollTop : 0;
  mutate(plan);
  planStore.set(plan);
  if (scroller) {
    scroller.scrollTop = top;
    if (focusSel) {
      const el = scroller.querySelector(focusSel);
      if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }
}

function planGeneratedCompact(value) {
  if (!value) return "";
  const d = new Date(value);
  if (isNaN(d.getTime())) return escHtml(value);
  const months = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  return `${d.getUTCDate()} ${months[d.getUTCMonth()]} ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")} UTC`;
}

function planAiracChip(plan) {
  const cycle = airacCycle(appAirac);
  const ofpCycle = airacCycle(((plan || {}).ofp || {}).airac);
  const dates = cycle ? airacDatesForCycle(cycle) : null;
  const stale = !!(dates && new Date() > dates.next);
  const diverge = !!(ofpCycle && cycle && ofpCycle !== cycle);
  const cls = !cycle ? "err" : (stale || diverge) ? "warn" : "ok";
  const text = cycle ? "AIRAC " + cycle : "AIRAC --";
  const tip = diverge
    ? `O OFP usa AIRAC ${ofpCycle}; o app usa ${cycle}. Fixos e aerovias podem divergir.`
    : stale ? `AIRAC ${cycle} vencido; o vigente é ${airacForDate(new Date()).cycle}.`
      : `O app usa o AIRAC ${cycle} instalado no X-Plane.`;
  return `<span class="plan-airac-chip ${cls}" data-action="airac-tip">${escHtml(text)}</span>` +
    `<span class="plan-airac-tip">${escHtml(tip)}</span>`;
}

function planProfileChip(plan, calc) {
  const icao = planAircraftCodes(plan)[0] || "—";
  const prof = activeProfileForPlan(plan);
  if (!prof) {
    const tas = effectiveManualTas(plan);
    const tasHint = plan && plan.origem === "manual" && tas > 0
      ? `<span class="plan-profile-chip">usando TAS padrão de ${Math.round(tas)} kt</span>` : "";
    return `<span class="plan-profile-chip warn" data-action="profile-menu">Sem perfil para ${escHtml(icao)}</span>` +
      tasHint +
      `<button class="plan-profile-create" type="button" data-action="create-profile">Criar perfil</button>`;
  }
  if (prof.incompleto) {
    return `<span class="plan-profile-chip warn" data-action="profile-menu">Perfil incompleto: faltam razão de subida e de descida</span>` +
      `<button class="plan-profile-create" type="button" data-action="complete-profile">Completar</button>`;
  }
  const tip = calc && calc.simbriefTip ? escHtml(calc.simbriefTip) : "Clique para escolher outro perfil.";
  const base = plan && plan.perfilBase ? " (tipo base)" : "";
  const alt = numOrNull((((plan || {}).ofp || {}).summary || {}).initial_altitude);
  const teto = numOrNull(prof.tetoServicoFt);
  const tetoChip = alt > 0 && teto > 0 && alt > teto
    ? `<span class="plan-profile-chip warn" title="Teto de serviço do perfil">${escHtml(altitudeLabel(alt))} acima do teto do perfil (${escHtml(altitudeLabel(teto))})</span>`
    : "";
  const labelIcao = normIcaoCode(prof.icao) || normIcaoCode(profileCodes(prof)[0]) || "?";
  return `<span class="plan-profile-chip" data-action="profile-menu" title="${tip}">Perfil: ${escHtml(labelIcao)} · ${escHtml(String(prof.nome || "").trim())}${escHtml(base)}</span>` + tetoChip;
}

function openProfilePicker(plan) {
  if (!plan || !cfgState.perfis.length) { openProfileEditor(null); return; }
  const actions = [{ id: "auto", label: "Automático" }];
  cfgState.perfis.forEach((p) => actions.push({ id: p.id, label: `${p.icao || "—"} · ${p.nome}` }));
  actions.push({ id: "cancel", label: "Cancelar" });
  openAppDialog({
    title: "Perfil de aeronave",
    text: "Escolha o perfil usado no cálculo de TOC/TOD deste voo.",
    actions,
  }).then((id) => {
    if (!id || id === "cancel") return;
    if (id === "auto") autoSelectPlanProfile(plan);
    else { plan.perfilId = id; plan.perfilManual = true; }
    planStore.set(plan);
    refreshActivePlanTocTod();
  });
}

function createProfileFromPlan(plan) {
  const info = (((plan || {}).ofp || {}).aircraft_info) || {};
  const icao = planAircraftCodes(plan)[0] || "";
  const nome = String(info.name || "").trim() || icao;
  // Já estamos na tela do plano: navegar de novo dispara um View Transition e
  // um hashchange que podem fechar a folha recém-aberta. Só navega se vier de
  // outra tela.
  if ((location.hash || "").toLowerCase() !== "#/plano-voo") navigate("#/plano-voo");
  openProfileEditor(null, { icao, nome });
}

function highlightCfgCard(which) {
  navigate("#/config");
  setTimeout(() => {
    const card = document.getElementById("cfg-card-" + which);
    if (!card) return;
    card.classList.add("highlight");
    try { card.scrollIntoView({ block: "nearest", behavior: "smooth" }); } catch (e) {}
    setTimeout(() => card.classList.remove("highlight"), 2000);
  }, 120);
}

function renderPlanSummaryCard(plan, airacChip, profileChip, missingChips) {
  const ofp = (plan && plan.ofp) || {};
  const s = ofp.summary || {}, t = ofp.times || {}, f = ofp.fuel || {};
  const alt = Number(s.initial_altitude);
  const dist = s.route_distance
    ? (String(s.route_distance).replace(/[^\d.,]/g, "") || s.route_distance) + (String(s.route_distance).indexOf("NM") >= 0 ? "" : " NM")
    : (plan.total_distance_nm ? Number(plan.total_distance_nm).toFixed(0) + " NM" : "");
  const items = [
    ["NÍVEL", isFinite(alt) && alt ? "FL" + String(Math.round(alt / 100)).padStart(3, "0") : ""],
    ["DISTÂNCIA", dist],
    ["TEMPO", t.est_time_enroute || plan.block_time || ""],
    ["COMBUSTÍVEL", planAmount(f.plan_ramp || (plan.fuel || {}).block_kg, plan)],
  ].filter((x) => x[1]);
  const kpis = items.map(([label, value]) =>
    `<div class="plan-minikpi"><label>${escHtml(label)}</label><b>${value}</b></div>`).join("");
  const generated = ofp.generated_at
    ? `<div class="plan-summary__meta">OFP ${escHtml(planGeneratedCompact(ofp.generated_at))}` +
      (formatAgo(ofp.generated_at) ? " · " + escHtml(formatAgo(ofp.generated_at)) : "") + `</div>`
    : "";
  return `<section class="plan-summary-card">` +
    `<div class="plan-summary__chips">${airacChip || ""}${profileChip || ""}</div>` +
    (missingChips ? `<div class="plan-summary__missing">${missingChips}</div>` : "") +
    (kpis ? `<div class="plan-summary__kpis">${kpis}</div>` : "") +
    generated + `</section>`;
}

// A folha é um componente único: "Detalhes do OFP" e "Frequências" usam o
// mesmo DOM, a mesma animação de 200 ms e o mesmo Botão voltar/Esc.
function renderOfpSheet(sectionsHtml) {
  ofpSheetHtml = sectionsHtml || "";
  const body = document.getElementById("ofp-sheet-body");
  if (!body) return;
  if (ofpSheetMode !== "freq") body.innerHTML = ofpSheetHtml;
  const sheet = document.getElementById("ofp-sheet");
  if (sheet) sheet.setAttribute("aria-hidden", ofpSheetOpen ? "false" : "true");
}

function openSheet(mode, title, subtitle, html) {
  const sheet = document.getElementById("ofp-sheet");
  if (!sheet) return;
  ofpSheetMode = mode;
  const t = document.getElementById("ofp-sheet-title");
  if (t) t.textContent = title || "";
  const sub = document.getElementById("ofp-sheet-sub");
  if (sub) {
    sub.innerHTML = subtitle || "";
    if (subtitle) sub.removeAttribute("hidden"); else sub.setAttribute("hidden", "hidden");
  }
  const body = document.getElementById("ofp-sheet-body");
  if (body) body.innerHTML = html == null ? "" : html;
  const foot = document.getElementById("ofp-sheet-foot");
  if (foot) foot.hidden = mode !== "perfil-edit";
  ofpSheetOpen = true;
  sheet.classList.add("open");
  sheet.setAttribute("aria-hidden", "false");
  const back = document.getElementById("ofp-sheet-back");
  if (back) back.focus();
}

function openOfpSheet() {
  openSheet("ofp", "Detalhes do OFP", "", ofpSheetHtml);
}

function closeOfpSheet() {
  const sheet = document.getElementById("ofp-sheet");
  if (!sheet) return;
  if (ofpSheetMode === "lnm-import") lnmImportDraft = null;
  ofpSheetOpen = false;
  ofpSheetMode = "";
  sheet.classList.remove("open");
  sheet.setAttribute("aria-hidden", "true");
}

function bindOfpSheetActions() {
  if (ofpSheetBound) return;
  ofpSheetBound = true;
  const back = document.getElementById("ofp-sheet-back");
  if (back) back.addEventListener("click", () => {
    if (ofpSheetMode === "lnm-import") { lnmImportDraft = null; renderPerfisSheet(); }
    else if (ofpSheetMode === "perfil-edit") renderPerfisSheet();
    else closeOfpSheet();
  });
  const body = document.getElementById("ofp-sheet-body");
  if (body) body.addEventListener("click", (e) => {
    const target = e.target && e.target.closest ? e.target.closest("[data-action]") : null;
    if (!target) return;
    const action = target.getAttribute("data-action");
    if (action === "view-ofp") {
      const plan = planStore.get();
      if (plan && plan.ofp && plan.ofp.plan_html) openOfpModal(plan.ofp.plan_html);
    } else if (action === "download-ofp") {
      downloadOfpHtml(planStore.get());
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && ofpSheetOpen) { closeOfpSheet(); e.stopPropagation(); }
  }, true);
}

// ---- Folha de frequências (uso exclusivo do painel compacto) ----
const PLAN_FREQ_GROUPS = [
  { key: "atis", label: "ATIS", types: ["ATIS"] },
  { key: "del", label: "Clearance/Delivery", types: ["DEL", "CLR", "CLD", "CLEARANCE", "DELIVERY"] },
  { key: "gnd", label: "Ground", types: ["GND", "GROUND", "TAXI"] },
  { key: "twr", label: "Tower", types: ["TWR", "TOWER"] },
  { key: "app", label: "Approach", types: ["APP", "APCH", "ARR", "APPROACH"] },
  { key: "dep", label: "Departure", types: ["DEP", "DEPARTURE"] },
  { key: "ctr", label: "Center", types: ["CTR", "CENTER", "RCO"] },
  { key: "afis", label: "AFIS/Informação", types: ["AFIS", "AFI", "INFO", "INFORMATION", "AIS", "FSS"] },
  { key: "unicom", label: "Unicom/CTAF", types: ["UNICOM", "CTAF", "ATF", "A/G", "AG"] },
  { key: "other", label: "Outras", types: [] },
];
const PLAN_FREQ_BADGES = {
  ATIS: "ATIS", DEL: "DEL", CLR: "DEL", GND: "GND", GROUND: "GND", TWR: "TWR",
  APP: "APP", APCH: "APP", DEP: "DEP", CTR: "CTR", AFIS: "AFIS", FSS: "AFIS",
  UNICOM: "UNI", CTAF: "CTAF", "A/G": "A/G", OTHER: "OUT",
};

function planFreqType(f) {
  return String((f && f.type) || "OTHER").trim().toUpperCase() || "OTHER";
}
function planFreqGroupKey(type) {
  const g = PLAN_FREQ_GROUPS.find((x) => x.types.indexOf(type) >= 0);
  return g ? g.key : "other";
}
function planFreqValue(f) {
  const raw = f && (f.mhz != null ? f.mhz : f.frequency);
  const n = Number(raw);
  // Os dados vêm com até 3 casas decimais; apenas normalizamos a impressão.
  return isFinite(n) && raw != null && raw !== "" ? n.toFixed(3) : String(raw == null ? "" : raw);
}
function planFreqSplit(description) {
  const text = String(description || "").trim();
  const at = text.indexOf("/");
  if (at < 0) return { name: text, detail: "" };
  return { name: text.slice(0, at).trim(), detail: text.slice(at + 1).trim() };
}

function renderFrequencySheet(plan, role, icao) {
  const airport = flightCharts.airports[icao] || {};
  const name = airport.name || (airport.local && airport.local.name) || "";
  const freqs = Array.isArray(airport.frequencies) ? airport.frequencies : [];
  const groups = PLAN_FREQ_GROUPS.map((g) => Object.assign({}, g, { items: [] }));
  const byKey = {};
  groups.forEach((g) => { byKey[g.key] = g; });
  const seen = new Set();
  freqs.forEach((f) => {
    const type = planFreqType(f), value = planFreqValue(f);
    const dedupe = type + "|" + value;
    if (seen.has(dedupe)) return;
    seen.add(dedupe);
    byKey[planFreqGroupKey(type)].items.push({ f: f, type: type, value: value });
  });
  groups.forEach((g) => g.items.sort((a, b) => Number(a.value) - Number(b.value)));
  const html = groups.filter((g) => g.items.length).map((g) => {
    const cards = g.items.map((it) => {
      const parts = planFreqSplit(it.f.description);
      const badge = PLAN_FREQ_BADGES[it.type] || (it.type.length <= 6 ? it.type : "OUT");
      return `<button class="freq-card" type="button" data-fc-action="copy-freq" data-value="${escHtml(it.value)}" title="Copiar frequência" aria-label="Copiar frequência ${escHtml(it.value)}">` +
        `<span class="freq-card__badge">${escHtml(badge)}</span>` +
        `<span class="freq-card__main"><b>${escHtml(parts.name || it.type)}</b>` +
        (parts.detail ? `<span class="freq-card__desc">${escHtml(parts.detail)}</span>` : "") + `</span>` +
        `<span class="freq-card__value">${escHtml(it.value)}</span>` +
        `<span class="freq-card__copy">${PLAN_ICON_COPY}</span></button>`;
    }).join("");
    return `<section class="freq-group"><div class="freq-group__title">${escHtml(g.label)} <span>${g.items.length}</span></div>` +
      `<div class="freq-group__list">${cards}</div></section>`;
  }).join("") || `<div class="proc-empty">Sem frequências nos dados para ${escHtml(icao)}</div>`;
  const subtitle = `${escHtml(icao)}${name ? " · " + escHtml(name) : ""}`;
  openSheet("freq", "Frequências", subtitle, html);
}

async function copyFrequency(value) {
  try {
    if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("sem clipboard");
    await navigator.clipboard.writeText(value);
  } catch (e) {
    try {
      const ta = document.createElement("textarea");
      ta.value = value;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    } catch (_) { /* o toast ainda confirma a ação */ }
  }
  showActionToast(value + " copiada", null, { duration: 2000 });
}

function bindPlanSummaryActions() {
  if (planSummaryBound) return;
  planSummaryBound = true;
  document.addEventListener("click", (e) => {
    const t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('[data-action="airac-tip"]')) { highlightCfgCard("airac"); return; }
    if (t.closest('[data-action="profile-menu"]')) { openProfilePicker(planStore.get()); return; }
    if (t.closest('[data-action="create-profile"]')) { createProfileFromPlan(planStore.get()); return; }
    if (t.closest('[data-action="complete-profile"]')) {
      const plan = planStore.get();
      const prof = activeProfileForPlan(plan);
      if (prof) openProfileEditor(prof.id);
      return;
    }
  });
}

function focusPlanAirport(role, opts) {
  const plan = planStore.get();
  if (!plan || !PLAN_AIRPORT_ROLES.some((e) => e.role === role)) return;
  const o = opts || {};
  const icao = planRoleIcao(plan, role);
  if (o.highlightRunway) flightCharts.procUi.highlightRunway[role] = o.highlightRunway;
  setPlanUi(plan, (p) => {
    normalizePlanUi(p);
    p.ui.aeroportoAberto = role;
    if (o.category && icao) p.ui.categoria[icao] = o.category;
  }, `.ap-accordion[data-airport="${role}"] .plan-cat-list`);
  const card = document.querySelector(`.ap-accordion[data-airport="${role}"]`);
  if (card && card.scrollIntoView) card.scrollIntoView({ block: "center", behavior: "smooth" });
}

function renderAirportCards(plan) {
  const host = document.getElementById("plan-airport-cards");
  if (!host) return;
  if (!plan) { host.innerHTML = ""; return; }
  normalizePlanUi(plan);
  host.innerHTML = PLAN_AIRPORT_ROLES.map((entry) => airportCardHtml(plan, entry.role, entry.label)).join("");
}

function airportSummaryChips(plan, role, icao) {
  const cur = (plan && plan[role]) || {};
  const rwy = normRwy(cur.pista) || ofpRunway(plan, role);
  const chip = rwy ? runwayChip(icao, rwy) : null;
  const ofpRwy = ofpRunway(plan, role);
  let html = "";
  if (rwy) {
    const seal = ofpRwy && (!chip || chip.aliases.indexOf(ofpRwy) >= 0)
      ? ` <em class="plan-chip__ofp">OFP</em>` : "";
    html += `<span class="plan-chip plan-chip--rwy">Pista ${escHtml(chip ? chip.ident : rwy)}${seal}</span>`;
  }
  if (role === "saida") {
    html += cur.sidIdent
      ? `<span class="plan-chip ok">SID ${escHtml(cur.sidIdent)}</span>`
      : `<span class="plan-chip muted">Sem SID</span>`;
  } else if (role === "chegada") {
    const parts = [cur.starIdent ? "STAR " + cur.starIdent : "", cur.aproximacaoIdent ? "ILS " + cur.aproximacaoIdent : ""].filter(Boolean);
    html += parts.length
      ? `<span class="plan-chip ok">${escHtml(parts.join(" · "))}</span>`
      : `<span class="plan-chip muted">Sem STAR</span>`;
  }
  if (role === "saida" || role === "chegada") {
    const fix = role === "saida" ? departureFix(plan) : arrivalFix(plan);
    const procs = flightCharts.procedures[icao] || {};
    const pairs = role === "saida"
      ? [["sid", procs.sids, cur.sidIdent]]
      : [["star", procs.stars, cur.starIdent], ["app", procs.approaches, cur.aproximacaoIdent]];
    let linkFix = "";
    pairs.forEach(([kind, list, inserted]) => {
      if (inserted || linkFix || !fix) return;
      if ((Array.isArray(list) ? list : []).some((p) => procLinksFix(p, fix, kind))) linkFix = fix;
    });
    if (linkFix) html += `<span class="mag-tag plan-chip--link">Liga em ${escHtml(linkFix)}</span>`;
  }
  return html;
}

function airportCardHtml(plan, role, label) {
  normalizePlanUi(plan);
  const icao = planRoleIcao(plan, role);
  const open = plan.ui.aeroportoAberto === role;
  const chips = airportSummaryChips(plan, role, icao);
  return `<section class="ap-accordion${open ? " open" : ""}" data-airport="${role}" data-icao="${escHtml(icao)}">` +
    `<button class="ap-accordion__head" type="button" data-fc-action="airport-toggle" data-role="${role}" aria-expanded="${open}">` +
    `<span class="ap-accordion__line"><b class="ap-accordion__icao">${escHtml(icao || "—")}</b>` +
    `<span class="ap-accordion__name">${escHtml(planRoleName(plan, role))}</span></span>` +
    `<span class="ap-accordion__line ap-accordion__line--sub"><span class="ap-accordion__role">${escHtml(label)}</span>${chips}</span>` +
    `<span class="ap-accordion__chev">${PLAN_ICON_CHEVRON}</span></button>` +
    (open ? `<div class="ap-accordion__body">${airportCardBody(plan, role, icao)}</div>` : "") +
    `</section>`;
}

function airportInfoFor(plan, role, icao) {
  const api = flightCharts.airports[icao] || {};
  const ofp = (plan && plan.ofp) || {};
  const part = role === "saida" ? (ofp.origin || {}) : role === "chegada" ? (ofp.destination || {}) : (ofp.alternate || {});
  const w = api.weather || {};
  const ofpMetarRaw = role === "saida"
    ? String(part.metar || (plan && plan.origin_metar) || "")
    : role === "chegada"
      ? String(part.metar || (plan && plan.destination_metar) || "")
      : String(part.metar || "");
  const metarRaw = ofpMetarRaw || String((w.metar || {}).raw || "");
  const tafRaw = String(part.taf || "") || String((w.taf || {}).raw || "");
  const info = Object.assign({}, api, {
    ident: icao, icao: icao,
    name: api.name || part.name || planRoleName(plan, role),
    city: api.city || "", iso_country: api.iso_country || "", type: api.type || "",
    elevation_ft: api.elevation_ft != null ? api.elevation_ft
      : (role === "saida" ? (plan && plan.origin_elev) : role === "chegada" ? (plan && plan.destination_elev) : null),
    lat: api.lat != null ? api.lat : (role === "saida" ? (plan && plan.origin_lat) : role === "chegada" ? (plan && plan.destination_lat) : null),
    lon: api.lon != null ? api.lon : (role === "saida" ? (plan && plan.origin_lon) : role === "chegada" ? (plan && plan.destination_lon) : null),
    weather: {
      metar: Object.assign({}, w.metar || {}, { raw: metarRaw }),
      taf: Object.assign({}, w.taf || {}, { raw: tafRaw }),
    },
    frequencies: Array.isArray(api.frequencies) ? api.frequencies : [],
    runways: Array.isArray(api.runways) ? api.runways : [],
  });
  info.__source = ofpMetarRaw ? "OFP" : "ao vivo";
  return info;
}

function airportCardBody(plan, role, icao) {
  const info = airportInfoFor(plan, role, icao);
  const card = AirportInfoCard(info, {
    compact: true, icao: icao, role: role, hideTitle: true,
    sourceLabel: info.__source,
    runwaysHtml: runwayChipsHtml(plan, role, icao),
  });
  const charts = flightCharts.charts[icao] || [];
  const groups = chartGroups(charts);
  const cats = PLAN_CHART_CATS.filter((t) => (groups[t] || []).length > 0);
  const active = currentPlanCategory(plan, role, icao);
  const rwy = normRwy((plan[role] || {}).pista) || ofpRunway(plan, role);
  const context = `${escHtml(icao || "—")} · ${charts.length} cartas em ${cats.length} categorias. Escolha a categoria.`;
  const insertedPills = {};
  PLAN_CHART_CATS.forEach((t) => {
    const k = t === "SID" ? "sid" : t === "STAR" ? "star" : t === "IAC" ? "app" : "";
    if (k && selectedProcedure(plan, k)) insertedPills[t] = true;
  });
  const pills = CategoryPills(groups, { types: cats, active: active, compact: true, role: role, icao: icao, inserted: insertedPills });
  const ofpRwy = ofpRunway(plan, role);
  const sameRwy = !!rwy && !!ofpRwy && normRwy(rwy) === normRwy(ofpRwy);
  const ofpBit = sameRwy
    ? `<span class="plan-chip ok plan-breadcrumb__ofp">OFP</span>`
    : (ofpRwy ? `<span class="plan-chip warn plan-breadcrumb__diff">Difere do OFP (${escHtml(ofpRwy)})</span>` : "");
  const breadcrumb = ["ADC", "VAC"].indexOf(active) >= 0 ? "" :
    `<div class="plan-breadcrumb"><button class="chart-back" type="button" data-fc-action="runway-scroll" data-role="${role}">${uiIcon("back")} Pistas</button>` +
    `<span>Pista ${escHtml(rwy || "—")}</span>${ofpBit}</div>`;
  const list = renderPlanCategoryList(plan, role, icao, active);
  return `<div class="ap-accordion__inner">${card}` +
    `<div class="plan-charts-area"><div class="plan-context">${context}</div>` +
    `<div class="plan-cats">${pills}</div>${breadcrumb}` +
    `<div class="plan-cat-list">${list}</div></div></div>`;
}

function runwayChipsHtml(plan, role, icao) {
  const runways = runwayList(icao);
  if (!runways.length) {
    return `<div class="proc-empty">Sem dados de pista para ${escHtml(icao)} neste conjunto de dados</div>`;
  }
  const chosen = normRwy((plan[role] || {}).pista);
  const ofpRwy = ofpRunway(plan, role);
  const highlighted = flightCharts.procUi.highlightRunway[role];
  const chips = runways.map((r) => {
    const selected = chosen && r.aliases.indexOf(chosen) >= 0;
    const meta = [r.lengthM ? r.lengthM.toLocaleString("pt-BR") + " m" : "",
      r.heading != null ? String(r.heading).padStart(3, "0") + "°" : ""].filter(Boolean).join(" · ");
    const comp = windComponents(ofpMetar(plan, role) || ((flightCharts.airports[icao] || {}).weather || {}).metar && (flightCharts.airports[icao] || {}).weather.metar.raw, r.heading);
    return `<button class="rwy-chip${selected ? " selected" : ""}${highlighted && r.aliases.indexOf(highlighted) >= 0 ? " highlight" : ""}"` +
      ` type="button" data-fc-action="runway" data-role="${role}" data-rw="${escHtml(r.ident)}"` +
      ` data-aliases="${escHtml(r.aliases.join(","))}" aria-label="Pista ${escHtml(r.ident)}">` +
      `<b>${escHtml(r.ident)}</b>` +
      `<span class="rwy-chip__meta">${escHtml(meta)}</span>` +
      (r.otherAliases.length ? `<span class="rwy-chip__alias">também ${escHtml(r.otherAliases.join(", "))}</span>` : "") +
      (r.aliases.indexOf(ofpRwy) >= 0 ? `<span class="rwy-chip__ofp">OFP</span>` : "") +
      (comp ? `<span class="rwy-chip__wind">proa ${comp.head} kt · través ${comp.cross} kt</span>` : "") +
      `</button>`;
  }).join("");
  return `<div class="rwy-chips">${chips}</div>`;
}

function planProcUiKey(icao, cat) {
  return normIcao(icao) + ":" + String(cat || "");
}
function planCategoryKind(cat) {
  return cat === "SID" ? "sid" : cat === "STAR" ? "star" : cat === "IAC" ? "app" : "";
}
function insertedCategoryRow(plan, role, cat, icao) {
  const kind = planCategoryKind(cat);
  if (!kind) return null;
  const proc = selectedProcedure(plan, kind);
  if (!proc) return null;
  const code = normIcao(icao || (kind === "sid" ? plan.dep : plan.arr));
  const row = makeProcRow(plan, role, kind, proc, code);
  row.ident = String(proc.ident || "");
  return row;
}
function planProcExpanded(plan, icao, cat) {
  const ui = (plan && plan.ui) || {};
  return !!((ui.procExpand || {})[planProcUiKey(icao, cat)]);
}
function setPlanProcExpanded(plan, icao, cat, value) {
  normalizePlanUi(plan);
  plan.ui.procExpand[planProcUiKey(icao, cat)] = !!value;
}
function planOtherChartsOpen(plan, icao, cat) {
  const ui = (plan && plan.ui) || {};
  return !!((ui.otherCharts || {})[planProcUiKey(icao, cat)]);
}
function setPlanOtherChartsOpen(plan, icao, cat, value) {
  normalizePlanUi(plan);
  plan.ui.otherCharts[planProcUiKey(icao, cat)] = !!value;
}

function planProcCardHtml(plan, row, icao, opts) {
  const proc = row.proc || {}, kind = row.kind, role = row.role;
  const ident = String(proc.ident || "");
  const inserted = !!selectedProcTransition(plan, kind, proc);
  const preview = isProcPreview(role, kind, proc);
  const rwy = normRwy((plan[role] || {}).pista);
  const chart = findMatchingChart(icao, proc, kind, rwy);
  const key = chart ? chartKey(chart) : "";
  const nfixes = Array.isArray(proc.fixes) ? proc.fixes.length : (Array.isArray(proc.legs) ? proc.legs.length : 0);
  const segs = procedureSegments(plan, row);
  const nm = segs.length ? Math.round(segs[0].rows.reduce((a, r) => a + (parseApprox(r.distance) || 0), 0)) : 0;
  const label = kind === "sid" ? "SID" : kind === "star" ? "STAR" : String(proc.approach_type || "APCH").toUpperCase();
  const meta = [label, proc.runway ? "RWY " + normRwy(proc.runway) : "", nfixes + " fixos", nm ? "≈" + nm + " NM" : ""].filter(Boolean).join(" · ");
  const viewText = opts && opts.withLabels ? `<span>Ver carta</span>` : "";
  const view = chart
    ? `<button class="plan-proc-card__icon${viewText ? " labeled" : ""}" type="button" data-fc-action="view-chart" data-key="${escHtml(key)}" data-role="${role}" title="Ver carta" aria-label="Ver carta">${PLAN_ICON_DOC}${viewText}</button>`
    : `<button class="plan-proc-card__icon" type="button" disabled title="Carta não encontrada" aria-label="Carta não encontrada">${PLAN_ICON_DOC}</button>`;
  const pin = chart
    ? `<button class="chart-pin${isChartPinned(plan, key) ? " pinned" : ""}" type="button" data-fc-action="pin" data-key="${escHtml(key)}" data-role="${role}" title="Fixar no voo" aria-label="Fixar no voo">${isChartPinned(plan, key) ? PLAN_ICON_PINNED : PLAN_ICON_PIN}</button>`
    : "";
  const action = inserted
    ? `<span class="plan-proc-card__done">${PLAN_ICON_CHECK_GREEN}<span>No plano</span></span>` +
      `<button class="plan-proc-card__remove" type="button" data-fc-action="remove-proc" data-role="${role}">Remover</button>`
    : `<button class="plan-proc-card__insert" type="button" data-fc-action="insert-one" data-role="${role}" data-kind="${kind}" data-ident="${escHtml(ident)}">Inserir no plano</button>`;
  return `<div class="plan-proc-card${row.linked ? " linked" : ""}${inserted ? " in-plan" : ""}${preview ? " selected" : ""}"` +
    ` data-fc-action="proc" data-role="${role}" data-kind="${kind}" data-ident="${escHtml(ident)}"` +
    ` data-transition="${escHtml(String(row.transition || proc.transition || ""))}" tabindex="0" role="button">` +
    `<div class="plan-proc-card__main"><div class="plan-proc-card__id">${escHtml(ident)}` +
    (row.linked && row.fix ? ` <span class="mag-tag">Liga em ${escHtml(row.fix)}</span>` : "") +
    (inserted && !(opts && opts.insertedOnly) ? ` <span class="inplan-tag">No plano</span>` : "") +
    `</div><div class="plan-proc-card__meta">${escHtml(meta)}</div></div>` +
    `<div class="plan-proc-card__actions">${view}${pin}${action}</div></div>`;
}

function planNoProcCardHtml(plan, role, kind) {
  const labels = {
    sid: "Sem SID · direto ao primeiro fixo",
    star: "Sem STAR · direto ao último fixo",
    app: "Sem aproximação · visual",
  };
  const active = !insertedProcRows(plan, role).some((r) => r.kind === kind);
  const preview = procUiSelection(role).none === kind;
  return `<div class="plan-proc-none${active ? " active" : ""}${preview ? " selected" : ""}"` +
    ` data-fc-action="no-proc" data-role="${role}" data-kind="${kind}" tabindex="0" role="button">` +
    `<span>${escHtml(labels[kind] || "Sem procedimento")}</span>${active ? CHECK_ICON : ""}</div>`;
}

function renderPlanCategoryList(plan, role, icao, cat) {
  const charts = flightCharts.charts[icao] || [];
  const chartOpts = { compact: true, withPin: true, role: role, gridOnly: true, emptyText: "Sem cartas nesta categoria" };
  if (cat === "ADC" || cat === "VAC") {
    return ChartList(charts.filter((c) => c.type === cat), chartOpts);
  }
  const procs = flightCharts.procedures[icao] || {};
  const kind = cat === "SID" ? "sid" : cat === "STAR" ? "star" : "app";
  const raw = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
  const rwy = normRwy((plan[role] || {}).pista);
  const inRwy = procsForRunway(raw, rwy, icao);
  let fix = role === "saida" ? departureFix(plan) : arrivalFix(plan);
  if (kind === "app") {
    const cur = plan.chegada || {};
    const star = (Array.isArray(procs.stars) ? procs.stars : []).find((p) => normIdent(p.ident) === normIdent(cur.starIdent));
    if (star && Array.isArray(star.fixes) && star.fixes.length) {
      const last = star.fixes[star.fixes.length - 1];
      if (last && last.ident) fix = String(last.ident).toUpperCase();
    }
  }
  const rows = inRwy.map((p) => makeProcRow(plan, role, kind, p, icao));
  rows.forEach((r) => { r.fix = fix; r.linked = procLinksFix(r.proc, fix, kind); });
  rows.sort((a, b) => (b.linked ? 1 : 0) - (a.linked ? 1 : 0));
  const matched = new Set();
  inRwy.forEach((p) => {
    const c = findMatchingChart(icao, p, kind, rwy);
    if (c) matched.add(chartKey(c));
  });
  const unmatched = charts.filter((c) => c.type === cat && !matched.has(chartKey(c)));
  const categoryLabel = cat === "IAC" ? "APPROACH" : cat;
  const insRow = insertedCategoryRow(plan, role, cat, icao);
  if (insRow) {
    insRow.fix = fix;
    insRow.linked = procLinksFix(insRow.proc, fix, kind);
    const expanded = planProcExpanded(plan, icao, cat);
    if (!expanded) {
      let html = `<div class="plan-proc-collapsed">` +
        planProcCardHtml(plan, insRow, icao, { withLabels: true, insertedOnly: true }) +
        `<button class="plan-proc-swap" type="button" data-fc-action="proc-expand" data-role="${role}" data-icao="${escHtml(icao)}" data-cat="${escHtml(cat)}">Trocar procedimento</button>` +
        `</div>`;
      const othersOpen = planOtherChartsOpen(plan, icao, cat);
      html += `<button class="plan-other-toggle${othersOpen ? " open" : ""}" type="button" data-fc-action="other-charts" data-role="${role}" data-icao="${escHtml(icao)}" data-cat="${escHtml(cat)}">` +
        `${PLAN_ICON_CHEVRON}<span>Outras cartas de ${escHtml(categoryLabel)} (${unmatched.length})</span></button>`;
      if (othersOpen && unmatched.length) html += `<div class="chart-group">${ChartList(unmatched, chartOpts)}</div>`;
      return html;
    }
    const isIns = (r) => normIdent(r.proc && r.proc.ident) === normIdent(insRow.proc && insRow.proc.ident);
    rows.sort((a, b) => (isIns(b) ? 1 : 0) - (isIns(a) ? 1 : 0) || (b.linked ? 1 : 0) - (a.linked ? 1 : 0));
    const head = `<button class="plan-proc-swap plan-proc-collapse" type="button" data-fc-action="proc-collapse" data-role="${role}" data-icao="${escHtml(icao)}" data-cat="${escHtml(cat)}">Recolher</button>`;
    let html = head + (rows.length
      ? rows.map((r) => planProcCardHtml(plan, r, icao)).join("")
      : `<div class="proc-empty">Sem procedimentos para a pista ${escHtml(rwy || "—")}</div>`);
    if (kind !== "app") html += planNoProcCardHtml(plan, role, kind);
    if (unmatched.length) {
      html += `<div class="chart-group__title">Cartas desta categoria</div>` + ChartList(unmatched, chartOpts);
    }
    return html;
  }
  let html = rows.length
    ? rows.map((r) => planProcCardHtml(plan, r, icao)).join("")
    : `<div class="proc-empty">Sem procedimentos para a pista ${escHtml(rwy || "—")}</div>`;
  if (kind !== "app") html += planNoProcCardHtml(plan, role, kind);
  if (unmatched.length) {
    html += `<div class="chart-group__title">Cartas desta categoria</div>` + ChartList(unmatched, chartOpts);
  }
  return html;
}

function openOfpModal(html) {
  let modal = document.getElementById("plan-ofp-modal");
  if (!modal) {
    modal = document.createElement("div");
    modal.id = "plan-ofp-modal";
    modal.className = "plan-modal hidden";
    modal.innerHTML = `<div class="plan-modal__bar"><div class="plan-modal__title">OFP completo</div>` +
      `<button class="plan-modal__close" type="button" data-close><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>Fechar</button></div>` +
      `<iframe sandbox="" title="OFP completo"></iframe>`;
    document.body.appendChild(modal);
    modal.querySelector("[data-close]").addEventListener("click", closeOfpModal);
  }
  modal.classList.remove("hidden");
  modal.querySelector("iframe").srcdoc = html || "<pre>Sem texto bruto disponível.</pre>";
}

function closeOfpModal() {
  const modal = document.getElementById("plan-ofp-modal");
  if (modal) modal.classList.add("hidden");
}

// ---------- Etapa 5B: pistas, procedimentos e cartas ligadas ----------
function normIcao(v) { return String(v || "").trim().toUpperCase(); }

function hasFlightData(icao) {
  const k = normIcao(icao);
  return Object.prototype.hasOwnProperty.call(flightCharts.procedures, k) &&
    Object.prototype.hasOwnProperty.call(flightCharts.charts, k) &&
    Object.prototype.hasOwnProperty.call(flightCharts.airports, k);
}

async function fetchFlightData(icao) {
  const k = normIcao(icao);
  if (!/^[A-Z0-9]{3,4}$/.test(k)) return null;
  if (hasFlightData(k)) {
    return { procedures: flightCharts.procedures[k], charts: flightCharts.charts[k], airport: flightCharts.airports[k] };
  }
  if (flightCharts.pending[k]) { await flightCharts.pending[k]; }
  else {
    flightCharts.pending[k] = (async () => {
      const [procedures, chartData, airport] = await Promise.all([
        api(`/api/procedures?icao=${encodeURIComponent(k)}`).catch(() => null),
        api(`/api/charts?icao=${encodeURIComponent(k)}`).catch(() => ({ charts: [] })),
        api(`/api/airports/${encodeURIComponent(k)}`).catch(() => null),
      ]);
      flightCharts.procedures[k] = procedures && typeof procedures === "object" ? procedures : null;
      flightCharts.charts[k] = Array.isArray(chartData && chartData.charts) ? chartData.charts : [];
      flightCharts.airports[k] = airport && typeof airport === "object" ? airport : null;
    })().finally(() => { delete flightCharts.pending[k]; });
    await flightCharts.pending[k];
  }
  return { procedures: flightCharts.procedures[k], charts: flightCharts.charts[k], airport: flightCharts.airports[k] };
}

async function ensurePlanFlightData(plan) {
  if (!plan) return;
  const icaos = [plan.dep, plan.arr, plan.alt].filter(Boolean).map(normIcao);
  await Promise.all(icaos.map(fetchFlightData));
}

function compactText(v) { return String(v || "").toUpperCase().replace(/[^A-Z0-9]/g, ""); }
function textTokens(v) { return String(v || "").toUpperCase().replace(/[^A-Z0-9]+/g, " ").trim().split(" ").filter(Boolean); }
function normIdent(v) { return compactText(v); }

function normRwy(v) {
  const s = String(v || "").toUpperCase().replace(/\b(RWY|RW)\b/g, " ").replace(/[^A-Z0-9]+/g, " ").trim();
  const m = s.match(/(\d{1,2})([LRC]?)/);
  if (!m) return "";
  return m[1].padStart(2, "0") + m[2];
}

function chartKey(chart) {
  return [chart && chart.source, chart && chart.id, chart && chart.page || 1].join("|");
}

function chartCopy(chart) {
  if (!chart) return null;
  return {
    id: chart.id, name: chart.name, type: chart.type, url: chart.url,
    source: chart.source, page: chart.page || 1, runway: chart.runway || "",
    pages: chart.pages || 1,
  };
}

function routeFixIdents(plan) {
  const skip = new Set(["TOC", "TOD", "TOPC", "TOPD", "DCT"]);
  const ids = [];
  const dep = normIcao(plan && plan.dep), arr = normIcao(plan && plan.arr);
  const push = (raw, sidStar) => {
    const id = normIcao(raw);
    if (!id || skip.has(id) || id === dep || id === arr) return;
    if (String(sidStar || "0") === "1") return;
    if (ids.indexOf(id) < 0) ids.push(id);
  };
  ((plan && plan.waypoints) || []).forEach((w) => push(w && w.ident, w && w.is_sid_star));
  if (!ids.length) {
    ((plan && plan.ofp && plan.ofp.navlog) || []).forEach((x) => {
      if (x && x.pos_lat != null && x.pos_long != null) push(x.ident, x.is_sid_star);
    });
  }
  return ids;
}

function departureFix(plan) { const ids = routeFixIdents(plan); return ids.length ? ids[0] : ""; }
function arrivalFix(plan) { const ids = routeFixIdents(plan); return ids.length ? ids[ids.length - 1] : ""; }

function ofpRunway(plan, role) {
  const ofp = (plan && plan.ofp) || {};
  const raw = role === "saida"
    ? (plan && plan.origin_rwy) || (ofp.origin && ofp.origin.plan_rwy)
    : (plan && plan.destination_rwy) || (ofp.destination && ofp.destination.plan_rwy);
  return normRwy(raw);
}

function ofpMetar(plan, role) {
  const ofp = (plan && plan.ofp) || {};
  const raw = role === "saida"
    ? (ofp.origin && ofp.origin.metar) || (plan && plan.origin_metar)
    : (ofp.destination && ofp.destination.metar) || (plan && plan.destination_metar);
  return String(raw || "");
}

function normalizePlanRole(plan, role) {
  const prev = (plan && plan[role]) && typeof plan[role] === "object" ? plan[role] : {};
  const rwy = ofpRunway(plan, role);
  const base = {
    pista: prev.pista || rwy,
    pistaAliases: Array.isArray(prev.pistaAliases) && prev.pistaAliases.length
      ? prev.pistaAliases.slice() : (prev.pista ? [normRwy(prev.pista)] : [rwy].filter(Boolean)),
    inserido: !!prev.inserido,
    anchorFix: prev.anchorFix || "",
  };
  if (role === "saida") {
    return { ...base, sidIdent: prev.sidIdent || "", transicao: prev.transicao || "" };
  }
  return {
    ...base,
    starIdent: prev.starIdent || "", transicao: prev.transicao || "",
    aproximacaoIdent: prev.aproximacaoIdent || "", transicaoApp: prev.transicaoApp || "",
  };
}

async function preparePlanFlightInfo(plan) {
  if (!plan) return;
  plan.saida = normalizePlanRole(plan, "saida");
  plan.chegada = normalizePlanRole(plan, "chegada");
  plan.cartasVoo = Array.isArray(plan.cartasVoo) ? plan.cartasVoo : [];
  plan.cartasRemovidas = Array.isArray(plan.cartasRemovidas) ? plan.cartasRemovidas : [];
  await ensurePlanFlightData(plan);
  revalidatePlanProcedures(plan);
  suggestFlightCharts(plan);
}

// Uma cabeceira = um chip. runwayKey separa número e sufixo (L/R/C).
function runwayKey(id) {
  const raw = String(id == null ? "" : id).trim().toUpperCase().replace(/^RW\s*Y?\s*/, "");
  const m = raw.match(/^(\d{1,2})([LRC]?)$/);
  if (!m) return { num: raw, lado: "" };
  return { num: String(Number(m[1])).padStart(2, "0"), lado: m[2] || "" };
}

function runwayList(icao) {
  const airport = flightCharts.airports[icao] || {};
  const procedures = flightCharts.procedures[icao] || {};
  const local = Array.isArray(airport.local && airport.local.runways) ? airport.local.runways : [];
  const outer = Array.isArray(airport.runways) ? airport.runways : [];
  const cifpRws = Array.isArray(procedures.runways) ? procedures.runways : [];
  const entries = new Map();
  const addEntry = (r, source) => {
    const ident = normRwy(r && r.ident);
    if (!ident || entries.has(ident)) return;
    if (!isFinite(Number(r.lat)) || !isFinite(Number(r.lon))) return;
    entries.set(ident, { ident, lat: Number(r.lat), lon: Number(r.lon), source });
  };
  local.forEach((r) => addEntry(r, "navdata"));
  cifpRws.forEach((r) => addEntry(r, "cifp"));

  // Pistas físicas vêm do OurAirports (le/he). EGLL tem duas com número 09 e
  // duas com 27; EDDG tem uma só com 07 e uma só com 25.
  const physicalCount = (num) => outer.filter((o) =>
    [normRwy(o && o.le_ident), normRwy(o && o.he_ident)].some((x) => runwayKey(x).num === num)).length;
  const samePhysicalEnd = (a, b) => {
    const key = runwayKey(a.ident);
    if (key.num !== runwayKey(b.ident).num) return false;
    if (physicalCount(key.num) === 1) return true;
    return nmBetween(a.lat, a.lon, b.lat, b.lon) * 1852 < 50;
  };

  const groups = [];
  entries.forEach((e) => {
    const group = groups.find((g) => g.some((m) => samePhysicalEnd(m, e)));
    if (group) group.push(e); else groups.push([e]);
  });

  const sideRank = { "": 0, L: 1, R: 2, C: 3 };
  const result = groups.map((members) => {
    members.sort((a, b) => (sideRank[runwayKey(a.ident).lado] ?? 9) - (sideRank[runwayKey(b.ident).lado] ?? 9) ||
      a.ident.localeCompare(b.ident, "pt-BR", { numeric: true }));
    const primary = members[0];
    let lengthM = null, heading = null;
    for (const member of [primary, ...members.slice(1)]) {
      const our = outer.find((o) => [normRwy(o && o.le_ident), normRwy(o && o.he_ident)].indexOf(member.ident) >= 0);
      if (our) {
        if (lengthM == null && our.length_ft != null && isFinite(Number(our.length_ft))) {
          lengthM = Math.round(Number(our.length_ft) * 0.3048 / 10) * 10;
        }
        if (heading == null) {
          const otherIdent = normRwy(our.le_ident) === member.ident ? our.he_ident : our.le_ident;
          const other = local.find((x) => normRwy(x && x.ident) === otherIdent);
          if (other && isFinite(Number(other.lat)) && isFinite(Number(other.lon))) {
            heading = Math.round((bearing(member.lat, member.lon, Number(other.lat), Number(other.lon)) + 360) % 360);
          }
        }
      }
      const fromCifp = cifpRws.find((x) => normRwy(x && x.ident) === member.ident);
      if (lengthM == null && fromCifp && fromCifp.length_m != null && isFinite(Number(fromCifp.length_m))) {
        lengthM = Math.round(Number(fromCifp.length_m) / 10) * 10;
      }
      if (heading == null && fromCifp && fromCifp.heading != null && isFinite(Number(fromCifp.heading))) {
        heading = Math.round(Number(fromCifp.heading));
      }
      if (lengthM != null && heading != null) break;
    }
    return {
      ident: primary.ident,
      aliases: members.map((m) => m.ident),
      otherAliases: members.slice(1).map((m) => m.ident),
      lat: primary.lat, lon: primary.lon,
      lengthM, heading, source: primary.source,
    };
  });
  result.sort((a, b) => a.ident.localeCompare(b.ident, "pt-BR", { numeric: true }));
  return result;
}

function runwayChip(icao, ident) {
  const target = normRwy(ident);
  if (!target) return null;
  const list = runwayList(icao);
  return list.find((c) => c.aliases.indexOf(target) >= 0) ||
    (target ? { ident: target, aliases: [target], otherAliases: [], lat: null, lon: null } : null);
}

function procRunwayTokens(proc) {
  const out = [];
  [proc && proc.runway, proc && proc.transition].forEach((v) => {
    if (v && String(v).trim()) out.push(String(v).trim().toUpperCase());
  });
  (Array.isArray(proc && proc.legs) ? proc.legs : []).forEach((l) => {
    if (l && /^RW\d/.test(String(l.fix || "").toUpperCase())) out.push(String(l.fix).trim().toUpperCase());
  });
  return out;
}

// RW07B é o token "ambas" do CIFP: vale para 07L e 07R. RW07 vale para
// qualquer alias de número 07 (a cabeceira principal ou um sufixo guardado).
function procMatchesRunwayChip(proc, chip) {
  const tokens = procRunwayTokens(proc);
  if (!tokens.length) return true;
  const aliases = (chip && chip.aliases) || (chip && chip.ident ? [chip.ident] : []);
  return tokens.some((raw) => {
    if (raw.indexOf("ALL") >= 0) return true;
    const m = raw.match(/^RW(\d{1,2})([LRCB]?)$/);
    if (!m) return false;
    const num = m[1].padStart(2, "0"), side = m[2];
    if (side === "B") return aliases.some((a) => runwayKey(a).num === num);
    const target = num + side;
    return aliases.some((a) => normRwy(a) === target);
  });
}

function procsForRunway(list, rwy, icao) {
  const target = normRwy(rwy);
  if (!target) return Array.isArray(list) ? list : [];
  const chip = (icao ? runwayChip(icao, target) : null) || { ident: target, aliases: [target] };
  return (Array.isArray(list) ? list : []).filter((p) => procMatchesRunwayChip(p, chip));
}

function parseMetarWind(raw) {
  const m = String(raw || "").match(/(?:^|\s)(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT\b/);
  if (!m) return null;
  return { dir: m[1] === "VRB" ? null : Number(m[1]), kt: Number(m[2]), gust: m[3] ? Number(m[3]) : null };
}

function windComponents(raw, heading) {
  const w = parseMetarWind(raw);
  if (!w || w.dir == null || heading == null || !isFinite(Number(heading))) return null;
  const diff = ((w.dir - Number(heading) + 540) % 360) - 180;
  const rad = diff * Math.PI / 180;
  return { dir: w.dir, kt: w.kt, head: Math.round(w.kt * Math.cos(rad)), cross: Math.abs(Math.round(w.kt * Math.sin(rad))) };
}

function procLinksFix(proc, fix, kind) {
  if (!proc || !fix) return false;
  const target = normIdent(fix);
  const fixes = Array.isArray(proc.fixes) ? proc.fixes : [];
  const transition = normIdent(proc.transition);
  if (transition === target) return true;
  // Um procedimento "liga na rota" quando o fixo aparece em qualquer ponto da
  // sequência: a rota pode entrar/sair por uma transição intermediária (ex.:
  // STAR BARM1H passa por SABER entre LOGAN e BRASO).
  return fixes.some((f) => normIdent(f && f.ident) === target);
}

function transitionsFor(list, ident) {
  const out = [];
  (Array.isArray(list) ? list : []).forEach((p) => {
    if (normIdent(p && p.ident) !== normIdent(ident)) return;
    const t = String((p && p.transition) || "").trim();
    if (t && out.indexOf(t) < 0) out.push(t);
  });
  return out;
}

function chartMatchesRunway(chart, rwy, icao) {
  const target = normRwy(rwy);
  if (!target) return true;
  const chip = (icao ? runwayChip(icao, target) : null) || { aliases: [target] };
  const targets = chip.aliases || [target];
  const declared = normRwy(chart && chart.runway);
  if (declared && targets.indexOf(declared) >= 0) return true;
  const name = String((chart && chart.name) || "").toUpperCase();
  const re = /\bRWY\s+(\d{1,2}[LRC]?(?:\s*\/\s*\d{1,2}[LRC]?)?)/g;
  let m, foundAny = false;
  while ((m = re.exec(name))) {
    foundAny = true;
    const candidates = m[1].replace(/\s+/g, "").split("/").map(normRwy);
    if (candidates.some((c) => targets.indexOf(c) >= 0)) return true;
  }
  return !foundAny && !declared;
}

function identMatches(ident, title) {
  const proc = normIdent(ident);
  if (!proc) return false;
  const tokens = textTokens(title);
  if (compactText(title).indexOf(proc) >= 0) return true;
  const pair = String(ident || "").toUpperCase().match(/^([A-Z]{2,6})[\s-]?(\d[A-Z])$/);
  if (pair) {
    const prefix = pair[1], suffix = pair[2];
    if (tokens.indexOf(suffix) >= 0 && tokens.some((t) => t.indexOf(prefix) === 0)) return true;
  }
  const abbr = String(ident || "").toUpperCase().match(/^([A-Z]{4})(\d[A-Z])$/);
  if (abbr && tokens.indexOf(abbr[2]) >= 0 && tokens.some((t) => t.length >= 5 && t.indexOf(abbr[1]) === 0)) return true;
  return false;
}

function isAirportChart(chart) { return /^(ADC|AGMC|PDC|AOC|VAC)$/.test(String((chart && chart.type) || "").toUpperCase()); }

function findMatchingChart(icao, proc, kind, rwy) {
  const typeRx = kind === "sid" ? /^(SID|OID)$/ : kind === "star" ? /^STAR$/ : /^(IAC|APCH)$/;
  const charts = (flightCharts.charts[icao] || []).filter((c) =>
    typeRx.test(String(c.type || "").toUpperCase()) && chartMatchesRunway(c, rwy, icao));
  const direct = charts.find((c) => identMatches(proc && proc.ident, c.name));
  if (direct) return direct;
  if (kind !== "app") return null;
  // Ident CIFP de aproximação codifica o tipo e a pista (I09L = ILS RWY 09L),
  // enquanto a carta pode trazer apenas o designador local (I-AA). Casar por
  // tipo + pista + prefixo é inequívoco e não depende do id do PDF.
  const code = String((proc && proc.ident) || "").toUpperCase().match(/^([ILRNV])(\d{2}[LRC]?)$/);
  if (!code) return null;
  const kinds = { I: /ILS|LLZ/, L: /LOC|LLZ/, R: /RNAV|RNP|GNSS/, N: /NDB/, V: /VOR/ };
  const rx = kinds[code[1]];
  const candidates = charts.filter((c) => rx.test(String(c.name || "").toUpperCase()));
  const proper = candidates.find((c) => /APPROACH CHART/.test(String(c.name || "").toUpperCase()));
  if (proper) return proper;
  const nonInitial = candidates.find((c) => !/INITIAL APPROACH PROCEDURES/.test(String(c.name || "").toUpperCase()));
  return nonInitial || candidates[0] || null;
}

function isChartPinned(plan, key) {
  return !!((plan && plan.cartasVoo) || []).some((e) => e && e.role === "fixada" && e.key === key);
}

function sortedFlightCharts(entries) {
  const rank = { saida: 0, chegada: 1, alternativa: 2, fixada: 3 };
  return entries.slice().sort((a, b) => (rank[a.role] == null ? 9 : rank[a.role]) - (rank[b.role] == null ? 9 : rank[b.role]));
}

function suggestFlightCharts(plan) {
  if (!plan) return;
  const removed = new Set(plan.cartasRemovidas || []);
  const next = ((plan.cartasVoo || []).filter((e) => e && e.role === "fixada"));
  const add = (entry) => {
    if (!entry || !entry.chart || removed.has(entry.key)) return;
    if (next.some((e) => e.key === entry.key && e.role === entry.role)) return;
    next.push(entry);
  };

  const depFix = departureFix(plan), arrFix = arrivalFix(plan);
  const sidIdent = plan.saida && plan.saida.sidIdent;
  if (sidIdent && depFix) {
    const sids = ((flightCharts.procedures[plan.dep] || {}).sids) || [];
    const chosen = sids.filter((p) => normIdent(p.ident) === normIdent(sidIdent));
    const linked = chosen.find((p) => procLinksFix(p, depFix, "sid"));
    if (linked) {
      const chart = findMatchingChart(plan.dep, linked, "sid", plan.saida.pista);
      if (chart) add({ key: chartKey(chart), role: "saida", suggested: true, icao: normIcao(plan.dep), fix: depFix, ident: linked.ident, chart: chartCopy(chart) });
    }
  }

  const arrivalProc = flightCharts.procedures[plan.arr] || {};
  const starIdent = plan.chegada && plan.chegada.starIdent;
  const appIdent = plan.chegada && plan.chegada.aproximacaoIdent;
  let arrivalLinkFix = arrFix;
  if (starIdent) {
    const stars = arrivalProc.stars || [];
    const star = stars.find((p) => normIdent(p.ident) === normIdent(starIdent) && procLinksFix(p, arrFix, "star"));
    if (star && Array.isArray(star.fixes) && star.fixes.length) {
      const last = star.fixes[star.fixes.length - 1];
      if (last && last.ident) arrivalLinkFix = String(last.ident).toUpperCase();
    }
  }
  // STAR e aproximação podem, cada um, fornecer uma carta sugerida de chegada.
  if (starIdent && arrivalLinkFix) {
    const stars = arrivalProc.stars || [];
    const linked = stars.find((p) => normIdent(p.ident) === normIdent(starIdent) && procLinksFix(p, arrFix, "star"));
    const chart = linked ? findMatchingChart(plan.arr, linked, "star", plan.chegada.pista) : null;
    if (chart) add({ key: chartKey(chart), role: "chegada", suggested: true, icao: normIcao(plan.arr), fix: arrFix, ident: linked.ident, chart: chartCopy(chart) });
  }
  if (appIdent && arrivalLinkFix) {
    const apps = arrivalProc.approaches || [];
    const chosen = apps.filter((p) => normIdent(p.ident) === normIdent(appIdent));
    const linked = chosen.find((p) => procLinksFix(p, arrivalLinkFix, "app"));
    const chart = linked ? findMatchingChart(plan.arr, linked, "app", plan.chegada.pista) : null;
    if (chart) add({ key: chartKey(chart), role: "chegada", suggested: true, icao: normIcao(plan.arr), fix: arrivalLinkFix, ident: linked.ident, chart: chartCopy(chart) });
  }
  plan.cartasVoo = sortedFlightCharts(next);
}

function flightBlock(title, body) {
  return `<div class="proc-block"><div class="proc-block__title">${escHtml(title)}</div>` +
    `<div class="proc-block__body">${body}</div></div>`;
}

function renderFlightSections(plan) {
  // O corpo do painel agora é o sanfona de aeroportos; as antigas seções
  // SAÍDA/CHEGADA não existem mais no DOM.
  renderAirportCards(plan);
}

function flightSectionHtml(plan, role, icao) {
  const open = flightCharts.open[role] !== false;
  const title = (role === "saida" ? "SAÍDA" : "CHEGADA") + " · " + icao;
  const actions = `<div class="plan-sec-actions">` +
    `<button class="plan-sec-action" type="button" data-fc-action="choose-proc" data-role="${role}">` +
    `${PLAN_ICON_CHEVRON}<span>Escolher procedimento</span></button>` +
    `<button class="plan-sec-action" type="button" data-fc-action="hub" data-role="${role}">` +
    `${PLAN_ICON_DOC}<span>Ver cartas</span></button></div>`;
  const body = hasFlightData(icao)
    ? actions + renderRunwayBlock(plan, role, icao) +
      renderProcedureBlock(plan, role, icao) +
      renderChartsBlock(plan, role, icao)
    : actions + `<div class="proc-empty">Carregando dados de ${escHtml(icao)}...</div>`;
  return `<details class="plan-section plan-sec-proc"${open ? " open" : ""} data-role="${role}">` +
    `<summary><span>${escHtml(title)}</span>` +
    `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></summary>` +
    `<div class="plan-section__body">${body}</div></details>`;
}

function renderRunwayBlock(plan, role, icao) {
  const runways = runwayList(icao);
  if (!runways.length) {
    return flightBlock("Pista", `<div class="proc-empty">Sem dados de pista para ${escHtml(icao)} neste conjunto de dados</div>`);
  }
  const chosen = normRwy((plan[role] || {}).pista);
  const ofpRwy = ofpRunway(plan, role);
  const highlighted = flightCharts.procUi.highlightRunway[role];
  const chips = runways.map((r) => {
    const selected = chosen && r.aliases.indexOf(chosen) >= 0;
    const meta = [r.lengthM ? r.lengthM.toLocaleString("pt-BR") + " m" : "",
      r.heading != null ? String(r.heading).padStart(3, "0") + "°" : ""].filter(Boolean).join(" · ");
    return `<button class="rwy-chip${selected ? " selected" : ""}${highlighted && r.aliases.indexOf(highlighted) >= 0 ? " highlight" : ""}"` +
      ` type="button" data-fc-action="runway" data-role="${role}" data-rw="${escHtml(r.ident)}"` +
      ` data-aliases="${escHtml(r.aliases.join(","))}" aria-label="Pista ${escHtml(r.ident)}">` +
      `<b>${escHtml(r.ident)}</b>` +
      `<span class="rwy-chip__meta">${escHtml(meta)}</span>` +
      (r.otherAliases.length ? `<span class="rwy-chip__alias">também ${escHtml(r.otherAliases.join(", "))}</span>` : "") +
      (r.aliases.indexOf(ofpRwy) >= 0 ? `<span class="rwy-chip__ofp">OFP</span>` : "") +
      `</button>`;
  }).join("");
  const metar = ofpMetar(plan, role);
  const winds = metar ? runways.map((r) => {
    const comp = windComponents(metar, r.heading);
    return comp ? `<div><strong>${escHtml(r.ident)}</strong> · proa ${comp.head} kt · través ${comp.cross} kt</div>` : "";
  }).join("") : "";
  return flightBlock("Pista", `<div class="rwy-chips">${chips}</div>` +
    (winds ? `<div class="rwy-wind">${winds}</div>` : ""));
}

// ---------- Prévia × inserção ----------
function procUiSelection(role) {
  const ui = flightCharts.procUi;
  if (!ui.selection) ui.selection = {};
  if (!ui.selection[role]) ui.selection[role] = {};
  return ui.selection[role];
}

function makeProcRow(plan, role, kind, proc, icao) {
  const fix = procLinkFix(plan, kind);
  return { proc, kind, fix, linked: procLinksFix(proc, fix, kind), icao, role };
}

function selectedProcRows(plan, role) {
  const sel = procUiSelection(role);
  const keys = role === "saida" ? ["sid"] : ["star", "app"];
  return keys.map((k) => sel[k]).filter(Boolean);
}

function clearProcSelection(role) {
  const sel = procUiSelection(role);
  ["sid", "star", "app", "none"].forEach((k) => { sel[k] = null; });
}

function insertedProcRows(plan, role) {
  const out = [];
  if (!plan) return out;
  ["sid", "star", "app"].forEach((kind) => {
    const proc = selectedProcedure(plan, kind);
    if (proc && (kind === "sid" ? role === "saida" : role === "chegada")) {
      out.push(makeProcRow(plan, role, kind, proc, kind === "sid" ? normIcao(plan.dep) : normIcao(plan.arr)));
    }
  });
  return out;
}

function insertionLabel(plan, role) {
  const sel = procUiSelection(role);
  if (role === "saida") return sel.sid ? `Inserir ${sel.sid.proc.ident} no plano` : "Inserir no plano";
  const ids = [sel.star && sel.star.proc.ident, sel.app && sel.app.proc.ident].filter(Boolean);
  if (ids.length === 2) return "Inserir STAR e aproximação";
  return ids.length === 1 ? `Inserir ${ids[0]} no plano` : "Inserir no plano";
}

function insertedSummaryText(plan, role) {
  return procedureSegments(plan).filter((s) => s.role === role).map((s) => {
    const label = s.kind === "sid" ? "SID" : s.kind === "star" ? "STAR" : "APCH";
    const rwy = normRwy(((plan || {})[role] || {}).pista);
    const nm = Math.round(s.rows.reduce((a, r) => a + (parseApprox(r.distance) || 0), 0));
    const fixes = (Array.isArray(s.proc.fixes) ? s.proc.fixes.length : 0) + (s.kind === "sid" ? 1 : 0);
    return `${label} ${s.proc.ident}${rwy ? " · RWY " + rwy : ""} · ${fixes} fixos · ≈${nm} NM`;
  }).join(" + ");
}

function insertionFooterHtml(plan, role, icao) {
  const inserted = insertedProcRows(plan, role);
  if (inserted.length) {
    return `<div class="proc-commit proc-commit--inserted">` +
      `<div class="proc-commit__summary">${PLAN_ICON_CHECK_GREEN}<span>${escHtml(insertedSummaryText(plan, role))}</span></div>` +
      `<div class="proc-commit__actions">` +
      `<button class="proc-commit__done" type="button" disabled>${PLAN_ICON_CHECK_GREEN}<span>No plano</span></button>` +
      `<button class="proc-commit__remove" type="button" data-fc-action="remove-proc" data-role="${role}">Remover</button>` +
      `</div></div>`;
  }
  const rows = selectedProcRows(plan, role);
  const label = insertionLabel(plan, role);
  return `<div class="proc-commit">` +
    `<div class="proc-commit__hint">${rows.length ? "Prévia na lista · pronto para aplicar" : "Selecione um procedimento na lista"}</div>` +
    `<button class="proc-commit__btn" type="button" data-fc-action="insert-proc" data-role="${role}" data-icao="${escHtml(icao)}"` +
    `${rows.length ? "" : " disabled"}>${PLAN_ICON_ADD}<span>${escHtml(label)}</span></button></div>`;
}

function isProcPreview(role, kind, proc) {
  const row = procUiSelection(role)[kind];
  return !!(row && normIdent(row.proc && row.proc.ident) === normIdent(proc && proc.ident));
}

function procItemHtml(role, kind, proc, fix, selectedIdent, selectedTransition, list, muted, plan) {
  const ident = String((proc && proc.ident) || "");
  const transitions = transitionsFor(list, ident);
  const linked = procLinksFix(proc, fix, kind);
  const selected = isProcPreview(role, kind, proc);
  const inserted = !!plan && selectedProcTransition(plan, kind, proc);
  const fixes = Array.isArray(proc && proc.fixes) ? proc.fixes.length : 0;
  const label = kind === "sid" ? "SID" : kind === "star" ? "STAR" : String((proc && proc.approach_type) || "APCH").toUpperCase();
  const meta = [label, proc && proc.runway ? "RWY " + normRwy(proc.runway) : "", fixes + " fixos",
    proc && proc.transition ? "transição " + proc.transition : ""].filter(Boolean).join(" · ");
  const preview = procUiSelection(role)[kind];
  const activeTransition = (preview && normIdent(preview.proc && preview.proc.ident) === normIdent(ident) && preview.transition) ||
    selectedTransition || (transitions.length ? transitions[0] : String((proc && proc.transition) || ""));
  const sel = transitions.length > 1
    ? `<select class="proc-select" data-fc-action="transition" data-role="${role}" data-kind="${kind}" data-ident="${escHtml(ident)}" aria-label="Transição">` +
      transitions.map((t) => {
        const tLinked = kind === "sid" ? normIdent(t) === normIdent(fix) : false;
        return `<option value="${escHtml(t)}"${t === activeTransition ? " selected" : ""}>${escHtml(t)}${tLinked ? " · liga em " + escHtml(fix) : ""}</option>`;
      }).join("") + `</select>`
    : "";
  const transValue = activeTransition;
  return `<div class="proc-item${linked ? " linked" : ""}${muted ? " muted" : ""}${selected ? " selected" : ""}${inserted ? " in-plan" : ""}"` +
    ` data-fc-action="proc" data-role="${role}" data-kind="${kind}" data-ident="${escHtml(ident)}" data-transition="${escHtml(transValue)}" tabindex="0" role="button">` +
    `<div class="proc-item__main"><div class="proc-item__id">${escHtml(ident)} ` +
    (linked && fix ? `<span class="mag-tag">Liga em ${escHtml(fix)}</span>` : "") +
    (inserted ? `<span class="inplan-tag">No plano</span>` : "") +
    `</div><div class="proc-item__meta">${escHtml(meta)}</div></div>` +
    `<div class="proc-item__side">${sel}${selected && !inserted ? `<button class="proc-item__insert" type="button" data-fc-action="insert-one" data-role="${role}" data-kind="${kind}" data-ident="${escHtml(ident)}">Inserir</button>` : ""}${selected ? CHECK_ICON : ""}</div></div>`;
}

function noProcItemHtml(role, kind, selected, label, plan) {
  const preview = procUiSelection(role).none === kind;
  return `<div class="proc-item${preview ? " selected" : ""}" data-fc-action="no-proc" data-role="${role}" data-kind="${kind}" tabindex="0" role="button">` +
    `<div class="proc-item__main"><div class="proc-item__id">${escHtml(label)}</div>` +
    `<div class="proc-item__meta">${selected ? "no plano · perna direta do OFP" : preview ? "prévia da perna direta" : "sem procedimento"}</div></div>` +
    `<div class="proc-item__side">${preview ? CHECK_ICON : ""}</div></div>`;
}

function renderProcedureBlock(plan, role, icao) {
  const procs = flightCharts.procedures[icao];
  if (!procs || (!Array.isArray(procs.sids) && !Array.isArray(procs.stars) && !Array.isArray(procs.approaches))) {
    return flightBlock("Procedimento", `<div class="proc-empty">Sem dados de procedimentos para ${escHtml(icao)} neste conjunto de dados</div>`);
  }
  const rwy = normRwy((plan[role] || {}).pista);
  const fix = role === "saida" ? departureFix(plan) : arrivalFix(plan);
  const ofp = plan.ofp || {};
  const summary = ofp.summary || {};
  let html = "";

  if (role === "saida") {
    const all = procsForRunway(procs.sids, rwy, icao);
    const linked = all.filter((p) => procLinksFix(p, fix, "sid"));
    const others = all.filter((p) => linked.indexOf(p) < 0);
    const current = plan.saida || {};
    if (fix && !linked.length) html += `<div class="proc-empty">Nenhum SID da pista ${escHtml(rwy || "—")} termina em ${escHtml(fix)}</div>`;
    if (linked.length) html += `<div class="proc-list">${linked.map((p) => procItemHtml(role, "sid", p, fix, current.sidIdent, current.transicao, all, false, plan)).join("")}</div>`;
    html += noProcItemHtml(role, "sid", !current.sidIdent, "Sem SID: direto ao primeiro fixo", plan);
    if (others.length) html += `<div class="proc-list" style="margin-top:6px">${others.map((p) => procItemHtml(role, "sid", p, fix, current.sidIdent, current.transicao, all, true, plan)).join("")}</div>`;
    const ofpSid = String(summary.sid_ident || "").trim();
    if (ofpSid && !all.some((p) => normIdent(p.ident) === normIdent(ofpSid))) {
      html += `<div class="proc-none">SID ${escHtml(ofpSid)} do OFP não encontrado nos dados</div>`;
    }
  } else {
    const current = plan.chegada || {};
    const stars = procsForRunway(procs.stars, rwy, icao);
    const linkedStars = stars.filter((p) => procLinksFix(p, fix, "star"));
    const otherStars = stars.filter((p) => linkedStars.indexOf(p) < 0);
    if (fix && !linkedStars.length) html += `<div class="proc-empty">Sem STAR a partir de ${escHtml(fix)}</div>`;
    if (linkedStars.length) html += `<div class="proc-list">${linkedStars.map((p) => procItemHtml(role, "star", p, fix, current.starIdent, current.transicao, stars, false, plan)).join("")}</div>`;
    html += noProcItemHtml(role, "star", !current.starIdent, "Sem STAR: direto ao último fixo", plan);

    let appFix = fix;
    const star = stars.find((p) => normIdent(p.ident) === normIdent(current.starIdent));
    if (star && Array.isArray(star.fixes) && star.fixes.length) {
      const last = star.fixes[star.fixes.length - 1];
      if (last && last.ident) appFix = String(last.ident).toUpperCase();
    }
    const apps = procsForRunway(procs.approaches, rwy, icao);
    const linkedApps = apps.filter((p) => procLinksFix(p, appFix, "app"));
    const otherApps = apps.filter((p) => linkedApps.indexOf(p) < 0);
    if (apps.length) {
      html += `<div class="chart-group__title" style="margin-top:10px">Aproximações</div>`;
      if (linkedApps.length) html += `<div class="proc-list">${linkedApps.map((p) => procItemHtml(role, "app", p, appFix, current.aproximacaoIdent, current.transicaoApp, apps, false, plan)).join("")}</div>`;
      html += noProcItemHtml(role, "app", !current.aproximacaoIdent, "Sem aproximação: aproximação visual", plan);
      if (otherApps.length) html += `<div class="proc-list" style="margin-top:6px">${otherApps.map((p) => procItemHtml(role, "app", p, appFix, current.aproximacaoIdent, current.transicaoApp, apps, true, plan)).join("")}</div>`;
    }
    const ofpStar = String(summary.star_ident || "").trim();
    if (ofpStar && !stars.some((p) => normIdent(p.ident) === normIdent(ofpStar))) {
      html += `<div class="proc-none">STAR ${escHtml(ofpStar)} do OFP não encontrado nos dados</div>`;
    }
  }
  return flightBlock("Procedimento", html + insertionFooterHtml(plan, role, icao));
}

function chartCardHtml(chart, role, highlight, fix, plan) {
  const key = chartKey(chart);
  const pinned = isChartPinned(plan, key);
  const meta = [String(chart.type || "").toUpperCase(), chart.runway ? "RWY " + normRwy(chart.runway) : "",
    (chart.pages || 1) > 1 ? chart.pages + " páginas" : ""].filter(Boolean).join(" · ");
  return `<div class="chart-card${highlight ? " highlight" : ""}" data-fc-action="chart" data-role="${role}" data-key="${escHtml(key)}" tabindex="0" role="button">` +
    PLAN_ICON_DOC +
    `<div class="chart-card__body"><div class="chart-card__title">${escHtml(chart.name || "")}</div>` +
    `<div class="chart-card__meta">${escHtml(meta)}</div>` +
    (highlight ? `<div style="margin-top:4px"><span class="chart-suggested">Carta sugerida</span> <span class="mag-tag">Liga em ${escHtml(fix || "rota")}</span></div>` : "") +
    `</div><div class="chart-card__actions">` +
    `<button class="chart-pin${pinned ? " pinned" : ""}" type="button" data-fc-action="pin" data-key="${escHtml(key)}" data-role="${role}" title="Fixar no voo" aria-label="Fixar no voo">${pinned ? PLAN_ICON_PINNED : PLAN_ICON_PIN}</button>` +
    `</div></div>`;
}

function renderChartsBlock(plan, role, icao) {
  const charts = flightCharts.charts[icao] || [];
  if (!charts.length) return flightBlock("Cartas", `<div class="proc-empty">Sem cartas para ${escHtml(icao)}</div>`);
  const rwy = normRwy((plan[role] || {}).pista);
  const eligible = charts.filter((c) => isAirportChart(c) || chartMatchesRunway(c, rwy, icao));
  const suggestedList = (plan.cartasVoo || []).filter((e) => e && e.role === role && e.suggested);
  const suggestedKeys = new Set(suggestedList.map((e) => e.key));
  const current = plan[role] || {};
  const selectedIdents = role === "saida"
    ? [current.sidIdent]
    : [current.starIdent, current.aproximacaoIdent].filter(Boolean);
  const fix = role === "saida" ? departureFix(plan) : arrivalFix(plan);
  let html = "";
  suggestedList.forEach((e) => {
    if (e.chart) html += chartCardHtml(e.chart, role, true, e.fix, plan);
  });
  selectedIdents.forEach((ident) => {
    if (ident && fix && !suggestedList.some((e) => normIdent(e.ident) === normIdent(ident))) {
      html += `<div class="chart-missing">Carta de ${escHtml(ident)} não encontrada nos dados</div>`;
    }
  });
  const groups = [
    ["Aeródromo", (c) => isAirportChart(c)],
    ["SID/Saída", (c) => /^(SID|OID)$/.test(String(c.type || "").toUpperCase())],
    ["STAR/Chegada", (c) => /^STAR$/.test(String(c.type || "").toUpperCase())],
    ["Aproximação", (c) => /^(IAC|APCH)$/.test(String(c.type || "").toUpperCase())],
  ];
  groups.forEach(([label, test]) => {
    const items = eligible.filter((c) => test(c) && !suggestedKeys.has(chartKey(c)));
    if (!items.length) return;
    html += `<div class="chart-group"><div class="chart-group__title">${label}</div>` +
      items.map((c) => chartCardHtml(c, role, false, "", plan)).join("") + `</div>`;
  });
  const others = eligible.filter((c) => !groups.some(([, test]) => test(c)) && !suggestedKeys.has(chartKey(c)));
  if (others.length) {
    const open = !!flightCharts.otherOpen[role];
    html += `<button class="chart-other-toggle" type="button" data-fc-action="others" data-role="${role}">Outras cartas (${others.length})</button>`;
    if (open) html += `<div class="chart-group">${others.map((c) => chartCardHtml(c, role, false, "", plan)).join("")}</div>`;
  }
  return flightBlock("Cartas", `<div class="chart-list">${html}</div>`);
}

function updateFlightViews() {
  const plan = planStore.get();
  const generation = ++flightCharts.generation;
  bindDrawerTabs();
  bindChartHubActions();
  renderFlightSections(plan);
  renderFlightChartsBar(plan);
  if (flightCharts.drawerTab === "procedimentos" && plan) renderProcedurePanel(plan);
  if (flightCharts.hub.open && plan) renderChartHub(plan);
  drawFlightChartMapOverlays(plan);
  refreshMonitorChartWidgets();
  if (!plan || !plan.dep || !plan.arr) return;
  if (hasFlightData(plan.dep) && hasFlightData(plan.arr)) return;
  ensurePlanFlightData(plan).then(() => {
    if (generation !== flightCharts.generation || planStore.get() !== plan) return;
    revalidatePlanProcedures(plan);
    suggestFlightCharts(plan);
    persistPlan(plan);
    renderFlightSections(plan);
    renderFlightChartsBar(plan);
    if (flightCharts.drawerTab === "procedimentos") renderProcedurePanel(plan);
    if (flightCharts.hub.open) renderChartHub(plan);
    drawFlightChartMapOverlays(plan);
    renderPlanFooter(plan, !!(plan.ofp && plan.ofp.plan_html));
    renderRouteDrawer(plan);
    // Os nomes dos aeroportos vêm da API; quando ela chega depois do traçado,
    // é preciso redesenhar os rótulos para não deixar apenas o ICAO no mapa.
    if (typeof drawRouteOnRouteMap === "function") drawRouteOnRouteMap(plan);
    refreshMonitorChartWidgets();
  });
}

function renderFlightChartsBar(plan) {
  const bar = $("flight-charts-bar"), chips = $("flight-charts-chips"), area = $("plan-map-area");
  const list = (plan && Array.isArray(plan.cartasVoo)) ? plan.cartasVoo : [];
  flightCharts.list = list;
  if (!bar || !chips) return;
  bar.classList.toggle("hidden", !list.length);
  if (area) area.classList.toggle("with-flight-charts", !!list.length);
  chips.innerHTML = list.map((e, i) => {
    const chart = e.chart || {};
    const rwy = chart.runway ? normRwy(chart.runway) : "";
    return `<div class="chart-chip${e.suggested ? " highlight" : ""}" data-fc-action="openflight" data-index="${i}" tabindex="0" role="button" title="${escHtml(chart.name || "")}">` +
      `<span class="chart-chip__type">${escHtml(String(chart.type || "CARTA").toUpperCase())}</span>` +
      `<span>${escHtml(e.ident || chart.name || "")}</span>` +
      (rwy ? `<span>${escHtml(rwy)}</span>` : "") +
      (e.suggested ? `<span class="mag-tag" style="font-size:9px;padding:0 5px;">Liga em ${escHtml(e.fix || "rota")}</span>` : "") +
      `<button class="chart-chip__remove" type="button" data-fc-action="remove" data-index="${i}" title="Remover das cartas do voo" aria-label="Remover das cartas do voo">` +
      `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>` +
      `</div>`;
  }).join("");
}

function addChartMapMarker(layer, lat, lon, plan, role, label) {
  if (!isFinite(Number(lat)) || !isFinite(Number(lon))) return;
  const icon = L.divIcon({
    className: "",
    html: `<div class="chart-map-marker" title="${escHtml("Cartas · " + (label || ""))}">${PLAN_ICON_MAPCHART}</div>`,
    iconSize: [26, 26], iconAnchor: [13, 13],
  });
  const marker = L.marker([Number(lat), Number(lon)], { icon, zIndexOffset: 900 }).addTo(layer);
  const icao = normIcao(role === "saida" ? plan.dep : role === "chegada" ? plan.arr : (plan.alt || (plan.alternates || [])[0] || {}).icao);
  marker.on("click", () => focusPlanAirport(role, { category: defaultPlanCategory(role, icao) }));
}

function drawProcedureLine(layer, plan, role, kind) {
  const current = plan[role] || {};
  const icao = normIcao(role === "saida" ? plan.dep : plan.arr);
  const procs = flightCharts.procedures[icao] || {};
  const ident = kind === "sid" ? current.sidIdent : kind === "star" ? current.starIdent : current.aproximacaoIdent;
  if (!ident) return;
  const list = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
  const transition = kind === "app" ? current.transicaoApp : current.transicao;
  const proc = (Array.isArray(list) ? list : []).find((p) =>
    normIdent(p && p.ident) === normIdent(ident) && (!transition || String(p.transition || "") === String(transition)));
  if (!proc || !Array.isArray(proc.fixes)) return;
  const latlngs = proc.fixes
    .filter((f) => f && isFinite(Number(f.lat)) && isFinite(Number(f.lon)))
    .map((f) => [Number(f.lat), Number(f.lon)]);
  if (latlngs.length < 2) return;
  L.polyline(latlngs, { color: "#d100b8", weight: 2, dashArray: "6 6", opacity: 0.9 }).addTo(layer);

  // Rótulo do ident do procedimento: escolhe o maior trecho em pixels e
  // desloca 14 px perpendicularmente à linha, com halo branco e anti-colisão.
  if (routeMap && routeMap.latLngToContainerPoint) {
    let best = -1, seg = 0, pa = null, pb = null;
    for (let i = 0; i < latlngs.length - 1; i++) {
      const a = routeMap.latLngToContainerPoint(latlngs[i]);
      const b = routeMap.latLngToContainerPoint(latlngs[i + 1]);
      const len = Math.hypot(b.x - a.x, b.y - a.y);
      if (len > best) { best = len; seg = i; pa = a; pb = b; }
    }
    if (pa && pb && best > 0) {
      const ux = (pb.x - pa.x) / best, uy = (pb.y - pa.y) / best;
      const px = -uy * 14, py = ux * 14;
      const mid = routeMap.containerPointToLatLng([(pa.x + pb.x) / 2 + px, (pa.y + pb.y) / 2 + py]);
      const marker = L.marker(mid, {
        icon: L.divIcon({ className: "", html: "", iconSize: [0, 0], iconAnchor: [0, 0] }),
        interactive: false,
      }).addTo(layer);
      placeOverlayLabel(marker, `<span>${escHtml(String(proc.ident || ""))}</span>`, [
        { dir: "center", offset: [0, 0] },
        { dir: "center", offset: [px * 2, py * 2] },
        { dir: "center", offset: [-px * 2, -py * 2] },
        { dir: "top", offset: [0, -10] },
        { dir: "bottom", offset: [0, 10] },
      ], "proc-ident-label", 3);
    }
  }
}

function drawFlightChartMapOverlays(plan) {
  if (!routeMap || typeof L === "undefined") return;
  if (!flightCharts.overlay) flightCharts.overlay = L.layerGroup().addTo(routeMap);
  const layer = flightCharts.overlay;
  layer.clearLayers();
  if (!plan) return;
  drawProcedureOverlays(plan);
  addChartMapMarker(layer, plan.origin_lat, plan.origin_lon, plan, "saida", plan.dep);
  addChartMapMarker(layer, plan.destination_lat, plan.destination_lon, plan, "chegada", plan.arr);
  const ids = routeFixIdents(plan);
  const pts = routePointsFromPlan(plan);
  const depFix = ids.length ? ids[0] : "", arrFix = ids.length ? ids[ids.length - 1] : "";
  const depPt = pts.find((p) => normIdent(p.ident) === normIdent(depFix));
  const arrPt = pts.find((p) => normIdent(p.ident) === normIdent(arrFix));
  if (depPt) addChartMapMarker(layer, depPt.lat, depPt.lon, plan, "saida", depFix);
  if (arrPt) addChartMapMarker(layer, arrPt.lat, arrPt.lon, plan, "chegada", arrFix);
  const altIcao = normIcao(plan.alt || ((plan.alternates || [])[0] || {}).icao);
  const altCoord = altIcao ? airportCoords(altIcao) : null;
  if (altCoord) addChartMapMarker(layer, altCoord.lat, altCoord.lon, plan, "alternativa", altIcao);
}

function chartIcao(plan, entry) {
  const role = entry && entry.role;
  if (role === "saida") return normIcao(plan && plan.dep);
  if (role === "chegada") return normIcao(plan && plan.arr);
  return "";
}

function chartDisplayTitle(entry) {
  const plan = planStore.get() || {};
  const icao = entry.icao || (entry.role === "saida" ? plan.dep : entry.role === "chegada" ? plan.arr : (plan.alt || ""));
  const chart = entry.chart || {};
  const type = String(chart.type || "CARTA").toUpperCase() + (chart.runway ? " RWY " + normRwy(chart.runway) : "");
  return [icao, type, entry.ident || ""].filter(Boolean).join(" · ");
}

function chartEntryFor(chart, role) {
  const plan = planStore.get() || {};
  const list = Array.isArray(plan.cartasVoo) ? plan.cartasVoo : [];
  const key = chartKey(chart);
  const found = list.find((e) => e && e.key === key);
  if (found) return { entry: found, list, index: list.indexOf(found) };
  const entry = { key, role: role || "fixada", suggested: false, icao: chartIcao(plan, { role: role || "fixada" }), chart: chartCopy(chart) };
  return { entry, list: list.concat([entry]), index: list.length };
}

function openViewerForChart(chart, role) {
  if (!chart) return;
  const { entry, list, index } = chartEntryFor(chart, role);
  openChart(entry.chart, { context: "plan", list, index, title: chartDisplayTitle(entry) });
}

function openFlightChartsViewer(index, opts) {
  const list = flightCharts.list || [];
  if (!list.length) return;
  const i = Math.max(0, Math.min(list.length - 1, Number(index) || 0));
  openChart(list[i].chart, {
    context: "plan", list, index: i, title: chartDisplayTitle(list[i]),
    fromHub: !!(opts && opts.fromHub),
  });
}

function openChartForRole(plan, role) {
  // Nunca abrir uma carta diretamente: o ícone do mapa abre o hub do aeroporto.
  openChartHub(plan, role, "map", { focusGroup: role === "saida" ? "sid" : "star" });
}

function setViewerHost(context) {
  const viewer = $("viewer");
  if (!viewer) return;
  if (context === "plan" && $("plan-map-area")) {
    if (viewer.parentElement !== $("plan-map-area")) $("plan-map-area").appendChild(viewer);
    viewer.classList.add("viewer--plan");
  } else {
    viewer.classList.remove("viewer--plan");
    viewer.classList.remove("viewer-night");
    flightCharts.night = false;
    if (viewer.parentElement !== document.body) document.body.appendChild(viewer);
  }
}

function stepFlightChart(delta) {
  const list = flightCharts.list || [];
  if (!list.length) return;
  const i = ((flightCharts.viewerIndex + delta) % list.length + list.length) % list.length;
  openFlightChartsViewer(i, { fromHub: flightCharts.hub.fromViewer });
}

function togglePinCurrentChart() {
  const entry = (flightCharts.list || [])[flightCharts.viewerIndex];
  const plan = planStore.get();
  if (!entry || !plan) return;
  plan.cartasVoo = Array.isArray(plan.cartasVoo) ? plan.cartasVoo : [];
  if (isChartPinned(plan, entry.key)) {
    plan.cartasVoo = plan.cartasVoo.filter((e) => !(e && e.role === "fixada" && e.key === entry.key));
  } else {
    plan.cartasVoo = plan.cartasVoo.concat([{ key: entry.key, role: "fixada", suggested: false, icao: entry.icao || chartIcao(plan, entry), chart: chartCopy(entry.chart) }]);
  }
  planStore.set(plan);
  const pin = $("v-pin");
  if (pin) pin.style.color = isChartPinned(planStore.get(), entry.key) ? "#ff6bec" : "";
}

async function fitChartToScreen() {
  if (!state.pdf) return;
  const body = document.querySelector("#viewer .viewer-body");
  if (!body) return;
  const page = await state.pdf.getPage(state.pdfPage);
  const viewport = page.getViewport({ scale: 1 });
  const w = Math.max(120, body.clientWidth - 24), h = Math.max(120, body.clientHeight - 24);
  state.pdfScale = Math.max(0.4, Math.min(4, Math.min(w / viewport.width, h / viewport.height)));
  await renderPdfPage();
}

function toggleChartFullscreen() {
  const viewer = $("viewer");
  if (!viewer) return;
  if (document.fullscreenElement) { try { document.exitFullscreen(); } catch (e) {} return; }
  if (viewer.requestFullscreen) { try { viewer.requestFullscreen().catch(() => {}); } catch (e) {} }
}

function setupFlightViewerControls() {
  const bind = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
  bind("v-back", () => {
    const fromHub = flightCharts.hub.fromViewer;
    closeViewer();
    if (fromHub && flightCharts.hub.open) {
      const plan = planStore.get();
      renderChartHub(plan, { preserveScroll: true });
      const body = $("chart-hub-body");
      if (body) body.scrollTop = flightCharts.hub.scroll[flightCharts.hub.role] || 0;
    }
  });
  bind("v-prev", () => stepFlightChart(-1));
  bind("v-next", () => stepFlightChart(1));
  bind("v-pin", togglePinCurrentChart);
  bind("v-fit", fitChartToScreen);
  bind("v-full", toggleChartFullscreen);
  bind("v-night", () => {
    const viewer = $("viewer");
    if (!viewer) return;
    flightCharts.night = viewer.classList.toggle("viewer-night");
  });
  const body = document.querySelector("#viewer .viewer-body");
  if (body) {
    body.addEventListener("wheel", async (e) => {
      if (!e.ctrlKey || !state.pdf) return;
      e.preventDefault();
      state.pdfScale = Math.max(0.4, Math.min(4, state.pdfScale + (e.deltaY < 0 ? 0.12 : -0.12)));
      await renderPdfPage();
    }, { passive: false });
    const canvas = $("v-canvas");
    let drag = null, pinch = null;
    body.addEventListener("touchstart", (e) => {
      if (e.touches.length === 2 && canvas) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        pinch = { dist: Math.hypot(dx, dy), scale: state.pdfScale };
      } else if (e.touches.length === 1 && canvas) {
        drag = { x: e.touches[0].clientX, y: e.touches[0].clientY, ox: flightCharts.panX || 0, oy: flightCharts.panY || 0 };
      }
    }, { passive: true });
    body.addEventListener("touchmove", (e) => {
      if (pinch && e.touches.length === 2) {
        e.preventDefault();
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const next = pinch.scale * (Math.hypot(dx, dy) / Math.max(1, pinch.dist));
        state.pdfScale = Math.max(0.4, Math.min(4, next));
        renderPdfPage();
      } else if (drag && e.touches.length === 1 && canvas) {
        e.preventDefault();
        flightCharts.panX = drag.ox + (e.touches[0].clientX - drag.x);
        flightCharts.panY = drag.oy + (e.touches[0].clientY - drag.y);
        canvas.style.transform = `translate(${flightCharts.panX}px, ${flightCharts.panY}px)`;
      }
    }, { passive: false });
    body.addEventListener("touchend", () => { drag = null; pinch = null; }, { passive: true });
  }
}

function showActionToast(message, undo, opts) {
  const area = document.getElementById("plan-map-area") || document.body;
  let el = document.getElementById("proc-action-toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "proc-action-toast";
    el.className = "proc-action-toast hidden";
    area.appendChild(el);
  }
  const o = opts || {};
  el.innerHTML = `<span>${escHtml(message)}</span>` +
    (undo ? `<button type="button" data-toast="undo">${PLAN_ICON_UNDO}<span>Desfazer</span></button>` : "") +
    `<button type="button" class="proc-action-toast__close" data-toast="close" aria-label="Fechar aviso">` +
    `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>`;
  el.classList.remove("hidden");
  if (flightCharts.procToast && flightCharts.procToast.timer) clearTimeout(flightCharts.procToast.timer);
  const hide = () => {
    if (flightCharts.procToast && flightCharts.procToast.timer) clearTimeout(flightCharts.procToast.timer);
    flightCharts.procToast = null;
    if (el) el.classList.add("hidden");
  };
  const undoBtn = el.querySelector('[data-toast="undo"]');
  if (undoBtn) undoBtn.addEventListener("click", () => { hide(); if (undo) undo(); });
  const closeBtn = el.querySelector('[data-toast="close"]');
  if (closeBtn) closeBtn.addEventListener("click", hide);
  flightCharts.procToast = { timer: setTimeout(hide, o.duration || 6000) };
}

function clearInsertedForRole(plan, role) {
  const kinds = role === "saida" ? ["sid"] : ["star", "app"];
  const before = JSON.parse(JSON.stringify(plan[role] || {}));
  kinds.forEach((kind) => {
    if (kind === "sid") { plan.saida.sidIdent = ""; plan.saida.transicao = ""; }
    else if (kind === "star") { plan.chegada.starIdent = ""; plan.chegada.transicao = ""; }
    else { plan.chegada.aproximacaoIdent = ""; plan.chegada.transicaoApp = ""; }
  });
  plan[role].inserido = false;
  plan[role].anchorFix = "";
  return before;
}

function applyRunwayChoice(plan, role, chip, fromLabel) {
  if (!plan || !chip) return;
  plan[role] = plan[role] || {};
  const old = normRwy(plan[role].pista);
  if (old && old !== chip.ident) {
    const before = clearInsertedForRole(plan, role);
    const hadProcedure = !!(before.sidIdent || before.starIdent || before.aproximacaoIdent);
    plan[role].pista = chip.ident;
    plan[role].pistaAliases = chip.aliases.slice();
    clearProcSelection(role);
    suggestFlightCharts(plan);
    planStore.set(plan);
    if (hadProcedure) {
      showActionToast("Procedimento removido: a pista mudou", () => {
        plan.saida = role === "saida" ? before : plan.saida;
        plan.chegada = role === "chegada" ? before : plan.chegada;
        planStore.set(plan);
      });
    }
  } else {
    plan[role].pista = chip.ident;
    plan[role].pistaAliases = chip.aliases.slice();
    suggestFlightCharts(plan);
    planStore.set(plan);
  }
  if (fromLabel) {
    flightCharts.open[role] = true;
    focusPlanAirport(role, { highlightRunway: chip.ident });
  }
}

function commitProcedureInsertion(plan, role, onlyKind) {
  let rows = selectedProcRows(plan, role);
  if (onlyKind) rows = rows.filter((r) => r.kind === onlyKind);
  if (!plan || !rows.length) return;
  const before = {
    saida: JSON.parse(JSON.stringify(plan.saida || {})),
    chegada: JSON.parse(JSON.stringify(plan.chegada || {})),
  };
  plan.saida = plan.saida || {};
  plan.chegada = plan.chegada || {};
  rows.forEach((row) => {
    const transition = String(row.transition || (row.proc && row.proc.transition) || "");
    if (row.kind === "sid") {
      plan.saida.sidIdent = row.proc.ident;
      plan.saida.transicao = transition;
      plan.saida.inserido = true;
      plan.saida.anchorFix = departureFix(plan);
    } else if (row.kind === "star") {
      plan.chegada.starIdent = row.proc.ident;
      plan.chegada.transicao = transition;
      plan.chegada.inserido = true;
      plan.chegada.anchorFix = arrivalFix(plan);
    } else {
      plan.chegada.aproximacaoIdent = row.proc.ident;
      plan.chegada.transicaoApp = transition;
      plan.chegada.inserido = true;
      plan.chegada.anchorFix = arrivalFix(plan);
    }
    const icao = row.kind === "sid" ? normIcao(plan.dep) : normIcao(plan.arr);
    const chip = runwayChip(icao, (plan[row.kind === "sid" ? "saida" : "chegada"] || {}).pista);
    if (chip) plan[row.kind === "sid" ? "saida" : "chegada"].pistaAliases = chip.aliases.slice();
  });
  clearProcSelection(role);
  suggestFlightCharts(plan);
  planStore.set(plan);
  const label = rows.map((r) => r.proc.ident).join(" e ");
  showActionToast(`${label} inserido no plano`, () => {
    plan.saida = before.saida;
    plan.chegada = before.chegada;
    suggestFlightCharts(plan);
    planStore.set(plan);
  });
}

function removeInsertedProcedures(plan, role, kinds, message) {
  if (!plan) return;
  const before = JSON.parse(JSON.stringify({
    saida: plan.saida || {}, chegada: plan.chegada || {},
  }));
  const list = kinds || (role === "saida" ? ["sid"] : ["star", "app"]);
  list.forEach((kind) => {
    if (kind === "sid") { plan.saida = plan.saida || {}; plan.saida.sidIdent = ""; plan.saida.transicao = ""; }
    else if (kind === "star") { plan.chegada = plan.chegada || {}; plan.chegada.starIdent = ""; plan.chegada.transicao = ""; }
    else { plan.chegada = plan.chegada || {}; plan.chegada.aproximacaoIdent = ""; plan.chegada.transicaoApp = ""; }
  });
  plan[role].inserido = false;
  plan[role].anchorFix = "";
  suggestFlightCharts(plan);
  planStore.set(plan);
  if (message) {
    showActionToast(message, () => {
      plan.saida = before.saida;
      plan.chegada = before.chegada;
      suggestFlightCharts(plan);
      planStore.set(plan);
    });
  }
}

function bindFlightChartActions() {
  if (flightCharts.actionsBound) return;
  flightCharts.actionsBound = true;
  document.addEventListener("click", (e) => {
    const el = e.target && e.target.closest ? e.target.closest("[data-fc-action]") : null;
    if (!el) return;
    const action = el.dataset.fcAction;
    if (action === "remove") e.stopPropagation();
    const plan = planStore.get();
    if (!plan && action !== "others") return;
    const role = el.dataset.role || "saida";
    if (action === "frequencies") {
      const icao = normIcao(el.dataset.icao || planRoleIcao(plan, role));
      renderFrequencySheet(plan, role, icao);
      return;
    }
    if (action === "copy-freq") {
      copyFrequency(el.dataset.value || "");
      return;
    }
    if (action === "proc-expand" || action === "proc-collapse") {
      const icao = normIcao(el.dataset.icao || planRoleIcao(plan, role));
      setPlanUi(plan, (p) => setPlanProcExpanded(p, icao, el.dataset.cat, action === "proc-expand"),
        ".ap-accordion.open .plan-cat-list");
      return;
    }
    if (action === "other-charts") {
      const icao = normIcao(el.dataset.icao || planRoleIcao(plan, role));
      setPlanUi(plan, (p) => setPlanOtherChartsOpen(p, icao, el.dataset.cat, !planOtherChartsOpen(p, icao, el.dataset.cat)),
        ".ap-accordion.open .plan-cat-list");
      return;
    }
    if (action === "airport-toggle") {
      if (plan) setPlanUi(plan, (p) => {
        normalizePlanUi(p);
        p.ui.aeroportoAberto = p.ui.aeroportoAberto === role ? "" : role;
      });
      return;
    }
    if (action === "focus-airport") {
      focusPlanAirport(role, { category: el.dataset.cat });
      return;
    }
    if (action === "category") {
      const icao = normIcao(el.dataset.icao || planRoleIcao(plan, role));
      const cat = el.dataset.cat === "IAC" ? "APPROACH" : el.dataset.cat;
      if (plan) setPlanUi(plan, (p) => {
        normalizePlanUi(p);
        p.ui.categoria[icao] = cat;
      }, ".ap-accordion.open .plan-cat-list");
      return;
    }
    if (action === "runway-back") {
      if (plan) setPlanUi(plan, (p) => {
        normalizePlanUi(p);
        p.ui.aeroportoAberto = role;
      }, ".ap-accordion.open .rwy-chips");
      return;
    }
    if (action === "runway-scroll") {
      if (plan) {
        const card = document.querySelector(".ap-accordion.open");
        const chip = card && card.querySelector(".rwy-chip.selected");
        if (chip && chip.scrollIntoView) chip.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
      return;
    }
    if (action === "metar-all") {
      const which = el.dataset.which;
      const card = el.closest(".ap-accordion");
      const pre = card && card.querySelector(which === "taf" ? "#ap-taf" : "#ap-metar");
      if (pre) pre.classList.toggle("metar--clamp");
      return;
    }
    if (action === "metar-refresh") {
      const icao = planRoleIcao(plan, role);
      if (icao) {
        delete flightCharts.airports[icao];
        fetchFlightData([icao]).then(() => { if (plan) planStore.set(plan); });
      }
      return;
    }
    if (action === "runway" || action === "runway-label") {
      const icao = normIcao(role === "saida" ? plan.dep : plan.arr);
      const aliases = (el.dataset.aliases || el.dataset.rw || "").split(",").filter(Boolean);
      const chip = runwayChip(icao, aliases[0]) ||
        runwayList(icao).find((c) => aliases.some((a) => c.aliases.indexOf(a) >= 0));
      if (chip) applyRunwayChoice(plan, role, chip, action === "runway-label");
    } else if (action === "proc") {
      const kind = el.dataset.kind;
      const icao = normIcao(kind === "sid" ? plan.dep : plan.arr);
      const procs = flightCharts.procedures[icao] || {};
      const list = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
      const proc = (Array.isArray(list) ? list : []).find((p) => normIdent(p.ident) === normIdent(el.dataset.ident));
      if (!proc) return;
      const sel = procUiSelection(role);
      sel[kind] = makeProcRow(plan, role, kind, proc, icao);
      sel[kind].transition = el.dataset.transition || String(proc.transition || "");
      sel.none = null;
      renderFlightSections(plan);
      drawFlightChartMapOverlays(plan);
      if (flightCharts.drawerTab === "procedimentos") renderProcedurePanel(plan);
    } else if (action === "no-proc") {
      const kind = el.dataset.kind;
      if (insertedProcRows(plan, role).some((r) => r.kind === kind)) {
        const label = kind === "sid" ? "Sem SID" : kind === "star" ? "Sem STAR" : "Sem aproximação";
        removeInsertedProcedures(plan, role, [kind], label + ": perna direta do OFP restaurada");
      } else {
        const sel = procUiSelection(role);
        sel[kind] = null;
        sel.none = kind;
        renderFlightSections(plan);
        drawFlightChartMapOverlays(plan);
        if (flightCharts.drawerTab === "procedimentos") renderProcedurePanel(plan);
      }
    } else if (action === "insert-one") {
      const kind = el.dataset.kind;
      const icao = normIcao(kind === "sid" ? plan.dep : plan.arr);
      const procs = flightCharts.procedures[icao] || {};
      const list = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
      const proc = (Array.isArray(list) ? list : []).find((p) => normIdent(p.ident) === normIdent(el.dataset.ident));
      if (proc) {
        const sel = procUiSelection(role);
        sel[kind] = makeProcRow(plan, role, kind, proc, icao);
        const card = el.closest ? el.closest(".plan-proc-card") : null;
        sel[kind].transition = (card && card.dataset.transition) || el.dataset.transition || String(proc.transition || "");
        sel.none = null;
        const cat = kind === "sid" ? "SID" : kind === "star" ? "STAR" : "IAC";
        setPlanProcExpanded(plan, icao, cat, false);
      }
      commitProcedureInsertion(plan, role, kind);
    } else if (action === "insert-proc") {
      commitProcedureInsertion(plan, role, null);
    } else if (action === "remove-proc") {
      removeInsertedProcedures(plan, role, null, null);
    } else if (action === "pin") {
      const chart = findChartByKey(el.dataset.key);
      if (!chart) return;
      plan.cartasVoo = Array.isArray(plan.cartasVoo) ? plan.cartasVoo : [];
      if (isChartPinned(plan, el.dataset.key)) {
        plan.cartasVoo = plan.cartasVoo.filter((x) => !(x && x.role === "fixada" && x.key === el.dataset.key));
      } else {
        plan.cartasVoo = plan.cartasVoo.concat([{ key: el.dataset.key, role: "fixada", suggested: false, icao: normIcao(role === "saida" ? plan.dep : plan.arr), chart: chartCopy(chart) }]);
      }
      planStore.set(plan);
    } else if (action === "chart") {
      const chart = findChartByKey(el.dataset.key);
      if (chart) openViewerForChart(chart, role);
    } else if (action === "view-chart") {
      const chart = findChartByKey(el.dataset.key);
      if (chart) openChart(chart, { context: "plan" });
    } else if (action === "openflight") {
      // "Cartas do voo" é uma porta de entrada: abre o hub, nunca a carta direto.
      const entry = (plan.cartasVoo || [])[Number(el.dataset.index) || 0];
      if (plan) openChartHub(plan, (entry && entry.role) || "saida", "map");
    } else if (action === "remove") {
      const entry = (plan.cartasVoo || [])[Number(el.dataset.index) || 0];
      if (!entry) return;
      plan.cartasRemovidas = (plan.cartasRemovidas || []).concat([entry.key]);
      plan.cartasVoo = plan.cartasVoo.filter((x) => x !== entry);
      planStore.set(plan);
    } else if (action === "others") {
      flightCharts.otherOpen[role] = !flightCharts.otherOpen[role];
      renderFlightSections(plan);
    }
  });

  document.addEventListener("change", (e) => {
    const el = e.target;
    if (!el || el.dataset.fcAction !== "transition") return;
    const plan = planStore.get();
    if (!plan) return;
    const role = el.dataset.role || "saida";
    const row = procUiSelection(role)[el.dataset.kind];
    if (row) row.transition = el.value;
    renderFlightSections(plan);
    drawFlightChartMapOverlays(plan);
  });

  document.addEventListener("toggle", (e) => {
    const details = e.target;
    if (details && details.classList && details.classList.contains("plan-sec-proc")) {
      flightCharts.open[details.dataset.role] = !!details.open;
    }
  }, true);
}

function findChartByKey(key) {
  const plan = planStore.get();
  const pinned = ((plan && plan.cartasVoo) || []).find((e) => e && e.key === key);
  if (pinned && pinned.chart) return pinned.chart;
  const icaos = plan ? [plan.dep, plan.arr, plan.alt].filter(Boolean).map(normIcao) : [];
  for (const icao of icaos) {
    const found = (flightCharts.charts[icao] || []).find((c) => chartKey(c) === key);
    if (found) return found;
  }
  return null;
}

// ---------- Etapa 5B (correção): hub, procedimentos LNM e traçado ----------
function flightRoles(plan) {
  if (!plan) return [];
  const roles = [
    { role: "saida", icao: normIcao(plan.dep), label: "SAÍDA" },
    { role: "chegada", icao: normIcao(plan.arr), label: "CHEGADA" },
  ];
  const alt = normIcao(plan.alt || ((plan.alternates || [])[0] || {}).icao);
  if (alt) roles.push({ role: "alternativa", icao: alt, label: "ALTERNATIVA" });
  return roles.filter((r) => r.icao);
}

function roleIcao(plan, role) {
  const found = flightRoles(plan).find((r) => r.role === role);
  return found ? found.icao : "";
}

function airportDisplayName(icao) {
  const k = normIcao(icao);
  const plan = planStore.get() || {};
  if (k === normIcao(plan.dep)) return plan.origin || k;
  if (k === normIcao(plan.arr)) return plan.destination || k;
  const alt = (plan.alternates || []).find((a) => normIcao(a && a.icao) === k);
  if (alt && alt.name) return alt.name;
  const ap = flightCharts.airports[k] || {};
  return ap.name || (ap.local && ap.local.name) || k;
}

function isFiniteCoord(lat, lon) {
  return isFinite(Number(lat)) && isFinite(Number(lon));
}

function airportCoords(icao) {
  const k = normIcao(icao);
  if (!k) return null;
  const plan = planStore.get() || {};
  if (k === normIcao(plan.dep) && isFiniteCoord(plan.origin_lat, plan.origin_lon)) {
    return { lat: Number(plan.origin_lat), lon: Number(plan.origin_lon) };
  }
  if (k === normIcao(plan.arr) && isFiniteCoord(plan.destination_lat, plan.destination_lon)) {
    return { lat: Number(plan.destination_lat), lon: Number(plan.destination_lon) };
  }
  const alt = (plan.alternates || []).find((a) => normIcao(a && a.icao) === k);
  if (alt && isFiniteCoord(alt.lat, alt.lon)) return { lat: Number(alt.lat), lon: Number(alt.lon) };
  if (k === normIcao(plan.alt) && isFiniteCoord(plan.alternate_lat, plan.alternate_lon)) {
    return { lat: Number(plan.alternate_lat), lon: Number(plan.alternate_lon) };
  }
  const ap = flightCharts.airports[k] || {};
  for (const obj of [ap, ap.local, ap.airport, ap.info]) {
    if (obj && isFiniteCoord(obj.lat, obj.lon)) return { lat: Number(obj.lat), lon: Number(obj.lon) };
  }
  const rws = runwayList(k);
  if (rws.length) {
    const valid = rws.filter((r) => isFiniteCoord(r.lat, r.lon));
    if (valid.length) {
      return {
        lat: valid.reduce((s, r) => s + Number(r.lat), 0) / valid.length,
        lon: valid.reduce((s, r) => s + Number(r.lon), 0) / valid.length,
      };
    }
  }
  return null;
}

// Coordenada da cabeceira escolhida (não do centro do aeroporto).
function runwayEndCoord(plan, role) {
  const icao = normIcao(role === "saida" ? (plan && plan.dep) : (plan && plan.arr));
  const current = (plan && plan[role]) || {};
  const ident = normRwy(current.pista) || ofpRunway(plan, role);
  if (!icao || !ident) return null;
  const chip = runwayChip(icao, ident);
  if (chip && isFiniteCoord(chip.lat, chip.lon)) {
    return { lat: Number(chip.lat), lon: Number(chip.lon), ident: chip.ident };
  }
  return null;
}

// Distância da perna do OFP que o procedimento substitui (valor publicado).
function ofpLegDistanceFor(plan, kind) {
  const navlog = Array.isArray(plan && plan.ofp && plan.ofp.navlog) ? plan.ofp.navlog : [];
  if (!navlog.length) return 0;
  if (kind === "sid") {
    const fix = departureFix(plan);
    const first = navlog.find((x) => normIdent(x && x.ident) === normIdent(fix) ||
      String((x && x.is_sid_star) || "0") === "1");
    return first ? (Number(first.distance) || 0) : 0;
  }
  const arr = normIdent(plan && plan.arr);
  const last = navlog.slice().reverse().find((x) => normIdent(x && x.ident) === arr);
  return last ? (Number(last.distance) || 0) : 0;
}

function nmBetween(lat1, lon1, lat2, lon2) {
  if (!isFiniteCoord(lat1, lon1) || !isFiniteCoord(lat2, lon2)) return null;
  const rad = Math.PI / 180, R = 3440.065;
  const p1 = Number(lat1) * rad, p2 = Number(lat2) * rad;
  const dp = p2 - p1, dl = (Number(lon2) - Number(lon1)) * rad;
  const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
}

let routeCoordGuard = false;

function baseRouteCoordForFix(plan, ident) {
  const id = normIdent(ident);
  if (!id || !plan) return null;
  const lists = [
    Array.isArray(plan.waypoints) ? plan.waypoints : [],
    Array.isArray(plan.ofp && plan.ofp.navlog) ? plan.ofp.navlog : [],
  ];
  for (const list of lists) {
    const m = list.find((x) => normIdent(x && x.ident) === id);
    if (!m) continue;
    const lat = m.lat != null ? m.lat : m.pos_lat;
    const lon = m.lon != null ? m.lon : m.pos_long;
    if (isFiniteCoord(lat, lon)) return { lat: Number(lat), lon: Number(lon) };
  }
  const rw = normRwy(ident);
  for (const icao of [normIcao(plan.dep), normIcao(plan.arr), normIcao(plan.alt)].filter(Boolean)) {
    const r = runwayList(icao).find((x) => x.aliases.indexOf(rw) >= 0);
    if (r && isFiniteCoord(r.lat, r.lon)) return { lat: Number(r.lat), lon: Number(r.lon) };
    if (id === normIcao(icao)) return airportCoords(icao);
  }
  return null;
}

function routeCoordForFix(plan, ident) {
  const id = normIdent(ident);
  if (!id) return null;
  const direct = baseRouteCoordForFix(plan, ident);
  if (direct) return direct;
  // Segunda passagem (somente fora do cálculo de pernas) inclui fixos de procedimento.
  if (!routeCoordGuard) {
    routeCoordGuard = true;
    try {
      const match = routePointsFromPlan(plan).find((p) => normIdent(p.ident) === id);
      if (match && isFiniteCoord(match.lat, match.lon)) return { lat: Number(match.lat), lon: Number(match.lon) };
    } finally { routeCoordGuard = false; }
  }
  return null;
}

function legCoord(plan, leg) {
  if (leg && isFiniteCoord(leg.lat, leg.lon)) return { lat: Number(leg.lat), lon: Number(leg.lon) };
  return routeCoordForFix(plan, leg && leg.fix);
}

function chartGroupKey(chart) {
  const t = String((chart && chart.type) || "").toUpperCase();
  if (/^(ADC|AGMC|PDC|AOC|VAC)$/.test(t)) return "aerodromo";
  if (/^(SID|OID)$/.test(t)) return "sid";
  if (/^STAR$/.test(t)) return "star";
  if (/^(IAC|APCH)$/.test(t)) return "app";
  return "outras";
}

const CHART_GROUPS = [
  ["aerodromo", "Aeródromo/Solo"], ["sid", "SID/Saída"], ["star", "STAR/Chegada"],
  ["app", "Aproximação"], ["outras", "Outras"],
];

function hubSuggestedKeys(plan, role) {
  const keys = new Set();
  ((plan && plan.cartasVoo) || []).forEach((e) => {
    if (e && e.role === role && e.suggested && e.key) keys.add(e.key);
  });
  return keys;
}

function hubCardHtml(chart, plan, role, suggested) {
  const key = chartKey(chart);
  const meta = [String((chart && chart.type) || "").toUpperCase(),
    chart && chart.runway ? "RWY " + normRwy(chart.runway) : "",
    (chart && chart.pages || 1) > 1 ? chart.pages + " páginas" : ""].filter(Boolean).join(" · ");
  return `<button class="hub-card${suggested ? " suggested" : ""}" type="button" data-hub-action="open" data-role="${role}" data-key="${escHtml(key)}">` +
    `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h4"/></svg>` +
    `<span class="hub-card__body"><span class="hub-card__title">${escHtml((chart && chart.name) || "")}</span>` +
    `<span class="hub-card__meta">${escHtml(meta)}</span>` +
    (suggested ? `<span class="hub-card__seal">${PLAN_ICON_SEAL}Carta sugerida</span>` : "") +
    `</span></button>`;
}

function renderChartHub(plan, opts) {
  const hubEl = $("chart-hub"), body = $("chart-hub-body"), tabs = $("chart-hub-tabs");
  if (!hubEl || !body || !tabs) return;
  const hub = flightCharts.hub;
  const roles = flightRoles(plan);
  if (!roles.length) { hub.open = false; hubEl.classList.add("hidden"); return; }
  if (!roles.some((r) => r.role === hub.role)) hub.role = roles[0].role;
  const previousRole = hubEl.dataset.renderedRole;
  if (previousRole && previousRole !== hub.role) {
    hub.scroll[previousRole] = body.scrollTop;
  }
  const atDrawer = hub.host === "drawer";
  const parent = atDrawer ? $("drawer-panel-cartas") : $("plan-map-area");
  if (parent && hubEl.parentElement !== parent) parent.appendChild(hubEl);
  hubEl.classList.toggle("chart-hub--drawer", atDrawer);
  hubEl.classList.toggle("chart-hub--map", !atDrawer);
  hubEl.classList.remove("hidden");
  hub.open = true;
  hubEl.dataset.renderedRole = hub.role;

  tabs.innerHTML = roles.map((r) =>
    `<button class="chart-hub__tab${r.role === hub.role ? " active" : ""}" type="button" role="tab" data-hub-action="tab" data-role="${r.role}" aria-selected="${r.role === hub.role}">` +
    `${r.label} · ${escHtml(r.icao)}</button>`).join("");

  const icao = roleIcao(plan, hub.role);
  const charts = flightCharts.charts[icao] || [];
  const suggested = hubSuggestedKeys(plan, hub.role);
  const suggestedCharts = charts.filter((c) => suggested.has(chartKey(c)));
  const q = compactText(hub.search);
  const matches = (c) => !q || compactText([c.name, c.type, c.runway].join(" ")).indexOf(q) >= 0;
  let html = "";
  const matchedSuggested = suggestedCharts.filter(matches);
  if (matchedSuggested.length) {
    html += `<div class="hub-suggested"><div class="hub-suggested__title">Cartas sugeridas para o voo</div>` +
      matchedSuggested.map((c) => hubCardHtml(c, plan, hub.role, true)).join("") + `</div>`;
  }
  CHART_GROUPS.forEach(([key, label]) => {
    const items = charts.filter((c) => chartGroupKey(c) === key && matches(c));
    if (!items.length) return;
    const collapsed = !!hub.collapsed[hub.role + ":" + key];
    html += `<details class="hub-group" data-hub-group="${key}" data-role="${hub.role}"${collapsed ? "" : " open"}>` +
      `<summary>${PLAN_ICON_CHEVRON}<span>${label}</span><span class="hub-group__count">${items.length}</span></summary>` +
      `<div class="hub-group__body">` +
      items.map((c) => hubCardHtml(c, plan, hub.role, suggested.has(chartKey(c)))).join("") +
      `</div></details>`;
  });
  if (!html) {
    html = `<div class="hub-empty">${q ? "Nenhuma carta corresponde à busca." : "Sem cartas para " + escHtml(icao) + "."}</div>`;
  }
  body.innerHTML = html;
  if (opts && typeof opts.search === "string") {
    hub.search = opts.search;
    const input = $("chart-hub-search");
    if (input) input.value = opts.search;
  }
  if (hub.focusGroup) {
    const target = body.querySelector(`[data-hub-group="${hub.focusGroup}"]`);
    if (target) {
      target.open = true;
      hub.collapsed[hub.role + ":" + hub.focusGroup] = false;
      target.scrollIntoView({ block: "start" });
      body.scrollTop = Math.max(0, target.offsetTop - body.offsetTop - 4);
    }
    hub.focusGroup = "";
  } else {
    body.scrollTop = hub.scroll[hub.role] || 0;
  }
  body.onscroll = () => { hub.scroll[hub.role] = body.scrollTop; };
}

function openChartHub(plan, role, host, opts) {
  if (!plan) return;
  const o = opts || {};
  const hub = flightCharts.hub;
  hub.host = host === "drawer" ? "drawer" : "map";
  hub.role = role || "saida";
  hub.focusGroup = o.focusGroup || "";
  if (o.search !== undefined) hub.search = String(o.search);
  if (hub.host === "drawer") setDrawerTab("cartas", plan);
  renderChartHub(plan, { search: hub.search });
}

function closeChartHub() {
  const el = $("chart-hub");
  flightCharts.hub.open = false;
  if (el) el.classList.add("hidden");
  if (flightCharts.hub.host === "drawer") setDrawerTab("plano", planStore.get());
}

function hubChartList(plan, role) {
  const icao = roleIcao(plan, role);
  const suggested = hubSuggestedKeys(plan, role);
  return (flightCharts.charts[icao] || []).map((c) => ({
    key: chartKey(c), role, icao, suggested: suggested.has(chartKey(c)), chart: chartCopy(c),
  }));
}

function openHubChart(chart, index) {
  const plan = planStore.get();
  if (!plan || !chart) return;
  const role = flightCharts.hub.role;
  const body = $("chart-hub-body");
  if (body) flightCharts.hub.scroll[role] = body.scrollTop;
  const list = hubChartList(plan, role);
  const i = Math.max(0, Math.min(Math.max(0, list.length - 1), Number(index) || 0));
  const entry = list[i] || { key: chartKey(chart), role, icao: roleIcao(plan, role), chart: chartCopy(chart) };
  openChart(entry.chart, {
    context: "plan", list, index: i, title: chartDisplayTitle(entry), fromHub: true,
  });
}

function bindChartHubActions() {
  if (flightCharts.hubBound) return;
  flightCharts.hubBound = true;
  const closeBtn = $("chart-hub-close");
  if (closeBtn) closeBtn.addEventListener("click", closeChartHub);
  document.addEventListener("click", (e) => {
    const el = e.target && e.target.closest ? e.target.closest("[data-hub-action],[data-fc-action]") : null;
    if (!el) return;
    const plan = planStore.get();
    const action = el.dataset.hubAction || el.dataset.fcAction;
    if (action === "hub") {
      if (plan) openChartHub(plan, el.dataset.role || "saida", "map");
      return;
    }
    if (action === "choose-proc") {
      if (plan) setDrawerTab("procedimentos", plan, { role: el.dataset.role });
      return;
    }
    if (action === "tab") {
      flightCharts.hub.role = el.dataset.role || "saida";
      renderChartHub(plan);
      return;
    }
    if (action === "close") { closeChartHub(); return; }
    if (action === "open") {
      const chart = findChartByKey(el.dataset.key);
      if (!chart) return;
      const list = hubChartList(plan, flightCharts.hub.role);
      const index = list.findIndex((x) => x.key === el.dataset.key);
      openHubChart(chart, index < 0 ? 0 : index);
    }
  });
  const search = $("chart-hub-search");
  if (search) {
    search.addEventListener("input", () => {
      flightCharts.hub.search = search.value || "";
      renderChartHub(planStore.get());
      const again = $("chart-hub-search");
      if (again) { again.focus(); again.setSelectionRange(again.value.length, again.value.length); }
    });
  }
  document.addEventListener("toggle", (e) => {
    const d = e.target;
    if (d && d.classList && d.classList.contains("hub-group")) {
      flightCharts.hub.collapsed[d.dataset.role + ":" + d.dataset.hubGroup] = !d.open;
    }
  }, true);
}

function procKindOptions(role) {
  return role === "saida" ? [["sid", "SID"]] : [["star", "STAR"], ["app", "Aproximação"]];
}

function selectedProcedure(plan, kind) {
  const current = kind === "sid" ? (plan && plan.saida) : (plan && plan.chegada);
  if (!current) return null;
  const ident = kind === "sid" ? current.sidIdent : kind === "star" ? current.starIdent : current.aproximacaoIdent;
  if (!ident) return null;
  const icao = kind === "sid" ? normIcao(plan.dep) : normIcao(plan.arr);
  const procs = flightCharts.procedures[icao] || {};
  const list = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
  const transition = kind === "app" ? current.transicaoApp : current.transicao;
  return (Array.isArray(list) ? list : []).find((p) =>
    normIdent(p.ident) === normIdent(ident) &&
    (!transition || String(p.transition || "") === String(transition))) || null;
}

function arrivalLinkFix(plan) {
  const star = selectedProcedure(plan, "star");
  if (star && Array.isArray(star.fixes) && star.fixes.length) {
    const last = star.fixes[star.fixes.length - 1];
    if (last && last.ident) return String(last.ident).toUpperCase();
  }
  return arrivalFix(plan);
}

function procLinkFix(plan, kind) {
  return kind === "sid" ? departureFix(plan) : kind === "star" ? arrivalFix(plan) : arrivalLinkFix(plan);
}

function procedureRowsForPanel(plan) {
  const ui = flightCharts.procUi;
  const icao = ui.icao || normIcao(plan.dep);
  const procs = flightCharts.procedures[icao];
  if (!procs) return { icao, empty: "Sem dados de procedimentos para " + icao, rows: [], fix: "" };
  const role = procRoleForIcao(plan, icao);
  const q = compactText(ui.search);
  const rows = [];
  procKindOptions(role).forEach(([kind]) => {
    const list = kind === "sid" ? procs.sids : kind === "star" ? procs.stars : procs.approaches;
    procsForRunway(list, ui.runway, icao).forEach((p) => {
      const fix = procLinkFix(plan, kind);
      const linked = procLinksFix(p, fix, kind);
      const searchable = compactText([p.ident, p.transition, p.runway, (p.fixes || []).map((f) => f.ident).join(" "), p.approach_type].join(" "));
      if (ui.kind && ui.kind !== kind) return;
      if (q && searchable.indexOf(q) < 0) return;
      if (ui.onlyLinked && !linked) return;
      rows.push({ proc: p, kind, fix, linked, icao, role });
    });
  });
  rows.sort((a, b) => (b.linked ? 1 : 0) - (a.linked ? 1 : 0) ||
    String(a.proc.ident).localeCompare(String(b.proc.ident), "pt-BR", { numeric: true }));
  return { icao, empty: "", rows, fix: procLinkFix(plan, ui.kind), role };
}

function procRoleForIcao(plan, icao) {
  return normIcao(icao) === normIcao(plan.arr) ? "chegada" : "saida";
}

function selectedProcTransition(plan, kind, proc) {
  const current = kind === "sid" ? plan.saida : plan.chegada;
  if (!current || normIdent(proc && proc.ident) !== normIdent(current[kind === "sid" ? "sidIdent" : kind === "star" ? "starIdent" : "aproximacaoIdent"])) return false;
  const transition = kind === "app" ? current.transicaoApp : current.transicao;
  return !transition || String(proc.transition || "") === String(transition);
}

function procRestrictionText(proc) {
  const out = [];
  (Array.isArray(proc && proc.legs) ? proc.legs : []).forEach((l) => {
    (Array.isArray(l.constraints) ? l.constraints : []).forEach((c) => { if (c && out.indexOf(c) < 0) out.push(c); });
  });
  return out.slice(0, 3).join(" · ");
}

function procWaypointText(proc) {
  const fixes = (Array.isArray(proc && proc.fixes) ? proc.fixes : []).map((f) => f && f.ident).filter(Boolean);
  if (!fixes.length) return "—";
  return fixes[0] + (fixes.length > 1 ? " → " + fixes[fixes.length - 1] : "");
}

function procLegRowsHtml(plan, row) {
  const legs = Array.isArray(row.proc.legs) ? row.proc.legs : [];
  if (!legs.length) return `<div class="proc-empty">Sem pernas detalhadas nos dados CIFP.</div>`;
  let prev = row.kind === "sid" ? airportCoords(row.icao) : null;
  return legs.map((leg, i) => {
    const cur = legCoord(plan, leg);
    if (row.kind !== "sid" && !prev) prev = cur;
    const from = prev || cur;
    let crs = leg.course != null ? Math.round(leg.course) : null;
    let dist = null;
    if (cur && from && (cur.lat !== from.lat || cur.lon !== from.lon)) {
      crs = Math.round((bearing(from.lat, from.lon, cur.lat, cur.lon) + 360) % 360);
      dist = nmBetween(from.lat, from.lon, cur.lat, cur.lon);
    } else if (/^(VA|VI|VM|CA|FA|FC|FM|FD|CD|VD|CR|CI)$/.test(String(leg.type || "").toUpperCase())) {
      dist = 3;
    }
    if (cur) prev = cur;
    return `<div class="proc-leg"><b>${escHtml(leg.fix || "—")}</b>` +
      `<span class="proc-leg__type">${escHtml(leg.type || "—")}</span>` +
      `<span>${crs != null ? "≈" + String(crs).padStart(3, "0") + "°" : "—"}</span>` +
      `<span>${dist != null ? "≈" + fmtNumber(Math.round(dist * 10) / 10) + " NM" : "—"}</span>` +
      `<span>${escHtml((leg.constraints || []).join(" · ") || "—")}</span></div>`;
  }).join("");
}

function procTableRowHtml(plan, row, index) {
  const ofp = plan.ofp || {}, s = ofp.summary || {};
  const ofpIdent = row.kind === "sid" ? s.sid_ident : row.kind === "star" ? s.star_ident : "";
  const isOfp = ofpIdent && normIdent(ofpIdent) === normIdent(row.proc.ident);
  const inserted = selectedProcTransition(plan, row.kind, row.proc);
  const selected = isProcPreview(row.role, row.kind, row.proc);
  const chart = findMatchingChart(row.icao, row.proc, row.kind, flightCharts.procUi.runway || ((plan[row.role] || {}).pista));
  const expanded = !!flightCharts.procUi.expanded[row.kind + ":" + row.proc.ident + ":" + (row.proc.transition || "")];
  const cls = ["proc-row", row.linked ? "linked" : "", selected ? "selected" : "", inserted ? "in-plan" : "", expanded ? "expanded" : ""].filter(Boolean).join(" ");
  const label = row.kind === "sid" ? "SID" : row.kind === "star" ? "STAR" : String(row.proc.approach_type || "APCH").toUpperCase();
  const trans = row.proc.transition && row.proc.transition !== "RW07" ? " · " + row.proc.transition : "";
  return `<tr class="${cls}" data-proc-row="${index}">` +
    `<td class="proc-table__exp"><button class="proc-action-btn" type="button" data-proc-action="expand" data-index="${index}" aria-label="Expandir pernas">${PLAN_ICON_CHEVRON}</button></td>` +
    `<td><span class="proc-desc__airport">${escHtml(airportDisplayName(row.icao))}</span>` +
    `<span class="proc-desc__kind">${escHtml(label + " · RWY " + normRwy(row.proc.runway))}</span></td>` +
    `<td><span class="proc-ident">${escHtml(row.proc.ident + trans)}</span>` +
    (isOfp ? `<span class="proc-info__ofp">OFP</span>` : "") +
    (row.linked ? `<span class="proc-tag proc-tag--link">Liga em ${escHtml(row.fix)}</span>` : "") +
    (inserted ? `<span class="inplan-tag">No plano</span>` : "") +
    `</td>` +
    `<td class="proc-restriction">${escHtml(procRestrictionText(row.proc) || "—")}</td>` +
    `<td class="proc-waypoints">${escHtml(procWaypointText(row.proc))}</td>` +
    `<td>${chart ? `<button class="proc-chart-btn" type="button" data-proc-action="chart" data-index="${index}" data-key="${escHtml(chartKey(chart))}" title="${escHtml(chart.name || "Carta")}" aria-label="Abrir carta">${PLAN_ICON_DOC}</button>` : "—"}</td>` +
    `<td class="proc-table__act"><button class="proc-action-btn" type="button" data-proc-action="${inserted ? "remove" : "insert"}" data-index="${index}">${inserted ? "Remover" : "Inserir"}</button></td></tr>` +
    (expanded ? `<tr class="proc-legs"><td colspan="7"><div class="proc-legs__inner">` +
      `<div class="proc-legs__title">Pernas do procedimento · ${escHtml(row.proc.ident)}</div>` +
      procLegRowsHtml(plan, row) + `</div></td></tr>` : "");
}

function renderProcedurePanel(plan, opts) {
  const airportSel = $("proc-airport"), kindSel = $("proc-kind"), rwySel = $("proc-runway");
  const search = $("proc-search"), linked = $("proc-only-linked"), info = $("proc-info"), body = $("proc-table-body");
  if (!airportSel || !kindSel || !rwySel || !body) return;
  const ui = flightCharts.procUi;
  const o = opts || {};
  const roles = flightRoles(plan);
  const airportRoles = roles.filter((r) => r.role === "saida" || r.role === "chegada");
  if (o.role && airportRoles.some((r) => r.role === o.role)) ui.icao = roleIcao(plan, o.role);
  if (!airportRoles.some((r) => r.icao === ui.icao)) ui.icao = airportRoles.length ? airportRoles[0].icao : normIcao(plan && plan.dep);
  const currentRole = procRoleForIcao(plan, ui.icao);
  const kinds = procKindOptions(currentRole);
  if (!kinds.some((k) => k[0] === ui.kind)) ui.kind = kinds[0][0];
  const runways = runwayList(ui.icao);
  const ofpRwy = ofpRunway(plan, currentRole);
  // Aceitar aliases (07L, 25R) no filtro: normalizar para a cabeceira do chip.
  const wantedChip = runwayChip(ui.icao, ui.runway);
  if (wantedChip && runways.some((r) => r.ident === wantedChip.ident)) ui.runway = wantedChip.ident;
  else if (!runways.some((r) => r.ident === ui.runway)) ui.runway = ofpRwy;
  airportSel.innerHTML = airportRoles.map((r) =>
    `<option value="${escHtml(r.icao)}"${r.icao === ui.icao ? " selected" : ""}>${r.role === "saida" ? "Origem" : "Destino"} ${escHtml(r.icao)}</option>`).join("");
  kindSel.innerHTML = kinds.map(([k, label]) =>
    `<option value="${k}"${k === ui.kind ? " selected" : ""}>${label}</option>`).join("");
  rwySel.innerHTML = `<option value="">Todas</option>` + runways.map((r) =>
    `<option value="${escHtml(r.ident)}"${r.ident === ui.runway ? " selected" : ""}>${escHtml(r.ident)}${r.ident === ofpRwy ? " · OFP" : ""}</option>`).join("");
  if (search && document.activeElement !== search) search.value = ui.search;
  if (linked) linked.checked = !!ui.onlyLinked;

  const metar = ofpMetar(plan, currentRole);
  const winds = parseMetarWind(metar);
  let fav = "";
  if (winds && winds.dir != null) {
    const ranked = runways.map((r) => ({ r, comp: windComponents(metar, r.heading) }))
      .filter((x) => x.comp && x.comp.head > 0)
      .sort((a, b) => b.comp.head - a.comp.head);
    if (ranked.length) {
      const top = ranked[0].comp.head;
      const names = ranked.filter((x) => x.comp.head >= top - 2).map((x) => x.r.ident);
      fav = `Vento favorável às pistas ${names.join(" e ")}. Fonte METAR ${escHtml(winds.dir != null ? "SimBrief/OFP" : "OFP")}`;
    }
  }
  if (info) {
    info.innerHTML = `<span class="proc-info__name">${escHtml(airportDisplayName(ui.icao))} · ${escHtml(ui.icao)}</span>` +
      (fav ? `<span class="proc-info__wind">${fav}</span>` : "");
  }

  const data = procedureRowsForPanel(plan);
  let html = "";
  if (data.empty) {
    html = `<tr class="proc-empty-row"><td colspan="7">${escHtml(data.empty)}</td></tr>`;
  } else {
    if (!data.rows.some((r) => r.linked) && data.fix && !ui.onlyLinked && !ui.search) {
      const label = ui.kind === "sid" ? `Nenhum SID da pista ${escHtml(ui.runway || "—")} termina em ${escHtml(data.fix)}`
        : ui.kind === "star" ? `Nenhuma STAR da pista ${escHtml(ui.runway || "—")} liga em ${escHtml(data.fix)}`
        : `Nenhuma aproximação da pista ${escHtml(ui.runway || "—")} liga em ${escHtml(data.fix)}`;
      html += `<tr class="proc-empty-row"><td colspan="7">${label}</td></tr>`;
    }
    if (!data.rows.length) {
      html += `<tr class="proc-empty-row"><td colspan="7">Nenhum procedimento corresponde aos filtros.</td></tr>`;
    } else {
      html += data.rows.map((r, i) => procTableRowHtml(plan, r, i)).join("");
    }
    flightCharts.procPanelRows = data.rows;
  }
  body.innerHTML = html;
  const commitBar = $("proc-commit-bar");
  if (commitBar) {
    commitBar.innerHTML = insertionFooterHtml(plan, currentRole, ui.icao);
    commitBar.querySelectorAll("[data-fc-action]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const current = planStore.get();
        const action = btn.dataset.fcAction;
        if (action === "insert-proc") commitProcedureInsertion(current, btn.dataset.role, null);
        else if (action === "remove-proc") removeInsertedProcedures(current, btn.dataset.role, null, null);
      });
    });
  }
  bindProcedurePanelEvents(plan, data.rows || []);
}

function bindProcedurePanelEvents(plan, rows) {
  const body = $("proc-table-body");
  if (!body) return;
  const findRow = (el) => rows[Number(el && el.dataset.index)] || null;
  body.querySelectorAll("[data-proc-action]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const row = findRow(btn);
      if (!row) return;
      const action = btn.dataset.procAction;
      if (action === "expand") {
        const key = row.kind + ":" + row.proc.ident + ":" + (row.proc.transition || "");
        flightCharts.procUi.expanded[key] = !flightCharts.procUi.expanded[key];
        renderProcedurePanel(planStore.get());
      } else if (action === "insert") {
        insertSingleRow(planStore.get(), row);
      } else if (action === "remove") {
        removeInsertedProcedures(planStore.get(), row.role, [row.kind], null);
      } else if (action === "chart") {
        const chart = findChartByKey(btn.dataset.key);
        if (chart) openViewerForChart(chart, row.role);
      }
    });
  });
  body.querySelectorAll("tr[data-proc-row]").forEach((tr) => {
    tr.addEventListener("click", () => {
      const row = findRow(tr.querySelector("[data-proc-action]"));
      if (!row) return;
      selectProcedureRow(planStore.get(), row);
    });
    tr.addEventListener("mouseenter", () => {
      const row = findRow(tr.querySelector("[data-proc-action]"));
      if (!row) return;
      flightCharts.procUi.preview = row;
      drawFlightChartMapOverlays(planStore.get());
    });
    tr.addEventListener("mouseleave", () => {
      flightCharts.procUi.preview = null;
      drawFlightChartMapOverlays(planStore.get());
    });
  });
}

function selectProcedureRow(plan, row) {
  if (!plan || !row) return;
  const sel = procUiSelection(row.role);
  sel[row.kind] = row;
  sel.none = null;
  renderProcedurePanel(plan);
  drawFlightChartMapOverlays(plan);
}

function insertSingleRow(plan, row) {
  if (!plan || !row) return;
  const sel = procUiSelection(row.role);
  sel[row.kind] = row;
  sel.none = null;
  commitProcedureInsertion(plan, row.role, row.kind);
}

function setDrawerTab(tab, plan, opts) {
  flightCharts.drawerTab = tab;
  if (tab === "cartas") flightCharts.hub.host = "drawer";
  if (tab !== "cartas" && flightCharts.hub.host === "drawer") {
    flightCharts.hub.open = false;
    const hubEl = $("chart-hub");
    if (hubEl) hubEl.classList.add("hidden");
  }
  document.querySelectorAll("[data-drawer-tab]").forEach((btn) => {
    const active = btn.dataset.drawerTab === tab;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  ["plano", "procedimentos", "cartas"].forEach((name) => {
    const panel = $("drawer-panel-" + name);
    if (panel) panel.classList.toggle("hidden", name !== tab);
  });
  const drawer = $("route-drawer");
  if (drawer && drawer.classList.contains("collapsed")) {
    drawer.classList.remove("collapsed");
    updateRouteDrawerVisibility();
  }
  if (!plan) return;
  if (tab === "procedimentos") renderProcedurePanel(plan, opts);
  if (tab === "cartas") renderChartHub(plan);
  if (tab === "plano") renderRouteDrawer(plan);
}

function bindDrawerTabs() {
  document.querySelectorAll("[data-drawer-tab]").forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = "1";
    btn.addEventListener("click", () => setDrawerTab(btn.dataset.drawerTab, planStore.get()));
  });
  const airport = $("proc-airport"), kind = $("proc-kind"), rwy = $("proc-runway");
  const search = $("proc-search"), only = $("proc-only-linked");
  if (airport) airport.addEventListener("change", () => {
    flightCharts.procUi.icao = airport.value;
    flightCharts.procUi.runway = "";
    flightCharts.procUi.expanded = {};
    renderProcedurePanel(planStore.get());
  });
  if (kind) kind.addEventListener("change", () => {
    flightCharts.procUi.kind = kind.value;
    renderProcedurePanel(planStore.get());
  });
  if (rwy) rwy.addEventListener("change", () => {
    flightCharts.procUi.runway = rwy.value;
    renderProcedurePanel(planStore.get());
  });
  if (search) search.addEventListener("input", () => {
    flightCharts.procUi.search = search.value || "";
    renderProcedurePanel(planStore.get());
    const again = $("proc-search");
    if (again) { again.focus(); again.setSelectionRange(again.value.length, again.value.length); }
  });
  if (only) only.addEventListener("change", () => {
    flightCharts.procUi.onlyLinked = !!only.checked;
    renderProcedurePanel(planStore.get());
  });
}

function revalidatePlanProcedures(plan) {
  if (!plan) return;
  plan.saida = normalizePlanRole(plan, "saida");
  plan.chegada = normalizePlanRole(plan, "chegada");
  // Um procedimento que não liga no fixo pode ser inserido (com aviso).
  // Só remover quando o ident deixar de existir na base de dados.
  const sid = selectedProcedure(plan, "sid");
  if (plan.saida.sidIdent && !sid) {
    plan.saida.sidIdent = ""; plan.saida.transicao = "";
    plan.saida.inserido = false; plan.saida.anchorFix = "";
  }
  const star = selectedProcedure(plan, "star");
  if (plan.chegada.starIdent && !star) {
    plan.chegada.starIdent = ""; plan.chegada.transicao = "";
    plan.chegada.inserido = false; plan.chegada.anchorFix = "";
  }
  const app = selectedProcedure(plan, "app");
  if (plan.chegada.aproximacaoIdent && !app) {
    plan.chegada.aproximacaoIdent = ""; plan.chegada.transicaoApp = "";
    plan.chegada.inserido = false; plan.chegada.anchorFix = "";
  }
}

// ---------- Pernas inseridas: tabela de rota, total e mapa ----------
function arcPoints(center, radiusNm, start, end) {
  if (!center || !radiusNm || !start) return null;
  const rad = Math.PI / 180, R = 111.32;
  const angle = (p) => Math.atan2((p.lat - center.lat) * R, (p.lon - center.lon) * R * Math.cos(center.lat * rad));
  let a0 = angle(start);
  let a1 = end ? angle(end) : a0 + Math.PI / 2;
  let delta = a1 - a0;
  while (delta > Math.PI) delta -= 2 * Math.PI;
  while (delta < -Math.PI) delta += 2 * Math.PI;
  const dLat = (radiusNm * 1.852) / R;
  const dLon = dLat / Math.max(0.2, Math.cos(center.lat * rad));
  const pts = [];
  for (let i = 0; i <= 16; i += 1) {
    const a = a0 + delta * (i / 16);
    pts.push([center.lat + dLat * Math.sin(a), center.lon + dLon * Math.cos(a)]);
  }
  return pts;
}

function procedureSegments(plan, override) {
  if (!plan) return [];
  const out = [];
  const depFix = departureFix(plan), arrFix = arrivalFix(plan);
  const add = (kind, role) => {
    const isOverride = !!(override && override.kind === kind);
    const sel = isOverride ? override.proc : selectedProcedure(plan, kind);
    if (!sel) return;
    const fix = isOverride && override.fix ? override.fix : procLinkFix(plan, kind);
    const linked = isOverride && typeof override.linked === "boolean"
      ? override.linked : (!fix || procLinksFix(sel, fix, kind));
    const legs = Array.isArray(sel.legs) ? sel.legs : [];
    const rows = [];
    let total = 0, replaced = 0;
    let prev = kind === "sid"
      ? (runwayEndCoord(plan, "saida") || airportCoords(normIcao(plan.dep))) : null;
    let lastCoord = null;
    legs.forEach((leg, i) => {
      const cur = legCoord(plan, leg);
      if (kind !== "sid" && !prev) prev = cur || routeCoordForFix(plan, fix);
      const type = String(leg.type || "").toUpperCase();
      const from = prev || cur;
      let crs = leg.course != null ? Math.round(leg.course) : null;
      let dist = null;
      let geometry = null;
      if (/^(HM|HA|HF)$/.test(type)) {
        geometry = { kind: "hold", at: cur || from };
      } else if (/^(RF|AF)$/.test(type) && leg.center_lat != null && leg.center_lon != null && leg.radius_nm) {
        const pts = arcPoints({ lat: Number(leg.center_lat), lon: Number(leg.center_lon) }, Number(leg.radius_nm), from, cur);
        if (pts) {
          geometry = { kind: "line", points: pts };
          crs = Math.round((bearing(pts[0][0], pts[0][1], pts[pts.length - 1][0], pts[pts.length - 1][1]) + 360) % 360);
          dist = nmBetween(pts[0][0], pts[0][1], pts[pts.length - 1][0], pts[pts.length - 1][1]);
        }
      } else if (/^(VA|VI|VM|CA|FA|FC|FM|FD|CD|VD|CR|CI)$/.test(type)) {
        dist = 3;
        geometry = { kind: "arrow", from: from, course: crs };
      } else if (cur && from && (cur.lat !== from.lat || cur.lon !== from.lon)) {
        crs = Math.round((bearing(from.lat, from.lon, cur.lat, cur.lon) + 360) % 360);
        dist = nmBetween(from.lat, from.lon, cur.lat, cur.lon);
        geometry = { kind: "line", points: [[from.lat, from.lon], [cur.lat, cur.lon]] };
      }
      if (dist) total += dist;
      if (cur) { prev = cur; lastCoord = cur; }
      const ident = String(leg.fix || type || "");
      const duplicate = linked && ((kind === "sid" && i === legs.length - 1 && normIdent(ident) === normIdent(fix)) ||
        (kind !== "sid" && i === 0 && normIdent(ident) === normIdent(fix)));
      rows.push({
        ident, name: "perna " + type, procedure: sel.ident,
        airway: "", type: "procedimento", frequency: "", track_mag: crs != null ? "≈" + String(crs).padStart(3, "0") + "°" : "",
        distance: dist > 0 ? "≈" + fmtNumber(Math.round(dist * 10) / 10) : "",
        remaining: "", time_leg: "–", time_total: "", wind: "", altitude: "", fuel_remaining: "–", fuel_used: "–",
        lat: cur ? cur.lat : null, lon: cur ? cur.lon : null, mapIndex: -1,
        detail: (leg.constraints || []).join(" · "), procApprox: true, duplicate,
        geometry, leg,
      });
    });
    // A aproximação termina na cabeceira da pista de pouso, não no centro do aeroporto.
    if (kind === "app" && lastCoord) {
      const threshold = runwayEndCoord(plan, "chegada");
      if (threshold && isFiniteCoord(threshold.lat, threshold.lon) &&
          (Math.abs(Number(lastCoord.lat) - Number(threshold.lat)) > 1e-6 ||
           Math.abs(Number(lastCoord.lon) - Number(threshold.lon)) > 1e-6)) {
        const d = nmBetween(lastCoord.lat, lastCoord.lon, threshold.lat, threshold.lon);
        const crs = d ? Math.round((bearing(lastCoord.lat, lastCoord.lon, threshold.lat, threshold.lon) + 360) % 360) : null;
        if (d) total += d;
        rows.push({
          ident: threshold.ident || "", name: "cabeceira", procedure: sel.ident,
          airway: "", type: "procedimento", frequency: "",
          track_mag: crs != null ? "≈" + String(crs).padStart(3, "0") + "°" : "",
          distance: d > 0 ? "≈" + fmtNumber(Math.round(d * 10) / 10) : "",
          remaining: "", time_leg: "–", time_total: "", wind: "", altitude: "", fuel_remaining: "–", fuel_used: "–",
          lat: threshold.lat, lon: threshold.lon, mapIndex: -1,
          detail: "cabeceira da pista", procApprox: true, duplicate: false, toThreshold: true,
          geometry: { kind: "line", points: [[lastCoord.lat, lastCoord.lon], [threshold.lat, threshold.lon]] },
        });
        lastCoord = threshold;
      }
    }
    // SID que não liga no primeiro fixo: a perna direta tracejada também entra no cálculo.
    if (!linked && fix && lastCoord) {
      const link = routeCoordForFix(plan, fix);
      if (link && isFiniteCoord(link.lat, link.lon) &&
          (Math.abs(Number(lastCoord.lat) - Number(link.lat)) > 1e-6 ||
           Math.abs(Number(lastCoord.lon) - Number(link.lon)) > 1e-6)) {
        const d = nmBetween(lastCoord.lat, lastCoord.lon, link.lat, link.lon);
        const crs = d ? Math.round((bearing(lastCoord.lat, lastCoord.lon, link.lat, link.lon) + 360) % 360) : null;
        if (d) total += d;
        rows.push({
          ident: fix, name: "direto ao primeiro fixo", procedure: sel.ident,
          airway: "", type: "procedimento", frequency: "",
          track_mag: crs != null ? "≈" + String(crs).padStart(3, "0") + "°" : "",
          distance: d > 0 ? "≈" + fmtNumber(Math.round(d * 10) / 10) : "",
          remaining: "", time_leg: "–", time_total: "", wind: "", altitude: "", fuel_remaining: "–", fuel_used: "–",
          lat: link.lat, lon: link.lon, mapIndex: -1,
          detail: "não liga em " + fix + " · perna direta", procApprox: true,
          procWarn: true, dashedLeg: true, duplicate: false,
          geometry: { kind: "line", points: [[lastCoord.lat, lastCoord.lon], [link.lat, link.lon]] },
        });
      }
    }
    if (kind === "sid") {
      const a = runwayEndCoord(plan, "saida") || airportCoords(normIcao(plan.dep));
      const b = routeCoordForFix(plan, depFix);
      if (a && b) replaced = nmBetween(a.lat, a.lon, b.lat, b.lon) || 0;
    } else {
      const a = routeCoordForFix(plan, fix), b = runwayEndCoord(plan, "chegada") || airportCoords(normIcao(plan.arr));
      if (a && b) replaced = nmBetween(a.lat, a.lon, b.lat, b.lon) || 0;
    }
    out.push({
      kind, role, proc: sel, fix, linked, rows, distance: total, replaced,
      ofpReplaced: ofpLegDistanceFor(plan, kind),
      pos: kind === "sid" ? "afterOrigin" : "beforeDest",
      lastCoord, linkCoord: routeCoordForFix(plan, fix),
    });
  };
  add("sid", "saida");
  add("star", "chegada");
  add("app", "chegada");
  return out;
}

function planDistanceSummary(plan) {
  const ofp = (plan && plan.ofp) || {}, s = ofp.summary || {};
  const navlog = Array.isArray(ofp.navlog) ? ofp.navlog : [];
  const original = navlog.reduce((sum, x) => sum + (Number(x && x.distance) || 0), 0) ||
    Number(s.route_distance) || Number(plan && plan.total_distance_nm) || 0;
  const segs = procedureSegments(plan);
  const added = segs.reduce((sum, seg) => sum + seg.rows.reduce((a, r) => a + (parseApprox(r.distance) || 0), 0), 0);
  const depSeg = segs.find((seg) => seg.kind === "sid");
  const arrSegs = segs.filter((seg) => seg.pos === "beforeDest");
  // A perna substituída é uma só por extremidade: STAR e aproximação dividem
  // a mesma perna "último fixo → aeroporto" do OFP.
  const removed = (depSeg ? (depSeg.ofpReplaced || depSeg.replaced || 0) : 0) +
    arrSegs.reduce((a, seg) => Math.max(a, seg.ofpReplaced || seg.replaced || 0), 0);
  return {
    original: Math.round(original),
    withProc: (original && segs.length) ? Math.max(0, Math.round(original + added - removed)) : null,
  };
}

// Planos manuais precisam do mesmo "formato OFP" dos planos SimBrief: a
// tabela, o rodapé, os rótulos do mapa e a análise de relevo leem ofp.navlog.
// Estes helpers montam esse navlog a partir do resultado de /api/route/plan
// (ou das coordenadas do plano, em registros salvos antes desta correção).
function manualClock(minutes) {
  const total = Math.max(0, Math.round(Number(minutes) || 0));
  return String(Math.floor(total / 60)).padStart(2, "0") + ":" +
    String(total % 60).padStart(2, "0") + ":00";
}

function manualAltitudeFt(plan) {
  if (!plan) return null;
  if (plan.cruise_alt != null && isFinite(Number(plan.cruise_alt))) return Number(plan.cruise_alt);
  if (plan.cruise_fl != null && isFinite(Number(plan.cruise_fl))) return Number(plan.cruise_fl) * 100;
  return null;
}

function airportNameForManual(ident) {
  const ap = (flightCharts.airports || {})[normIcaoCode(ident)] || {};
  return String(ap.name || "");
}

function buildManualOfp(plan, result) {
  if (!plan || !result || !Array.isArray(result.points) || result.points.length < 2) return null;
  const pts = result.points.filter((p) => p && isFiniteCoord(p.lat, p.lon));
  if (pts.length < 2) return null;
  const legs = Array.isArray(result.legs) ? result.legs : [];
  const altitudeFt = manualAltitudeFt(plan);
  let clock = 0;
  const navlog = pts.slice(1).map((p, i) => {
    const leg = legs[i] || {};
    const dist = Number(leg.distance_nm);
    const bearing = Number(leg.bearing_deg);
    const ete = Number(leg.ete_min);
    clock += isFinite(ete) ? ete : 0;
    return {
      ident: String(p.ident || "").toUpperCase(),
      name: String(p.name || ""),
      type: i === pts.length - 2 ? "apt" : "wpt",
      via_airway: String(p.via || "DCT").trim().toUpperCase() || "DCT",
      pos_lat: Number(p.lat), pos_long: Number(p.lon),
      distance: isFinite(dist) ? dist : _haversineNm(pts[i].lat, pts[i].lon, p.lat, p.lon),
      // O backend fornece rumo verdadeiro; manter a unidade explícita para
      // não rotular como magnético um valor que não passou pela variação.
      track_mag: isFinite(bearing) ? Math.round(bearing) : "",
      track_unit: "T",
      time_leg: manualClock(ete),
      time_total: manualClock(clock),
      altitude_feet: altitudeFt,
      frequency: p.frequency || "",
    };
  });
  const total = Number(result.total_distance_nm);
  const block = plan.block_time || (result.ete_hours ? `${Math.round(result.ete_hours * 60)} min` : "");
  const fuelKg = result.fuel && Number(result.fuel.total_kg);
  return {
    source: "manual",
    generated_at: new Date().toISOString(),
    summary: {
      route_distance: isFinite(total) ? total : navlog.reduce((a, x) => a + (Number(x.distance) || 0), 0),
      initial_altitude: altitudeFt,
      route: plan.route || "",
      sid_ident: "", star_ident: "",
    },
    origin: {
      icao_code: plan.dep || "", name: airportNameForManual(plan.dep),
      plan_rwy: plan.origin_rwy || "", elevation: plan.origin_elev || "",
      pos_lat: plan.origin_lat, pos_long: plan.origin_lon,
    },
    destination: {
      icao_code: plan.arr || "", name: airportNameForManual(plan.arr),
      plan_rwy: plan.destination_rwy || "", elevation: plan.destination_elev || "",
      pos_lat: plan.destination_lat, pos_long: plan.destination_lon,
    },
    alternate: {
      icao_code: plan.alt || "", name: airportNameForManual(plan.alt),
      pos_lat: plan.alternate_lat, pos_long: plan.alternate_lon,
    },
    times: { est_time_enroute: block, est_block: block },
    fuel: fuelKg && isFinite(fuelKg) ? { plan_ramp: fuelKg } : {},
    navlog,
  };
}

// Planos manuais salvos antes desta correção não têm navlog: reconstrói a
// tabela/a análise de relevo a partir das coordenadas já persistidas.
function ensureManualOfp(plan) {
  if (!plan || plan.origem !== "manual") return plan && plan.ofp;
  const existing = plan.ofp;
  if (existing && Array.isArray(existing.navlog) && existing.navlog.length) {
    if (Number(plan.total_distance_nm) > 0) {
      existing.summary = existing.summary || {};
      existing.summary.route_distance = Number(plan.total_distance_nm);
    }
    return existing;
  }
  const pts = routePointsBasicFromPlan(plan);
  if (pts.length < 2) return existing;
  const legs = pts.slice(1).map((p, i) => ({
    distance_nm: _haversineNm(pts[i].lat, pts[i].lon, p.lat, p.lon),
    bearing_deg: _bearingDeg(pts[i].lat, pts[i].lon, p.lat, p.lon),
    ete_min: 0,
  }));
  const total = legs.reduce((a, l) => a + l.distance_nm, 0);
  const tas = effectiveManualTas(plan);
  legs.forEach((l) => { l.ete_min = tas > 0 ? l.distance_nm / tas * 60 : 0; });
  plan.ofp = buildManualOfp(plan, {
    points: pts, legs,
    total_distance_nm: Number(plan.total_distance_nm) || total,
    ete_hours: tas > 0 ? total / tas : 0,
    fuel: null,
  });
  return plan.ofp;
}

function parseApprox(value) {
  const m = String(value == null ? "" : value).replace(",", ".").match(/-?\d+(?:\.\d+)?/);
  return m ? Number(m[0]) : 0;
}

function sameProcRow(a, b) {
  return !!(a && b && a.kind === b.kind && normIdent(a.proc && a.proc.ident) === normIdent(b.proc && b.proc.ident));
}

function drawProcedureOverlays(plan) {
  const layer = flightCharts.overlay;
  if (!layer || !plan) return;
  const inserted = insertedProcRows(plan, "saida").concat(insertedProcRows(plan, "chegada"));
  const selection = selectedProcRows(plan, "saida").concat(selectedProcRows(plan, "chegada"));
  const hover = flightCharts.procUi.preview;
  const segs = procedureSegments(plan);
  const drafts = [];
  [selection, hover ? [hover] : []].forEach((list) => {
    list.forEach((row) => {
      if (inserted.some((r) => sameProcRow(r, row))) return;
      if (drafts.some((r) => sameProcRow(r, row))) return;
      drafts.push(row);
    });
  });
  drafts.forEach((row) => {
    const seg = procedureSegments(plan, row).find((s) => s.kind === row.kind &&
      normIdent(s.proc.ident) === normIdent(row.proc.ident));
    if (seg) segs.push({ ...seg, preview: true });
  });
  segs.forEach((seg) => drawProcedureSegment(layer, plan, seg, seg.rows || []));
  const warn = segs.find((s) => !s.linked && s.fix);
  updateProcMapLegend(segs.length > 0, warn ? "Não liga em " + warn.fix : "");
}

const HOLD_TYPES = /^(HM|HA|HF)$/;
const ARROW_TYPES = /^(VA|VI|VM|CA|FA|FC|FM|FD|CD|VD|CR|CI)$/;

function drawProcedureSegment(layer, plan, seg, rows) {
  if (!layer) return;
  const isPreview = !!seg.preview;
  const drawn = [];
  rows.forEach((row) => {
    const g = row.geometry;
    if (!g) return;
    if (g.kind === "hold" && g.at && isFiniteCoord(g.at.lat, g.at.lon)) {
      L.marker([g.at.lat, g.at.lon], {
        icon: L.divIcon({ className: "", html: `<div class="proc-hold-icon"></div>`, iconSize: [20, 20], iconAnchor: [10, 10] }),
        interactive: false,
      }).addTo(layer);
      return;
    }
    if (g.kind === "arrow" && g.from && isFiniteCoord(g.from.lat, g.from.lon)) {
      const course = ((Number(g.course) || 0) + 90) * Math.PI / 180;
      const dLat = Math.cos(course) * 3 / 60, dLon = Math.sin(course) * 3 / (60 * Math.max(0.3, Math.cos(g.from.lat * Math.PI / 180)));
      const end = [g.from.lat + dLat, g.from.lon + dLon];
      const pts = [[g.from.lat, g.from.lon], end];
      strokePolyline(layer, pts, isPreview);
      triangleAt(layer, end, Math.round(Number(g.course) || 0), isPreview);
      return;
    }
    if (g.kind === "line" && Array.isArray(g.points) && g.points.length > 1) {
      const pts = g.points.filter((p) => isFiniteCoord(p[0], p[1]));
      if (pts.length < 2) return;
      strokePolyline(layer, pts, isPreview);
      const mid = pts[Math.floor(pts.length / 2)];
      const crs = Math.round((bearing(pts[0][0], pts[0][1], pts[pts.length - 1][0], pts[pts.length - 1][1]) + 360) % 360);
      triangleAt(layer, mid, crs, isPreview);
      drawn.push(...pts);
      return;
    }
    if (row.lat != null && row.lon != null && !HOLD_TYPES.test(String(row.leg && row.leg.type))) {
      L.marker([Number(row.lat), Number(row.lon)], {
        icon: L.divIcon({ className: "proc-fix-icon", html: `<div class="proc-fix-label">${escHtml(row.ident)}</div>`, iconSize: [0, 0], iconAnchor: [0, 0] }),
        interactive: false,
      }).addTo(layer);
    }
  });
  if (seg.linkCoord && isFiniteCoord(seg.linkCoord.lat, seg.linkCoord.lon)) {
    L.marker([seg.linkCoord.lat, seg.linkCoord.lon], {
      icon: L.divIcon({ className: "proc-fix-icon", html: `<div class="proc-fix-label">${escHtml(seg.fix)}</div>`, iconSize: [0, 0], iconAnchor: [0, 0] }),
      interactive: false,
    }).addTo(layer);
  }
  const all = drawn.filter((p) => isFiniteCoord(p[0], p[1]));
  if (all.length > 1) {
    const mid = all[Math.floor(all.length / 2)];
    L.marker(mid, {
      icon: L.divIcon({ className: "proc-ident-icon", html: `<div class="proc-ident-label">${escHtml(seg.proc.ident)}</div>`, iconSize: [0, 0], iconAnchor: [0, 0] }),
      interactive: false,
    }).addTo(layer);
  }
  if (!seg.linked && seg.lastCoord && seg.linkCoord && isFiniteCoord(seg.lastCoord.lat, seg.lastCoord.lon) && isFiniteCoord(seg.linkCoord.lat, seg.linkCoord.lon)) {
    strokePolyline(layer, [[seg.lastCoord.lat, seg.lastCoord.lon], [seg.linkCoord.lat, seg.linkCoord.lon]], true);
  }
}

function strokePolyline(layer, pts, isPreview) {
  if (isPreview) {
    L.polyline(pts, { color: "#d100b8", weight: 3, dashArray: "5 6", opacity: 0.95 }).addTo(layer);
    return;
  }
  L.polyline(pts, { color: "#ffffff", weight: 8, opacity: 0.85, lineJoin: "round", lineCap: "round" }).addTo(layer);
  L.polyline(pts, { color: "#d100b8", weight: 4, opacity: 1, lineJoin: "round", lineCap: "round" }).addTo(layer);
}

function triangleAt(layer, ll, course, isPreview) {
  if (!isFiniteCoord(ll[0], ll[1])) return;
  const angle = (Number(course) || 0) + 90;
  const color = isPreview ? "#ff6bec" : "#d100b8";
  const html = `<svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true" style="transform:rotate(${angle}deg)"><polygon points="6,1 11,11 6,8 1,11" fill="${color}" stroke="#fff" stroke-width="1"/></svg>`;
  L.marker(ll, { icon: L.divIcon({ className: "", html, iconSize: [12, 12], iconAnchor: [6, 6] }), interactive: false }).addTo(layer);
}

function updateProcMapLegend(show, warn) {
  const area = $("plan-map-area");
  if (!area) return;
  if (!show) {
    if (flightCharts.procLegend) { flightCharts.procLegend.remove(); flightCharts.procLegend = null; }
    if (flightCharts.procWarn) { flightCharts.procWarn.remove(); flightCharts.procWarn = null; }
    return;
  }
  if (!flightCharts.procLegend) {
    const el = document.createElement("div");
    el.className = "proc-map-legend";
    el.textContent = "Traçado esquemático do procedimento";
    area.appendChild(el);
    flightCharts.procLegend = el;
  }
  if (warn) {
    if (!flightCharts.procWarn) {
      const el = document.createElement("div");
      el.className = "proc-nolink-chip";
      area.appendChild(el);
      flightCharts.procWarn = el;
    }
    flightCharts.procWarn.textContent = warn;
  } else if (flightCharts.procWarn) {
    flightCharts.procWarn.remove(); flightCharts.procWarn = null;
  }
}

function planChartEntry(plan, role) {
  if (!plan) return null;
  const list = Array.isArray(plan.cartasVoo) ? plan.cartasVoo : [];
  return list.find((e) => e && e.role === role) || null;
}

function renderMonitorChartWidget(inst) {
  if (!inst || !inst.body) return;
  const role = inst.id === "carta-aproximacao" ? "chegada" : "saida";
  const entry = planChartEntry(planStore.get(), role);
  const body = inst.body;
  body.innerHTML = "";
  if (!entry || !entry.chart) {
    const msg = document.createElement("div");
    msg.className = "mw-placeholder";
    msg.textContent = "Escolha as cartas no Plano de Voo";
    body.appendChild(msg);
    return;
  }
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "mw-chart-btn";
  btn.innerHTML = PLAN_ICON_DOC + `<span>${escHtml(entry.chart.name || String(entry.chart.type || "Carta"))}</span>`;
  btn.onclick = () => openChart(entry.chart, { context: "charts" });
  body.appendChild(btn);
}

function refreshMonitorChartWidgets() {
  document.querySelectorAll('#monitor .page[data-widget="carta-aproximacao"], #monitor .page[data-widget="carta-aeroporto"]').forEach((page) => {
    if (page._inst) renderMonitorChartWidget(page._inst);
  });
}

// ---------- Cabeçalho/rodapé fixos e gaveta de rota ----------
function pinnedCount(plan) {
  const n = (((plan && plan.cartasVoo) || []).filter((e) => e && e.role === "fixada")).length;
  return n ? `<span class="plan-iconbtn__badge" aria-label="${n} cartas fixadas">${n}</span>` : "";
}

function renderPlanHead(plan) {
  const head = document.getElementById("plan-head");
  if (!head) return;
  let html = "";
  if (routeState === "a") {
    const back = plan
      ? `<button class="plan-head__back" type="button" data-head="to-plan" aria-label="Cancelar e voltar ao plano">` +
        `${PLAN_ICON_BACK}<span>Voltar ao plano ${escHtml(plan.dep || "?")} → ${escHtml(plan.arr || "?")}</span></button>`
      : `<div class="plan-head__back">NOVO PLANO</div>`;
    html = back +
      `<div class="plan-head__center"><div class="plan-head__route">Plano de Voo</div>` +
      `<div class="plan-head__sub">Importar OFP ou montar uma rota</div></div>` +
      `<div class="plan-head__actions"></div>`;
  } else if (routeState === "b") {
    html = `<button class="plan-head__back" type="button" data-head="to-a">${PLAN_ICON_BACK}<span>Voltar</span></button>` +
      `<div class="plan-head__center"><div class="plan-head__route">Montar manualmente</div>` +
      `<div class="plan-head__sub">Origem, destino, fixos e aerovias</div></div>` +
      `<div class="plan-head__actions"></div>`;
  } else {
    const ofp = (plan && plan.ofp) || {};
    const ac = ofp.aircraft_info || {};
    const acName = String(ac.name || "");
    const acDisplay = acName && !/[a-z]/.test(acName)
      ? acName.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase())
      : acName;
    const sub = [ofp.callsign || (plan && plan.flight_number), acDisplay]
      .filter(Boolean).map(escHtml).join(" · ");
    html = `<button class="plan-head__back" type="button" data-head="to-a">${PLAN_ICON_BACK}<span>Voltar</span></button>` +
      `<div class="plan-head__center">` +
      `<div class="plan-head__route">${escHtml((plan && plan.dep) || "?")} ${PLAN_ICON_ARROW} ${escHtml((plan && plan.arr) || "?")}</div>` +
      `<div class="plan-head__sub" title="${sub}">${sub}</div></div>` +
      `<div class="plan-head__actions">` +
      `<button class="plan-iconbtn plan-iconbtn--badge" type="button" data-head="charts" title="Cartas do voo" aria-label="Cartas do voo">${PLAN_ICON_CHARTS}` +
      pinnedCount(plan) + `</button>` +
      `<button class="plan-iconbtn" type="button" data-head="refresh" title="Atualizar OFP" aria-label="Atualizar OFP">${PLAN_ICON_REFRESH}</button>` +
      `<button class="plan-iconbtn danger" type="button" data-head="clear" title="Limpar plano" aria-label="Limpar plano">${PLAN_ICON_TRASH}</button>` +
      `<button class="plan-iconbtn" type="button" data-head="wide" title="Alargar painel" aria-label="Alargar painel">${PLAN_ICON_EXPAND}</button>` +
      `</div>`;
  }
  head.innerHTML = html;
  head.querySelectorAll("[data-head]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const action = btn.dataset.head;
      if (action === "to-a") showRouteState("a");
      else if (action === "to-plan") showRouteState("c");
      else if (action === "charts") openChartHub(planStore.get(), "saida", "map");
      else if (action === "refresh") refreshFromSimbrief();
      else if (action === "clear") clearPlan(true);
      else if (action === "wide") togglePlanWidth();
    });
  });
}

function togglePlanWidth() {
  const screen = document.querySelector(".plan-screen");
  if (!screen) return;
  const wide = screen.classList.toggle("wide");
  const panel = document.getElementById("plan-panel");
  if (panel) panel.classList.toggle("wide", wide);
  if (routeMap) setTimeout(() => { try { routeMap.invalidateSize(); } catch (e) {} }, 60);
}

function ofpFileBaseName(plan) {
  const dep = normIcao((plan && plan.dep) || ((plan && plan.ofp && plan.ofp.origin && plan.ofp.origin.icao_code) || "")) || "OFP";
  const arr = normIcao((plan && plan.arr) || ((plan && plan.ofp && plan.ofp.destination && plan.ofp.destination.icao_code) || ""));
  return arr ? `${dep}-${arr}-OFP` : `${dep}-OFP`;
}

function downloadOfpHtml(plan) {
  const p = plan || (typeof planStore !== "undefined" && planStore.get ? planStore.get() : null);
  const html = p && p.ofp && p.ofp.plan_html;
  if (!html || !String(html).trim()) {
    showActionToast("OFP indisponível para download.", null, { duration: 3000 });
    return;
  }
  const blob = new Blob([String(html)], { type: "text/html;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${ofpFileBaseName(p)}.html`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  showActionToast("OFP baixado.", null, { duration: 2000 });
}

function renderPlanFooter(plan, hasHtml) {
  const foot = document.getElementById("plan-footer");
  if (!foot) return;
  if (!plan || routeState !== "c") { foot.innerHTML = ""; return; }
  const pdf = (plan.ofp && plan.ofp.pdf_url)
    ? `<a class="plan-foot-secondary" href="${escHtml(plan.ofp.pdf_url)}" target="_blank" rel="noopener">${PLAN_ICON_PDF}Abrir PDF</a>`
    : "";
  const htmlDl = hasHtml
    ? `<button class="plan-foot-secondary" type="button" data-foot="ofp-download">${PLAN_ICON_PDF}Baixar OFP</button>`
    : "";
  const dist = planDistanceSummary(plan);
  const distText = `OFP ${dist.original} NM` + (dist.withProc != null ? ` · com procedimentos ≈ ${dist.withProc} NM` : "");
  foot.innerHTML =
    `<span class="plan-foot-distance">${escHtml(distText)}</span>` +
    `<button class="plan-foot-primary" type="button" data-foot="monitor">${PLAN_ICON_MONITOR}Abrir no Monitor</button>` + pdf + htmlDl +
    `<div class="plan-foot-attr"><b>${escHtml(TERRAIN_ANALYSIS_ATTRIBUTION)}</b></div>`;
  const btn = foot.querySelector('[data-foot="monitor"]');
  if (btn) btn.addEventListener("click", () => navigate("#/dados-voo"));
  const dl = foot.querySelector('[data-foot="ofp-download"]');
  if (dl) dl.addEventListener("click", () => downloadOfpHtml(plan));
}

function routeColumns() {
  let chosen = null;
  try { chosen = JSON.parse(localStorage.getItem(ROUTE_COLUMNS_KEY) || "null"); } catch (e) {}
  const set = Array.isArray(chosen) ? new Set(chosen) : null;
  return ROUTE_COLUMNS.map((c) => ({ ...c, enabled: set ? set.has(c.key) : !!c.isDefault }));
}

function altitudeLabel(feet) {
  if (feet === null || feet === undefined || feet === "") return "";
  const n = Number(feet);
  if (!isFinite(n)) return String(feet);
  return n >= 18000 ? "FL" + String(Math.round(n / 100)).padStart(3, "0") : fmtNumber(n) + " ft";
}

function tocTodFromSimbrief(plan) {
  const navlog = (plan && plan.ofp && Array.isArray(plan.ofp.navlog)) ? plan.ofp.navlog : [];
  return navlog
    .filter((x) => /^(TOC|TOD|TOPC|TOPD)$/i.test(String((x && x.ident) || "")))
    .map((x) => ({
      ident: /TOD/i.test(String(x.ident)) ? "TOD" : "TOC",
      lat: x.pos_lat,
      lon: x.pos_long,
      distance: x.distance,
    }));
}

function activeTocTod(plan) {
  const prefer = cfgState.perfisCfg.preferirTocTod !== false;
  if (prefer) {
    const calculated = safeFeature("computeTocTod", null, () => {
      const prof = activeProfileForPlan(plan);
      return computeTocTod(plan, prof);
    }, "TOC/TOD calculado indisponível");
    if (calculated && Array.isArray(calculated.points) && calculated.points.length) {
      const prof = calculated.perfil || activeProfileForPlan(plan);
      const label = prof ? `${normIcaoCode(prof.icao) || "?"} ${String(prof.nome || "perfil").trim()}`.trim() : "perfil";
      return {
        points: calculated.points,
        legend: "Calculado · " + label,
        calc: calculated,
      };
    }
  }
  return safeFeature("tocTodFromSimbrief", { points: [], legend: "Indisponível", calc: null }, () => ({
    points: tocTodFromSimbrief(plan), legend: "SimBrief", calc: null,
  }), "TOC/TOD indisponível");
}

function routeTableRows(plan) {
  if (!plan) return [];
  const ofp = plan.ofp || {};
  const s = ofp.summary || {};
  const org = ofp.origin || {};
  const dst = ofp.destination || {};
  const alt = ofp.alternate || {};
  const navlog = Array.isArray(ofp.navlog) ? ofp.navlog : [];
  const unit = planUnit(plan);
  const dep = String(plan.dep || org.icao_code || "?").toUpperCase();
  const arr = String(plan.arr || dst.icao_code || "?").toUpperCase();
  const sid = s.sid_ident || "";
  const star = s.star_ident || "";
  const totalDist = navlog.reduce((sum, x) => sum + (Number(x && x.distance) || 0), 0) ||
    Number(s.route_distance) || Number(plan.total_distance_nm) || 0;
  const segs = procedureSegments(plan);
  const sidActive = segs.some((seg) => seg.kind === "sid");
  const arrActive = segs.some((seg) => seg.pos === "beforeDest");
  const depFix = departureFix(plan);
  const rows = [];
  let cum = 0;
  let mapIdx = 0;
  let prevCoord = isFiniteCoord(plan.origin_lat, plan.origin_lon)
    ? { lat: Number(plan.origin_lat), lon: Number(plan.origin_lon) } : null;

  rows.push({
    ident: dep,
    name: org.name || plan.origin || "",
    procedure: sid || "-",
    airway: "",
    type: "aeroporto",
    frequency: "",
    track_mag: "",
    distance: "",
    remaining: totalDist,
    time_leg: "",
    time_total: "",
    wind: "",
    altitude: "",
    fuel_remaining: "",
    fuel_used: "",
    lat: plan.origin_lat,
    lon: plan.origin_lon,
    mapIndex: mapIdx,
    detail: [org.plan_rwy || plan.origin_rwy ? "RWY " + (org.plan_rwy || plan.origin_rwy) : "",
      org.elevation || plan.origin_elev ? "Elev " + (org.elevation || plan.origin_elev) + " ft" : ""]
      .filter(Boolean).join(" · "),
  });

  navlog.forEach((x) => {
    const id = String((x && x.ident) || "").trim().toUpperCase();
    if (!id || id === dep) return;
    // A perna direta origem→primeiro fixo é substituída pelas pernas do SID.
    if (sidActive && normIdent(id) === normIdent(depFix)) {
      if (isFiniteCoord(x.pos_lat, x.pos_long)) prevCoord = { lat: Number(x.pos_lat), lon: Number(x.pos_long) };
      return;
    }
    const legDistance = Number(x.distance) || 0;
    cum += legDistance;
    const isSpecial = /^(TOC|TOD|TOPC|TOPD)$/.test(id);
    const specialType = /TOD/i.test(id) ? "TOD" : "TOC";
    let type = String(x.type || "").toLowerCase();
    if (isSpecial) type = specialType;
    else if (type === "apt" || type === "airport") type = "aeroporto";
    else if (type === "wpt" || type === "fix") type = "fixo";
    else if (type === "vor") type = "VOR";
    else if (type === "ndb") type = "NDB";
    const isDest = id === arr;
    const sidStar = String(x.is_sid_star || "0") === "1"
      ? (String(x.stage || "") === "DSC" ? (star || "STAR") : (sid || "SID"))
      : "-";
    if (!isSpecial) mapIdx += 1;
    const replacedLeg = isDest && arrActive;
    const detailParts = isDest ? [dst.plan_rwy ? "RWY " + dst.plan_rwy : "",
      dst.elevation ? "Elev " + dst.elevation + " ft" : ""].filter(Boolean) : [];
    // Nunca alterar o número do OFP em silêncio: se a perna não foi alterada
    // e o valor publicado diverge do geométrico, avisar discretamente.
    const replacedBySid = sidActive && normIdent(id) === normIdent(depFix);
    if (!replacedLeg && !replacedBySid && !isSpecial && legDistance >= 1 && isFiniteCoord(x.pos_lat, x.pos_long) && prevCoord) {
      const geo = nmBetween(prevCoord.lat, prevCoord.lon, Number(x.pos_lat), Number(x.pos_long));
      const diff = Math.abs(legDistance - geo);
      if (diff >= 1) detailParts.push("difere do geométrico: " + fmtNumber(Math.round(diff * 10) / 10) + " NM");
    }
    if (isFiniteCoord(x.pos_lat, x.pos_long)) prevCoord = { lat: Number(x.pos_lat), lon: Number(x.pos_long) };
    rows.push({
      ident: id,
      name: isDest ? (dst.name || x.name || "") : (x.name || ""),
      procedure: isSpecial ? "-" : sidStar,
      airway: isSpecial ? "" : (x.via_airway || ""),
      type,
      frequency: x.frequency || "",
      track_mag: x.track_mag !== null && x.track_mag !== undefined && x.track_mag !== ""
        ? String(x.track_mag).padStart(3, "0") + (x.track_unit === "T" ? "°T" : "°M") : "",
      distance: replacedLeg ? "" : (legDistance ? fmtNumber(legDistance) : ""),
      remaining: Math.max(0, Math.round((totalDist - cum) * 10) / 10),
      time_leg: replacedLeg ? "–" : (x.time_leg || ""),
      time_total: x.time_total || "",
      wind: x.wind_dir !== null && x.wind_dir !== undefined && x.wind_dir !== ""
        ? `${x.wind_dir}/${String(x.wind_spd || "000").padStart(3, "0")} kt` : "",
      altitude: altitudeLabel(x.altitude_feet),
      fuel_remaining: x.fuel_plan_onboard !== null && x.fuel_plan_onboard !== undefined && x.fuel_plan_onboard !== ""
        ? fmtNumber(x.fuel_plan_onboard) + " " + unit : "",
      fuel_used: replacedLeg ? "–" : (x.fuel_totalused !== null && x.fuel_totalused !== undefined && x.fuel_totalused !== ""
        ? fmtNumber(x.fuel_totalused) + " " + unit : ""),
      lat: x.pos_lat,
      lon: x.pos_long,
      mapIndex: isSpecial ? -1 : mapIdx,
      special: isSpecial,
      detail: detailParts.join(" · "),
    });
  });

  const sidRows = [], arrivalRows = [];
  segs.forEach((seg) => {
    const rowsToAdd = seg.rows.slice();
    if (seg.pos === "afterOrigin") sidRows.push(...rowsToAdd);
    else arrivalRows.push(...rowsToAdd);
  });
  if (sidRows.length) rows.splice(1, 0, ...sidRows);
  if (arrivalRows.length) {
    let destIndex = rows.findIndex((r) => normIdent(r.ident) === normIdent(arr) && !r.alternate && !r.procApprox);
    if (destIndex < 0) destIndex = rows.length;
    rows.splice(destIndex, 0, ...arrivalRows);
  }

  const summary = planDistanceSummary(plan);
  const totalWith = summary.withProc || totalDist;
  let procCum = 0;
  rows.filter((r) => !r.alternate).forEach((r) => {
    procCum += parseApprox(r.distance);
    r.remaining = Math.max(0, Math.round((totalWith - procCum) * 10) / 10);
  });
  const mainRows = rows.filter((r) => !r.alternate);
  if (mainRows.length) mainRows[mainRows.length - 1].remaining = 0;

  const alternates = Array.isArray(plan.alternates) ? plan.alternates : [];
  const altIdent = plan.alt || (alternates[0] && alternates[0].icao) || alt.icao_code || "";
  if (altIdent) {
    const alt0 = alternates[0] || {};
    const altLat = isFiniteCoord(alt0.lat, alt0.lon) ? Number(alt0.lat)
      : (isFiniteCoord(alt.pos_lat, alt.pos_long) ? Number(alt.pos_lat)
        : (isFiniteCoord(plan.alternate_lat, plan.alternate_lon) ? Number(plan.alternate_lat) : null));
    const altLon = isFiniteCoord(alt0.lat, alt0.lon) ? Number(alt0.lon)
      : (isFiniteCoord(alt.pos_lat, alt.pos_long) ? Number(alt.pos_long)
        : (isFiniteCoord(plan.alternate_lat, plan.alternate_lon) ? Number(plan.alternate_lon) : null));
    rows.push({
      ident: String(altIdent).toUpperCase(),
      name: alt0.name || alt.name || airportNameForManual(altIdent),
      procedure: "-", airway: "", type: "procedimento", frequency: "", track_mag: "",
      distance: "", remaining: "", time_leg: "", time_total: "", wind: "", altitude: "",
      fuel_remaining: "", fuel_used: "", lat: altLat, lon: altLon, mapIndex: -1,
      alternate: true, detail: (alt0.rwy || alt.plan_rwy) ? "RWY " + (alt0.rwy || alt.plan_rwy) : "",
    });
  }
  return rows;
}

function updateRouteDrawerVisibility() {
  const drawer = document.getElementById("route-drawer");
  const area = document.getElementById("plan-map-area");
  if (!drawer || !area) return;
  const visible = !!planStore.value;
  drawer.classList.toggle("hidden", !visible);
  if (!visible) {
    drawer.classList.remove("collapsed");
    area.style.setProperty("--drawer-h", "0px");
  } else if (drawer.classList.contains("collapsed")) {
    area.style.setProperty("--drawer-h", "44px");
  } else {
    area.style.setProperty("--drawer-h", routeDrawerHeight);
  }
  if (routeMap) setTimeout(() => { try { routeMap.invalidateSize(); } catch (e) {} }, 40);
}

function renderRouteDrawer(plan) {
  updateRouteDrawerVisibility();
  bindDrawerTabs();
  document.querySelectorAll("[data-drawer-tab]").forEach((btn) => {
    const active = btn.dataset.drawerTab === flightCharts.drawerTab;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  ["plano", "procedimentos", "cartas"].forEach((name) => {
    const panel = $("drawer-panel-" + name);
    if (panel) panel.classList.toggle("hidden", name !== flightCharts.drawerTab);
  });
  if (!plan) return;
  if (flightCharts.drawerTab === "procedimentos") {
    safeFeature("renderProcedurePanel", undefined, () => renderProcedurePanel(plan), "Procedimentos indisponíveis na gaveta");
  }
  if (flightCharts.drawerTab === "cartas") {
    safeFeature("renderChartHub", undefined, () => renderChartHub(plan), "Cartas indisponíveis na gaveta");
  }
  if (flightCharts.drawerTab !== "plano") return;
  const rows = safeFeature("routeTableRows", [], () => terrainPointRows(plan), "Tabela de rota indisponível");
  const cols = routeColumns().filter((c) => c.enabled);
  const head = document.getElementById("route-table-head");
  const body = document.getElementById("route-table-body");
  const foot = document.getElementById("route-drawer-foot");
  const legend = document.getElementById("route-drawer-legend");
  if (legend) {
    safeFeature("routeDrawerLegend", undefined, () => {
      const act = activeTocTod(plan);
      legend.textContent = "TOC/TOD " + act.legend;
      legend.title = act.calc && act.calc.simbriefTip ? act.calc.simbriefTip : "";
    }, "Legenda TOC/TOD indisponível");
  }

  if (head) {
    head.innerHTML = "<tr>" + cols.map((c) =>
      `<th class="${c.numeric ? "num" : ""}" title="${escHtml(c.label)}">${escHtml(c.short || c.label)}</th>`
    ).join("") + "</tr>";
  }
  if (body) {
    body.innerHTML = rows.map((row, index) => {
      const cls = [row.special ? "special" : "", row.alternate ? "alternate" : "",
        row.procApprox ? "proc-approx" : "", row.procWarn ? "proc-warn" : "",
        row.terrainConflict ? "terrain-conflict" : ""].filter(Boolean).join(" ");
      const cells = cols.map((c) => {
        const value = row[c.key] === null || row[c.key] === undefined ? "" : String(row[c.key]);
        let html = escHtml(value);
        if (c.key === "name" && row.detail) html += `<span class="route-row-detail">${escHtml(row.detail)}</span>`;
        const terrainClass = c.key === "terrainElev" ? " terrain-elev"
          : (c.key === "terrainSuggested" ? " terrain-suggested" : "");
        return `<td class="${c.numeric ? "num" : ""}${terrainClass}">${html}</td>`;
      }).join("");
      return `<tr data-row="${index}"${cls ? ` class="${cls}"` : ""}${row.title ? ` title="${escHtml(row.title)}"` : ""}>${cells}</tr>`;
    }).join("");
    body.querySelectorAll("tr[data-row]").forEach((tr) => {
      const index = Number(tr.dataset.row);
      tr.addEventListener("click", () => selectRouteRow(index, true));
      tr.addEventListener("mouseenter", () => highlightRouteLeg(rows[index] ? rows[index].mapIndex : -1));
      tr.addEventListener("mouseleave", () => {
        if (routeOverlays) routeOverlays.hover.clearLayers();
      });
    });
  }
  updateRouteDrawerFoot(plan);
  renderColumnsMenu();
}

function updateRouteDrawerFoot(plan) {
  const foot = document.getElementById("route-drawer-foot");
  if (!foot) return;
  if (!plan) { foot.textContent = ""; return; }
  const ofp = plan.ofp || {};
  const s = ofp.summary || {};
  const t = ofp.times || {};
  const f = ofp.fuel || {};
  const summary = planDistanceSummary(plan);
  const rowsForTotal = safeFeature("routeTableRowsFoot", [], () => routeTableRows(plan), "Tabela de rota indisponível");
  const dist = summary.original || fmtNumber(s.route_distance ||
    rowsForTotal.reduce((sum, r) => sum + (parseApprox(r.distance) || 0), 0)) || "--";
  const withProc = summary.withProc != null ? ` · com procedimentos ≈ ${summary.withProc} NM` : "";
  const time = t.est_time_enroute || plan.block_time || "--";
  const fuel = fmtNumber(f.plan_ramp || (plan.fuel || {}).block_kg) || "--";
  foot.textContent = `Total ${dist} NM${withProc} · ${time} · Combustível de bloco ${fuel} ${planUnit(plan)}`;
}

function renderColumnsMenu() {
  const menu = document.getElementById("route-columns-menu");
  if (!menu) return;
  menu.innerHTML = routeColumns().map((c) =>
    `<label><input type="checkbox" data-col="${c.key}"${c.enabled ? " checked" : ""}><span>${escHtml(c.label)}</span></label>`
  ).join("");
  menu.querySelectorAll("input[data-col]").forEach((input) => {
    input.addEventListener("change", () => {
      const next = routeColumns().filter((c) => c.enabled).map((c) => c.key);
      const key = input.dataset.col;
      if (input.checked && next.indexOf(key) < 0) next.push(key);
      if (!input.checked) {
        const at = next.indexOf(key);
        if (at >= 0) next.splice(at, 1);
      }
      try { localStorage.setItem(ROUTE_COLUMNS_KEY, JSON.stringify(next)); } catch (e) {}
      renderRouteDrawer(planStore.value);
    });
  });
}

function selectRouteRow(index, fly) {
  const body = document.getElementById("route-table-body");
  if (!body) return;
  const trs = Array.from(body.querySelectorAll("tr[data-row]"));
  trs.forEach((tr) => tr.classList.toggle("selected", Number(tr.dataset.row) === index));
  if (!routeOverlays || !routeMap) return;
  routeOverlays.selection.clearLayers();
  const row = routeTableRows(planStore.value)[index];
  if (!row || row.lat === null || row.lat === undefined || row.lon === null || row.lon === undefined) return;
  const ll = [Number(row.lat), Number(row.lon)];
  if (!isFinite(ll[0]) || !isFinite(ll[1])) return;
  L.circleMarker(ll, {
    pane: EDITOR_HIT_PANE, radius: 10, color: "#2dd4bf", weight: 2,
    fillOpacity: 0, className: "route-pulse-ring",
  }).addTo(routeOverlays.selection);
  if (fly) {
    const zoom = routeMap.getBounds().contains(ll) ? routeMap.getZoom() : Math.max(routeMap.getZoom(), 8);
    routeMap.flyTo(ll, zoom, { duration: 0.6 });
  } else if (trs[index]) {
    trs[index].scrollIntoView({ block: "nearest" });
  }
}

function highlightRouteLeg(mapIndex) {
  if (!routeOverlays || !routeMap || mapIndex === null || mapIndex === undefined || mapIndex < 0) return;
  routeOverlays.hover.clearLayers();
  const pts = routePointsFromPlan(planStore.value);
  if (mapIndex >= pts.length) return;
  const before = pts[Math.max(0, mapIndex - 1)];
  const after = pts[Math.min(pts.length - 1, mapIndex + 1)];
  const beforeLl = [Number(before.lat), Number(before.lon)];
  const afterLl = [Number(after.lat), Number(after.lon)];
  if (!beforeLl.every(isFinite) || !afterLl.every(isFinite)) return;
  L.polyline([beforeLl, afterLl], {
    pane: EDITOR_HIT_PANE, color: "#2dd4bf", weight: 7, opacity: 0.55, lineCap: "round",
  }).addTo(routeOverlays.hover);
}

function bindMapFixClicks(pts) {
  if (!routeOverlays || !routeMap) return;
  routeOverlays.hit.clearLayers();
  const plan = planStore.value;
  const manual = !!(plan && plan.origem === "manual");
  const rows = routeTableRows(plan);
  const wps = Array.isArray(plan && plan.waypoints) ? plan.waypoints : [];
  editorHitMap = pts.map((p) => {
    if (!manual) return -1;
    return wps.findIndex((w) => w && isFiniteCoord(w.lat, w.lon) &&
      Math.abs(Number(w.lat) - Number(p.lat)) < 1e-6 &&
      Math.abs(Number(w.lon) - Number(p.lon)) < 1e-6);
  });
  const covered = new Set(editorHitMap.filter((i) => i >= 0));
  pts.forEach((p, index) => {
    const ll = [Number(p.lat), Number(p.lon)];
    if (!ll.every(isFinite)) return;
    const wpIndex = editorHitMap[index];
    const draggable = manual && wpIndex >= 0;
    const marker = draggable
      ? L.marker(ll, {
        pane: EDITOR_HIT_PANE, zIndexOffset: 1000,
        icon: L.divIcon({ className: "plan-drag-marker", html: "", iconSize: [18, 18], iconAnchor: [9, 9] }),
        draggable: true, autoPan: false, keyboard: true, bubblingMouseEvents: false,
      })
      : L.circleMarker(ll, {
        pane: EDITOR_HIT_PANE, radius: 9, stroke: false, fillOpacity: 0,
        interactive: true, bubblingMouseEvents: false,
      });
    marker.addTo(routeOverlays.hit);
    if (draggable) marker._editorWpIndex = wpIndex;
    marker.on("click", () => {
      const rowIndex = rows.findIndex((r) => r.mapIndex === index);
      if (rowIndex >= 0) selectRouteRow(rowIndex, false);
    });
    if (draggable) {
      marker.on("contextmenu", (ev) => {
        if (ev.originalEvent) {
          ev.originalEvent.preventDefault();
          ev.originalEvent.stopPropagation();
          ev.originalEvent.__planEditorHandled = true;
        }
        showPlanContextMenu(ev, { kind: "point", index: wpIndex, latlng: [ll[0], ll[1]] });
      });
      marker.on("dragend", () => {
        const pos = marker.getLatLng();
        movePoint(wpIndex, [pos.lat, pos.lon]);
      });
    }
  });
  // Pontos manuais que coincidem com a origem/destino são removidos do desenho
  // como duplicatas; ainda precisam ser arrastáveis no editor.
  if (manual) {
    wps.forEach((w, wpIndex) => {
      if (covered.has(wpIndex) || !isFiniteCoord(w.lat, w.lon)) return;
      const ll = [Number(w.lat), Number(w.lon)];
      const marker = L.marker(ll, {
        pane: EDITOR_HIT_PANE, zIndexOffset: 1000,
        icon: L.divIcon({ className: "plan-drag-marker", html: "", iconSize: [18, 18], iconAnchor: [9, 9] }),
        draggable: true, autoPan: false, keyboard: true, bubblingMouseEvents: false,
      }).addTo(routeOverlays.hit);
      marker._editorWpIndex = wpIndex;
      marker.on("contextmenu", (ev) => {
        if (ev.originalEvent) {
          ev.originalEvent.preventDefault();
          ev.originalEvent.stopPropagation();
          ev.originalEvent.__planEditorHandled = true;
        }
        showPlanContextMenu(ev, { kind: "point", index: wpIndex, latlng: ll });
      });
      marker.on("dragend", () => {
        const pos = marker.getLatLng();
        movePoint(wpIndex, [pos.lat, pos.lon]);
      });
    });
  }
  if (manual && pts.length > 1) {
    for (let i = 1; i < pts.length; i++) {
      const line = L.polyline([
        [Number(pts[i - 1].lat), Number(pts[i - 1].lon)],
        [Number(pts[i].lat), Number(pts[i].lon)],
      ], {
        pane: EDITOR_HIT_PANE, color: "#ffffff", opacity: 0, weight: 18,
        interactive: true, bubblingMouseEvents: false,
      })
        .addTo(routeOverlays.hit);
      line.on("contextmenu", (ev) => {
        if (ev.originalEvent) {
          ev.originalEvent.preventDefault();
          ev.originalEvent.stopPropagation();
          ev.originalEvent.__planEditorHandled = true;
        }
        showPlanContextMenu(ev, { kind: "leg", index: i, latlng: [ev.latlng.lat, ev.latlng.lng] });
      });
    }
  }
}

function initRouteDrawer() {
  const drawer = document.getElementById("route-drawer");
  const area = document.getElementById("plan-map-area");
  const toggle = document.getElementById("route-drawer-toggle");
  const columnsBtn = document.getElementById("route-columns-btn");
  const menu = document.getElementById("route-columns-menu");
  const grip = document.getElementById("route-drawer-grip");

  if (toggle && !toggle.dataset.bound) {
    toggle.dataset.bound = "1";
    toggle.addEventListener("click", () => {
      const collapsed = drawer.classList.toggle("collapsed");
      area.style.setProperty("--drawer-h", collapsed ? "44px" : routeDrawerHeight);
      toggle.setAttribute("aria-expanded", String(!collapsed));
      toggle.setAttribute("aria-label", collapsed ? "Expandir tabela" : "Recolher tabela");
      if (routeMap) setTimeout(() => { try { routeMap.invalidateSize(); } catch (e) {} }, 40);
    });
  }
  if (columnsBtn && menu && !columnsBtn.dataset.bound) {
    columnsBtn.dataset.bound = "1";
    columnsBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const open = menu.classList.toggle("hidden") === false;
      columnsBtn.setAttribute("aria-expanded", String(open));
      if (open) renderColumnsMenu();
    });
    document.addEventListener("click", (e) => {
      if (!menu.contains(e.target) && e.target !== columnsBtn && !columnsBtn.contains(e.target)) {
        menu.classList.add("hidden");
        columnsBtn.setAttribute("aria-expanded", "false");
      }
    });
  }
  if (grip && !grip.dataset.bound) {
    grip.dataset.bound = "1";
    grip.addEventListener("pointerdown", (e) => {
      drawer.classList.remove("collapsed");
      if (toggle) {
        toggle.setAttribute("aria-expanded", "true");
        toggle.setAttribute("aria-label", "Recolher tabela");
      }
      grip.setPointerCapture(e.pointerId);
      const move = (ev) => {
        const rect = area.getBoundingClientRect();
        const max = Math.max(120, rect.height * 0.7);
        const px = Math.min(max, Math.max(120, rect.bottom - ev.clientY));
        routeDrawerHeight = Math.round(px) + "px";
        area.style.setProperty("--drawer-h", routeDrawerHeight);
        if (routeMap) { try { routeMap.invalidateSize(); } catch (err) {} }
      };
      const up = () => {
        grip.removeEventListener("pointermove", move);
        grip.removeEventListener("pointerup", up);
        if (routeMap) { try { routeMap.invalidateSize(); } catch (err) {} }
      };
      grip.addEventListener("pointermove", move);
      grip.addEventListener("pointerup", up);
      e.preventDefault();
    });
  }
}

function openPlanClearDialog() {
  const dialog = document.getElementById("plan-clear-dialog");
  if (!dialog) return;
  dialog.classList.remove("hidden");
  const cancel = document.getElementById("plan-clear-cancel");
  if (cancel) setTimeout(() => cancel.focus(), 0);
}

function closePlanClearDialog() {
  const dialog = document.getElementById("plan-clear-dialog");
  if (!dialog || dialog.classList.contains("hidden")) return false;
  dialog.classList.add("hidden");
  return true;
}

function showRouteState(name) {
  routeState = name;
  ["a", "b", "c"].forEach((s) => {
    const el = document.getElementById("route-state-" + s);
    if (el) el.classList.toggle("hidden", s !== name);
  });
  if (name === "b") {
    populateProfileSelect(planStore.value && planStore.value.perfilId);
    renderMyPlans();
    if (planStore.value && planStore.value.origem === "manual") {
      syncFormFromPlan(planStore.value);
    } else {
      updateLevelUnit((document.getElementById("route-rules") || {}).value || "IFR");
    }
  }
  renderPlanHead(planStore.value);
  renderPlanFooter(planStore.value, !!(planStore.value && planStore.value.ofp && planStore.value.ofp.plan_html));
  updateRouteDrawerVisibility();
  if (name === "c" && planStore.value) requestTerrainAnalysis(planStore.value);
  const scroller = document.getElementById("plan-scroll");
  if (scroller) scroller.scrollTop = 0;
}

async function updateSimbriefHint() {
  const hint = document.getElementById("choice-sb-hint");
  if (!hint) return;
  const id = await getSimbriefId();
  hint.textContent = id ? "ID " + id : "Configure seu ID em Configurações.";
}

async function refreshFromSimbrief() {
  const id = await getSimbriefId();
  if (!id) { updateSimbriefHint(); return; }
  const res = await api("/api/simbrief/import");
  await applyPlan(res.plan || {});
}

async function importFromRouteChoice() {
  const btn = document.getElementById("choice-simbrief");
  const manual = document.getElementById("choice-manual");
  const status = document.getElementById("choice-status");
  const id = await getSimbriefId();
  if (!id) {
    if (status) status.innerHTML = '<span style="color:var(--warn)">Informe seu ID do SimBrief em Configurações.</span> <button class="plan-foot-btn" type="button" data-config>Abrir Configurações</button>';
    const link = status && status.querySelector("[data-config]");
    if (link) link.addEventListener("click", () => navigate("#/config"));
    updateSimbriefHint();
    return;
  }
  if (btn) btn.disabled = true;
  if (manual) manual.disabled = true;
  if (status) status.textContent = "Buscando seu OFP...";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await api("/api/simbrief/import", { signal: controller.signal });
    await applyPlan(res.plan || {});
    if (status) status.textContent = "";
    showRouteState("c");
  } catch (e) {
    const msg = e.name === "AbortError" ? "O SimBrief demorou para responder." : (e.message || "Falha ao importar.");
    if (status) status.innerHTML = `<span style="color:var(--warn)">${escHtml(msg)}</span> <button class="plan-foot-btn" type="button" data-retry>Tentar de novo</button>`;
    const retry = status && status.querySelector("[data-retry]");
    if (retry) retry.addEventListener("click", importFromRouteChoice);
  } finally {
    clearTimeout(timer);
    if (btn) btn.disabled = false;
    if (manual) manual.disabled = false;
  }
}

function clearPlan(ask) {
  if (ask) { openPlanClearDialog(); return; }
  const current = planStore.value;
  planStore.clear();
  closeViewer();
  flightCharts.list = [];
  flightCharts.viewerIndex = 0;
  flightCharts.hub.open = false;
  flightCharts.hub.role = "saida";
  flightCharts.hub.search = "";
  flightCharts.hub.scroll = { saida: 0, chegada: 0, alternativa: 0 };
  flightCharts.hub.collapsed = {};
  flightCharts.drawerTab = "plano";
  flightCharts.procUi = {
    icao: "", kind: "sid", runway: "", search: "", onlyLinked: false, expanded: {}, preview: null,
    selection: { saida: { sid: null, none: null }, chegada: { star: null, app: null, none: null } },
    highlightRunway: { saida: "", chegada: "" },
  };
  if (flightCharts.procToast && flightCharts.procToast.timer) clearTimeout(flightCharts.procToast.timer);
  flightCharts.procToast = null;
  const toastEl = $("proc-action-toast");
  if (toastEl) toastEl.classList.add("hidden");
  const commitBar = $("proc-commit-bar");
  if (commitBar) commitBar.innerHTML = "";
  const hubEl = $("chart-hub");
  if (hubEl) hubEl.classList.add("hidden");
  updateProcMapLegend(false, "");
  routeMapFitted = false;
  lastRoutePlanSignature = "";
  state.mapFitted = false;
  ["route-orig", "route-dest", "route-alt", "route-input"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.value = "";
  });
  Object.keys(AIRPORT_FIELDS).forEach((key) => {
    airportFieldState[key] = null;
    hideAirportList(key);
    setAirportState(key, key === "alt" ? "" : "Digite ao menos 2 caracteres para buscar.", null);
  });
  const autoSummary = document.getElementById("auto-route-summary");
  if (autoSummary) { autoSummary.textContent = ""; delete autoSummary.dataset.pick; }
  ["route-summary", "route-airways", "route-sb-status", "legs", "choice-status"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = "";
  });
  showRouteState("a");
  if (current && current.id) idbDeleteRaw(current.id);
  if (routeMap) { try { routeMap.setView(EUROPA_CENTER, EUROPA_ZOOM); } catch (e) {} }
  drawRouteOnMonitorMaps();
  updateSimbriefHint();
}

// ---------- Editor manual do plano de voo (FASE 1) ----------
// O mesmo objeto FlightPlan é usado pelo SimBrief e pelo editor manual. Campos
// novos (rules/tas/etd/editor) são acrescentados sem alterar os existentes.
const EDITOR_PARSE_MS = 300;
const EDITOR_AUTOSAVE_MS = 700;
const EDITOR_LONG_PRESS_MS = 500;
let editorUndoStack = [];
let editorRedoStack = [];
let editorParseTimer = null;
let editorAutosaveTimer = null;
let editorParseSeq = 0;
let editorParseBaseline = null;
let editorLongPressTimer = null;
let editorOpen = false;
let editorSnapEnabled = true;
let editorHitMap = [];
let editorContextTarget = null;
const EDITOR_HIT_PANE = "simnavEditorHit";

function normalizeFlightPlanShape(plan) {
  if (!plan || typeof plan !== "object") return plan;
  if (!Array.isArray(plan.waypoints)) plan.waypoints = [];
  // cruise_alt é a forma canônica (ft). cruise_fl permanece para leitores antigos.
  if (plan.cruise_alt == null && plan.cruise_fl != null) {
    const fl = Number(plan.cruise_fl);
    if (isFinite(fl)) plan.cruise_alt = fl * 100;
  }
  if (plan.cruise_fl == null && plan.cruise_alt != null) {
    const ft = Number(plan.cruise_alt);
    if (isFinite(ft)) plan.cruise_fl = Math.round(ft / 100);
  }
  if (!plan.rules) plan.rules = plan.origem === "manual"
    ? ((document.getElementById("route-rules") || {}).value || "IFR") : "IFR";
  if (plan.tas === undefined) plan.tas = null;
  if (plan.etd === undefined) plan.etd = "";
  if (!plan.editor || typeof plan.editor !== "object") plan.editor = { snap: true, revisoes: 0 };
  ensureManualOfp(plan);
  return plan;
}

function fmtCoord(lat, lon) {
  if (!isFiniteCoord(lat, lon)) return "sem coordenada";
  return Number(lat).toFixed(4) + ", " + Number(lon).toFixed(4);
}

function planToRouteText(plan) {
  if (!plan) return "";
  const wps = (Array.isArray(plan.waypoints) ? plan.waypoints : [])
    .filter((w) => w && isFiniteCoord(w.lat, w.lon));
  if (!wps.length) return plan.route || "";
  const tokens = [String(wps[0].ident || "").trim()].filter(Boolean);
  wps.slice(1).forEach((w) => {
    const ident = String(w.ident || "").trim();
    if (!ident) return;
    const via = String(w.via || "DCT").trim().toUpperCase();
    if (via && via !== "DCT") tokens.push(via, ident);
    else tokens.push("DCT", ident);
  });
  return tokens.join(" ");
}

function refreshPlanEndpoints(plan) {
  if (!plan || plan.origem !== "manual") return;
  // Quando origem/destino vêm de aeroportos confirmados, seus coeficientes são
  // canônicos: inserir um ponto nunca transforma o último waypoint no destino.
  if (plan.endpointsFromAirports) {
    const orig = airportFieldState.orig;
    const dest = airportFieldState.dest;
    if (orig && orig.ident === normIcaoCode(plan.dep) && isFiniteCoord(orig.lat, orig.lon)) {
      plan.origin_lat = orig.lat; plan.origin_lon = orig.lon;
    }
    if (dest && dest.ident === normIcaoCode(plan.arr) && isFiniteCoord(dest.lat, dest.lon)) {
      plan.destination_lat = dest.lat; plan.destination_lon = dest.lon;
    }
    return;
  }
  const wps = Array.isArray(plan.waypoints) ? plan.waypoints : [];
  if (!wps.length) return;
  plan.origin_lat = wps[0].lat;
  plan.origin_lon = wps[0].lon;
  plan.destination_lat = wps[wps.length - 1].lat;
  plan.destination_lon = wps[wps.length - 1].lon;
}

function editorSnapshot(plan) {
  if (!plan) return null;
  return JSON.parse(JSON.stringify({
    dep: plan.dep, arr: plan.arr, alt: plan.alt, route: plan.route,
    waypoints: plan.waypoints, origin_lat: plan.origin_lat, origin_lon: plan.origin_lon,
    destination_lat: plan.destination_lat, destination_lon: plan.destination_lon,
    cruise_alt: plan.cruise_alt, cruise_fl: plan.cruise_fl, rules: plan.rules,
    tas: plan.tas, etd: plan.etd,
  }));
}

function editorRestore(plan, snapshot) {
  if (!plan || !snapshot) return;
  Object.assign(plan, JSON.parse(JSON.stringify(snapshot)));
  normalizeFlightPlanShape(plan);
}

function flashAutosave() {
  const el = document.getElementById("pe-save-state");
  if (!el) return;
  el.textContent = "Salvo localmente";
  clearTimeout(flashAutosave._timer);
  flashAutosave._timer = setTimeout(() => { el.textContent = "Salvamento automático"; }, 1600);
}

function scheduleEditorAutosave() {
  clearTimeout(editorAutosaveTimer);
  editorAutosaveTimer = setTimeout(() => {
    const plan = planStore.value;
    if (plan) { persistPlan(plan); flashAutosave(); renderMyPlans(); }
  }, EDITOR_AUTOSAVE_MS);
}

function updateEditorButtons() {
  const undo = document.getElementById("pe-undo");
  const redo = document.getElementById("pe-redo");
  if (undo) undo.disabled = !editorUndoStack.length;
  if (redo) redo.disabled = !editorRedoStack.length;
  const snap = document.getElementById("pe-snap");
  if (snap) snap.checked = editorSnapEnabled;
}

function updateEditorText(plan) {
  const text = planToRouteText(plan);
  const pe = document.getElementById("pe-route-text");
  if (pe && pe.value !== text) pe.value = text;
  const input = document.getElementById("route-input");
  if (input && input.value !== text) input.value = text;
}

async function recalcManualRoute(plan) {
  if (!plan || plan.origem !== "manual") return;
  try {
    const perf = manualRoutePerf(plan);
    const pts = routePointsBasicFromPlan(plan);
    const points = pts.map((p) => ({
      ident: p.ident, lat: p.lat, lon: p.lon, via: p.via || "DCT",
      frequency: p.frequency || null,
    }));
    const result = await api("/api/route/plan", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ points, perf }),
    });
    const offset = plan.origin_lat != null && plan.origin_lon != null ? 1 : 0;
    (result.points || []).forEach((p, i) => {
      const w = plan.waypoints[i - offset];
      if (!w) return;
      if (p.distance != null) w.distance = Number(p.distance);
      if (p.track_mag != null) w.track_mag = Number(p.track_mag);
    });
    plan.total_distance_nm = result.total_distance_nm;
    plan.block_time = result.ete_hours ? `${Math.round(result.ete_hours * 60)} min` : plan.block_time;
    plan.ofp = buildManualOfp(plan, result);
    planStore.set(plan, { persist: false });
    scheduleEditorAutosave();
  } catch (e) { /* distâncias permanecem estimadas */ }
}

function editorCommit(plan, options = {}) {
  if (!plan) return;
  if (options.history !== false) {
    editorUndoStack.push(options.before || editorSnapshot(plan));
    if (editorUndoStack.length > 60) editorUndoStack.shift();
    editorRedoStack.length = 0;
  }
  if (options.route !== undefined) plan.route = options.route;
  if (plan.editor && typeof plan.editor === "object") plan.editor.revisoes = (plan.editor.revisoes || 0) + 1;
  normalizeFlightPlanShape(plan);
  refreshPlanEndpoints(plan);
  planStore.set(plan, { persist: false });
  updateEditorText(plan);
  renderEditorPanel(plan);
  updateEditorButtons();
  scheduleEditorAutosave();
  if (options.toast) showActionToast(options.toast, null, { duration: 1800 });
  if (options.recalc !== false && plan.origem === "manual") recalcManualRoute(plan);
}

function editorUndo() {
  const plan = planStore.value;
  if (!plan || !editorUndoStack.length) return;
  editorRedoStack.push(editorSnapshot(plan));
  editorRestore(plan, editorUndoStack.pop());
  planStore.set(plan, { persist: false });
  updateEditorText(plan);
  renderEditorPanel(plan);
  updateEditorButtons();
  scheduleEditorAutosave();
  showActionToast("Alteração desfeita", null, { duration: 1400 });
}

function editorRedo() {
  const plan = planStore.value;
  if (!plan || !editorRedoStack.length) return;
  editorUndoStack.push(editorSnapshot(plan));
  editorRestore(plan, editorRedoStack.pop());
  planStore.set(plan, { persist: false });
  updateEditorText(plan);
  renderEditorPanel(plan);
  updateEditorButtons();
  scheduleEditorAutosave();
  showActionToast("Alteração refeita", null, { duration: 1400 });
}

function freePoint(latlng) {
  const plan = planStore.value;
  let max = 0;
  ((plan && plan.waypoints) || []).forEach((w) => {
    const m = /^WP(\d{3,})$/.exec(String((w && w.ident) || ""));
    if (m) max = Math.max(max, Number(m[1]));
  });
  return {
    ident: "WP" + String(max + 1).padStart(3, "0"),
    lat: Number(latlng[0]), lon: Number(latlng[1]), via: "DCT", type: "USER",
  };
}

async function snapToNavFeature(latlng) {
  const d = 0.35;
  const bbox = [latlng[1] - d, latlng[0] - d, latlng[1] + d, latlng[0] + d].join(",");
  const data = await api(`/api/navdata/geo?bbox=${encodeURIComponent(bbox)}&zoom=14&layers=airports,navaids,fixes`);
  let best = null, bestNm = Infinity;
  ["airports", "navaids", "fixes"].forEach((name) => {
    const layer = (data.layers || {})[name];
    ((layer && layer.features) || []).forEach((f) => {
      const nm = _haversineNm(latlng[0], latlng[1], f.lat, f.lon);
      if (nm < bestNm) { bestNm = nm; best = f; }
    });
  });
  return bestNm <= 30 ? best : null;
}

async function insertPointAt(latlng, index, forceFree = false) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") return;
  const before = editorSnapshot(plan);
  let entry = null;
  if (editorSnapEnabled && !forceFree) {
    try { entry = await snapToNavFeature(latlng); } catch (e) { entry = null; }
  }
  if (entry) {
    entry = { ident: entry.id, lat: entry.lat, lon: entry.lon, via: "DCT" };
  } else {
    entry = freePoint(latlng);
  }
  const wps = (plan.waypoints || []).slice();
  const at = index == null ? wps.length : Math.max(0, Math.min(index, wps.length));
  wps.splice(at, 0, entry);
  plan.waypoints = wps;
  editorCommit(plan, { before, route: planToRouteText(plan), toast: "Ponto inserido" });
}

function movePoint(index, latlng) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual" || index < 0) return;
  const wps = Array.isArray(plan.waypoints) ? plan.waypoints : [];
  const wp = wps[index];
  if (!wp) return;
  const before = editorSnapshot(plan);
  wp.lat = Number(latlng[0]);
  wp.lon = Number(latlng[1]);
  wp.via = wp.via || "DCT";
  editorCommit(plan, { before, route: planToRouteText(plan), toast: "Ponto movido" });
}

function removePoint(index) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") return;
  const wps = (plan.waypoints || []).slice();
  if (index < 0 || index >= wps.length) return;
  const before = editorSnapshot(plan);
  const removed = wps.splice(index, 1)[0];
  plan.waypoints = wps;
  if (wps.length) {
    plan.origin_lat = wps[0].lat; plan.origin_lon = wps[0].lon;
    plan.destination_lat = wps[wps.length - 1].lat; plan.destination_lon = wps[wps.length - 1].lon;
  }
  editorCommit(plan, { before, route: planToRouteText(plan), toast: "Ponto removido: " + (removed && removed.ident || "") });
}

function reorderPoint(from, to) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") return;
  const wps = (plan.waypoints || []).slice();
  if (from < 0 || from >= wps.length || to < 0 || to >= wps.length || from === to) return;
  const before = editorSnapshot(plan);
  const [moved] = wps.splice(from, 1);
  wps.splice(to, 0, moved);
  plan.waypoints = wps;
  editorCommit(plan, { before, route: planToRouteText(plan), toast: "Ponto reordenado" });
}

function selectPointOnMap(index) {
  const plan = planStore.value;
  const wp = plan && plan.waypoints && plan.waypoints[index];
  if (!wp || !isFiniteCoord(wp.lat, wp.lon) || !routeMap) return;
  const ll = [Number(wp.lat), Number(wp.lon)];
  routeMap.flyTo(ll, Math.max(routeMap.getZoom(), 9), { duration: 0.5 });
  if (routeOverlays) {
    routeOverlays.selection.clearLayers();
    L.circleMarker(ll, { radius: 10, color: "#2dd4bf", weight: 2, fillOpacity: 0 })
      .addTo(routeOverlays.selection);
  }
}

function renderEditorPanel(plan) {
  const list = document.getElementById("pe-points");
  if (!list) return;
  const wps = (plan && Array.isArray(plan.waypoints)) ? plan.waypoints : [];
  if (!wps.length) {
    list.innerHTML = '<li class="pe-empty">Nenhum ponto. Use o botão direito no mapa para adicionar.</li>';
    return;
  }
  list.innerHTML = wps.map((w, i) => {
    const ident = escHtml(w.ident || ("WP" + String(i + 1).padStart(3, "0")));
    const via = escHtml(w.via || "DCT");
    return `<li class="pe-point" data-index="${i}" draggable="true" title="Arraste para reordenar">
      <span class="pe-grip" aria-hidden="true">⋮⋮</span>
      <span class="pe-ident">${ident}</span>
      <span class="pe-via">${via}</span>
      <span class="pe-coord">${escHtml(fmtCoord(w.lat, w.lon))}</span>
      <button type="button" class="pe-remove" data-remove="${i}" aria-label="Remover ${ident}">×</button>
    </li>`;
  }).join("");
  list.querySelectorAll("li.pe-point").forEach((li) => {
    const index = Number(li.dataset.index);
    li.addEventListener("dragstart", (ev) => {
      if (ev.dataTransfer) { ev.dataTransfer.setData("text/plain", String(index)); ev.dataTransfer.effectAllowed = "move"; }
      li.classList.add("dragging");
    });
    li.addEventListener("dragend", () => li.classList.remove("dragging"));
    li.addEventListener("dragover", (ev) => { ev.preventDefault(); li.classList.add("dragover"); });
    li.addEventListener("dragleave", () => li.classList.remove("dragover"));
    li.addEventListener("drop", (ev) => {
      ev.preventDefault();
      li.classList.remove("dragover");
      const from = Number(ev.dataTransfer && ev.dataTransfer.getData("text/plain"));
      if (isFinite(from) && from !== index) reorderPoint(from, index);
    });
    li.addEventListener("click", (ev) => {
      if (ev.target.closest("[data-remove]")) return;
      selectPointOnMap(index);
    });
  });
  list.querySelectorAll("[data-remove]").forEach((btn) => {
    btn.addEventListener("click", (ev) => { ev.stopPropagation(); removePoint(Number(btn.dataset.remove)); });
  });
}

async function parseEditorText(text) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") return;
  const seq = ++editorParseSeq;
  const tokens = (text || "").split(/[\s,;]+/).map((s) => s.trim()).filter(Boolean);
  const errEl = document.getElementById("pe-errors");
  if (!tokens.length) {
    if (errEl) errEl.textContent = "";
    return;
  }
  try {
    const perf = manualRoutePerf(plan);
    const result = await api("/api/route/plan", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ points: tokens, perf }),
    });
    if (seq !== editorParseSeq) return;
    if (result.missing && result.missing.length) {
      if (errEl) errEl.innerHTML = `<span>Não encontrados: ${escHtml(result.missing.join(", "))}</span>`;
      return; // texto e pontos permanecem intactos
    }
    if (errEl) errEl.textContent = "";
    const before = JSON.stringify(plan.waypoints || []);
    plan.waypoints = (result.points || []).map((p) => ({
      ident: p.ident, lat: p.lat, lon: p.lon, via: p.via || "DCT",
      frequency: p.frequency || null,
      distance: p.distance != null ? Number(p.distance) : null,
      track_mag: p.track_mag != null ? Number(p.track_mag) : null,
      procedure: p.procedure || null,
    }));
    plan.route = text;
    plan.total_distance_nm = result.total_distance_nm;
    plan.block_time = result.ete_hours ? `${Math.round(result.ete_hours * 60)} min` : "";
    plan.ofp = buildManualOfp(plan, result);
    if (JSON.stringify(plan.waypoints) !== before) {
      if (editorParseBaseline) {
        editorUndoStack.push(editorParseBaseline);
        if (editorUndoStack.length > 60) editorUndoStack.shift();
        editorRedoStack.length = 0;
        editorParseBaseline = null;
      }
    }
    const status = document.getElementById("pe-status");
    if (status) status.textContent = result.note || "";
    editorCommit(plan, { history: false, route: text, recalc: false });
  } catch (e) {
    if (seq !== editorParseSeq) return;
    if (errEl) errEl.innerHTML = `<span>${escHtml(e.message || "Erro ao interpretar a rota.")}</span>`;
  }
}

function pointSegmentNm(lat, lon, lat1, lon1, lat2, lon2) {
  const k = Math.cos(lat * Math.PI / 180) || 1e-6;
  const x1 = lon1 * k, y1 = lat1, x2 = lon2 * k, y2 = lat2;
  const px = lon * k, py = lat;
  const dx = x2 - x1, dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  if (len2 < 1e-12) return _haversineNm(lat, lon, lat1, lon1);
  let t = ((px - x1) * dx + (py - y1) * dy) / len2;
  t = Math.max(0, Math.min(1, t));
  return _haversineNm(lat, lon, y1 + t * dy, (x1 + t * dx) / k);
}

function findNearbyLeg(latlng) {
  const plan = planStore.value;
  if (!plan || plan.origem !== "manual") return null;
  const pts = routePointsBasicFromPlan(plan);
  if (pts.length < 2) return null;
  const lat = Number(latlng[0]), lon = Number(latlng[1]);
  if (!isFiniteCoord(lat, lon)) return null;
  let best = null, bestNm = Infinity;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    const nm = pointSegmentNm(lat, lon, a.lat, a.lon, b.lat, b.lon);
    if (nm < bestNm) { bestNm = nm; best = i; }
  }
  return bestNm <= 30 ? best : null;
}

function hidePlanContextMenu() {
  const menu = document.getElementById("plan-context-menu");
  if (menu) menu.classList.add("hidden");
  editorContextTarget = null;
}

function showPlanContextMenu(ev, target) {
  hidePlanContextMenu();
  editorContextTarget = target || {
    kind: "map",
    latlng: [ev.latlng.lat, ev.latlng.lng !== undefined ? ev.latlng.lng : ev.latlng.lon],
  };
  const menu = document.getElementById("plan-context-menu");
  if (!menu) return;
  const snapLabel = editorSnapEnabled ? "Desativar snap" : "Ativar snap";
  const items = [];
  if (editorContextTarget.kind === "point") {
    items.push(["before", "Inserir antes"], ["after", "Inserir depois"],
      ["drag", "Arrastar ponto"], ["remove", "Remover ponto"], ["snap", snapLabel]);
  } else if (editorContextTarget.kind === "leg") {
    items.push(["insert-leg", "Inserir ponto no trecho"], ["snap", snapLabel], ["close", "Fechar menu"]);
  } else {
    items.push(["add-here", "Adicionar ponto aqui"], ["snap", snapLabel], ["fit", "Ajustar mapa à rota"]);
  }
  items.push(["save-point", "Salvar como ponto"]);
  menu.innerHTML = items.map(([id, label]) =>
    `<button type="button" role="menuitem" data-editor-action="${id}">${escHtml(label)}</button>`).join("");
  const oe = ev.originalEvent || {};
  const x = Math.max(8, Math.min(oe.clientX || 120, window.innerWidth - 210));
  const y = Math.max(8, Math.min(oe.clientY || 120, window.innerHeight - (items.length * 32 + 24)));
  menu.style.left = x + "px";
  menu.style.top = y + "px";
  menu.classList.remove("hidden");
  menu.querySelectorAll("[data-editor-action]").forEach((btn) => {
    btn.addEventListener("click", () => handleEditorContextAction(btn.dataset.editorAction));
  });
}

function handleEditorContextAction(action) {
  const target = editorContextTarget || { kind: "map" };
  hidePlanContextMenu();
  if (action === "snap") {
    editorSnapEnabled = !editorSnapEnabled;
    const snap = document.getElementById("pe-snap");
    if (snap) snap.checked = editorSnapEnabled;
    const plan = planStore.value;
    if (plan) { plan.editor = plan.editor || {}; plan.editor.snap = editorSnapEnabled; scheduleEditorAutosave(); }
    return;
  }
  if (action === "close") return;
  if (action === "fit") {
    if (routeMap && planStore.value) {
      const pts = routePointsBasicFromPlan(planStore.value);
      if (pts.length) routeMap.fitBounds(pts.map((p) => [p.lat, p.lon]), { padding: [30, 30], maxZoom: 12 });
    }
    return;
  }
  if (action === "drag") {
    if (target.index != null) selectPointOnMap(target.index);
    return;
  }
  if (action === "save-point") {
    openUserPointDialog(null, target.latlng || null);
    return;
  }
  if (action === "remove") {
    if (target.index != null) removePoint(target.index);
    return;
  }
  const ll = target.latlng || [EUROPA_CENTER[0], EUROPA_CENTER[1]];
  if (action === "add-here") insertPointAt(ll, null);
  else if (action === "insert-leg") insertPointAt(ll, target.index != null ? target.index : null);
  else if (action === "before") insertPointAt(ll, target.index != null ? target.index : 0);
  else if (action === "after") insertPointAt(ll, target.index != null ? target.index + 1 : null);
}

function bindEditorControls() {
  const toggle = document.getElementById("plan-editor-toggle");
  if (toggle && !toggle.dataset.bound) {
    toggle.dataset.bound = "1";
    toggle.addEventListener("click", () => editorOpen ? closeEditorPanel() : openEditorPanel());
  }
  const close = document.getElementById("pe-close");
  if (close && !close.dataset.bound) {
    close.dataset.bound = "1";
    close.addEventListener("click", closeEditorPanel);
  }
  const undo = document.getElementById("pe-undo");
  if (undo && !undo.dataset.bound) { undo.dataset.bound = "1"; undo.addEventListener("click", editorUndo); }
  const redo = document.getElementById("pe-redo");
  if (redo && !redo.dataset.bound) { redo.dataset.bound = "1"; redo.addEventListener("click", editorRedo); }
  const add = document.getElementById("pe-add");
  if (add && !add.dataset.bound) {
    add.dataset.bound = "1";
    add.addEventListener("click", () => {
      const plan = planStore.value;
      if (!plan || plan.origem !== "manual") return;
      const pts = routePointsBasicFromPlan(plan);
      const last = pts.length > 1 ? pts[pts.length - 2] : null;
      const ll = last ? [last.lat + 0.2, last.lon + 0.2] : EUROPA_CENTER;
      insertPointAt(ll, null);
    });
  }
  const snap = document.getElementById("pe-snap");
  if (snap && !snap.dataset.bound) {
    snap.dataset.bound = "1";
    snap.addEventListener("change", () => {
      editorSnapEnabled = snap.checked;
      const plan = planStore.value;
      if (plan) { plan.editor = plan.editor || {}; plan.editor.snap = editorSnapEnabled; scheduleEditorAutosave(); }
    });
  }
  const text = document.getElementById("pe-route-text");
  if (text && !text.dataset.bound) {
    text.dataset.bound = "1";
    text.addEventListener("input", () => {
      const plan = planStore.value;
      if (!plan || plan.origem !== "manual") return;
      if (!editorParseBaseline) editorParseBaseline = editorSnapshot(plan);
      const value = text.value;
      const input = document.getElementById("route-input");
      if (input) input.value = value;
      plan.route = value;
      clearTimeout(editorParseTimer);
      editorParseTimer = setTimeout(() => parseEditorText(value), EDITOR_PARSE_MS);
    });
  }
  const rules = document.getElementById("route-rules");
  if (rules && !rules.dataset.bound) {
    rules.dataset.bound = "1";
    rules.addEventListener("change", () => updateLevelUnit(rules.value));
  }
  document.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0) return; // clique direito abre o menu; não deve fechá-lo
    const menu = document.getElementById("plan-context-menu");
    if (!menu || menu.classList.contains("hidden")) return;
    if (ev.target && menu.contains(ev.target)) return;
    hidePlanContextMenu();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      const menu = document.getElementById("plan-context-menu");
      if (menu && !menu.classList.contains("hidden")) {
        hidePlanContextMenu();
        ev.preventDefault();
        ev.stopImmediatePropagation();
      }
      return;
    }
    if (!editorOpen) return;
    const tag = ev.target && ev.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA") return;
    const key = String(ev.key || "").toLowerCase();
    if ((ev.ctrlKey || ev.metaKey) && key === "z") {
      ev.preventDefault();
      if (ev.shiftKey) editorRedo(); else editorUndo();
    } else if ((ev.ctrlKey || ev.metaKey) && key === "y") {
      ev.preventDefault(); editorRedo();
    }
  });
}

function bindEditorMapEvents() {
  if (!routeMap || routeMap._editorEventsBound) return;
  routeMap._editorEventsBound = true;
  const showMapContextMenu = (ev, ll) => {
    const legIndex = findNearbyLeg(ll);
    showPlanContextMenu(ev, legIndex != null
      ? { kind: "leg", index: legIndex, latlng: ll }
      : { kind: "map", latlng: ll });
  };
  routeMap.on("contextmenu", (ev) => {
    if (ev.originalEvent) {
      if (ev.originalEvent.__planEditorHandled) return;
      ev.originalEvent.preventDefault();
      ev.originalEvent.stopPropagation();
      ev.originalEvent.__planEditorHandled = true;
    }
    showMapContextMenu(ev, [ev.latlng.lat, ev.latlng.lng]);
  });
  const container = routeMap.getContainer();
  // Pressão longa usa eventos reais do Leaflet no container; não há fallback
  // por coordenadas de cliente.
  container.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0) return;
    let ll;
    try { ll = routeMap.mouseEventToLatLng(ev); } catch (e) { return; }
    clearTimeout(editorLongPressTimer);
    editorLongPressTimer = setTimeout(() => {
      editorLongPressTimer = null;
      const pos = [ll.lat, ll.lng];
      const legIndex = findNearbyLeg(pos);
      showPlanContextMenu({ latlng: ll, originalEvent: ev },
        legIndex != null ? { kind: "leg", index: legIndex, latlng: pos } : { kind: "map", latlng: pos });
    }, EDITOR_LONG_PRESS_MS);
  });
  ["pointermove", "pointerup", "pointercancel"].forEach((name) => {
    container.addEventListener(name, () => {
      if (editorLongPressTimer) { clearTimeout(editorLongPressTimer); editorLongPressTimer = null; }
    });
  });
}

function openEditorPanel() {
  editorOpen = true;
  const panel = document.getElementById("plan-editor");
  const btn = document.getElementById("plan-editor-toggle");
  if (panel) panel.classList.remove("hidden");
  if (btn) btn.setAttribute("aria-pressed", "true");
  const plan = planStore.value;
  if (plan) {
    editorSnapEnabled = !!(plan.editor && plan.editor.snap !== false);
    updateEditorText(plan);
    renderEditorPanel(plan);
  }
  renderUserPoints();
  updateSavePointButton();
  updateEditorButtons();
  bindEditorControls();
  bindEditorMapEvents();
}

function closeEditorPanel() {
  editorOpen = false;
  const panel = document.getElementById("plan-editor");
  const btn = document.getElementById("plan-editor-toggle");
  if (panel) panel.classList.add("hidden");
  if (btn) btn.setAttribute("aria-pressed", "false");
  hidePlanContextMenu();
}

function updateLevelUnit(rules) {
  const label = document.getElementById("route-level-label");
  const input = document.getElementById("route-level");
  if (!input) return;
  if (rules === "VFR") {
    if (label) label.textContent = "Altitude de cruzeiro (ft, opcional)";
    input.min = "0"; input.max = "60000"; input.step = "500"; input.placeholder = "ex.: 5500";
  } else {
    if (label) label.textContent = "Nível de cruzeiro (FL, opcional)";
    input.min = "10"; input.max = "600"; input.step = "10"; input.placeholder = "ex.: 350";
  }
}

function populateProfileSelect(selectedId) {
  const sel = document.getElementById("route-profile");
  if (!sel) return;
  const list = Array.isArray(cfgState.perfis) ? cfgState.perfis : [];
  sel.innerHTML = '<option value="">Automático (perfil da aeronave)</option>' +
    list.map((p) => `<option value="${escHtml(p.id)}">${escHtml(p.nome || p.id)}</option>`).join("");
  sel.value = selectedId || "";
}

function syncFormFromPlan(plan) {
  if (!plan) return;
  const set = (id, value) => {
    const el = document.getElementById(id);
    if (el) el.value = value === null || value === undefined ? "" : String(value);
  };
  set("route-orig", plan.dep || "");
  set("route-dest", plan.arr || "");
  set("route-alt", plan.alt || "");
  set("route-input", plan.route || planToRouteText(plan));
  const rules = plan.rules || "IFR";
  set("route-rules", rules);
  updateLevelUnit(rules);
  const level = rules === "VFR"
    ? (plan.cruise_alt != null ? Math.round(plan.cruise_alt) : "")
    : (plan.cruise_fl != null ? plan.cruise_fl
      : (plan.cruise_alt != null ? Math.round(plan.cruise_alt / 100) : ""));
  set("route-level", level);
  set("route-tas", plan.tas || "");
  set("route-etd", plan.etd || "");
  populateProfileSelect(plan.perfilId);
  setAirportFieldFromPlan("orig", plan.dep, plan.origin_lat, plan.origin_lon);
  setAirportFieldFromPlan("dest", plan.arr, plan.destination_lat, plan.destination_lon);
  setAirportFieldFromPlan("alt", plan.alt, plan.alternate_lat, plan.alternate_lon);
  renderAutoRouteSummary(plan);
}

// ---------- Etapa 3.1: exportar/importar planos locais (arquivo) ----------
const PLAN_EXPORT_SCHEMA = "simnav.plan-export.v1";

function planExportFilename(label) {
  const base = String(label || "plano").replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "plano";
  return `${base}.json`;
}

function downloadJsonFile(filename, obj) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function sanitizeStoredPlanForExport(storedPlan) {
  const plan = JSON.parse(JSON.stringify(storedPlan || {}));
  if (plan.ofp) {
    plan.ofp = { ...plan.ofp };
    delete plan.ofp.plan_html; // vai em ofp_raw no envelope
  }
  return plan;
}

async function exportPlanEntryById(id) {
  const data = readPlanData();
  const entry = (data.planos || []).find((p) => p && p.id === id);
  if (!entry) throw new Error("Plano não encontrado.");
  const ofpRaw = await idbGetRaw(id);
  const outEntry = {
    id: entry.id,
    nome: entry.nome || null,
    origem: entry.origem || "manual",
    criado: entry.criado || null,
    plan: sanitizeStoredPlanForExport(entry.plan || entry),
  };
  if (ofpRaw) outEntry.ofp_raw = ofpRaw;
  const nome = outEntry.nome || ((outEntry.plan && outEntry.plan.dep) || "?") + "-" + ((outEntry.plan && outEntry.plan.arr) || "?");
  return { payload: { schema: PLAN_EXPORT_SCHEMA, exportedAt: new Date().toISOString(), plans: [outEntry] }, filename: planExportFilename(nome) };
}

async function exportAllMyPlans() {
  const data = readPlanData();
  const plans = (data.planos || []).slice();
  if (!plans.length) { showActionToast("Nenhum plano para exportar.", null, { duration: 2500 }); return; }
  const entries = [];
  for (const entry of plans) {
    if (!entry) continue;
    const ofpRaw = await idbGetRaw(entry.id);
    const outEntry = {
      id: entry.id,
      nome: entry.nome || null,
      origem: entry.origem || "manual",
      criado: entry.criado || null,
      plan: sanitizeStoredPlanForExport(entry.plan || entry),
    };
    if (ofpRaw) outEntry.ofp_raw = ofpRaw;
    entries.push(outEntry);
  }
  downloadJsonFile("simnav-planos.json", { schema: PLAN_EXPORT_SCHEMA, exportedAt: new Date().toISOString(), plans: entries });
  showActionToast(`${entries.length} plano(s) exportado(s).`, null, { duration: 2500 });
}

function coerceImportedPlanEntries(parsed) {
  if (!parsed) return [];
  let items = [];
  if (Array.isArray(parsed)) items = parsed;
  else if (Array.isArray(parsed.plans)) items = parsed.plans;
  else if (parsed.plan || parsed.waypoints || parsed.dep || parsed.route) items = [parsed];
  else if (Array.isArray(parsed.planos)) items = parsed.planos; // compat com dump interno
  const out = [];
  items.forEach((item) => {
    if (!item || typeof item !== "object") return;
    const plan = (item.plan && typeof item.plan === "object") ? item.plan : item;
    if (!plan || typeof plan !== "object") return;
    if (!plan.dep && !plan.arr && !plan.route && !Array.isArray(plan.waypoints)) return;
    out.push({
      nome: item.nome || null,
      origem: item.origem || plan.origem || "manual",
      criado: item.criado || plan.criado || null,
      plan: JSON.parse(JSON.stringify(plan)),
      ofp_raw: typeof item.ofp_raw === "string" ? item.ofp_raw : (typeof item.ofpRaw === "string" ? item.ofpRaw : null),
    });
  });
  return out;
}

async function importMyPlansFromFile(file) {
  if (!file) return;
  let parsed;
  try { parsed = JSON.parse(await file.text()); }
  catch (e) { showActionToast("Arquivo inválido: não é JSON.", null, { duration: 3500 }); return; }
  const entries = coerceImportedPlanEntries(parsed);
  if (!entries.length) { showActionToast("Nenhum plano válido encontrado no arquivo.", null, { duration: 3500 }); return; }
  const data = readPlanData();
  data.planos = Array.isArray(data.planos) ? data.planos : [];
  const existingIds = new Set(data.planos.map((p) => p && p.id).filter(Boolean));
  let imported = 0;
  for (const item of entries) {
    let plan = normalizeFlightPlanShape(item.plan);
    if (!plan) continue;
    let id = String(plan.id || ("plan_" + Date.now() + "_" + Math.floor(Math.random() * 1e6)));
    while (existingIds.has(id)) id = "plan_" + Date.now() + "_" + Math.floor(Math.random() * 1e6);
    existingIds.add(id);
    plan.id = id;
    // Se o OFP veio embutido com plan_html, separar para ofp_raw.
    let raw = item.ofp_raw;
    if (!raw && plan.ofp && typeof plan.ofp.plan_html === "string" && plan.ofp.plan_html) {
      raw = plan.ofp.plan_html;
    }
    const storedPlan = JSON.parse(JSON.stringify(plan));
    if (storedPlan.ofp) { storedPlan.ofp = { ...storedPlan.ofp }; delete storedPlan.ofp.plan_html; }
    data.planos.push({
      id,
      nome: item.nome || (plan.dep || "?") + " - " + (plan.arr || "?"),
      origem: item.origem || plan.origem || "manual",
      criado: item.criado || plan.criado || new Date().toISOString(),
      plan: storedPlan,
    });
    if (raw) await idbPutRaw(id, raw);
    imported += 1;
  }
  try { localStorage.setItem(PLAN_STORAGE_KEY, JSON.stringify(data)); } catch (e) { /* segue */ }
  renderMyPlans();
  showActionToast(`${imported} plano(s) importado(s).`, null, { duration: 3000 });
}

function renderMyPlans() {
  const host = document.getElementById("my-plans");
  if (!host) return;
  const data = readPlanData();
  const plans = (data.planos || []).slice().sort((a, b) =>
    String(b.criado || "").localeCompare(String(a.criado || "")));
  if (!plans.length) {
    host.innerHTML = '<div class="summary">Nenhum plano salvo ainda.</div>';
    return;
  }
  host.innerHTML = plans.map((p) => {
    const nome = p.nome || ((p.plan && p.plan.dep) || "?") + " - " + ((p.plan && p.plan.arr) || "?");
    return `<div class="my-plan" data-id="${escHtml(p.id)}">
      <button type="button" class="my-plan__load" data-load="${escHtml(p.id)}">${escHtml(nome)}</button>
      <button type="button" class="my-plan__export" data-export="${escHtml(p.id)}" aria-label="Exportar plano">Exportar</button>
      <button type="button" class="my-plan__del" data-del="${escHtml(p.id)}" aria-label="Excluir plano">×</button>
    </div>`;
  }).join("");
  host.querySelectorAll("[data-load]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const data2 = readPlanData();
      const entry = (data2.planos || []).find((p) => p && p.id === btn.dataset.load);
      if (!entry) return;
      const plan = normalizeFlightPlanShape(JSON.parse(JSON.stringify(entry.plan || entry)));
      planStore.set(plan);
      syncFormFromPlan(plan);
      showRouteState("c");
      openEditorPanel();
      showActionToast("Plano carregado", null, { duration: 1600 });
    });
  });
  host.querySelectorAll("[data-export]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const { payload, filename } = await exportPlanEntryById(btn.dataset.export);
        downloadJsonFile(filename, payload);
        showActionToast("Plano exportado.", null, { duration: 2000 });
      } catch (e) {
        showActionToast("Falha ao exportar: " + (e && e.message ? e.message : e), null, { duration: 3500 });
      }
    });
  });
  host.querySelectorAll("[data-del]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const data2 = readPlanData();
      data2.planos = (data2.planos || []).filter((p) => !p || p.id !== btn.dataset.del);
      if (data2.ativo === btn.dataset.del) data2.ativo = null;
      try { localStorage.setItem(PLAN_STORAGE_KEY, JSON.stringify(data2)); } catch (e) {}
      idbDeleteRaw(btn.dataset.del);
      renderMyPlans();
    });
  });
}

async function buildManualPlanFromForm() {
  const formPerf = manualRoutePerf({
    origem: "manual",
    dep: String(((document.getElementById("route-orig") || {}).value) || "").trim().toUpperCase(),
    ...manualPlanCommonFields(),
  });
  const result = await planRoute(null, { silent: true, perf: formPerf });
  if (!result || !result.points || !result.points.length) throw new Error("Nenhum ponto válido na rota.");
  const pts = result.points;
  const orig = document.getElementById("route-orig");
  const dest = document.getElementById("route-dest");
  const alt = document.getElementById("route-alt");
  const route = document.getElementById("route-input");
  const level = document.getElementById("route-level");
  const rulesEl = document.getElementById("route-rules");
  const tasEl = document.getElementById("route-tas");
  const etdEl = document.getElementById("route-etd");
  const profileEl = document.getElementById("route-profile");
  const rules = rulesEl && rulesEl.value === "VFR" ? "VFR" : "IFR";
  const rawLevel = level && level.value !== "" ? Number(level.value) : null;
  const cruiseAlt = rawLevel == null ? null : (rules === "VFR" ? rawLevel : rawLevel * 100);
  const plan = {
    id: "manual_" + Date.now(),
    origem: "manual",
    criado: new Date().toISOString(),
    dep: (orig && orig.value.trim().toUpperCase()) || (pts[0] && pts[0].ident) || "",
    arr: (dest && dest.value.trim().toUpperCase()) || (pts[pts.length - 1] && pts[pts.length - 1].ident) || "",
    alt: (alt && alt.value.trim().toUpperCase()) || "",
    route: (route && route.value.trim()) || "",
    rules,
    cruise_alt: cruiseAlt,
    cruise_fl: rawLevel != null && rules !== "VFR" ? rawLevel : null,
    tas: tasEl && tasEl.value !== "" ? Number(tasEl.value) : null,
    etd: etdEl && etdEl.value ? `${new Date().toISOString().slice(0, 10)}T${etdEl.value}:00Z` : "",
    perfilId: profileEl && profileEl.value ? profileEl.value : null,
    perfilManual: !!(profileEl && profileEl.value),
    waypoints: pts.map((p) => ({
      ident: p.ident, lat: p.lat, lon: p.lon, via: p.via || "DCT",
      frequency: p.frequency || null, distance: p.distance != null ? Number(p.distance) : null,
      track_mag: p.track_mag != null ? Number(p.track_mag) : null,
      procedure: p.procedure || null,
    })),
    origin_lat: airportFieldState.orig && airportFieldState.orig.ident === normIcaoCode(orig && orig.value)
      ? airportFieldState.orig.lat : (pts[0] && pts[0].lat),
    origin_lon: airportFieldState.orig && airportFieldState.orig.ident === normIcaoCode(orig && orig.value)
      ? airportFieldState.orig.lon : (pts[0] && pts[0].lon),
    destination_lat: airportFieldState.dest && airportFieldState.dest.ident === normIcaoCode(dest && dest.value)
      ? airportFieldState.dest.lat : (pts[pts.length - 1] && pts[pts.length - 1].lat),
    destination_lon: airportFieldState.dest && airportFieldState.dest.ident === normIcaoCode(dest && dest.value)
      ? airportFieldState.dest.lon : (pts[pts.length - 1] && pts[pts.length - 1].lon),
    endpointsFromAirports: !!(airportFieldState.orig && airportFieldState.dest),
    alternate_lat: airportFieldState.alt ? airportFieldState.alt.lat : null,
    alternate_lon: airportFieldState.alt ? airportFieldState.alt.lon : null,
    alternates: airportFieldState.alt ? [{
      icao: airportFieldState.alt.ident, name: airportFieldState.alt.name || "",
      lat: airportFieldState.alt.lat, lon: airportFieldState.alt.lon,
    }] : [],
    total_distance_nm: result.total_distance_nm,
    block_time: result.ete_hours ? `${Math.round(result.ete_hours * 60)} min` : "",
  };
  plan.ofp = buildManualOfp(plan, result);
  return normalizeFlightPlanShape(plan);
}

// ---------- Busca de aeroportos e rota automática do formulário manual ----------
const AIRPORT_FIELDS = {
  orig: { input: "route-orig", list: "route-orig-list", state: "route-orig-name" },
  dest: { input: "route-dest", list: "route-dest-list", state: "route-dest-name" },
  alt: { input: "route-alt", list: "route-alt-list", state: "route-alt-name" },
};
const airportFieldState = { orig: null, dest: null, alt: null };
const airportResults = { orig: [], dest: [], alt: [] };
const airportListIndex = { orig: -1, dest: -1, alt: -1 };
const airportSearchSeq = { orig: 0, dest: 0, alt: 0 };

function setAirportFieldFromPlan(key, ident, lat, lon) {
  if (!AIRPORT_FIELDS[key]) return;
  const code = normIcaoCode(ident);
  if (code && isFiniteCoord(lat, lon)) {
    const prev = airportFieldState[key];
    const same = prev && prev.ident === code ? prev : {};
    airportFieldState[key] = {
      ident: code, name: same.name || "", city: same.city || "",
      iata: same.iata || "", iso_country: same.iso_country || "",
      lat: Number(lat), lon: Number(lon),
    };
    setAirportState(key, "✓ " + code, "ok");
  } else {
    airportFieldState[key] = null;
    setAirportState(key, "", null);
  }
}

let airportPickTarget = null;
let airportPickBound = false;
let autoRouteTimer = null;
let autoRouteSeq = 0;

function airportEls(key) {
  const ids = AIRPORT_FIELDS[key];
  if (!ids) return null;
  return {
    input: document.getElementById(ids.input),
    list: document.getElementById(ids.list),
    state: document.getElementById(ids.state),
  };
}

function setAirportState(key, text, kind) {
  const els = airportEls(key);
  if (!els || !els.state) return;
  els.state.textContent = text || "";
  els.state.classList.toggle("ok", kind === "ok");
  els.state.classList.toggle("error", kind === "error");
}

function hideAirportList(key) {
  const els = airportEls(key);
  if (!els || !els.list) return false;
  const wasOpen = !els.list.classList.contains("hidden");
  els.list.classList.add("hidden");
  airportListIndex[key] = -1;
  return wasOpen;
}

function closePlanAirportLists() {
  let closed = false;
  Object.keys(AIRPORT_FIELDS).forEach((key) => {
    if (hideAirportList(key)) closed = true;
  });
  if (airportPickTarget) { exitAirportPickMode(); closed = true; }
  return closed;
}

function uppercaseInputValue(input) {
  if (!input) return;
  const start = input.selectionStart, end = input.selectionEnd;
  input.value = String(input.value || "").toUpperCase();
  try { if (start != null) input.setSelectionRange(start, end); } catch (e) {}
}

function renderAirportList(key, results) {
  const els = airportEls(key);
  if (!els || !els.list) return;
  airportResults[key] = results || [];
  airportListIndex[key] = -1;
  if (!airportResults[key].length) {
    els.list.innerHTML = '<div class="ap-item" aria-disabled="true">Nenhum aeroporto encontrado.</div>';
    els.list.classList.remove("hidden");
    return;
  }
  els.list.innerHTML = airportResults[key].map((ap, i) => {
    const meta = [ap.iata, ap.iso_country].filter(Boolean).join(" · ");
    const name = [ap.name, ap.city].filter(Boolean).join(" — ");
    return `<button type="button" class="ap-item" role="option" data-ap-index="${i}" aria-selected="false">` +
      `<span class="ap-item__icao">${escHtml(ap.ident || ap.icao || "")}</span>` +
      `<span class="ap-item__main">${escHtml(name || "Aeroporto")}</span>` +
      `<span class="ap-item__meta">${escHtml(meta)}</span></button>`;
  }).join("");
  els.list.querySelectorAll("[data-ap-index]").forEach((btn) => {
    btn.addEventListener("mousedown", (ev) => {
      ev.preventDefault();
      const ap = airportResults[key][Number(btn.dataset.apIndex)];
      if (ap) applyAirportSelection(key, ap);
    });
  });
  els.list.classList.remove("hidden");
}

function airportFromDetail(detail, fallback) {
  const ap = { ...(fallback || {}) };
  const src = detail && detail.found ? detail : null;
  ap.ident = String((src && (src.ident || src.icao)) || ap.ident || "").toUpperCase();
  ap.name = (src && (src.name || (src.local && src.local.name))) || ap.name || "";
  ap.city = (src && src.city) || ap.city || "";
  ap.iso_country = (src && (src.iso_country || src.country)) || ap.iso_country || "";
  const lat = src && (src.lat != null ? src.lat : src.local && src.local.lat);
  const lon = src && (src.lon != null ? src.lon : src.local && src.local.lon);
  if (lat != null && lon != null) { ap.lat = Number(lat); ap.lon = Number(lon); }
  return ap;
}

async function confirmAirportCode(key, code) {
  const seq = ++airportSearchSeq[key];
  try {
    const detail = await api("/api/airports/" + encodeURIComponent(code));
    if (seq !== airportSearchSeq[key]) return;
    if (detail && detail.found) {
      applyAirportSelection(key, airportFromDetail(detail, { ident: code }));
    } else {
      airportFieldState[key] = null;
      setAirportState(key, "ICAO não encontrado.", "error");
      hideAirportList(key);
      scheduleAutoRouteUpdate();
    }
  } catch (e) {
    if (seq !== airportSearchSeq[key]) return;
    airportFieldState[key] = null;
    setAirportState(key, "Não foi possível validar o ICAO.", "error");
    hideAirportList(key);
  }
}

async function searchAirportField(key) {
  const els = airportEls(key);
  if (!els || !els.input) return;
  const q = String(els.input.value || "").trim();
  const seq = ++airportSearchSeq[key];
  if (q.length < 2) {
    airportFieldState[key] = null;
    hideAirportList(key);
    setAirportState(key, q ? "Digite ao menos 2 caracteres." : "", null);
    scheduleAutoRouteUpdate();
    return;
  }
  try {
    const data = await api(`/api/airports/search?q=${encodeURIComponent(q)}&limit=8`);
    if (seq !== airportSearchSeq[key]) return;
    const results = (data.results || []).filter((ap) => ap.ident && ap.lat != null && ap.lon != null);
    if (/^[A-Z0-9]{4}$/.test(q)) {
      const exact = results.find((ap) => String(ap.ident).toUpperCase() === q);
      if (exact) { applyAirportSelection(key, exact); return; }
      await confirmAirportCode(key, q);
      return;
    }
    renderAirportList(key, results);
    if (!results.length) setAirportState(key, "Nenhum aeroporto encontrado.", "error");
  } catch (e) {
    if (seq !== airportSearchSeq[key]) return;
    setAirportState(key, "Busca indisponível no momento.", "error");
  }
}

function applyAirportSelection(key, ap) {
  if (!ap || !AIRPORT_FIELDS[key]) return;
  const ident = String(ap.ident || ap.icao || "").trim().toUpperCase();
  if (!ident) return;
  const normalized = {
    ident,
    iata: ap.iata || "",
    name: ap.name || "",
    city: ap.city || "",
    iso_country: ap.iso_country || "",
    lat: Number(ap.lat), lon: Number(ap.lon),
  };
  const els = airportEls(key);
  if (els && els.input) els.input.value = ident;
  airportFieldState[key] = isFiniteCoord(normalized.lat, normalized.lon) ? normalized : null;
  const detail = [normalized.name, normalized.city].filter(Boolean).join(" — ");
  setAirportState(key, "✓ " + ident + (detail ? " · " + detail : ""), "ok");
  hideAirportList(key);
  if (airportPickTarget === key) exitAirportPickMode();
  scheduleAutoRouteUpdate();
}

function moveAirportListSelection(key, delta) {
  const els = airportEls(key);
  if (!els || !els.list || els.list.classList.contains("hidden")) return;
  const items = Array.from(els.list.querySelectorAll("[data-ap-index]"));
  if (!items.length) return;
  let idx = airportListIndex[key] + delta;
  if (idx < 0) idx = items.length - 1;
  if (idx >= items.length) idx = 0;
  airportListIndex[key] = idx;
  items.forEach((it, i) => it.classList.toggle("active", i === idx));
  items[idx].scrollIntoView({ block: "nearest" });
}

function exitAirportPickMode() {
  airportPickTarget = null;
  document.querySelectorAll("[data-ap-pick]").forEach((btn) => btn.setAttribute("aria-pressed", "false"));
  const hint = document.getElementById("auto-route-summary");
  if (hint && hint.dataset.pick === "1") {
    hint.textContent = "";
    delete hint.dataset.pick;
  }
}

function setupAirportMapPick() {
  if (!routeMap || airportPickBound) return;
  airportPickBound = true;
  routeMap.on("click", async (ev) => {
    if (!airportPickTarget) return;
    const key = airportPickTarget;
    const lat = ev.latlng.lat, lon = ev.latlng.lng;
    const bbox = `${lon - 0.7},${lat - 0.6},${lon + 0.7},${lat + 0.6}`;
    try {
      const data = await api(`/api/navdata/geo?bbox=${encodeURIComponent(bbox)}&zoom=12&layers=airports`);
      const features = (((data || {}).layers || {}).airports || {}).features || [];
      let best = null, bestKm = Infinity;
      features.forEach((f) => {
        if (!isFiniteCoord(f.lat, f.lon)) return;
        const d = _haversineNm(lat, lon, f.lat, f.lon);
        if (d < bestKm) { bestKm = d; best = f; }
      });
      if (best && bestKm < 60) {
        let ap = {
          ident: String(best.ident || best.icao || "").toUpperCase(),
          name: best.name || "", city: best.city || "", iso_country: best.iso_country || "",
          lat: best.lat, lon: best.lon,
        };
        try {
          const detail = await api("/api/airports/" + encodeURIComponent(ap.ident));
          if (detail && detail.found) ap = airportFromDetail(detail, ap);
        } catch (e) {}
        applyAirportSelection(key, ap);
        showActionToast("Aeroporto " + ap.ident + " selecionado no mapa", null, { duration: 1800 });
      } else {
        showActionToast("Nenhum aeroporto próximo ao clique.", null, { duration: 2200 });
      }
    } catch (e) {
      showActionToast("Não foi possível buscar aeroportos no mapa.", null, { duration: 2200 });
    }
    exitAirportPickMode();
  });
}

function initAirportAutocomplete() {
  Object.keys(AIRPORT_FIELDS).forEach((key) => {
    const els = airportEls(key);
    if (!els || !els.input || els.input.dataset.apBound) return;
    els.input.dataset.apBound = "1";
    const search = debounce(() => searchAirportField(key), 150);
    els.input.addEventListener("input", () => {
      uppercaseInputValue(els.input);
      const q = String(els.input.value || "").trim().toUpperCase();
      if (!q) {
        airportFieldState[key] = null;
        hideAirportList(key);
        setAirportState(key, "", null);
      } else if (!airportFieldState[key] || airportFieldState[key].ident !== q) {
        setAirportState(key, "Buscando…", null);
      }
      search();
      scheduleAutoRouteUpdate();
    });
    els.input.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowDown") { ev.preventDefault(); moveAirportListSelection(key, 1); }
      else if (ev.key === "ArrowUp") { ev.preventDefault(); moveAirportListSelection(key, -1); }
      else if (ev.key === "Enter") {
        const idx = airportListIndex[key];
        const ap = idx >= 0 ? airportResults[key][idx] : null;
        if (ap) { ev.preventDefault(); applyAirportSelection(key, ap); }
        else if (/^[A-Z0-9]{4}$/.test(String(els.input.value || "").trim())) {
          ev.preventDefault(); confirmAirportCode(key, String(els.input.value).trim());
        }
      } else if (ev.key === "Escape") {
        if (hideAirportList(key)) { ev.preventDefault(); ev.stopPropagation(); }
      }
    });
  });
  document.querySelectorAll("[data-ap-pick]").forEach((btn) => {
    if (btn.dataset.apPickBound) return;
    btn.dataset.apPickBound = "1";
    btn.addEventListener("click", () => {
      const key = btn.dataset.apPick;
      if (airportPickTarget === key) { exitAirportPickMode(); return; }
      airportPickTarget = key;
      document.querySelectorAll("[data-ap-pick]").forEach((b) =>
        b.setAttribute("aria-pressed", b === btn ? "true" : "false"));
      const hint = document.getElementById("auto-route-summary");
      if (hint) {
        hint.dataset.pick = "1";
        hint.textContent = "Clique em um aeroporto no mapa para preencher " +
          (key === "orig" ? "a origem" : key === "dest" ? "o destino" : "a alternativa") + ".";
      }
      showActionToast("Modo escolha no mapa ativado.", null, { duration: 1600 });
    });
  });
}

function scheduleAutoRouteUpdate() {
  clearTimeout(autoRouteTimer);
  autoRouteTimer = setTimeout(() => {
    buildAutoPlanFromAirports().catch((e) => {
      const el = document.getElementById("auto-route-summary");
      if (el) el.textContent = "Não foi possível calcular a rota automática: " + (e.message || "erro");
    });
  }, 180);
}

function manualPlanCommonFields() {
  const rulesEl = document.getElementById("route-rules");
  const levelEl = document.getElementById("route-level");
  const tasEl = document.getElementById("route-tas");
  const etdEl = document.getElementById("route-etd");
  const profileEl = document.getElementById("route-profile");
  const rules = rulesEl && rulesEl.value === "VFR" ? "VFR" : "IFR";
  const rawLevel = levelEl && levelEl.value !== "" ? Number(levelEl.value) : null;
  return {
    rules,
    cruise_alt: rawLevel == null ? null : (rules === "VFR" ? rawLevel : rawLevel * 100),
    cruise_fl: rawLevel != null && rules !== "VFR" ? rawLevel : null,
    tas: tasEl && tasEl.value !== "" ? Number(tasEl.value) : null,
    etd: etdEl && etdEl.value ? `${new Date().toISOString().slice(0, 10)}T${etdEl.value}:00Z` : "",
    perfilId: profileEl && profileEl.value ? profileEl.value : null,
    perfilManual: !!(profileEl && profileEl.value),
  };
}

// TAS efetiva do plano manual: campo do formulário → perfil → config → 250 kt.
// A mesma função alimenta o resumo, o tempo e o pedido a /api/route/plan.
function effectiveManualTas(plan) {
  const own = Number(plan && plan.tas);
  if (isFinite(own) && own > 0) return own;
  const prof = activeProfileForPlan(plan);
  const cruise = prof && prof.cruzeiro && Number(prof.cruzeiro.ktas);
  if (isFinite(cruise) && cruise > 0) return cruise;
  const cfgTas = Number((cfgState && cfgState.aircraft || {}).cruise_tas_kt);
  if (isFinite(cfgTas) && cfgTas > 0) return cfgTas;
  return MANUAL_DEFAULT_TAS_KT;
}

function profileKg(perfil, value) {
  const num = Number(value);
  if (!isFinite(num)) return null;
  return String((perfil && perfil.unidade) || "").toLowerCase() === "lb" ? num * 0.45359237 : num;
}

// Converte o perfil de aeronave para o payload de performance do backend.
function manualRoutePerf(plan) {
  const perf = Object.assign({}, (cfgState && cfgState.aircraft) || {});
  const prof = activeProfileForPlan(plan);
  if (prof && !prof.incompleto) {
    const tas = Number(prof.cruzeiro && prof.cruzeiro.ktas);
    if (isFinite(tas) && tas > 0) perf.cruise_tas_kt = tas;
    const flow = profileKg(prof, prof.cruzeiro && prof.cruzeiro.consumoHora);
    if (flow > 0) perf.cruise_fuel_flow_kg_h = flow;
    const taxi = profileKg(prof, prof.combustivel && prof.combustivel.taxi);
    if (taxi > 0) perf.taxi_fuel_kg = taxi;
    const climbFlow = profileKg(prof, prof.subida && prof.subida.consumoHora);
    const fpm = Number(prof.subida && prof.subida.fpm);
    const depElev = Number(((flightCharts.airports || {})[normIcaoCode(plan && plan.dep)] || {}).elevation_ft) || 0;
    const climbMin = fpm > 0 ? Math.max(0, (manualAltitudeFt(plan) || 0) - depElev) / fpm : 0;
    if (climbFlow > 0 && climbMin > 0) perf.climb_fuel_kg = climbFlow * climbMin / 60;
    const contingency = Number(prof.combustivel && prof.combustivel.contingenciaPct);
    if (isFinite(contingency) && contingency >= 0) perf.contingency_pct = contingency;
    const reserveKg = profileKg(prof, prof.combustivel && prof.combustivel.reserva);
    if (reserveKg > 0 && Number(perf.cruise_fuel_flow_kg_h) > 0) {
      perf.reserve_minutes = reserveKg / Number(perf.cruise_fuel_flow_kg_h) * 60;
    }
  }
  const ownTas = Number(plan && plan.tas);
  if (isFinite(ownTas) && ownTas > 0) perf.cruise_tas_kt = ownTas;
  if (!(Number(perf.cruise_tas_kt) > 0)) perf.cruise_tas_kt = MANUAL_DEFAULT_TAS_KT;
  return perf;
}

function waypointFromPoint(p) {
  return {
    ident: p.ident, lat: Number(p.lat), lon: Number(p.lon),
    via: p.via || "DCT",
    frequency: p.frequency || null,
    distance: p.distance != null ? Number(p.distance) : null,
    track_mag: p.track_mag != null ? Number(p.track_mag) : null,
    procedure: p.procedure || null,
  };
}

function renderAutoRouteSummary(plan) {
  const el = document.getElementById("auto-route-summary");
  if (!el || el.dataset.pick === "1") return;
  const orig = airportFieldState.orig, dest = airportFieldState.dest;
  if (!orig || !dest) {
    el.textContent = "";
    return;
  }
  const dist = Number(plan.total_distance_nm) || _haversineNm(orig.lat, orig.lon, dest.lat, dest.lon);
  const brg = _bearingDeg(orig.lat, orig.lon, dest.lat, dest.lon);
  const tas = effectiveManualTas(plan);
  const minutes = tas > 0 ? Math.round(dist / tas * 60) : null;
  const profileHint = activeProfileForPlan(plan)
    ? "" : `<span class="plan-default-tas"> · usando TAS padrão de ${Math.round(tas)} kt · ` +
      `<button type="button" data-action="create-profile">Criar perfil</button></span>`;
  el.innerHTML = `<b>Rota automática DCT</b><br>` +
    `${dist.toFixed(0)} nm · proa inicial ${Math.round(brg)}° · ` +
    `${minutes == null ? "tempo indisponível" : minutes + " min estimados"} ` +
    `(TAS ${Math.round(tas)} kt)${profileHint}`;
  // O atalho "Criar perfil" usa a mesma delegação do card do plano.
  bindPlanSummaryActions();
}

async function buildAutoPlanFromAirports() {
  const orig = airportFieldState.orig;
  const dest = airportFieldState.dest;
  const alt = airportFieldState.alt;
  const summary = document.getElementById("auto-route-summary");
  if (!orig || !dest) {
    if (summary && summary.dataset.pick !== "1") {
      summary.textContent = orig || dest ? "Confirme origem e destino para desenhar a rota." : "";
    }
    return null;
  }
  const seq = ++autoRouteSeq;
  const current = planStore.value;
  const routeEl = document.getElementById("route-input");
  const routeText = String((routeEl && routeEl.value) || "").trim();
  const common = manualPlanCommonFields();
  const candidate = { origem: "manual", dep: orig.ident, alt: alt ? alt.ident : "", ...common };
  const perf = manualRoutePerf(candidate);
  let midPoints = [];
  if (routeText) {
    try {
      const parsed = await planRoute(null, { silent: true, noDraw: true, perf });
      if (parsed && Array.isArray(parsed.points)) {
        midPoints = parsed.points
          .filter((p) => normIcaoCode(p && p.ident) !== orig.ident && normIcaoCode(p && p.ident) !== dest.ident)
          .map(waypointFromPoint);
      }
    } catch (e) { /* mantém os pontos atuais */ }
  } else if (current && current.origem === "manual" && Array.isArray(current.waypoints)) {
    midPoints = current.waypoints.filter((w) => w && isFiniteCoord(w.lat, w.lon) &&
      normIcaoCode(w.ident) !== orig.ident && normIcaoCode(w.ident) !== dest.ident).map(waypointFromPoint);
  }
  if (seq !== autoRouteSeq) return null;
  const tokens = [
    { ident: orig.ident, lat: orig.lat, lon: orig.lon },
    ...midPoints,
    { ident: dest.ident, lat: dest.lat, lon: dest.lon },
  ];
  const result = await planRoute(tokens, { silent: true, noDraw: true, perf });
  if (!result || !Array.isArray(result.points) || seq !== autoRouteSeq) return null;
  const resolved = result.points;
  midPoints = midPoints.map((w, i) => {
    const r = resolved[i + 1] || {};
    return { ...w, distance: r.distance != null ? Number(r.distance) : w.distance,
      track_mag: r.track_mag != null ? Number(r.track_mag) : w.track_mag };
  });
  const plan = {
    id: current && current.origem === "manual" && current.id ? current.id : "manual_" + Date.now(),
    origem: "manual",
    criado: (current && current.criado) || new Date().toISOString(),
    dep: orig.ident, arr: dest.ident, alt: alt ? alt.ident : "",
    route: routeText || planToRouteText({ waypoints: midPoints }),
    ...common,
    waypoints: midPoints,
    origin_lat: orig.lat, origin_lon: orig.lon,
    destination_lat: dest.lat, destination_lon: dest.lon,
    endpointsFromAirports: true,
    alternate_lat: alt ? alt.lat : null, alternate_lon: alt ? alt.lon : null,
    alternates: alt ? [{ icao: alt.ident, name: alt.name || "", lat: alt.lat, lon: alt.lon }] : [],
    total_distance_nm: result.total_distance_nm,
    block_time: result.ete_hours ? `${Math.round(result.ete_hours * 60)} min` : "",
  };
  plan.ofp = buildManualOfp(plan, result);
  normalizeFlightPlanShape(plan);
  planStore.set(plan);
  renderMyPlans();
  flashAutosave();
  renderAutoRouteSummary(plan);
  return plan;
}

function initRouteView() {
  const choiceSb = document.getElementById("choice-simbrief");
  const choiceManual = document.getElementById("choice-manual");
  if (choiceSb && !choiceSb.dataset.bound) {
    choiceSb.dataset.bound = "1";
    choiceSb.addEventListener("click", importFromRouteChoice);
  }
  if (choiceManual && !choiceManual.dataset.bound) {
    choiceManual.dataset.bound = "1";
    choiceManual.addEventListener("click", () => showRouteState("b"));
  }
  updateSimbriefHint();
  initRouteDrawer();
  bindEditorControls();
  initAirportAutocomplete();
  setupAirportMapPick();
  renderMyPlans();
  const exportAllBtn = document.getElementById("my-plans-export-all");
  if (exportAllBtn && !exportAllBtn.dataset.bound) {
    exportAllBtn.dataset.bound = "1";
    exportAllBtn.addEventListener("click", () => { exportAllMyPlans().catch((e) => showActionToast("Falha ao exportar: " + e.message, null, { duration: 3500 })); });
  }
  const importBtn = document.getElementById("my-plans-import");
  const importFile = document.getElementById("my-plans-import-file");
  if (importBtn && importFile && !importBtn.dataset.bound) {
    importBtn.dataset.bound = "1";
    importBtn.addEventListener("click", () => importFile.click());
  }
  if (importFile && !importFile.dataset.bound) {
    importFile.dataset.bound = "1";
    importFile.addEventListener("change", async () => {
      const f = importFile.files && importFile.files[0];
      if (f) await importMyPlansFromFile(f);
      importFile.value = "";
    });
  }

  const dialog = document.getElementById("plan-clear-dialog");
  const cancelClear = document.getElementById("plan-clear-cancel");
  const confirmClear = document.getElementById("plan-clear-confirm");
  if (dialog && !dialog.dataset.bound) {
    dialog.dataset.bound = "1";
    dialog.addEventListener("click", (e) => { if (e.target === dialog) closePlanClearDialog(); });
  }
  if (cancelClear && !cancelClear.dataset.bound) {
    cancelClear.dataset.bound = "1";
    cancelClear.addEventListener("click", closePlanClearDialog);
  }
  if (confirmClear && !confirmClear.dataset.bound) {
    confirmClear.dataset.bound = "1";
    confirmClear.addEventListener("click", () => {
      closePlanClearDialog();
      clearPlan(false);
    });
  }

  const planBtn = document.getElementById("plan-btn");
  if (planBtn && !planBtn.dataset.bound) {
    planBtn.dataset.bound = "1";
    planBtn.addEventListener("click", async () => {
      const status = document.getElementById("route-summary");
      if (status) status.textContent = "Calculando a rota...";
      try {
        const plan = await buildManualPlanFromForm();
        editorUndoStack = [];
        editorRedoStack = [];
        editorParseBaseline = null;
        planStore.set(plan);
        persistPlan(plan);
        renderMyPlans();
        flashAutosave();
        showRouteState("c");
        openEditorPanel();
        // Cartas/procedimentos e METAR podem demorar; não bloqueiam a edição.
        preparePlanFlightInfo(plan).catch(() => {});
      } catch (e) {
        if (status) status.innerHTML = `<span style="color:var(--warn)">${escHtml(e.message || "Erro ao calcular a rota.")}</span>`;
      }
    });
  }
  const clearBtn = document.getElementById("clear-btn");
  if (clearBtn && !clearBtn.dataset.bound) {
    clearBtn.dataset.bound = "1";
    clearBtn.addEventListener("click", () => clearPlan(false));
  }
  ["route-orig", "route-dest", "route-alt", "route-input"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el || el.dataset.bound) return;
    el.dataset.bound = "1";
    el.addEventListener("input", () => {
      const orig = document.getElementById("route-orig");
      const dest = document.getElementById("route-dest");
      const route = document.getElementById("route-input");
      if (planStore.value && orig && dest && route && !orig.value.trim() && !dest.value.trim() && !route.value.trim()) {
        clearPlan(false);
        return;
      }
      if (id === "route-input") scheduleAutoRouteUpdate();
    });
  });
  const levelInput = document.getElementById("route-level");
  if (levelInput && !levelInput.dataset.bound) {
    levelInput.dataset.bound = "1";
    levelInput.addEventListener("input", () => {
      const plan = planStore.value;
      if (!plan || plan.origem !== "manual") return;
      Object.assign(plan, manualPlanCommonFields());
      planStore.set(plan, { persist: false });
      scheduleAutoRouteUpdate();
    });
  }
  ["route-rules", "route-tas", "route-etd", "route-profile"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el || el.dataset.autoBound) return;
    el.dataset.autoBound = "1";
    el.addEventListener("change", () => {
      const plan = planStore.value;
      if (plan && plan.origem === "manual") {
        Object.assign(plan, manualPlanCommonFields());
        planStore.set(plan, { persist: false });
      }
      scheduleAutoRouteUpdate();
    });
  });

  if (planStore.value) {
    renderPlanState(planStore.value);
    showRouteState("c");
  } else {
    showRouteState("a");
  }
}

// ---------- Gerenciador central de camadas do mapa do Plano de Voo ----------
// Registro declarativo: a barra, o estado e os grupos Leaflet derivam desta
// única fonte. Camadas ainda sem fonte gratuita ficam marcadas como indisponíveis.
const PLAN_MAP_STORAGE_KEY = "simnav.plan-map.v1";
const PLAN_ICON_PATHS = {
  route: '<path d="M4 18 9 6l5 8 6-9"/>',
  etops: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',
  airports: '<path d="M3 20h18M12 3v17M6 9l6-4 6 4"/>',
  vor: '<circle cx="12" cy="12" r="7"/><path d="M12 5v14M5 12h14"/>',
  ndb: '<path d="M4 18a8 8 0 0 1 16 0M8 18v-5a4 4 0 0 1 8 0v5M12 8V4"/>',
  fixes: '<path d="M12 4 4 19h16z"/>',
  ruler: '<path d="m3 16 13-13 5 5L8 21zM7 12l3 3M11 8l3 3"/>',
  airways: '<path d="M3 17 21 7M7 13h.01M13 10h.01M18 8h.01"/>',
  procedures: '<path d="M5 19V5l14 14V5"/>',
  track: '<path d="M3 12h18M7 8l-4 4 4 4M17 8l4 4-4 4"/>',
  fir: '<path d="M4 7 10 4l8 3 3 7-7 6-9-3z"/>',
  uir: '<path d="M4 5h16v14H4zM4 10h16"/>',
  theme: '<circle cx="12" cy="12" r="5"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>',
  cloud: '<path d="M7 18h10a4 4 0 0 0 .6-8A6 6 0 0 0 6 11a3.5 3.5 0 0 0 1 7z"/>',
  radar: '<circle cx="12" cy="12" r="8"/><path d="M12 12 18 6M12 4v2M4 12H2M12 20v2"/>',
  alert: '<path d="M12 4 3 19h18zM12 10v4M12 17h.01"/>',
  wind: '<path d="M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h7"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5zM3 13l9 5 9-5M3 17l9 5 9-5"/>',
  map: '<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15"/>',
  lock: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  pending: '<circle cx="12" cy="12" r="8" stroke-dasharray="2 3"/>',
  check: '<path d="m5 12 5 5L20 7"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  fullscreen: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
};

function pmIcon(name, size = 16) {
  const path = PLAN_ICON_PATHS[name] || PLAN_ICON_PATHS.layers;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" ` +
    `stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
}

const PLAN_LAYER_DEFS = [
  { id: "route", label: "ROUTE", icon: "route", kind: "route", on: true },
  { id: "etops", label: "ETOPS", icon: "etops", kind: "vector", on: false },
  { id: "airports", label: "Aeroportos", icon: "airports", kind: "nav", on: true, minZoom: 0 },
  { id: "navaids", label: "VOR", icon: "vor", kind: "nav", on: true, minZoom: 5 },
  { id: "ndb", label: "NDB", icon: "ndb", kind: "nav", on: false, minZoom: 5 },
  { id: "fixes", label: "Waypoints", icon: "fixes", kind: "nav", on: true, minZoom: 9 },
  { id: "ruler", label: "Régua", icon: "ruler", kind: "tool", on: false },
  { id: "airways", label: "Aerovias", icon: "airways", kind: "nav", on: true, minZoom: 6, filter: "airways" },
  { id: "procedures", label: "SID/STAR", icon: "procedures", kind: "vector", on: true },
  { id: "nats", label: "NATS", icon: "track", kind: "unavailable", on: false, unavailable: "Fonte de dados indisponível" },
  { id: "pacots", label: "PACOTS", icon: "track", kind: "unavailable", on: false, unavailable: "Fonte de dados indisponível" },
  { id: "fir", label: "FIR", icon: "fir", kind: "vector", on: false },
  { id: "uir", label: "UIR", icon: "uir", kind: "vector", on: false },
  { id: "theme", label: "Tema", icon: "theme", kind: "theme", on: false },
];

// Todas as camadas do painel usam fontes públicas, sem chave nem assinatura.
// "Velocidade Vertical" não é exibida: o Open-Meteo não expõe omega keyless.
const PLAN_WEATHER_DEFS = [
  { id: "metar", label: "Previsão do Aeroporto", icon: "cloud", group: "active", kind: "wx", available: true, source: "aviationweather.gov", info: "METAR/TAF e categoria visual do aeroporto do plano." },
  { id: "rainviewer", label: "Radar Meteorológico", icon: "radar", group: "active", kind: "wx", available: true, source: "RainViewer", info: "Imagem de radar de precipitação, atualizada a cada 10 minutos." },
  { id: "significant", label: "Clima Significativo", icon: "alert", group: "active", kind: "wx", available: true, source: "aviationweather.gov", info: "Áreas de SIGMET e AIRMET que podem afetar a rota." },
  { id: "sigmet", label: "SIGMETs", icon: "alert", group: "active", kind: "wx", available: true, source: "aviationweather.gov", info: "Avisos de fenômenos perigosos à aviação, desenhados como áreas." },
  { id: "tfr", label: "FAA TFRs", icon: "fir", group: "active", kind: "wx", available: true, source: "FAA ArcGIS", info: "Restrições temporárias de voo publicadas pela FAA." },
  { id: "windbarbs", label: "Wind Barbs", icon: "wind", group: "active", kind: "wx", available: true, source: "Open-Meteo", minZoom: 4, info: "Direção e velocidade do vento a 10 m; a densidade se adapta ao zoom." },
  { id: "jetstream", label: "Jet Streams", icon: "wind", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.9, minZoom: 4, levels: [{ id: "250", label: "250 hPa" }, { id: "300", label: "300 hPa" }], info: "Vento forte em altitude; isotacas a partir de 60 kt, com destaque acima de 100 kt." },
  { id: "turbulence", label: "Turbulência", icon: "alert", group: "active", kind: "wx", available: true, source: "aviationweather.gov (G-AIRMET)", opacity: 0.85, info: "Áreas de turbulência e cisalhamento de baixo nível previstas por G-AIRMET." },
  { id: "icing", label: "Glaçê (icing)", icon: "alert", group: "active", kind: "wx", available: true, source: "aviationweather.gov (G-AIRMET)", opacity: 0.85, info: "Áreas com potencial de formação de gelo na aeronave." },
  { id: "reflectivity", label: "Refletividade", icon: "radar", group: "active", kind: "wx", available: true, source: "RainViewer", opacity: 0.7, info: "Intensidade do eco de radar; vermelho indica precipitação mais forte." },
  { id: "cloudcover", label: "Cobertura total de nuvens (%)", icon: "cloud", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.45, minZoom: 3, info: "Porcentagem do céu coberto por nuvens em todas as camadas." },
  { id: "isa", label: "Temperatura ISA", icon: "theme", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.9, minZoom: 4, info: "Quanto a temperatura a 500 hPa está acima (+) ou abaixo (-) da atmosfera padrão." },
  { id: "mslp", label: "Pressão MSL", icon: "layers", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.85, minZoom: 4, info: "Pressão reduzida ao nível do mar, em hPa, usada para analisar centros de alta/baixa." },
  { id: "tropopause", label: "Tropopausa", icon: "layers", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.9, minZoom: 4, info: "Altura estimada da tropopausa, em flight level, a partir do perfil de temperatura." },
  { id: "visibility", label: "Visibilidade", icon: "wind", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.8, minZoom: 4, info: "Visibilidade horizontal em milhas náuticas: verde acima de 5 NM, amarelo de 3 a 5, laranja de 1 a 3 e vermelho abaixo de 1 NM." },
  { id: "convective", label: "Topos de Nuvens Convectivas", icon: "cloud", group: "active", kind: "wx", available: true, source: "aviationweather.gov (AIRSIGMET)", opacity: 0.9, info: "Topo das áreas de tempestade em FL; quanto mais escuro, mais alto o topo." },
  { id: "highcloud", label: "Nuvens altas (%)", icon: "cloud", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.85, minZoom: 4, info: "Cobertura de nuvens altas na camada escolhida; use Baixo/Médio/Alto para trocar a camada." },
  { id: "midcloud", label: "Nuvens médias (%)", icon: "cloud", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.85, minZoom: 4, info: "Cobertura de nuvens médias na camada escolhida; use Baixo/Médio/Alto para trocar a camada." },
  { id: "lowcloud", label: "Nuvens baixas (%)", icon: "cloud", group: "active", kind: "wx", available: true, source: "Open-Meteo", opacity: 0.85, minZoom: 4, info: "Cobertura de nuvens baixas na camada escolhida; use Baixo/Médio/Alto para trocar a camada." },
];

// Um nível por vez: o heatmap de nuvens usa estes IDs e o seletor do painel.
const CLOUD_LEVEL_IDS = ["lowcloud", "midcloud", "highcloud"];
const CLOUD_LEVELS = {
  lowcloud: { label: "baixa", cover: "coverLow", top: "cloudTopLowFl" },
  midcloud: { label: "média", cover: "coverMid", top: "cloudTopMidFl" },
  highcloud: { label: "alta", cover: "coverHigh", top: "cloudTopHighFl" },
};

// Paletas e formatadores compartilhados por raster, legenda e inspetor.
// Uma única definição por camada evita requsições duplicadas e cores divergentes.
const WX_CLOUD_STOPS = [
  [0, [232, 238, 245]], [25, [147, 197, 253]], [50, [59, 130, 246]],
  [75, [37, 99, 235]], [100, [30, 58, 138]],
];
const WX_STOPS = {
  tropopause: [[200, [233, 213, 255]], [300, [192, 132, 252]], [400, [147, 51, 234]], [500, [109, 40, 195]], [600, [76, 29, 149]]],
  isa: [[-10, [37, 99, 235]], [0, [226, 232, 240]], [10, [185, 28, 28]]],
  mslp: [[980, [37, 99, 235]], [1000, [147, 197, 253]], [1013, [226, 232, 240]], [1020, [248, 113, 113]], [1040, [153, 27, 27]]],
  jet: [[0, [59, 130, 246]], [60, [37, 99, 235]], [80, [124, 58, 237]], [100, [185, 28, 28]], [140, [127, 29, 29]]],
  convective: [[100, [253, 230, 138]], [240, [249, 115, 22]], [360, [220, 38, 38]], [480, [127, 29, 29]]],
};

function wxRampColor(value, stops) {
  const v = Number(value);
  if (!isFinite(v)) return stops[0][1];
  if (v <= stops[0][0]) return stops[0][1];
  for (let i = 1; i < stops.length; i += 1) {
    if (v > stops[i][0]) continue;
    const [p0, c0] = stops[i - 1], [p1, c1] = stops[i];
    const t = (v - p0) / (p1 - p0 || 1);
    return c0.map((c, k) => Math.round(c + (c1[k] - c) * t));
  }
  return stops[stops.length - 1][1];
}

function wxRampGradient(stops) {
  const lo = stops[0][0], hi = stops[stops.length - 1][0];
  return stops.map(([p, c]) =>
    `rgb(${c.join(",")}) ${Math.round((p - lo) / (hi - lo || 1) * 100)}%`).join(", ");
}

function wxVisibilityNm(point) {
  const m = Number(point && point.visM);
  return isFinite(m) ? m / 1852 : NaN;
}

function wxVisibilityColor(nm) {
  if (!isFinite(nm)) return "#cbd5e1";
  if (nm < 1) return "#dc2626";
  if (nm < 3) return "#ea580c";
  if (nm < 5) return "#ca8a04";
  return "#16a34a";
}

// Mesma interpolação usada pelo raster e pelo inspetor: um único cálculo serve
// para mancha, legenda e valor sob o cursor, sem refetch.
function wxInterpolate(points, lat, lon, getter) {
  let weighted = 0, total = 0;
  points.forEach((p) => {
    const value = Number(getter(p));
    if (!isFinite(value)) return;
    const dx = Math.abs(((Number(lon) - Number(p.lon) + 540) % 360) - 180);
    const dy = Number(lat) - Number(p.lat);
    const weight = 1 / (dx * dx + dy * dy * 4 + 0.05);
    weighted += value * weight;
    total += weight;
  });
  return total ? weighted / total : NaN;
}

function wxSpecLevel(spec) {
  return typeof spec.level === "function" ? spec.level() : spec.level;
}

// Algumas paletas devolvem RGB (arrays) e outras, cor CSS já pronta (visibilidade).
function wxColorCss(colorFn, value) {
  const c = colorFn(value);
  return Array.isArray(c) ? `rgb(${c.join(",")})` : String(c);
}

function wxColorRgb(colorFn, value) {
  const c = colorFn(value);
  if (Array.isArray(c)) return c;
  const hex = String(c).replace("#", "");
  if (hex.length === 3) return hex.split("").map((h) => parseInt(h + h, 16));
  return [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

function wxPointInPolygon(lat, lon, coords) {
  let inside = false;
  for (let i = 0, j = coords.length - 1; i < coords.length; j = i, i += 1) {
    const yi = Number(coords[i][0]), xi = Number(coords[i][1]);
    const yj = Number(coords[j][0]), xj = Number(coords[j][1]);
    if (![xi, yi, xj, yj].every(isFinite)) continue;
    if ((yi > lat) !== (yj > lat) &&
        lon < ((xj - xi) * (lat - yi)) / (yj - yi || 1e-12) + xi) inside = !inside;
  }
  return inside;
}

const WX_FIELD_SPECS = {
  cloudcover: {
    title: "Cobertura total de nuvens", unit: "%", level: "coluna toda",
    value: (p) => Number(p.cover), color: (v) => wxRampColor(v, WX_CLOUD_STOPS),
    format: (v) => `${Math.round(v)}%`,
    legend: { gradient: wxRampGradient(WX_CLOUD_STOPS), ticks: ["0%", "25%", "50%", "75%", "100%"] },
  },
  visibility: {
    title: "Visibilidade", unit: "NM", level: "superfície",
    value: wxVisibilityNm, color: (v) => wxVisibilityColor(v),
    format: (v) => isFinite(v) && v < 10 ? `${v.toFixed(1)} NM` : `${Math.round(v)} NM`,
    legend: { categories: [
      { label: "< 1 NM", color: "#dc2626" }, { label: "1–3 NM", color: "#ea580c" },
      { label: "3–5 NM", color: "#ca8a04" }, { label: "> 5 NM", color: "#16a34a" },
    ] },
  },
  isa: {
    title: "Temperatura ISA", unit: "°C", level: "500 hPa",
    value: (p) => Number(p.isaDelta), color: (v) => wxRampColor(v, WX_STOPS.isa),
    format: (v) => `ISA ${v >= 0 ? "+" : ""}${v.toFixed(0)} °C`,
    legend: { gradient: wxRampGradient(WX_STOPS.isa), ticks: ["−10", "0", "+10 °C"] },
  },
  mslp: {
    title: "Pressão MSL", unit: "hPa", level: "nível do mar",
    value: (p) => Number(p.mslp), color: (v) => wxRampColor(v, WX_STOPS.mslp),
    format: (v) => `Q${Math.round(v)} hPa`,
    legend: { gradient: wxRampGradient(WX_STOPS.mslp), ticks: ["980", "1000", "1013", "1040 hPa"] },
  },
  tropopause: {
    title: "Tropopausa", unit: "FL", level: "tropopausa",
    value: (p) => Number(p.tropoFl), color: (v) => wxRampColor(v, WX_STOPS.tropopause),
    format: (v) => `FL${Math.round(v)}`,
    legend: { gradient: wxRampGradient(WX_STOPS.tropopause), ticks: ["FL200", "FL300", "FL400", "FL500", "FL600"] },
  },
  jetstream: {
    title: "Jet streams", unit: "kt", level: () => `${planLayerManager.prefs.jetLevel || "250"} hPa`,
    value: (p) => Number((planLayerManager.prefs.jetLevel || "250") === "300" ? p.wind300kt : p.wind250kt),
    direction: (p) => Number((planLayerManager.prefs.jetLevel || "250") === "300" ? p.wind300dir : p.wind250dir),
    color: (v) => wxRampColor(v, WX_STOPS.jet),
    format: (v) => `${Math.round(v)} kt`,
    min: 60,
    legend: { gradient: wxRampGradient(WX_STOPS.jet), ticks: ["0", "60", "80", "100", "140 kt"] },
  },
  highcloud: {
    title: "Cobertura de nuvens alta", unit: "%", level: "alta",
    value: (p) => Number(p.coverHigh), top: (p) => Number(p.cloudTopHighFl),
    color: (v) => wxRampColor(v, WX_CLOUD_STOPS), format: (v) => `${Math.round(v)}%`,
    legend: { gradient: wxRampGradient(WX_CLOUD_STOPS), ticks: ["0%", "25%", "50%", "75%", "100%"] },
  },
  midcloud: {
    title: "Cobertura de nuvens média", unit: "%", level: "média",
    value: (p) => Number(p.coverMid), top: (p) => Number(p.cloudTopMidFl),
    color: (v) => wxRampColor(v, WX_CLOUD_STOPS), format: (v) => `${Math.round(v)}%`,
    legend: { gradient: wxRampGradient(WX_CLOUD_STOPS), ticks: ["0%", "25%", "50%", "75%", "100%"] },
  },
  lowcloud: {
    title: "Cobertura de nuvens baixa", unit: "%", level: "baixa",
    value: (p) => Number(p.coverLow), top: (p) => Number(p.cloudTopLowFl),
    color: (v) => wxRampColor(v, WX_CLOUD_STOPS), format: (v) => `${Math.round(v)}%`,
    legend: { gradient: wxRampGradient(WX_CLOUD_STOPS), ticks: ["0%", "25%", "50%", "75%", "100%"] },
  },
};

const WX_VALUE_LAYERS = ["visibility", "tropopause", "isa", "mslp", "jetstream",
  "cloudcover", "highcloud", "midcloud", "lowcloud", "windbarbs"];

function planLayerDef(id) {
  return PLAN_LAYER_DEFS.find((d) => d.id === id) ||
    PLAN_WEATHER_DEFS.find((d) => d.id === id && d.available) || null;
}

function planMapPrefsFromStorage() {
  try {
    const raw = localStorage.getItem(PLAN_MAP_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch (e) { return null; }
}

const planLayerManager = {
  uiReady: false,
  mounted: false,
  map: null,
  canvas: null,
  groups: {},
  listeners: [],
  handlers: { filter: {}, weather: {} },
  persistTimer: null,
  prefs: (() => {
    const layers = {};
    PLAN_LAYER_DEFS.forEach((def) => {
      layers[def.id] = def.kind !== "unavailable" && def.on === true;
    });
    // Camadas meteorológicas começam desligadas: evita tráfego de rede e
    // rendeu o mapa somente quando o usuário pedir cada fonte.
    PLAN_WEATHER_DEFS.filter((def) => def.available).forEach((def) => {
      layers[def.id] = false;
    });
    return {
      layers, filters: { airways: "all" }, theme: "light", cloudLevel: "midcloud",
      jetLevel: "250", showValues: false, valueLayer: "visibility",
    };
  })(),

  initUI() {
    if (this.uiReady) return;
    safeFeature("planMapToolbar", false, () => {
      this.uiReady = true;
      this.syncToolbar();
      this.renderWeatherPanel();
      const toolbar = $("plan-map-toolbar");
      if (toolbar) {
        toolbar.addEventListener("click", (ev) => {
          const btn = ev.target && ev.target.closest ? ev.target.closest("button[data-plan-layer]") : null;
          if (!btn || btn.disabled) return;
          const id = btn.getAttribute("data-plan-layer");
          const def = PLAN_LAYER_DEFS.find((d) => d.id === id);
          if (!def) return;
          if (def.kind === "theme") {
            this.setTheme(this.prefs.theme === "dark" ? "light" : "dark");
          } else {
            this.setEnabled(id, !this.prefs.layers[id]);
          }
        });
        toolbar.addEventListener("change", (ev) => {
          const sel = ev.target && ev.target.closest ? ev.target.closest("select[data-plan-filter]") : null;
          if (sel) this.setFilter(sel.getAttribute("data-plan-filter"), sel.value);
        });
      }
      const weatherHost = $("plan-weather-groups");
      if (weatherHost) {
        const toggle = (ev) => {
          const info = ev.target && ev.target.closest ? ev.target.closest("[data-wx-info]") : null;
          if (info) {
            const item = info.closest(".pm-weather-item");
            if (item) item.classList.toggle("is-expanded");
            return;
          }
          if (ev.target && ev.target.closest && ev.target.closest("[data-wx-control]")) return;
          const el = ev.target && ev.target.closest ? ev.target.closest("[data-weather-layer]") : null;
          if (!el || el.getAttribute("aria-disabled") === "true") return;
          const id = el.getAttribute("data-weather-layer");
          this.setEnabled(id, !this.prefs.layers[id]);
          if (CLOUD_LEVEL_IDS.includes(id) && this.prefs.layers[id]) this.setCloudLevel(id);
        };
        weatherHost.addEventListener("click", toggle);
        weatherHost.addEventListener("change", (ev) => {
          const sel = ev.target && ev.target.closest ? ev.target.closest("select[data-plan-cloud-level]") : null;
          if (sel) { this.setCloudLevel(sel.value); return; }
          const jet = ev.target && ev.target.closest ? ev.target.closest("select[data-plan-jet-level]") : null;
          if (jet) { this.setJetLevel(jet.value); return; }
          const values = ev.target && ev.target.closest ? ev.target.closest("input[data-plan-show-values]") : null;
          if (values) { this.setShowValues(values.checked); return; }
          const layer = ev.target && ev.target.closest ? ev.target.closest("select[data-plan-value-layer]") : null;
          if (layer) this.setValueLayer(layer.value);
        });
        weatherHost.addEventListener("keydown", (ev) => {
          if (ev.key !== "Enter" && ev.key !== " ") return;
          if (ev.target && ev.target.closest &&
              ev.target.closest("[data-wx-info], [data-wx-control]")) return;
          const el = ev.target && ev.target.closest ? ev.target.closest("[data-weather-layer]") : null;
          if (!el || el.getAttribute("aria-disabled") === "true") return;
          ev.preventDefault();
          toggle(ev);
        });
      }
      const rail = $("plan-weather-rail");
      if (rail) {
        rail.addEventListener("click", (ev) => {
          const btn = ev.target && ev.target.closest ? ev.target.closest("button[data-pm-panel]") : null;
          if (!btn) return;
          // O botão azul superior também fecha o painel de clima e abre o
          // seletor de mapa base (mesmo componente da tela Mapa).
          if (btn.hasAttribute("data-basemap-anchor")) {
            this.showWeatherPanel(false);
            openBasemapSelector(btn, routeMap);
            return;
          }
          this.showWeatherPanel(btn.getAttribute("data-pm-panel") === "layers");
        });
      }
      const close = $("plan-weather-close");
      if (close) close.addEventListener("click", () => this.showWeatherPanel(false));
      this.applyTheme(this.prefs.theme);
      return true;
    }, "Barra de camadas indisponível");
  },

  syncToolbar() {
    const host = $("plan-map-toolbar");
    if (!host) return;
    host.innerHTML = PLAN_LAYER_DEFS.map((def) => {
      const on = !!this.prefs.layers[def.id];
      const disabled = def.kind === "unavailable" ? "disabled" : "";
      const title = def.unavailable || (def.kind === "theme"
        ? "Alternar tema claro/escuro" : `Alternar ${def.label}`);
      const pressed = def.kind === "theme" ? "" : `aria-pressed="${on}"`;
      const chip = `<button type="button" class="pm-chip${on ? " on" : ""}" ` +
        `data-plan-layer="${def.id}" ${pressed} ${disabled} title="${escHtml(title)}">` +
        `${pmIcon(def.icon, 14)}<span>${escHtml(def.label)}</span></button>`;
      if (!def.filter) return chip;
      const options = ["high", "low", "all"].map((value) =>
        `<option value="${value}">${value === "high" ? "High" : value === "low" ? "Low" : "All"}</option>`).join("");
      // Mesmo grupo flex mantém chip + select na mesma linha da barra.
      return `<span class="pm-filter-group">${chip}` +
        `<select class="pm-select" data-plan-filter="${def.filter}" ` +
        `aria-label="Filtro de aerovias">${options}</select></span>`;
    }).join("");
    const sel = host.querySelector("select[data-plan-filter='airways']");
    if (sel) sel.value = this.prefs.filters.airways || "all";
  },

  renderWeatherPanel() {
    const host = $("plan-weather-groups");
    if (!host) return;
    const infoSvg = `<svg width="12" height="12" viewBox="0 0 12 12" fill="none" ` +
      `stroke="currentColor" stroke-width="1" aria-hidden="true">` +
      `<circle cx="6" cy="6" r="5"/><text x="6" y="8.5" text-anchor="middle" ` +
      `font-size="7" font-family="sans-serif" stroke="none" fill="currentColor">i</text></svg>`;
    const levelOptions = CLOUD_LEVEL_IDS.map((id) => {
      const label = id === "lowcloud" ? "Baixo" : id === "midcloud" ? "Médio" : "Alto";
      return `<option value="${id}">${label}</option>`;
    }).join("");
    const valueOptions = WX_VALUE_LAYERS.map((id) => {
      const def = planLayerDef(id);
      return `<option value="${id}">${escHtml(def ? def.label : id)}</option>`;
    }).join("");
    const controls =
      `<section class="pm-cloud-control" aria-label="Cobertura de nuvens (%)">` +
        `<div class="pm-cloud-control__title">Cobertura de nuvens (%)</div>` +
        `<div class="pm-cloud-control__row"><label for="plan-cloud-level">Nível</label>` +
        `<select id="plan-cloud-level" class="pm-select pm-select--cloud" data-plan-cloud-level ` +
          `data-wx-control aria-label="Nível das nuvens">${levelOptions}</select></div>` +
        `<div class="pm-cloud-legend" aria-hidden="true"><span>0%</span>` +
        `<span class="pm-cloud-legend__ramp"></span><span>100%</span></div>` +
        `<p class="pm-cloud-hint">Clique no mapa para ver todos os valores ativos naquele ponto.</p>` +
      `</section>` +
      `<section class="pm-cloud-control" aria-label="Mostrar valores no mapa">` +
        `<div class="pm-cloud-control__title">Mostrar valores</div>` +
        `<div class="pm-cloud-control__row"><label for="plan-show-values">Ativar números</label>` +
        `<input id="plan-show-values" type="checkbox" data-plan-show-values data-wx-control></div>` +
        `<div class="pm-cloud-control__row"><label for="plan-value-layer">Camada</label>` +
        `<select id="plan-value-layer" class="pm-select pm-select--cloud" data-plan-value-layer ` +
          `data-wx-control aria-label="Camada que mostra números">${valueOptions}</select></div>` +
        `<p class="pm-cloud-hint">Desligado por padrão. Quando ativo, mostra uma camada em zoom alto, ` +
        `com colisão evitada em relação à rota e aos waypoints.</p>` +
      `</section>`;
    // Lista única: sem subtítulos, cadeados ou itens desabilitados.
    host.innerHTML = controls + `<div class="pm-weather-list">` + PLAN_WEATHER_DEFS.map((def) => {
      const title = `Fonte gratuita: ${def.source || "keyless"}. Clique para alternar.`;
      const levels = def.levels
        ? `<select class="pm-select pm-select--level" data-plan-jet-level data-wx-control ` +
          `aria-label="Nível do jet stream">` +
          def.levels.map((l) => `<option value="${l.id}">${escHtml(l.label)}</option>`).join("") +
          `</select>`
        : "";
      return `<div class="pm-weather-item is-toggle" data-weather-layer="${def.id}" ` +
        `role="button" tabindex="0" aria-pressed="false" title="${escHtml(title)}">` +
        `${pmIcon(def.icon, 15)}<span class="pm-weather-item__label">${escHtml(def.label)}</span>` +
        levels +
        `<button class="pm-weather-item__info" type="button" data-wx-info="${def.id}" ` +
          `aria-label="Explicação de ${escHtml(def.label)}" title="${escHtml(def.info || "")}">${infoSvg}</button>` +
        `<span class="pm-weather-item__state">${pmIcon("pending", 13)}</span>` +
        `<span class="pm-weather-item__desc">${escHtml(def.info || "")}</span></div>`;
    }).join("") + `</div>`;
    this.syncWeatherPanel();
  },

  syncWeatherPanel() {
    const levelSel = document.querySelector("#plan-weather-groups select[data-plan-cloud-level]");
    if (levelSel) levelSel.value = this.prefs.cloudLevel;
    const jetSel = document.querySelector("#plan-weather-groups select[data-plan-jet-level]");
    if (jetSel) jetSel.value = this.prefs.jetLevel || "250";
    const values = document.querySelector("#plan-weather-groups input[data-plan-show-values]");
    if (values) values.checked = !!this.prefs.showValues;
    const valueSel = document.querySelector("#plan-weather-groups select[data-plan-value-layer]");
    if (valueSel) valueSel.value = this.prefs.valueLayer || "visibility";
    PLAN_WEATHER_DEFS.forEach((def) => {
      const el = document.querySelector(`#plan-weather-groups [data-weather-layer="${def.id}"]`);
      if (!el || !def.available) return;
      const on = !!this.prefs.layers[def.id];
      el.classList.toggle("on", on);
      el.setAttribute("aria-pressed", String(on));
      const state = el.querySelector(".pm-weather-item__state");
      if (state) state.innerHTML = pmIcon(on ? "check" : "pending", 13);
    });
  },

  showWeatherPanel(show) {
    const panel = $("plan-weather-panel");
    if (!panel) return;
    panel.classList.toggle("hidden", !show);
    document.querySelectorAll("#plan-weather-rail [data-pm-panel]").forEach((btn) => {
      const active = show ? btn.getAttribute("data-pm-panel") === "layers"
        : btn.getAttribute("data-pm-panel") === "map";
      btn.setAttribute("aria-pressed", String(active));
    });
  },

  mount(map) {
    if (!map) return;
    if (this.map === map && this.mounted) return;
    this.unmount();
    this.map = map;
    safeFeature("planMapGroups", undefined, () => {
      this.canvas = L.canvas({ padding: 0.5 });
      PLAN_LAYER_DEFS.concat(PLAN_WEATHER_DEFS.filter((def) => def.available))
        .filter((def) => def.kind === "nav" || def.kind === "vector" || def.kind === "wx")
        .forEach((def) => {
          const group = L.layerGroup().addTo(map);
          group._pmRenderer = this.canvas;
          this.groups[def.id] = group;
        });
      const handler = () => safeFeature("planMapZoomGates", undefined, () => {
        PLAN_LAYER_DEFS.concat(PLAN_WEATHER_DEFS.filter((def) => def.available)).forEach((def) => {
          if (def.kind === "nav" || def.kind === "vector" || def.kind === "wx") this.applyLayer(def);
        });
        if (typeof planWeatherLayers !== "undefined") planWeatherLayers.onZoomEnd();
      }, "Filtro por zoom indisponível");
      map.on("zoomend", handler);
      this.listeners.push(["zoomend", handler]);
      this.mounted = true;
      PLAN_LAYER_DEFS.concat(PLAN_WEATHER_DEFS.filter((def) => def.available)).forEach((def) => {
        if (def.kind !== "theme" && def.kind !== "unavailable") this.applyLayer(def);
      });
      return true;
    }, "Grupos de camadas indisponíveis");
  },

  unmount() {
    this.listeners.forEach(([event, fn]) => {
      if (!this.map) return;
      try { this.map.off(event, fn); } catch (e) { /* mapa já removido */ }
    });
    this.listeners = [];
    Object.keys(this.groups).forEach((id) => {
      try { this.groups[id].clearLayers(); } catch (e) { /* ignore */ }
      if (this.map) { try { this.map.removeLayer(this.groups[id]); } catch (e) { /* ignore */ } }
    });
    this.groups = {};
    this.map = null;
    this.canvas = null;
    this.mounted = false;
  },

  group(id) { return this.groups[id] || null; },
  renderer() { return this.canvas; },

  applyLayer(def) {
    if (!this.map || !def) return;
    const enabled = !!this.prefs.layers[def.id];
    if (def.kind === "route") {
      if (!planLayer) return;
      if (enabled) { if (!this.map.hasLayer(planLayer)) planLayer.addTo(this.map); }
      else if (this.map.hasLayer(planLayer)) this.map.removeLayer(planLayer);
      return;
    }
    const group = this.groups[def.id];
    if (!group) return;
    const gated = !!def.minZoom && this.map.getZoom() < def.minZoom;
    const visible = enabled && !gated;
    if (visible) { if (!this.map.hasLayer(group)) group.addTo(this.map); }
    else if (this.map.hasLayer(group)) this.map.removeLayer(group);
  },

  isEnabled(id) { return !!this.prefs.layers[id]; },

  setEnabled(id, on) {
    const def = planLayerDef(id);
    if (!def || def.kind === "unavailable" || def.kind === "theme") return false;
    return safeFeature("planMapLayer:" + id, false, () => {
      this.prefs.layers[id] = !!on;
      this.applyLayer(def);
      this.syncChip(def);
      if (def.kind === "wx") {
        this.syncWeatherPanel();
        if (typeof planWeatherLayers !== "undefined") {
          if (on) planWeatherLayers.ensure(id);
          else planWeatherLayers.onLayerDisabled(id);
          planWeatherLayers.updateLegends();
          planWeatherLayers.refreshInspector();
        }
      }
      this.persist();
      return true;
    }, `Camada ${def.label} indisponível`);
  },

  syncChip(def) {
    const btn = document.querySelector(`#plan-map-toolbar [data-plan-layer="${def.id}"]`);
    if (!btn) return;
    const on = !!this.prefs.layers[def.id];
    btn.classList.toggle("on", on);
    if (def.kind !== "theme") btn.setAttribute("aria-pressed", String(on));
  },

  setFilter(name, value) {
    if (name !== "airways") return false;
    const next = ["high", "low", "all"].includes(value) ? value : "all";
    return safeFeature("planMapFilter:" + name, false, () => {
      this.prefs.filters[name] = next;
      const sel = document.querySelector(`#plan-map-toolbar select[data-plan-filter="${name}"]`);
      if (sel) sel.value = next;
      const handler = this.handlers.filter[name];
      if (typeof handler === "function") handler(next);
      this.persist();
      return true;
    }, `Filtro ${name} indisponível`);
  },

  setCloudLevel(id) {
    const next = CLOUD_LEVEL_IDS.includes(id) ? id : "midcloud";
    return safeFeature("planCloudLevel", false, () => {
      this.prefs.cloudLevel = next;
      CLOUD_LEVEL_IDS.forEach((level) => {
        const on = level === next;
        if (this.prefs.layers[level] !== on) this.setEnabled(level, on);
      });
      this.syncWeatherPanel();
      if (typeof planWeatherLayers !== "undefined" && planWeatherLayers.fields) {
        planWeatherLayers.renderFields();
      }
      this.persist();
      return true;
    }, "Seletor de nível de nuvens indisponível");
  },

  setJetLevel(level) {
    const next = level === "300" ? "300" : "250";
    return safeFeature("planJetLevel", false, () => {
      this.prefs.jetLevel = next;
      this.syncWeatherPanel();
      if (typeof planWeatherLayers !== "undefined" && planWeatherLayers.fields) {
        planWeatherLayers.renderFields();
        planWeatherLayers.updateLegends();
        planWeatherLayers.refreshInspector();
      }
      this.persist();
      return true;
    }, "Seletor de nível do jet stream indisponível");
  },

  setShowValues(on) {
    return safeFeature("planShowValues", false, () => {
      this.prefs.showValues = !!on;
      this.syncWeatherPanel();
      if (typeof planWeatherLayers !== "undefined") planWeatherLayers.renderFields();
      this.persist();
      return true;
    }, "Alternador de valores indisponível");
  },

  setValueLayer(id) {
    const next = WX_VALUE_LAYERS.includes(id) ? id : "visibility";
    return safeFeature("planValueLayer", false, () => {
      this.prefs.valueLayer = next;
      this.syncWeatherPanel();
      if (typeof planWeatherLayers !== "undefined") planWeatherLayers.renderFields();
      this.persist();
      return true;
    }, "Seletor de camada com valores indisponível");
  },

  setTheme(theme) {
    const next = theme === "dark" ? "dark" : "light";
    return safeFeature("planMapTheme", false, () => {
      this.prefs.theme = next;
      this.applyTheme(next);
      this.persist();
      return true;
    }, "Tema do mapa indisponível");
  },

  applyTheme(theme) {
    const dark = theme === "dark";
    const screen = document.querySelector(".plan-screen");
    if (screen) {
      screen.classList.toggle("theme-dark", dark);
      screen.classList.toggle("theme-light", !dark);
    }
    const canvas = $("route-map");
    if (canvas) canvas.classList.toggle("theme-dark", dark);
    const chip = document.querySelector('#plan-map-toolbar [data-plan-layer="theme"]');
    if (chip) {
      chip.classList.toggle("on", dark);
      chip.setAttribute("aria-label", dark ? "Tema escuro ativo; alternar para claro" : "Tema claro ativo; alternar para escuro");
    }
  },

  applyPreferences(raw) {
    if (!raw || typeof raw !== "object") return;
    const layers = raw.layers || {};
    PLAN_LAYER_DEFS.concat(PLAN_WEATHER_DEFS.filter((def) => def.available)).forEach((def) => {
      if (def.kind === "unavailable") { this.prefs.layers[def.id] = false; return; }
      if (Object.prototype.hasOwnProperty.call(layers, def.id)) {
        this.prefs.layers[def.id] = !!layers[def.id];
      }
    });
    const filters = raw.filters || {};
    if (["high", "low", "all"].includes(filters.airways)) this.prefs.filters.airways = filters.airways;
    if (raw.theme === "dark" || raw.theme === "light") this.prefs.theme = raw.theme;
    if (CLOUD_LEVEL_IDS.includes(raw.cloudLevel)) this.prefs.cloudLevel = raw.cloudLevel;
    if (raw.jetLevel === "250" || raw.jetLevel === "300") this.prefs.jetLevel = raw.jetLevel;
    if (typeof raw.showValues === "boolean") this.prefs.showValues = raw.showValues;
    if (WX_VALUE_LAYERS.includes(raw.valueLayer)) this.prefs.valueLayer = raw.valueLayer;
    safeFeature("planMapPreferences", undefined, () => {
      this.syncToolbar();
      this.applyTheme(this.prefs.theme);
      if (this.map) {
        PLAN_LAYER_DEFS.concat(PLAN_WEATHER_DEFS.filter((def) => def.available)).forEach((def) => {
          if (def.kind !== "theme" && def.kind !== "unavailable") this.applyLayer(def);
        });
      }
      this.syncWeatherPanel();
      if (typeof planWeatherLayers !== "undefined") {
        planWeatherLayers.restoreEnabled();
        planWeatherLayers.updateLegends();
        planWeatherLayers.refreshInspector();
      }
      return true;
    }, "Preferências de camadas indisponíveis");
  },

  persist() {
    const prefs = {
      layers: Object.assign({}, this.prefs.layers),
      filters: Object.assign({}, this.prefs.filters),
      theme: this.prefs.theme,
      cloudLevel: this.prefs.cloudLevel,
      jetLevel: this.prefs.jetLevel,
      showValues: this.prefs.showValues,
      valueLayer: this.prefs.valueLayer,
    };
    try { localStorage.setItem(PLAN_MAP_STORAGE_KEY, JSON.stringify(prefs)); } catch (e) { /* ignore */ }
    // Vários toggles em sequência não podem salvar snapshots antigos por fora de ordem.
    clearTimeout(this.persistTimer);
    this.persistTimer = setTimeout(() => {
      this.persistTimer = null;
      api("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ map: { plan: prefs } }),
      }).catch(() => {});
    }, 250);
  },
};

// ---------- Navdata geográfica no mapa do plano ----------
// Consome o mesmo /api/navdata/geo da aba #mapa, mas grava nos grupos do
// planLayerManager. Os grupos não são recriados a cada pan/zoom: apenas seu
// conteúdo é atualizado, sempre com o renderer Canvas compartilhado.
const planNavLayers = {
  NAV_LAYERS: ["airports", "navaids", "fixes", "airways"],
  map: null,
  attached: false,
  timer: null,
  seq: 0,
  lastData: null,
  handlers: [],
  // Cache pequeno por viewport: evita reconsultar o mesmo bbox ao alternar
  // filtros ou voltar de um zoom. O backend mantém outro cache LRU.
  viewportCache: new Map(),

  attach(map) {
    if (!map) return;
    if (this.attached && this.map === map) return;
    this.detach();
    this.map = map;
    this.attached = true;
    const onChange = () => this.schedule();
    this.handlers = [["moveend", onChange], ["zoomend", onChange]];
    this.handlers.forEach(([event, fn]) => { try { map.on(event, fn); } catch (e) {} });
    planLayerManager.handlers.filter.airways = (value) => this.applyAirwayFilter(value);
    this.schedule();
  },

  detach() {
    clearTimeout(this.timer);
    this.timer = null;
    this.handlers.forEach(([event, fn]) => {
      if (!this.map) return;
      try { this.map.off(event, fn); } catch (e) {}
    });
    this.handlers = [];
    if (planLayerManager.handlers.filter.airways) planLayerManager.handlers.filter.airways = null;
    this.attached = false;
    this.map = null;
    this.seq += 1;
  },

  schedule() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.refresh(), 250);
  },

  bboxFor(map) {
    const b = map.getBounds();
    let west = Number(b.getWest()), east = Number(b.getEast());
    if (!isFinite(west) || !isFinite(east)) return "-180,-90,180,90";
    if (west > east) { west = -180; east = 180; }
    return [west, b.getSouth(), east, b.getNorth()]
      .map((n) => Number(n).toFixed(4)).join(",");
  },

  async refresh() {
    const map = this.map;
    if (!map || !this.attached) return;
    const seq = ++this.seq;
    const bbox = this.bboxFor(map);
    const zoom = Math.round(map.getZoom() * 100) / 100;
    // O zoom faz parte da chave: os gates de camadas mudam com ele.
    const cacheKey = `${bbox}|${zoom}`;
    const cached = this.viewportCache.get(cacheKey);
    if (cached) {
      this.lastData = cached;
      safeFeature("planNavRender", undefined, () => {
        this.render(this.lastData, zoom);
        return true;
      }, "Camadas de navegação indisponíveis no mapa do plano");
      clearFeatureWarning("planNavGeo");
      return;
    }
    try {
      const data = await api(
        `/api/navdata/geo?bbox=${bbox}&zoom=${zoom}&layers=${this.NAV_LAYERS.join(",")}`
      );
      if (seq !== this.seq || !this.attached) return;
      this.lastData = data || null;
      if (data && this.lastData.layers) {
        this.viewportCache.delete(cacheKey);
        this.viewportCache.set(cacheKey, data);
        while (this.viewportCache.size > 16) {
          this.viewportCache.delete(this.viewportCache.keys().next().value);
        }
      }
      safeFeature("planNavRender", undefined, () => {
        this.render(this.lastData, zoom);
        return true;
      }, "Camadas de navegação indisponíveis no mapa do plano");
      clearFeatureWarning("planNavGeo");
    } catch (e) {
      // API fora do ar: mantém o último desenho e sinaliza a degradação com
      // texto completo (o aviso não é mais cortado no topo do mapa).
      setFeatureWarning(
        "planNavGeo",
        "Dados de navegação indisponíveis no mapa do plano. " +
        "A API não respondeu; os últimos dados desenhados foram mantidos. " +
        "Tente novamente em instantes."
      );
    }
  },

  applyAirwayFilter(value) {
    const filter = ["high", "low", "all"].includes(value) ? value : "all";
    if (!this.lastData || !this.attached) return;
    safeFeature("planNavAirwayFilter", undefined, () => {
      this.renderAirways(this.lastData.layers && this.lastData.layers.airways, filter);
      return true;
    }, "Filtro de aerovias indisponível no mapa do plano");
  },

  near(features, center, max) {
    const list = (Array.isArray(features) ? features : []).slice();
    const clat = center ? center.lat : 0;
    const clon = center ? center.lng : 0;
    const ll = (f) => [Number(f.lat != null ? f.lat : f.lat1), Number(f.lon != null ? f.lon : f.lon1)];
    list.sort((a, b) => {
      const [alat, alon] = ll(a);
      const [blat, blon] = ll(b);
      const k = Math.cos(clat * Math.PI / 180);
      const da = Math.pow((alon - clon) * k, 2) + Math.pow(alat - clat, 2);
      const db = Math.pow((blon - clon) * k, 2) + Math.pow(blat - clat, 2);
      return da - db;
    });
    return list.slice(0, max);
  },

  label(marker, text, zoom, minZoom, max) {
    if (zoom < minZoom) return;
    const items = this.near([{ lat: marker.getLatLng().lat, lon: marker.getLatLng().lng, id: text }],
      this.map ? this.map.getCenter() : null, max);
    if (!items.length) return;
    marker.bindTooltip(String(text || ""), {
      permanent: true, direction: "top", offset: [0, -3],
      className: "plan-nav-tip", interactive: false,
    });
  },

  render(data, zoom) {
    const groups = planLayerManager.groups;
    ["airports", "navaids", "ndb", "fixes", "airways"].forEach((id) => {
      if (groups[id]) groups[id].clearLayers();
    });
    if (!data || !data.layers) return;
    const layers = data.layers;
    const center = this.map ? this.map.getCenter() : null;
    const renderer = planLayerManager.renderer();
    const filter = (planLayerManager.prefs.filters && planLayerManager.prefs.filters.airways) || "all";

    const airports = layers.airports && !layers.airports.gated ? layers.airports.features : [];
    const airportLabels = zoom >= 9 ? this.near(airports, center, 24) : [];
    const airportLabelIds = new Set(airportLabels.map((f) => f.id));
    (airports || []).forEach((f) => {
      if (!isFinite(Number(f.lat)) || !isFinite(Number(f.lon))) return;
      const m = L.circleMarker([Number(f.lat), Number(f.lon)], {
        radius: 5, color: "#2b6cb0", weight: 1.6,
        fillColor: "#9cc8ee", fillOpacity: 0.45, renderer,
      });
      m.bindPopup(`<b>${escHtml(String(f.id || ""))}</b>` +
        `${f.name ? "<br>" + escHtml(String(f.name)) : ""}` +
        `<br>${fmt(f.elev, 0)} ft · ${f.rwys || 0} pista(s)`);
      if (airportLabelIds.has(f.id)) this.label(m, f.id, zoom, 9, 24);
      if (groups.airports) groups.airports.addLayer(m);
    });

    const navaids = layers.navaids && !layers.navaids.gated ? layers.navaids.features : [];
    const vor = navaids.filter((f) => /^VOR/i.test(String(f.type || "")));
    const ndb = navaids.filter((f) => /^NDB/i.test(String(f.type || "")));
    const vorLabels = zoom >= 10 ? this.near(vor, center, 32) : [];
    const ndbLabels = zoom >= 10 ? this.near(ndb, center, 24) : [];
    const vorLabelIds = new Set(vorLabels.map((f) => f.id));
    const ndbLabelIds = new Set(ndbLabels.map((f) => f.id));
    vor.forEach((f) => {
      if (!isFinite(Number(f.lat)) || !isFinite(Number(f.lon))) return;
      const m = L.circleMarker([Number(f.lat), Number(f.lon)], {
        radius: 3.6, color: "#2b6cb0", weight: 1.4,
        fillColor: "#dbeafe", fillOpacity: 0.5, renderer,
      });
      m.bindPopup(`<b>VOR ${escHtml(String(f.id || ""))}</b>` +
        `${f.name ? "<br>" + escHtml(String(f.name)) : ""}` +
        `${f.freq ? "<br>" + escHtml(String(f.freq)) : ""}`);
      if (vorLabelIds.has(f.id)) this.label(m, f.id, zoom, 10, 32);
      if (groups.navaids) groups.navaids.addLayer(m);
    });
    ndb.forEach((f) => {
      if (!isFinite(Number(f.lat)) || !isFinite(Number(f.lon))) return;
      const m = L.circleMarker([Number(f.lat), Number(f.lon)], {
        radius: 3.6, color: "#8a5a2b", weight: 1.4,
        fillColor: "#fde3bd", fillOpacity: 0.55, renderer,
      });
      m.bindPopup(`<b>NDB ${escHtml(String(f.id || ""))}</b>` +
        `${f.name ? "<br>" + escHtml(String(f.name)) : ""}` +
        `${f.freq ? "<br>" + escHtml(String(f.freq)) : ""}`);
      if (ndbLabelIds.has(f.id)) this.label(m, f.id, zoom, 10, 24);
      if (groups.ndb) groups.ndb.addLayer(m);
    });

    const fixes = layers.fixes && !layers.fixes.gated ? layers.fixes.features : [];
    const fixLabels = zoom >= 12 ? this.near(fixes, center, 48) : [];
    const fixLabelIds = new Set(fixLabels.map((f) => f.id));
    fixes.forEach((f) => {
      if (!isFinite(Number(f.lat)) || !isFinite(Number(f.lon))) return;
      const m = L.circleMarker([Number(f.lat), Number(f.lon)], {
        radius: 2.2, color: "#4a5c70", weight: 1,
        fillColor: "#8fa3b8", fillOpacity: 0.7, renderer,
      });
      m.bindPopup(`<b>FIX ${escHtml(String(f.id || ""))}</b>` +
        `${f.name && f.name !== f.id ? "<br>" + escHtml(String(f.name)) : ""}`);
      if (fixLabelIds.has(f.id)) this.label(m, f.id, zoom, 12, 48);
      if (groups.fixes) groups.fixes.addLayer(m);
    });

    this.renderAirways(layers.airways, filter);
    // ETOPS reusa os aeroportos deste mesmo payload.
    if (typeof planRouteExtras !== "undefined" && planRouteExtras.attached) {
      safeFeature("planEtopsRefresh", undefined, () => {
        planRouteExtras.renderEtops();
        return true;
      }, "ETOPS indisponível no mapa do plano");
    }
  },

  segmentAngle(f, readable) {
    const lat1 = Number(f.lat1), lon1 = Number(f.lon1);
    const lat2 = Number(f.lat2), lon2 = Number(f.lon2);
    const meanLat = (lat1 + lat2) / 2;
    const dx = (lon2 - lon1) * Math.cos(meanLat * Math.PI / 180);
    const dy = lat2 - lat1;
    let angle = Math.atan2(-dy, dx) * 180 / Math.PI;
    if (readable) {
      if (angle > 90) angle -= 180;
      if (angle < -90) angle += 180;
    }
    return angle;
  },

  pointAt(f, t) {
    return [
      Number(f.lat1) + (Number(f.lat2) - Number(f.lat1)) * t,
      Number(f.lon1) + (Number(f.lon2) - Number(f.lon1)) * t,
    ];
  },

  renderAirways(layer, filter) {
    const group = planLayerManager.groups.airways;
    if (!group) return;
    group.clearLayers();
    if (!layer || layer.gated || !Array.isArray(layer.features)) return;
    const renderer = planLayerManager.renderer();
    const zoom = this.map ? this.map.getZoom() : 0;
    const visible = layer.features.filter((f) => {
      const high = !!f.high;
      if (filter === "high" && !high) return false;
      if (filter === "low" && high) return false;
      return [f.lat1, f.lon1, f.lat2, f.lon2].every((n) => isFinite(Number(n)));
    });
    // Declutter: rótulos/setas apenas em zoom adequado e nos segmentos mais
    // próximos do centro; cada aerovia recebe no máximo um rótulo.
    const decorated = zoom >= 7 ? this.near(visible, this.map.getCenter(), zoom >= 10 ? 80 : 40) : [];
    const labelled = new Set();
    visible.forEach((f) => {
      const high = !!f.high;
      const line = L.polyline(
        [[Number(f.lat1), Number(f.lon1)], [Number(f.lat2), Number(f.lon2)]],
        {
          color: high ? "#6f8fc9" : "#8497ad", weight: high ? 1.6 : 1.2,
          opacity: 0.68, renderer,
        }
      );
      line.bindTooltip(
        `<b>${escHtml(String(f.airway || ""))}</b><br>FL${pad3(f.min_fl)}–FL${pad3(f.max_fl)}` +
          `${high ? " · alta" : " · baixa"}` +
          `<br>${escHtml(String(f.fix1 || ""))} &rarr; ${escHtml(String(f.fix2 || ""))}` +
          `<br>${f.direction === "one-way" ? "Sentido único" : "Bidirecional"}`,
        { className: "plan-nav-tip", sticky: true }
      );
      group.addLayer(line);
    });
    decorated.forEach((f) => {
      const high = !!f.high;
      const name = String(f.airway || "");
      const readable = this.segmentAngle(f, true);
      const arrow = this.segmentAngle(f, false);
      if (name && !labelled.has(name)) {
        labelled.add(name);
        const labelIcon = L.divIcon({
          className: "plan-aw-rot",
          html: `<span style="transform:translate(-50%,-50%) rotate(${readable.toFixed(1)}deg)">${escHtml(name)}</span>`,
          iconSize: [0, 0], iconAnchor: [0, 0],
        });
        L.marker(this.pointAt(f, 0.34), { icon: labelIcon, interactive: false }).addTo(group);
      }
      const arrowIcon = L.divIcon({
        className: "plan-aw-arrow",
        html: `<span style="transform:rotate(${arrow.toFixed(1)}deg)">` +
          `<svg width="14" height="14" viewBox="0 0 14 14" fill="none" ` +
          `stroke="${high ? "#476caa" : "#5d7289"}" stroke-width="2" ` +
          `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">` +
          `<path d="M2 7h8M7 3l4 4-4 4"/></svg></span>`,
        iconSize: [14, 14], iconAnchor: [7, 7],
      });
      L.marker(this.pointAt(f, 0.68), { icon: arrowIcon, interactive: false }).addTo(group);
    });
  },
};

// ---------- FIR/UIR: GeoJSON local, carregado uma única vez ----------
const planAirspaceLayers = {
  map: null,
  attached: false,
  loading: null,
  loaded: false,

  attach(map) {
    if (!map) return;
    this.map = map;
    this.attached = true;
    this.load();
  },

  detach() {
    this.attached = false;
    this.map = null;
  },

  load() {
    if (this.loading) return this.loading;
    this.loading = fetch("data/fir-uir.json")
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((geojson) => {
        if (!this.attached || !this.map) return;
        safeFeature("planAirspace", undefined, () => {
          const renderer = planLayerManager.renderer();
          const features = Array.isArray(geojson.features) ? geojson.features : [];
          const split = (wanted) => ({
            type: "FeatureCollection",
            features: features.filter((f) => wanted.includes(String(f.properties?.UL_VISIBLE || ""))),
          });
          const tooltip = (p) =>
            `<b>${escHtml(String(p.AV_AIRSPAC || ""))}</b><br>${escHtml(String(p.AV_NAME || ""))}` +
            `<br>FL${pad3(p.MIN_FLIGHT)}–FL${pad3(p.MAX_FLIGHT)}`;
          const build = (group, collection, style) => {
            if (!group) return;
            group.clearLayers();
            L.geoJSON(collection, {
              renderer,
              style,
              onEachFeature: (feature, layer) => {
                layer.bindTooltip(tooltip(feature.properties || {}), {
                  className: "plan-nav-tip", sticky: true,
                });
              },
            }).addTo(group);
          };
          build(planLayerManager.group("fir"), split(["lower", "both"]), {
            color: "#2b6cb0", weight: 1, opacity: 0.7,
            fillColor: "#6fa8dc", fillOpacity: 0.1,
          });
          build(planLayerManager.group("uir"), split(["upper", "both"]), {
            color: "#6b5b95", weight: 1, opacity: 0.6,
            fillColor: "#a78bfa", fillOpacity: 0.07, dashArray: "5 4",
          });
          clearFeatureWarning("planAirspace");
          return true;
        }, "Camadas FIR/UIR indisponíveis no mapa do plano");
        this.loaded = true;
      })
      .catch(() => {
        setFeatureWarning("planAirspace", "Camadas FIR/UIR indisponíveis no mapa do plano");
        this.loading = null;
      });
    return this.loading;
  },
};

// ---------- ETOPS e SID/STAR derivados de dados já existentes ----------
const planRouteExtras = {
  map: null,
  attached: false,
  plan: null,
  seq: 0,
  procCache: new Map(),

  attach(map) { this.map = map; this.attached = true; },
  detach() { this.attached = false; this.map = null; this.seq += 1; },

  render(plan) {
    this.plan = plan || null;
    this.renderEtops();
    this.renderProcedures();
  },

  renderEtops() {
    const group = planLayerManager.group("etops");
    if (!group) return;
    group.clearLayers();
    const plan = this.plan;
    if (!plan || !this.map) return;
    const pts = routePointsBasicFromPlan(plan);
    if (pts.length < 2) return;
    const airports = (planNavLayers.lastData && planNavLayers.lastData.layers &&
      planNavLayers.lastData.layers.airports && planNavLayers.lastData.layers.airports.features) || [];
    if (!airports.length) return;
    const mid = pts[Math.floor(pts.length / 2)];
    const cos = Math.cos(mid.lat * Math.PI / 180);
    const nearby = airports
      .filter((a) => a.id !== plan.dep && a.id !== plan.arr && (a.rwys || 0) > 0 &&
        isFiniteCoord(a.lat, a.lon))
      .map((a) => ({ a, d: Math.pow((a.lon - mid.lon) * cos, 2) + Math.pow(a.lat - mid.lat, 2) }))
      .sort((x, y) => x.d - y.d)
      .slice(0, 2);
    const perfTas = (typeof cfgState !== "undefined" && cfgState.aircraft && cfgState.aircraft.cruise_tas_kt) || 0;
    const tas = Number(plan.cruise_tas_kt || perfTas || 450) || 450;
    const renderer = planLayerManager.renderer();
    nearby.forEach(({ a }) => {
      [60, 120].forEach((minutes) => {
        L.circle([Number(a.lat), Number(a.lon)], {
          radius: (minutes / 60) * tas * 1852,
          color: "#7b8794", weight: 1.2, opacity: 0.75,
          fill: false, dashArray: "4 5", renderer,
        }).bindTooltip(
          `ETOPS ${minutes} min · ${escHtml(String(a.id || ""))}`,
          { className: "plan-nav-tip", sticky: true }
        ).addTo(group);
      });
    });
    clearFeatureWarning("planEtops");
  },

  async renderProcedures() {
    const group = planLayerManager.group("procedures");
    if (!group) return;
    group.clearLayers();
    const plan = this.plan;
    if (!plan || !this.map) return;
    const seq = ++this.seq;
    const jobs = [];
    if (/^[A-Z0-9]{3,4}$/.test(String(plan.dep || ""))) {
      const saida = plan.saida || {};
      jobs.push({ icao: plan.dep, kind: "sid", ident: saida.sidIdent, rwy: saida.pista });
    }
    if (/^[A-Z0-9]{3,4}$/.test(String(plan.arr || ""))) {
      const chegada = plan.chegada || {};
      jobs.push({ icao: plan.arr, kind: "star", ident: chegada.starIdent, rwy: chegada.pista });
    }
    if (!jobs.length) return;
    const results = await Promise.all(jobs.map(async (job) => {
      // Cacheia a promise: renders concorrentes compartilham a mesma requisição.
      let pending = this.procCache.get(job.icao);
      if (!pending) {
        pending = api(`/api/procedures?icao=${encodeURIComponent(job.icao)}`)
          .catch(() => null);
        this.procCache.set(job.icao, pending);
      }
      const data = await pending;
      return Object.assign({}, job, { data });
    }));
    if (seq !== this.seq || !this.attached) return;
    safeFeature("planProcedures", undefined, () => {
      results.forEach((result) => {
        if (!result || !result.data || !result.data.found) return;
        const list = result.kind === "sid" ? (result.data.sids || []) : (result.data.stars || []);
        const byIdent = result.ident
          ? list.find((p) => normIdent(p.ident) === normIdent(result.ident)) : null;
        const chosen = (byIdent && result.rwy && byIdent.runway === result.rwy ? byIdent : null) ||
          byIdent ||
          list.find((p) => !result.rwy || p.runway === result.rwy) ||
          list[0];
        if (!chosen) return;
        const coords = (chosen.fixes || [])
          .filter((f) => isFiniteCoord(f.lat, f.lon))
          .map((f) => [Number(f.lat), Number(f.lon)]);
        if (coords.length < 2) return;
        L.polyline(coords, {
          color: result.kind === "sid" ? "#2dd4bf" : "#f0a35e",
          weight: 1.8, opacity: 0.8,
          dashArray: result.kind === "star" ? "5 3" : undefined,
          renderer: planLayerManager.renderer(),
        }).bindTooltip(
          `<b>${result.kind.toUpperCase()} ${escHtml(String(chosen.ident || ""))}</b>` +
            `${chosen.transition ? "<br>" + escHtml(String(chosen.transition)) : ""}` +
            `${chosen.runway ? "<br>Rwy " + escHtml(String(chosen.runway)) : ""}`,
          { className: "plan-nav-tip", sticky: true }
        ).addTo(group);
      });
      clearFeatureWarning("planProcedures");
      return true;
    }, "Procedimentos SID/STAR indisponíveis no mapa do plano");
  },
};

// ---------- Etapa 7: camadas meteorológicas gratuitas no mapa do plano ----------
// Toda fonte é keyless e passa por /api/plan-weather/* (proxy + cache no sudo
// servidor), de modo que o navegador nunca depende de CORS de terceiros e uma
// falha de rede nunca derruba o mapa.
const planWeatherLayers = {
  map: null,
  attached: false,
  seq: 0,
  windTimer: null,
  radarLayer: null,
  reflectLayer: null,
  data: { radar: null, significant: null, tfr: null },
  pending: {},
  winds: [],
  fields: null,
  fieldsBbox: "",
  fieldsDirty: false,
  cloudHeat: {},
  fieldHeat: {},
  convectiveItems: [],
  fieldTimer: null,
  fieldSeq: 0,
  attributionAdded: false,
  lastBbox: "",
  lastPolyBbox: "",
  moveHandler: null,
  clickHandler: null,
  hoverHandler: null,
  inspectLatLng: null,
  hoverLatLng: null,
  hoverAt: 0,
  legendCollapsed: false,
  metarTimer: null,
  metarRetries: 0,

  attach(map) {
    if (!map) return;
    if (this.attached && this.map === map) return;
    this.detach();
    this.map = map;
    this.attached = true;
    this.moveHandler = () => this.onMoveEnd();
    this.clickHandler = (ev) => this.inspectClick(ev);
    this.hoverHandler = (ev) => this.inspectHover(ev);
    map.on("moveend", this.moveHandler);
    map.on("click", this.clickHandler);
    map.on("mousemove", this.hoverHandler);
    this.ensureAttribution();
    this.updateLegends();
    this.ensureInspector();
  },

  ensureAttribution() {
    if (!this.map || !this.map.attributionControl || this.attributionAdded) return;
    this.map.attributionControl.addAttribution("Dados: Open-Meteo (CC BY 4.0), AWC/NOAA");
    this.attributionAdded = true;
  },

  detach() {
    if (this.map) {
      if (this.moveHandler) { try { this.map.off("moveend", this.moveHandler); } catch (e) { /* ignore */ } }
      if (this.clickHandler) { try { this.map.off("click", this.clickHandler); } catch (e) { /* ignore */ } }
      if (this.hoverHandler) { try { this.map.off("mousemove", this.hoverHandler); } catch (e) { /* ignore */ } }
    }
    this.moveHandler = null;
    this.clickHandler = null;
    this.hoverHandler = null;
    if (this.inspectPopup) { try { this.map && this.map.removeLayer(this.inspectPopup); } catch (e) { /* ignore */ } }
    if (this.inspectTip) { try { this.map && this.map.removeLayer(this.inspectTip); } catch (e) { /* ignore */ } }
    this.inspectPopup = null;
    this.inspectTip = null;
    this.inspectLatLng = null;
    this.hoverLatLng = null;
    clearTimeout(this.windTimer);
    this.windTimer = null;
    clearTimeout(this.fieldTimer);
    this.fieldTimer = null;
    clearTimeout(this.metarTimer);
    this.metarTimer = null;
    this.metarRetries = 0;
    this.attached = false;
    this.map = null;
    this.seq += 1;
    this.fieldSeq += 1;
    this.radarLayer = null;
    this.reflectLayer = null;
    this.winds = [];
    this.fields = null;
    this.fieldsBbox = "";
    this.fieldsDirty = false;
    this.cloudHeat = {};
    this.fieldHeat = {};
    this.convectiveItems = [];
    this.attributionAdded = false;
    this.pending = {};
    this.lastBbox = "";
    this.lastPolyBbox = "";
  },

  enabled(id) { return !!planLayerManager.prefs.layers[id]; },

  restoreEnabled() {
    if (!this.attached) return;
    PLAN_WEATHER_DEFS.filter((def) => def.available).forEach((def) => {
      if (this.enabled(def.id)) this.ensure(def.id);
    });
  },

  onZoomEnd() {
    if (!this.attached) return;
    if (this.enabled("windbarbs")) this.scheduleWind(true);
    if (this.anyFieldEnabled()) this.scheduleFields(true);
  },

  fieldLayerIds() {
    return ["jetstream", "cloudcover", "isa", "mslp", "tropopause",
      "visibility", "highcloud", "midcloud", "lowcloud"];
  },

  anyFieldEnabled() {
    return this.fieldLayerIds().some((id) => this.enabled(id));
  },

  // PAN/ZOOM: atualiza somente o conteúdo dos grupos já montados, nunca recria
  // os grupos. O guarda de bbox evita redesenho redundante no mesmo enquadramento.
  onMoveEnd() {
    if (!this.attached || !this.map) return;
    const b = this.map.getBounds();
    const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
      .map((n) => Number(n).toFixed(2)).join(",");
    if (bbox !== this.lastPolyBbox) {
      this.lastPolyBbox = bbox;
      const hasSig = (this.enabled("sigmet") || this.enabled("significant")) && this.data.significant;
      if (hasSig || (this.enabled("tfr") && this.data.tfr)) this.renderPolygons();
      if (this.enabled("convective") && this.data.significant) this.renderConvective();
      if (this.enabled("metar")) this.renderMetar();
    }
    if (this.enabled("windbarbs")) this.scheduleWind(false);
    if (this.anyFieldEnabled()) this.scheduleFields(false);
    this.updateLegends();
    this.refreshInspector();
  },

  clearRadar() {
    if (!this.radarLayer) return;
    const group = planLayerManager.group("rainviewer");
    if (group) { try { group.removeLayer(this.radarLayer); } catch (e) { /* ignore */ } }
    this.radarLayer = null;
  },

  onLayerDisabled(id) {
    // O grupo é removido do mapa pelo gerenciador; aqui limpamos também o
    // conteúdo e o estado interno para que um novo "on" busque dados frescos.
    if (id === "rainviewer") { this.clearRadar(); return; }
    if (id === "windbarbs") {
      clearTimeout(this.windTimer);
      this.windTimer = null;
      const group = planLayerManager.group("windbarbs");
      if (group) group.clearLayers();
      this.winds = [];
      this.lastBbox = "";
      this.seq += 1;
      return;
    }
    if (id === "metar") {
      clearTimeout(this.metarTimer);
      this.metarTimer = null;
      this.metarRetries = 0;
      const group = planLayerManager.group("metar");
      if (group) group.clearLayers();
      return;
    }
    if (id === "reflectivity") {
      const group = planLayerManager.group("reflectivity");
      if (group && this.reflectLayer) { try { group.removeLayer(this.reflectLayer); } catch (e) {} }
      this.reflectLayer = null;
      return;
    }
    if (id === "turbulence" || id === "icing" || id === "convective") {
      const group = planLayerManager.group(id);
      if (group) group.clearLayers();
      if (id === "convective") this.convectiveItems = [];
      this.refreshInspector();
      return;
    }
    if (this.fieldLayerIds().includes(id)) {
      const group = planLayerManager.group(id);
      if (group) group.clearLayers();
      if (CLOUD_LEVEL_IDS.includes(id)) this.cloudHeat[id] = null;
      this.fieldHeat[id] = null;
      this.fieldsDirty = true;
      this.refreshInspector();
      return;
    }
    if (id === "tfr" || id === "significant" || id === "sigmet") this.renderPolygons();
  },

  async fetch(key, url) {
    if (this.data[key]) return this.data[key];
    if (this.pending[key]) return this.pending[key];
    this.pending[key] = api(url).catch(() => null);
    const value = await this.pending[key];
    delete this.pending[key];
    if (value && value.available !== false) this.data[key] = value;
    return value;
  },

  ensure(id) {
    if (!this.attached) return Promise.resolve(null);
    if (id === "rainviewer") return this.ensureRadar();
    if (id === "windbarbs") return this.scheduleWind(true);
    if (id === "tfr") return this.fetch("tfr", "/api/plan-weather/tfr").then((v) => {
      if (v) this.renderPolygons();
      return v;
    });
    if (id === "sigmet" || id === "significant") {
      return this.fetch("significant", "/api/plan-weather/significant").then((v) => {
        if (v) this.renderPolygons();
        return v;
      });
    }
    if (id === "turbulence" || id === "icing") {
      return this.fetch("gairmet", "/api/plan-weather/gairmet").then((v) => {
        if (v) this.renderHazards();
        return v;
      });
    }
    if (id === "convective") {
      return this.fetch("significant", "/api/plan-weather/significant").then((v) => {
        if (v) this.renderConvective();
        return v;
      });
    }
    if (id === "reflectivity") {
      return this.fetch("radar", "/api/plan-weather/radar").then((v) => {
        if (v) this.renderReflectivity(v);
        return v;
      });
    }
    if (this.fieldLayerIds().includes(id)) {
      this.fieldsDirty = true;
      return this.scheduleFields(true);
    }
    if (id === "metar") return this.renderMetar();
    return Promise.resolve(null);
  },

  async ensureRadar() {
    const data = await this.fetch("radar", "/api/plan-weather/radar");
    // Falha de rede: mantém o último quadro desenhado em vez de apagar o mapa.
    if (!data) return data;
    if (!this.attached || !this.enabled("rainviewer") || !data.frames || !data.frames.length) {
      this.clearRadar();
      return data;
    }
    safeFeature("planWeatherRadar", undefined, () => {
      const group = planLayerManager.group("rainviewer");
      if (!group || !this.map) return false;
      const frame = data.frames[data.frames.length - 1];
      if (!this.radarLayer) {
        this.radarLayer = L.tileLayer(
          `${data.host}${frame.path}/256/{z}/{x}/{y}/2/1_1.png`,
          // RainViewer público só vai até z7; acima disso o servidor devolve
          // "Zoom level not supported". maxNativeZoom faz o Leaflet ampliar z7.
          { attribution: "Radar: RainViewer", opacity: 0.55, maxZoom: 19, maxNativeZoom: 7, crossOrigin: true }
        );
        this.radarLayer.addTo(group);
      } else {
        this.radarLayer.setUrl(`${data.host}${frame.path}/256/{z}/{x}/{y}/2/1_1.png`);
      }
      return true;
    }, "Radar meteorológico indisponível no mapa do plano");
    return data;
  },

  inView(lat, lon) {
    if (!this.map) return false;
    const b = this.map.getBounds();
    return lat >= b.getSouth() - 2 && lat <= b.getNorth() + 2 &&
      lon >= b.getWest() - 3 && lon <= b.getEast() + 3;
  },

  coordInView(points) {
    if (!points || !points.length || !this.map) return false;
    if (this.inView(points[0][0], points[0][1])) return true;
    // Um polígono pode cruzar a área visível mesmo com poucos vértices dentro
    // (ex.: TFR simplificado). Compara a bbox do polígono com a do mapa.
    let south = 90, north = -90, west = 180, east = -180;
    for (const point of points) {
      const lat = Number(point && point[0]);
      const lon = Number(point && point[1]);
      if (!isFinite(lat) || !isFinite(lon)) continue;
      if (lat < south) south = lat;
      if (lat > north) north = lat;
      if (lon < west) west = lon;
      if (lon > east) east = lon;
    }
    if (south > north) return false;
    const b = this.map.getBounds();
    return south <= b.getNorth() + 1 && north >= b.getSouth() - 1 &&
      west <= b.getEast() + 2 && east >= b.getWest() - 2;
  },

  hazardColor(hazard) {
    const h = String(hazard || "");
    if (/TS|CONVECT/i.test(h)) return "#e11d48";
    if (/VA|ASH|VOLCAN/i.test(h)) return "#7c3aed";
    if (/TURB/i.test(h)) return "#d97706";
    if (/ICE|ICING|FZ/i.test(h)) return "#0891b2";
    if (/LLWS|WS/i.test(h)) return "#be123c";
    return "#b45309";
  },

  renderPolygons() {
    const sigGroup = planLayerManager.group("sigmet");
    const significantGroup = planLayerManager.group("significant");
    const tfrGroup = planLayerManager.group("tfr");
    if (!sigGroup && !significantGroup && !tfrGroup) return;
    safeFeature("planWeatherPolygons", undefined, () => {
      if (sigGroup) sigGroup.clearLayers();
      if (significantGroup) significantGroup.clearLayers();
      if (tfrGroup) tfrGroup.clearLayers();
      const sigData = this.data.significant;
      const items = (sigData && sigData.sigmet) || [];
      const showSig = this.enabled("sigmet");
      const showSignificant = this.enabled("significant");
      const airmetCount = (sigData && sigData.airmet && sigData.airmet.length) || 0;
      // "Clima Significativo" é a visão guarda-chuva: mostra os mesmos SIGMET
      // com tracejado âmbar e informa a contagem de AIRMET ativos. O feed
      // gratuito do aviationweather.gov não publica coordenadas para AIRMET,
      // então não há como posicioná-los no mapa sem inventar geografia.
      const addSig = (item, target, umbrella) => {
        if (!target || !this.coordInView(item.coords)) return;
        const color = umbrella ? "#d97706" : this.hazardColor(item.hazard);
        L.polygon(item.coords, {
          color, weight: umbrella ? 1.2 : 1.4, opacity: 0.85,
          dashArray: umbrella ? "5 4" : undefined,
          fillColor: color, fillOpacity: umbrella ? 0.06 : 0.12,
          renderer: planLayerManager.renderer(),
        }).bindTooltip(
          `<b>${umbrella ? "Clima significativo" : "SIGMET"} · ${escHtml(String(item.type || "SIGMET"))}</b>` +
            `${item.firName ? "<br>" + escHtml(String(item.firName)) : ""}` +
            `${item.hazard ? "<br>" + escHtml(String(item.hazard)) : ""}` +
            `${item.top ? "<br>Topo " + escHtml(String(item.top)) + " ft" : ""}` +
            (umbrella && airmetCount ? `<br>AIRMET ativos: ${airmetCount}` : ""),
          { className: "plan-nav-tip", sticky: true }
        ).addTo(target);
      };
      items.forEach((item) => {
        if (showSig) addSig(item, sigGroup, false);
        if (showSignificant) addSig(item, significantGroup, true);
      });
      if (showSignificant && sigData && sigData.airmet) {
        sigData.airmet.slice(0, 20).forEach((item) => {
          if (!item.coords || !item.coords.length) return;
          if (!this.coordInView(item.coords)) return;
          if (!significantGroup) return;
          L.circleMarker(item.coords[0], {
            radius: 6, color: "#d97706", weight: 1.4,
            fillColor: "#fde68a", fillOpacity: 0.6,
            renderer: planLayerManager.renderer(),
          }).bindTooltip(
            `<b>AIRMET ${escHtml(String(item.hazard || ""))}</b>` +
              `<br>Região ${escHtml(String(item.region || ""))}`,
            { className: "plan-nav-tip", sticky: true }
          ).addTo(significantGroup);
        });
      }
      const tfrData = this.data.tfr;
      if (this.enabled("tfr") && tfrData && tfrData.features) {
        tfrData.features.forEach((feature) => {
          if (!tfrGroup) return;
          feature.polygons.forEach((coords) => {
            if (!this.coordInView(coords)) return;
            L.polygon(coords, {
              color: "#b91c1c", weight: 1.4, opacity: 0.85,
              fillColor: "#ef4444", fillOpacity: 0.14,
              renderer: planLayerManager.renderer(),
            }).bindTooltip(
              `<b>${escHtml(String(feature.name || "TFR"))}</b>` +
                `${feature.state ? "<br>" + escHtml(String(feature.state)) : ""}` +
                `<br>Fonte: FAA`,
              { className: "plan-nav-tip", sticky: true }
            ).addTo(tfrGroup);
          });
        });
      }
      return true;
    }, "Camadas de clima significativo/TFR indisponíveis no mapa do plano");
  },

  scheduleWind(immediate) {
    clearTimeout(this.windTimer);
    this.windTimer = setTimeout(() => this.refreshWind(), immediate ? 60 : 300);
  },

  async refreshWind() {
    if (!this.attached || !this.enabled("windbarbs") || !this.map) return;
    if (this.map.getZoom() < 4) {
      const group = planLayerManager.group("windbarbs");
      if (group) group.clearLayers();
      return;
    }
    const zoom = this.map.getZoom();
    const b = this.map.getBounds();
    const bbox = `z${zoom}|` + [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
      .map((n) => Number(n).toFixed(2)).join(",");
    if (bbox === this.lastBbox && this.winds.length) return;
    this.lastBbox = bbox;
    // Densidade adaptada ao zoom: poucas barbelas em visão continental,
    // malha completa somente quando há espaço real na tela.
    const rows = zoom < 6 ? 3 : zoom < 8 ? 5 : 6;
    const cols = zoom < 6 ? 4 : zoom < 8 ? 6 : 8;
    const max = zoom < 6 ? 12 : zoom < 8 ? 24 : 48;
    const latStep = Math.max(0.8, (b.getNorth() - b.getSouth()) / rows);
    const lonStep = Math.max(0.8, (b.getEast() - b.getWest()) / cols);
    const lats = [], lons = [];
    for (let lat = b.getSouth() + latStep / 2; lat < b.getNorth() && lats.length < max; lat += latStep) {
      for (let lon = b.getWest() + lonStep / 2; lon < b.getEast() && lons.length < max; lon += lonStep) {
        lats.push(Number(lat.toFixed(4)));
        lons.push(Number(lon.toFixed(4)));
      }
    }
    if (!lats.length) return;
    const seq = ++this.seq;
    const params = `lat=${lats.join(",")}&lon=${lons.join(",")}`;
    const data = await api(`/api/plan-weather/wind?${params}`).catch(() => null);
    if (seq !== this.seq || !this.attached || !data) return;
    this.winds = (data.winds || []).filter((w) => isFiniteCoord(w.lat, w.lon));
    safeFeature("planWeatherWind", undefined, () => {
      const group = planLayerManager.group("windbarbs");
      if (!group) return false;
      group.clearLayers();
      const showNumbers = !!planLayerManager.prefs.showValues &&
        planLayerManager.prefs.valueLayer === "windbarbs" && zoom >= 8;
      this.winds.forEach((w) => {
        const dir = Number(w.dir) || 0;
        const kt = Number(w.kt) || 0;
        const number = showNumbers ? `<span>${Math.round(kt)}</span>` : "";
        const icon = L.divIcon({
          className: "plan-wind-barb",
          html: `<svg width="20" height="20" viewBox="0 0 20 20" fill="none" ` +
            `stroke="#1e3a5f" stroke-width="1.6" stroke-linecap="round" ` +
            `stroke-linejoin="round" aria-hidden="true"><g transform="rotate(${dir.toFixed(0)} 10 10)">` +
            `<path d="M10 2v12M10 2l-3 3M10 2l3 3"/></g></svg>${number}`,
          iconSize: [20, showNumbers ? 30 : 20], iconAnchor: [10, 10],
        });
        L.marker([w.lat, w.lon], { icon, interactive: false }).addTo(group);
      });
      return true;
    }, "Wind barbs indisponíveis no mapa do plano");
  },

  // G-AIRMET: turbulência e gelo em polígonos, mesma paleta dos SIGMETs.
  renderHazards() {
    const turb = planLayerManager.group("turbulence");
    const ice = planLayerManager.group("icing");
    if (!turb && !ice) return;
    safeFeature("planWeatherHazards", undefined, () => {
      if (turb) turb.clearLayers();
      if (ice) ice.clearLayers();
      const data = this.data.gairmet;
      if (!data || !Array.isArray(data.features)) return false;
      data.features.forEach((item) => {
        const h = String(item.hazard || "").toUpperCase();
        const isTurb = /TURB|LLWS/.test(h);
        const isIce = /ICE|FZLVL/.test(h);
        if (!isTurb && !isIce) return;
        const group = isTurb ? turb : ice;
        if (!group || !this.coordInView(item.coords)) return;
        const def = planLayerDef(isTurb ? "turbulence" : "icing") || {};
        const op = def.opacity || 0.85;
        const color = this.hazardColor(h);
        L.polygon(item.coords, {
          color, weight: 1.4, opacity: op, fillColor: color, fillOpacity: op * 0.22,
          renderer: planLayerManager.renderer(),
        }).bindTooltip(
          `<b>${escHtml(h)}</b>${item.severity ? "<br>" + escHtml(String(item.severity)) : ""}` +
            `${item.dueTo ? "<br>" + escHtml(String(item.dueTo)) : ""}` +
            `${item.top ? "<br>TOP " + escHtml(String(item.top)) : ""}<br>Fonte: AWC/NOAA`,
          { className: "plan-nav-tip", sticky: true }
        ).addTo(group);
      });
      return true;
    }, "G-AIRMET indisponível no mapa do plano");
  },

  // Topos convectivos vêm dos AIRSIGMET: mancha por altura, sem etiquetas.
  renderConvective() {
    const group = planLayerManager.group("convective");
    if (!group) return;
    safeFeature("planWeatherConvective", undefined, () => {
      group.clearLayers();
      this.convectiveItems = [];
      const data = this.data.significant;
      if (!data || !Array.isArray(data.sigmet)) return false;
      const def = planLayerDef("convective") || {};
      const op = def.opacity || 0.9;
      data.sigmet.forEach((item) => {
        if (!/CONVECT|TS/.test(String(item.hazard || ""))) return;
        const top = Number(item.top);
        const coords = item.coords || [];
        if (!isFinite(top) || top <= 0 || coords.length < 3 || !this.coordInView(coords)) return;
        const fl = Math.round(top / 500) * 5;
        const rgb = wxRampColor(fl, WX_STOPS.convective);
        const color = `rgb(${rgb.join(",")})`;
        const fillOpacity = Math.min(0.42, 0.14 + (fl / 600) * 0.28) * op;
        L.polygon(coords, {
          color, weight: 1.2, opacity: op, fillColor: color, fillOpacity,
          interactive: false, renderer: planLayerManager.renderer(),
        }).addTo(group);
        this.convectiveItems.push({ coords, fl, color });
      });
      this.refreshInspector();
      return true;
    }, "Topos convectivos indisponíveis no mapa do plano");
  },

  // RainViewer permite trocar a paleta sem custo: vermelho/original para
  // refletividade, azul para o radar comum.
  renderReflectivity(data) {
    const group = planLayerManager.group("reflectivity");
    if (!group || !data || !data.frames || !data.frames.length) return;
    const frame = data.frames[data.frames.length - 1];
    const url = `${data.host}${frame.path}/256/{z}/{x}/{y}/1/1_1.png`;
    const def = planLayerDef("reflectivity") || {};
    safeFeature("planWeatherReflectivity", undefined, () => {
      if (!this.reflectLayer) {
        this.reflectLayer = L.tileLayer(url, {
          attribution: "Refletividade: RainViewer", opacity: def.opacity || 0.7,
          maxZoom: 19, maxNativeZoom: 7, crossOrigin: true,
        });
        this.reflectLayer.addTo(group);
      } else {
        this.reflectLayer.setUrl(url);
      }
      return true;
    }, "Refletividade indisponível no mapa do plano");
  },

  scheduleFields(immediate) {
    clearTimeout(this.fieldTimer);
    this.fieldTimer = setTimeout(() => this.loadFields(), immediate ? 60 : 300);
  },

  async loadFields() {
    if (!this.attached || !this.map || !this.anyFieldEnabled()) return;
    if (this.map.getZoom() < 3) {
      this.fieldLayerIds().forEach((id) => {
        const group = planLayerManager.group(id);
        if (group) group.clearLayers();
      });
      return;
    }
    const b = this.map.getBounds();
    const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
      .map((n) => Number(n).toFixed(2)).join(",");
    if (bbox === this.fieldsBbox && this.fields && !this.fieldsDirty) return;
    const latStep = Math.max(1.2, (b.getNorth() - b.getSouth()) / 6);
    const lonStep = Math.max(1.4, (b.getEast() - b.getWest()) / 8);
    const lats = [], lons = [];
    for (let lat = b.getSouth() + latStep / 2; lat < b.getNorth() && lats.length < 36; lat += latStep) {
      for (let lon = b.getWest() + lonStep / 2; lon < b.getEast() && lons.length < 36; lon += lonStep) {
        lats.push(Number(lat.toFixed(4)));
        lons.push(Number(lon.toFixed(4)));
      }
    }
    if (!lats.length) return;
    const seq = ++this.fieldSeq;
    const params = `lat=${lats.join(",")}&lon=${lons.join(",")}`;
    const data = await api(`/api/plan-weather/fields?${params}`).catch(() => null);
    if (seq !== this.fieldSeq || !this.attached || !data) return;
    // Falha de upstream preserva o último desenho, como no radar.
    if (data.available === false) return;
    this.fields = data;
    this.fieldsBbox = bbox;
    this.fieldsDirty = false;
    this.renderFields();
  },

  fieldBounds() {
    if (!this.map) return null;
    const b = this.map.getBounds();
    let west = Number(b.getWest()), east = Number(b.getEast());
    if (!isFinite(west) || !isFinite(east)) return null;
    if (west > east) { west = -180; east = 180; }
    const south = Number(b.getSouth()), north = Number(b.getNorth());
    if (![south, north].every(isFinite)) return null;
    return { west, east, south, north, bounds: L.latLngBounds([[south, west], [north, east]]) };
  },

  fieldAlpha(id, value, opacity) {
    if (id === "visibility") {
      const severity = Math.max(0, Math.min(1, (10 - value) / 10));
      return (0.07 + 0.32 * severity) * opacity;
    }
    if (id === "jetstream") {
      if (value < 60) return 0.015 * opacity;
      return (0.12 + 0.30 * Math.min(1, (value - 60) / 80)) * opacity;
    }
    if (CLOUD_LEVEL_IDS.includes(id) || id === "cloudcover") {
      return (0.10 + 0.55 * Math.max(0, Math.min(100, value)) / 100) * opacity;
    }
    return 0.26 * opacity;
  },

  // Raster contínuo compartilhado por todas as camadas de campo. A mesma
  // interpolação alimenta a legenda e o inspetor; nenhum marcador por ponto.
  renderFieldRaster(id, group, points, opacity) {
    const spec = WX_FIELD_SPECS[id];
    const box = this.fieldBounds();
    if (!spec || !group || !box) return;
    const width = 160, height = 112;
    const canvas = document.createElement("canvas");
    canvas.width = width; canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const image = ctx.createImageData(width, height);
    for (let y = 0; y < height; y += 1) {
      const lat = box.north - (box.north - box.south) * ((y + 0.5) / height);
      for (let x = 0; x < width; x += 1) {
        const lon = box.west + (box.east - box.west) * ((x + 0.5) / width);
        const value = wxInterpolate(points, lat, lon, spec.value);
        const offset = (y * width + x) * 4;
        if (!isFinite(value)) continue;
        const [r, g, blue] = wxColorRgb(spec.color, value);
        image.data[offset] = r;
        image.data[offset + 1] = g;
        image.data[offset + 2] = blue;
        image.data[offset + 3] = Math.round(Math.min(0.62, this.fieldAlpha(id, value, opacity)) * 255);
      }
    }
    ctx.putImageData(image, 0, 0);
    const bounds = box.bounds;
    const url = canvas.toDataURL("image/png");
    let record = this.fieldHeat[id];
    if (!record || !group.hasLayer(record.overlay)) {
      record = { overlay: L.imageOverlay(url, bounds, { opacity: 1, interactive: false }).addTo(group) };
      this.fieldHeat[id] = record;
      if (CLOUD_LEVEL_IDS.includes(id)) this.cloudHeat[id] = record;
    } else {
      record.overlay.setBounds(bounds);
      record.overlay.setUrl(url);
    }
  },

  // Nome preservado para o teste de regressão do heatmap de nuvens.
  renderCloudLevel(id, group, points, opacity) {
    return this.renderFieldRaster(id, group, points, opacity);
  },

  // Isotacas derivadas da mesma grade: contornos sem rótulos soltos.
  renderJetContours(group, points, box) {
    if (!group || !box) return;
    const cols = 40, rows = 28;
    const grid = [];
    for (let y = 0; y <= rows; y += 1) {
      const lat = box.north - (box.north - box.south) * (y / rows);
      const row = [];
      for (let x = 0; x <= cols; x += 1) {
        const lon = box.west + (box.east - box.west) * (x / cols);
        row.push({ lat, lon, value: wxInterpolate(points, lat, lon, WX_FIELD_SPECS.jetstream.value) });
      }
      grid.push(row);
    }
    const thresholds = [60, 80, 100, 120];
    thresholds.forEach((threshold) => {
      const segments = [];
      const crossing = (a, b) => {
        if (!isFinite(a.value) || !isFinite(b.value)) return null;
        if ((a.value < threshold) === (b.value < threshold)) return null;
        const t = (threshold - a.value) / (b.value - a.value || 1e-12);
        return [a.lat + (b.lat - a.lat) * t, a.lon + (b.lon - a.lon) * t];
      };
      for (let y = 0; y < rows; y += 1) {
        for (let x = 0; x < cols; x += 1) {
          const tl = grid[y][x], tr = grid[y][x + 1];
          const br = grid[y + 1][x + 1], bl = grid[y + 1][x];
          const hits = [crossing(tl, tr), crossing(tr, br), crossing(br, bl), crossing(bl, tl)].filter(Boolean);
          if (hits.length === 2) segments.push(hits);
          else if (hits.length === 4) { segments.push([hits[0], hits[1]], [hits[2], hits[3]]); }
        }
      }
      if (!segments.length) return;
      const rgb = wxRampColor(threshold, WX_STOPS.jet);
      L.polyline(segments, {
        color: `rgb(${rgb.join(",")})`, weight: threshold === 60 ? 1.6 : 1.1,
        opacity: 0.82, interactive: false, renderer: planLayerManager.renderer(),
      }).addTo(group);
    });
  },

  // Números são exceção: no máximo uma camada, zoom alto e anti-colisão real.
  renderValueLabels(points, zoom) {
    const prefs = planLayerManager.prefs;
    if (!prefs.showValues || zoom < 8 || prefs.valueLayer === "windbarbs") return;
    const id = prefs.valueLayer;
    if (!this.enabled(id) || !this.fieldLayerIds().includes(id)) return;
    if (CLOUD_LEVEL_IDS.includes(id) && id !== prefs.cloudLevel) return;
    const group = planLayerManager.group(id);
    const spec = WX_FIELD_SPECS[id];
    if (!group || !spec) return;
    const excluded = [];
    document.querySelectorAll(
      "#route-map .leaflet-marker-icon.seg-label-wrap, " +
      "#route-map .leaflet-tooltip.plan-airport-label, " +
      "#route-map .leaflet-tooltip.plan-fix-label-tip, " +
      "#route-map .leaflet-marker-icon.fix-tri"
    ).forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width && r.height) excluded.push(r);
    });
    const plan = state.currentPlan || {};
    const route = [];
    (plan.waypoints || []).forEach((w) => {
      if (isFiniteCoord(w && w.lat, w && w.lon)) route.push(this.map.latLngToContainerPoint([Number(w.lat), Number(w.lon)]));
    });
    if (isFiniteCoord(plan.origin_lat, plan.origin_lon)) route.push(this.map.latLngToContainerPoint([Number(plan.origin_lat), Number(plan.origin_lon)]));
    if (isFiniteCoord(plan.destination_lat, plan.destination_lon)) route.push(this.map.latLngToContainerPoint([Number(plan.destination_lat), Number(plan.destination_lon)]));
    const distSegment = (p, a, b) => {
      const dx = b.x - a.x, dy = b.y - a.y;
      const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy || 1)));
      return Math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy));
    };
    const placed = [];
    points.forEach((p) => {
      const value = spec.value(p);
      if (!isFinite(value)) return;
      const ll = L.latLng(Number(p.lat), Number(p.lon));
      const point = this.map.latLngToContainerPoint(ll);
      if (point.x < 20 || point.y < 20 || point.x > this.map.getSize().x - 20 || point.y > this.map.getSize().y - 20) return;
      if (route.some((r) => Math.hypot(point.x - r.x, point.y - r.y) < 32)) return;
      for (let i = 1; i < route.length; i += 1) {
        if (distSegment(point, route[i - 1], route[i]) < 24) return;
      }
      if (placed.some((q) => Math.abs(point.x - q.x) < 78 && Math.abs(point.y - q.y) < 34)) return;
      const color = wxColorCss(spec.color, value);
      const icon = L.divIcon({
        className: "plan-wx-value",
        html: `<span style="border-color:${color};color:${color}">${escHtml(spec.format(value))}</span>`,
        iconSize: [0, 0], iconAnchor: [0, 0],
      });
      const marker = L.marker(ll, { icon, interactive: false }).addTo(group);
      const el = marker.getElement();
      const rect = el ? el.getBoundingClientRect() : null;
      if (!rect || excluded.some((r) => planLabelOverlaps(r, rect)) ||
          placed.some((q) => planLabelOverlaps(q.rect, rect))) {
        group.removeLayer(marker);
        return;
      }
      placed.push({ x: point.x, y: point.y, rect });
    });
  },

  renderFields() {
    if (!this.map || !this.fields) return;
    const points = (this.fields.points || []).filter((p) => isFiniteCoord(p && p.lat, p && p.lon));
    if (!points.length) return;
    safeFeature("planWeatherFields", undefined, () => {
      const zoom = this.map.getZoom();
      const cloudLevel = planLayerManager.prefs.cloudLevel;
      this.fieldLayerIds().forEach((id) => {
        const group = planLayerManager.group(id);
        if (!group) return;
        group.clearLayers();
        if (!this.enabled(id)) {
          this.fieldHeat[id] = null;
          this.cloudHeat[id] = null;
          return;
        }
        if (CLOUD_LEVEL_IDS.includes(id) && id !== cloudLevel) {
          this.fieldHeat[id] = null;
          this.cloudHeat[id] = null;
          return;
        }
        const def = planLayerDef(id) || {};
        const op = def.opacity || 0.8;
        const box = this.fieldBounds();
        this.renderFieldRaster(id, group, points, op);
        if (id === "jetstream") this.renderJetContours(group, points, box);
      });
      this.renderValueLabels(points, zoom);
      this.updateLegends();
      this.refreshInspector();
      return true;
    }, "Camadas meteorológicas adicionais indisponíveis no mapa do plano");
  },

  ensureInspector() {
    if (!this.map || this.inspectPopup) return;
    this.inspectPopup = L.popup({
      className: "plan-wx-inspect", maxWidth: 300, minWidth: 230, autoPan: false,
    });
    this.inspectTip = L.tooltip({
      className: "plan-wx-inspect-tip", sticky: true, direction: "top",
      offset: [12, -12], opacity: 1,
    });
  },

  hasInspectorData() {
    return this.anyFieldEnabled() || this.enabled("windbarbs") || this.enabled("convective");
  },

  nearestWind(lat, lon) {
    let best = null, bestDist = Infinity;
    this.winds.forEach((w) => {
      const d = (Number(w.lat) - lat) ** 2 + (Number(w.lon) - lon) ** 2;
      if (d < bestDist) { bestDist = d; best = w; }
    });
    return bestDist <= 6.25 ? best : null;
  },

  inspectorHtml(latlng) {
    if (!latlng || !this.hasInspectorData()) return "";
    // Leaflet expõe LatLng.lng; pontos da grade usam .lon. Aceitar ambos mantém
    // o inspetor funcionando com o objeto do evento e com a grade de campos.
    const lat = Number(latlng.lat);
    const lon = Number(latlng.lng !== undefined ? latlng.lng : latlng.lon);
    if (!isFinite(lat) || !isFinite(lon)) return "";
    const rows = [];
    const points = (this.fields && this.fields.points) || [];
    this.fieldLayerIds().forEach((id) => {
      if (!this.enabled(id)) return;
      if (CLOUD_LEVEL_IDS.includes(id) && id !== planLayerManager.prefs.cloudLevel) return;
      const fieldSpec = WX_FIELD_SPECS[id];
      if (!fieldSpec) return;
      const value = wxInterpolate(points, lat, lon, fieldSpec.value);
      if (!isFinite(value)) return;
      let label = `${fieldSpec.title} <small>${escHtml(String(wxSpecLevel(fieldSpec)))}</small>`;
      let text = fieldSpec.format(value);
      if (fieldSpec.direction) {
        const dir = wxInterpolate(points, lat, lon, fieldSpec.direction);
        if (isFinite(dir)) text += ` &middot; ${Math.round(dir)}°`;
      }
      let color = wxColorCss(fieldSpec.color, value);
      if (CLOUD_LEVEL_IDS.includes(id)) {
        const spec = CLOUD_LEVELS[id];
        const top = wxInterpolate(points, lat, lon,
          fieldSpec.top || ((p) => Number(p[spec.top])));
        const flText = isFinite(top) && top > 0 ? `FL${Math.round(top)}` : "";
        const cover = `${Math.round(value)}%`;
        text = flText ? `${flText} &middot; ${cover}` : cover;
        label = `<b>Cobertura de nuvens ${spec.label}</b>`;
      }
      rows.push(`<div class="plan-wx-inspect__row"><span class="plan-wx-inspect__swatch" ` +
        `style="background:${color}"></span><span>${label}</span><b>${text}</b></div>`);
    });
    if (this.enabled("windbarbs")) {
      const w = this.nearestWind(lat, lon);
      if (w) rows.push(`<div class="plan-wx-inspect__row"><span class="plan-wx-inspect__swatch" ` +
        `style="background:#1e3a5f"></span><span>Vento <small>10 m</small></span><b>` +
        `${Math.round(Number(w.dir) || 0)}°/${Math.round(Number(w.kt) || 0)} kt</b></div>`);
    }
    if (this.enabled("convective")) {
      const hit = this.convectiveItems.find((item) => wxPointInPolygon(lat, lon, item.coords));
      if (hit) rows.push(`<div class="plan-wx-inspect__row"><span class="plan-wx-inspect__swatch" ` +
        `style="background:${hit.color}"></span><span>Topo convectivo <small>AIRSIGMET</small></span>` +
        `<b>FL${hit.fl}</b></div>`);
    }
    const time = (this.fields && this.fields.time) || "—";
    return `<div class="plan-wx-inspect__head"><b>Valores meteorológicos</b></div>` +
      `<div class="plan-wx-inspect__meta">${lat.toFixed(4)}, ${lon.toFixed(4)}<br>` +
      `Previsão: ${escHtml(String(time))}</div>` +
      (rows.length ? rows.join("") : `<div class="plan-wx-inspect__empty">Sem valores disponíveis neste ponto.</div>`);
  },

  inspectClick(ev) {
    if (!this.hasInspectorData() || !this.map) return;
    const html = this.inspectorHtml(ev.latlng);
    if (!html) return;
    this.ensureInspector();
    this.inspectLatLng = ev.latlng;
    this.inspectPopup.setLatLng(ev.latlng).setContent(html).openOn(this.map);
  },

  inspectHover(ev) {
    if (!this.hasInspectorData() || !this.map || !ev.latlng) return;
    const now = Date.now();
    if (now - this.hoverAt < 80) return;
    this.hoverAt = now;
    this.ensureInspector();
    this.hoverLatLng = ev.latlng;
    const html = this.inspectorHtml(ev.latlng);
    if (!html || !this.inspectTip) {
      if (this.inspectTip) { try { this.map.removeLayer(this.inspectTip); } catch (e) { /* ignore */ } }
      return;
    }
    this.inspectTip.setLatLng(ev.latlng).setContent(html);
    if (!this.map.hasLayer(this.inspectTip)) this.map.addLayer(this.inspectTip);
  },

  refreshInspector() {
    if (!this.map || !this.inspectPopup) return;
    if (this.inspectLatLng && this.map.hasLayer(this.inspectPopup)) {
      this.inspectPopup.setContent(this.inspectorHtml(this.inspectLatLng));
    }
    if (this.hoverLatLng && this.inspectTip && this.map.hasLayer(this.inspectTip)) {
      this.inspectTip.setContent(this.inspectorHtml(this.hoverLatLng));
    }
  },

  updateLegends() {
    const host = document.getElementById("plan-wx-legends");
    if (!host) return;
    if (!host.dataset.bound) {
      host.dataset.bound = "1";
      host.addEventListener("click", (ev) => {
        const btn = ev.target && ev.target.closest ? ev.target.closest("[data-legend-toggle]") : null;
        if (!btn) return;
        this.legendCollapsed = !this.legendCollapsed;
        host.classList.toggle("is-collapsed", this.legendCollapsed);
        btn.setAttribute("aria-expanded", String(!this.legendCollapsed));
      });
    }
    const active = this.fieldLayerIds().filter((id) => this.enabled(id) &&
      (!CLOUD_LEVEL_IDS.includes(id) || id === planLayerManager.prefs.cloudLevel));
    const withConvective = this.enabled("convective");
    if (!active.length && !withConvective) {
      host.innerHTML = "";
      host.classList.add("hidden");
      return;
    }
    host.classList.remove("hidden");
    host.classList.toggle("is-collapsed", this.legendCollapsed);
    const legendHtml = (title, unit, legend) => {
      const swatches = legend.categories
        ? `<div class="pm-legend__categories">${legend.categories.map((c) =>
            `<span><i style="background:${c.color}"></i>${escHtml(c.label)}</span>`).join("")}</div>`
        : `<div class="pm-legend__ramp" style="background:linear-gradient(90deg, ${legend.gradient})"></div>` +
          `<div class="pm-legend__ticks">${legend.ticks.map((t) => `<span>${escHtml(t)}</span>`).join("")}</div>`;
      return `<div class="pm-legend"><div class="pm-legend__title">${escHtml(title)} (${escHtml(unit)})</div>${swatches}</div>`;
    };
    const html = active.map((id) => {
      const spec = WX_FIELD_SPECS[id];
      return spec ? legendHtml(spec.title, spec.unit, spec.legend) : "";
    }).join("") + (withConvective ? legendHtml("Topos de nuvens convectivas", "FL", {
      gradient: wxRampGradient(WX_STOPS.convective), ticks: ["FL100", "FL240", "FL360", "FL480"],
    }) : "");
    host.innerHTML = `<button class="pm-legend-toggle" type="button" data-legend-toggle ` +
      `aria-expanded="${!this.legendCollapsed}">Legenda das camadas ativas</button>` +
      `<div class="pm-legend-body">${html}</div>`;
  },

  renderMetar() {
    const group = planLayerManager.group("metar");
    if (!group || !this.attached) return Promise.resolve(null);
    let placed = 0;
    safeFeature("planWeatherMetar", undefined, () => {
      group.clearLayers();
      const plan = (typeof planStore !== "undefined" && planStore.value) || {};
      const icaos = [plan.dep, plan.arr, plan.alt].filter((v) => /^[A-Z0-9]{3,4}$/.test(String(v || "")));
      const cache = (typeof flightCharts !== "undefined" && flightCharts.airports) || {};
      const geoAirports = (planNavLayers.lastData && planNavLayers.lastData.layers &&
        planNavLayers.lastData.layers.airports && planNavLayers.lastData.layers.airports.features) || [];
      icaos.forEach((icao) => {
        const ap = cache[icao] || {};
        const metar = ap.weather && ap.weather.metar;
        const geo = geoAirports.find((f) => f.id === icao) || {};
        const lat = Number(ap.lat != null ? ap.lat : geo.lat);
        const lon = Number(ap.lon != null ? ap.lon : geo.lon);
        if (!isFiniteCoord(lat, lon)) return;
        placed += 1;
        const cat = String((metar && metar.flight_category) || "").toUpperCase();
        const colors = { LIFR: "#dc2626", IFR: "#ea580c", MVFR: "#2563eb", VFR: "#16a34a" };
        const color = colors[cat] || "#64748b";
        L.circleMarker([lat, lon], {
          radius: 9, color, weight: 2, fillColor: color, fillOpacity: 0.22,
          renderer: planLayerManager.renderer(),
        }).bindTooltip(
          `<b>${escHtml(String(icao))}</b><br>${cat || "sem observação"}` +
            (metar && metar.raw ? `<br>${escHtml(String(metar.raw))}` : ""),
          { className: "plan-nav-tip", sticky: true }
        ).addTo(group);
      });
      return true;
    }, "Previsão do aeroporto indisponível no mapa do plano");
    if (placed) this.metarRetries = 0;
    // Após reload as preferências chegam antes do cache de aeroportos/navdata.
    // Tenta algumas vezes até as coordenadas existirem; nunca em loop infinito.
    if (!placed && this.enabled("metar") && !this.metarTimer && this.metarRetries < 4) {
      this.metarRetries += 1;
      this.metarTimer = setTimeout(() => {
        this.metarTimer = null;
        this.renderMetar();
      }, 1500);
    }
    return Promise.resolve(null);
  },
};

// ---------- mapa base: troca só a camada de tiles, nunca os overlays ----------
function applyBasemap(map, id) {
  if (!map || typeof L === "undefined") return null;
  const key = normalizeBasemap(id);
  const def = BASEMAPS[key];
  const prev = map._simnavBasemap;
  if (prev) {
    try { map.removeLayer(prev.layer); } catch (e) {}
    if (prev.labelLayer) { try { map.removeLayer(prev.labelLayer); } catch (e) {} }
  }
  if (!map.getPane("simnavLabelsPane")) {
    const labelsPane = map.createPane("simnavLabelsPane");
    labelsPane.style.zIndex = "250";
    labelsPane.style.pointerEvents = "none";
  }
  const layer = L.tileLayer(def.url, {
    maxZoom: def.maxZoom,
    maxNativeZoom: def.maxNativeZoom,
    attribution: def.attribution,
    crossOrigin: false,
    // Mantém uma faixa de tiles em memória para reduzir requisições: as fontes
    // aceitas permitem cache e exigem seu uso (política de tiles do OSM).
    keepBuffer: 4,
  });
  layer.addTo(map);
  let labelLayer = null;
  if (def.labels) {
    labelLayer = L.tileLayer(def.labels.url, {
      pane: "simnavLabelsPane",
      maxZoom: def.labels.maxZoom,
      maxNativeZoom: def.labels.maxNativeZoom,
      attribution: def.labels.attribution,
      crossOrigin: false,
      keepBuffer: 4,
    });
    labelLayer.addTo(map);
  }
  const entry = { id: key, layer, labelLayer };
  map._simnavBasemap = entry;
  const container = map.getContainer ? map.getContainer() : null;
  if (container) {
    container.setAttribute("data-basemap", key);
    const tilePane = container.querySelector(".leaflet-tile-pane");
    // Satélite escurecido e modo escuro: o filtro atinge só os tiles, nunca
    // rota magenta, aerovias, ícones, weather ou overlays.
    if (tilePane) tilePane.style.filter = def.filter || "";
  }
  // Cada fonte define seu teto real de detalhe; não anunciar zoom que a fonte
  // não tem evita tiles em branco e atribuição enganosa.
  if (map.setMaxZoom) map.setMaxZoom(def.maxZoom);

  let errors = 0;
  let loaded = false;
  layer.on("tileload", () => { loaded = true; });
  layer.on("tileerror", () => {
    if (loaded || map._simnavBasemap !== entry || key === DEFAULT_BASEMAP) return;
    errors += 1;
    if (errors >= 3) {
      console.warn(`Mapa base ${key} indisponível; voltando ao padrão.`);
      setBasemap(DEFAULT_BASEMAP, false);
    }
  });
  return key;
}

function setBasemap(id, persist = true) {
  const key = normalizeBasemap(id);
  state.basemap = key;
  state.mapRegistry.forEach((m) => applyBasemap(m, key));
  updateBasemapAnchors();
  if (persist) persistMapConfig();
  return key;
}

function updateBasemapAnchors() {
  const def = BASEMAPS[normalizeBasemap(state.basemap)] || BASEMAPS[DEFAULT_BASEMAP];
  document.querySelectorAll("[data-basemap-anchor]").forEach((btn) => {
    btn.setAttribute("title", `Mapa base: ${def.name}`);
    btn.setAttribute("aria-label", `Mapa base: ${def.name}`);
  });
  const pop = $("basemap-popover");
  if (pop && !pop.classList.contains("hidden")) renderBasemapItems(pop);
}

let basemapAnchor = null;
function onBasemapOutside(ev) {
  const pop = $("basemap-popover");
  if (!pop || pop.contains(ev.target)) return;
  if (basemapAnchor && basemapAnchor.contains(ev.target)) return;
  closeBasemapSelector();
}
function onBasemapKey(ev) {
  if (ev.key === "Escape") closeBasemapSelector();
}
function closeBasemapSelector() {
  const pop = $("basemap-popover");
  if (pop) pop.classList.add("hidden");
  document.removeEventListener("pointerdown", onBasemapOutside, true);
  document.removeEventListener("keydown", onBasemapKey, true);
  basemapAnchor = null;
}
function renderBasemapItems(pop) {
  const list = pop.querySelector(".basemap-popover__list");
  if (!list) return;
  list.innerHTML = Object.keys(BASEMAPS).map((key) => {
    const def = BASEMAPS[key];
    const selected = key === normalizeBasemap(state.basemap);
    const thumbStyle = def.thumbFilter ? ` style="filter:${def.thumbFilter}"` : "";
    const labelsThumb = def.labels
      ? `<img class="basemap-item__labels" src="${def.labels.thumb}" alt="" loading="lazy">`
      : "";
    return `<button type="button" class="basemap-item${selected ? " selected" : ""}" ` +
      `data-basemap-id="${key}" aria-pressed="${selected}">` +
      `<span class="basemap-item__thumb"><img src="${def.thumb}" alt="" loading="lazy"${thumbStyle}>${labelsThumb}</span>` +
      `<span class="basemap-item__meta"><strong>${def.name}</strong><small>${def.detail}</small></span>` +
      `<span class="basemap-item__check">${selected ? uiIcon("check", 14) : ""}</span>` +
      `</button>`;
  }).join("");
  list.querySelectorAll("[data-basemap-id]").forEach((btn) => {
    btn.onclick = () => {
      setBasemap(btn.getAttribute("data-basemap-id"));
      closeBasemapSelector();
    };
  });
}
function openBasemapSelector(anchor, map) {
  if (!anchor) return;
  const existing = $("basemap-popover");
  if (basemapAnchor === anchor && existing && !existing.classList.contains("hidden")) {
    closeBasemapSelector();
    return;
  }
  closeBasemapSelector();
  basemapAnchor = anchor;
  let pop = existing;
  if (!pop) {
    pop = document.createElement("div");
    pop.id = "basemap-popover";
    pop.className = "basemap-popover hidden";
    pop.innerHTML = '<div class="basemap-popover__head">Mapa base</div>' +
      '<div class="basemap-popover__list"></div>';
    document.body.appendChild(pop);
    pop.addEventListener("pointerdown", (ev) => ev.stopPropagation());
  }
  renderBasemapItems(pop);
  pop.classList.remove("hidden");
  const rect = anchor.getBoundingClientRect();
  const width = 268;
  pop.style.left = `${Math.max(8, Math.min(window.innerWidth - width - 8, rect.right - width))}px`;
  pop.style.top = `${rect.bottom + 8}px`;
  document.addEventListener("pointerdown", onBasemapOutside, true);
  document.addEventListener("keydown", onBasemapKey, true);
  updateBasemapAnchors();
}
function mountBasemapSelector(anchor, map) {
  if (!anchor || anchor.dataset.basemapBound) return;
  anchor.dataset.basemapBound = "1";
  anchor.addEventListener("click", (ev) => {
    ev.preventDefault();
    openBasemapSelector(anchor, map);
  });
}

// Single map factory shared by the Plano de Voo screen and the Monitor widget.
function mountRouteMap(containerEl, options = {}) {
  if (!containerEl || typeof L === "undefined") return null;
  const opts = options || {};
  const interactive = opts.interactive !== false;
  const map = L.map(containerEl, {
    zoomControl: false,
    attributionControl: interactive,
    scrollWheelZoom: interactive,
    dragging: interactive,
    doubleClickZoom: interactive,
    touchZoom: interactive,
    boxZoom: interactive,
    keyboard: interactive,
    minZoom: opts.minZoom ?? 3,
    maxZoom: opts.maxZoom ?? 19,
    zoomSnap: opts.zoomSnap ?? 1,
    zoomDelta: opts.zoomDelta ?? 1,
  }).setView(EUROPA_CENTER, EUROPA_ZOOM);
  state.mapRegistry.add(map);
  applyBasemap(map, opts.basemap || state.basemap);
  if (interactive) {
    const controlPosition = opts.zoomPosition || "bottomright";
    L.control.zoom({ position: controlPosition }).addTo(map);
    // A mira fica logo abaixo do "−": em topleft o Leaflet anexa os controles
    // ao fim do canto, e este é registrado antes do botão de tela cheia.
    if (opts.crosshair !== false) {
      const CrosshairControl = L.Control.extend({
        options: { position: controlPosition },
        onAdd: function () {
          const btn = L.DomUtil.create("button", "pm-crosshair-btn");
          btn.type = "button";
          btn.setAttribute("data-follow-crosshair", "1");
          btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
            'stroke-width="1.8" stroke-linecap="round" aria-hidden="true">' +
            '<circle cx="12" cy="12" r="6"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg>';
          L.DomEvent.disableClickPropagation(btn);
          L.DomEvent.on(btn, "click", () => {
            const d = state.aircraftDisplay;
            if (!d) return;
            setFollowAircraft(true);
            followAircraft(d, true, map);
          });
          updateFollowButton();
          return btn;
        },
      });
      new CrosshairControl().addTo(map);
    }
    if (opts.fullscreen) {
      const FullscreenControl = L.Control.extend({
        options: { position: controlPosition },
        onAdd: function () {
          const btn = L.DomUtil.create("button", "pm-fullscreen-btn");
          btn.type = "button";
          btn.title = "Tela cheia";
          btn.setAttribute("aria-label", "Alternar tela cheia");
          btn.innerHTML = pmIcon("fullscreen", 16);
          L.DomEvent.disableClickPropagation(btn);
          L.DomEvent.on(btn, "click", () => {
            try {
              if (document.fullscreenElement) document.exitFullscreen();
              else if (containerEl.requestFullscreen) containerEl.requestFullscreen();
            } catch (e) { /* navegador sem suporte */ }
          });
          return btn;
        },
      });
      new FullscreenControl().addTo(map);
    }
  }
  const layer = L.layerGroup().addTo(map);
  map._simnavRouteLayer = layer;
  let observer = null;
  if (typeof ResizeObserver !== "undefined") {
    observer = new ResizeObserver(() => { try { map.invalidateSize(); } catch (e) {} });
    observer.observe(containerEl);
  }
  requestAnimationFrame(() => { try { map.invalidateSize(); } catch (e) {} });
  return {
    map,
    layer,
    destroy() {
      if (observer) { try { observer.disconnect(); } catch (e) {} observer = null; }
      state.mapRegistry.delete(map);
      state.followExtraMaps.delete(map);
      try { map.remove(); } catch (e) {}
    },
  };
}

function initRouteMap() {
  if (routeMapInitialized) {
    if (routeMap) try { routeMap.invalidateSize(); } catch (e) {}
    return;
  }
  const el = document.getElementById("route-map");
  if (!el) return;
  routeMapInitialized = true;
  routeMapMount = mountRouteMap(el, { interactive: true, zoomPosition: "topleft", fullscreen: true });
  if (!routeMapMount) { routeMapInitialized = false; return; }
  routeMap = routeMapMount.map;
  planLayer = routeMapMount.layer;
  ensureAircraftMarkers();
  planLayerManager.mount(routeMap);
  planNavLayers.attach(routeMap);
  planAirspaceLayers.attach(routeMap);
  planRouteExtras.attach(routeMap);
  planWeatherLayers.attach(routeMap);
  ensureRouteOverlays();
  // Eventos do editor e a escolha de aeroporto no mapa ficam ativos desde a
  // abertura da tela, inclusive no formulário (antes de existir um plano).
  bindEditorMapEvents();
  setupAirportMapPick();
  if (!routeMapUnsubscribe) {
    routeMapUnsubscribe = planStore.subscribe((plan) => drawRouteOnRouteMap(plan));
  }
  requestAnimationFrame(() => { if (routeMap) try { routeMap.invalidateSize(); } catch (e) {} });
}

function ensureRouteOverlays() {
  if (routeOverlays || !routeMap) return;
  // Pano próprio acima da rota: os marcadores invisíveis de edição não podem
  // ficar atrás dos triângulos magenta do desenho da rota.
  if (!routeMap.getPane(EDITOR_HIT_PANE)) {
    const pane = routeMap.createPane(EDITOR_HIT_PANE);
    pane.style.zIndex = "650";
    pane.style.pointerEvents = "auto";
  }
  routeOverlays = {
    hit: L.layerGroup({ pane: EDITOR_HIT_PANE }).addTo(routeMap),
    selection: L.layerGroup({ pane: EDITOR_HIT_PANE }).addTo(routeMap),
    hover: L.layerGroup({ pane: EDITOR_HIT_PANE }).addTo(routeMap),
  };
}

function clearRouteOverlays() {
  if (!routeOverlays) return;
  Object.keys(routeOverlays).forEach((key) => routeOverlays[key].clearLayers());
}

function destroyRouteMap() {
  planWeatherLayers.detach();
  planRouteExtras.detach();
  planAirspaceLayers.detach();
  planNavLayers.detach();
  planLayerManager.unmount();
  if (routeMapUnsubscribe) { routeMapUnsubscribe(); routeMapUnsubscribe = null; }
  if (routeMapMount) { routeMapMount.destroy(); routeMapMount = null; }
  routeOverlays = null;
  routeMap = null;
  planLayer = null;
  routeMapInitialized = false;
  routeMapFitted = false;
  lastRoutePlanSignature = "";
}

function routePointsFromPlan(plan) {
  if (!plan) return [];
  const pts = [];
  const segs = procedureSegments(plan);
  const sidSeg = segs.find((s) => s.kind === "sid");
  const arrSegs = segs.filter((s) => s.role === "chegada");
  const thresholdDep = runwayEndCoord(plan, "saida");
  const thresholdArr = runwayEndCoord(plan, "chegada");

  if (plan.origin_lat != null && plan.origin_lon != null) {
    pts.push({
      lat: thresholdDep ? thresholdDep.lat : Number(plan.origin_lat),
      lon: thresholdDep ? thresholdDep.lon : Number(plan.origin_lon),
      ident: plan.dep || "", via: "DCT", threshold: !!thresholdDep,
    });
  }
  // Pernas do SID entram entre a cabeceira e o primeiro fixo da rota.
  pts.push(...segmentsToRoutePoints(sidSeg ? sidSeg.rows : []));
  let firstFixSeen = false;
  (Array.isArray(plan.waypoints) ? plan.waypoints : []).forEach((w) => {
    if (!w || w.lat == null || w.lon == null) return;
    const id = String(w.ident || "").toUpperCase();
    if (/^(TOC|TOD|TOPC|TOPD)$/.test(id)) return;
    const dashed = !firstFixSeen && !!sidSeg && !sidSeg.linked && !!sidSeg.fix && normIdent(id) === normIdent(sidSeg.fix);
    firstFixSeen = true;
    pts.push({
      lat: Number(w.lat), lon: Number(w.lon), ident: w.ident, via: w.via || "",
      frequency: w.frequency || w.freq || null,
      distance: w.distance != null ? Number(w.distance) : null,
      track_mag: w.track_mag != null ? Number(w.track_mag) : null,
      procDashed: dashed,
    });
  });
  const arrFix = arrivalFix(plan);
  const arrRows = arrSegs.reduce((all, s) => all.concat(s.rows || []), [])
    .filter((r) => !r.duplicate && !r.toThreshold && isFiniteCoord(r.lat, r.lon) &&
      (!arrFix || normIdent(r.ident) !== normIdent(arrFix)));
  pts.push(...segmentsToRoutePoints(arrRows));
  const thresholdPoint = arrRows.length ? (arrRows[arrRows.length - 1] || {}) : null;
  if (plan.destination_lat != null && plan.destination_lon != null) {
    pts.push({
      lat: thresholdPoint && thresholdPoint.lat != null ? Number(thresholdPoint.lat)
        : (thresholdArr ? thresholdArr.lat : Number(plan.destination_lat)),
      lon: thresholdPoint && thresholdPoint.lon != null ? Number(thresholdPoint.lon)
        : (thresholdArr ? thresholdArr.lon : Number(plan.destination_lon)),
      ident: plan.arr || "", via: "DCT", threshold: !!thresholdArr,
    });
  }
  return pts.filter((p, i, all) => isFinite(p.lat) && isFinite(p.lon) &&
    (i === 0 || Math.abs(p.lat - all[i - 1].lat) > 1e-7 || Math.abs(p.lon - all[i - 1].lon) > 1e-7));
}

function routePointsBasicFromPlan(plan) {
  if (!plan) return [];
  const pts = [];
  if (plan.origin_lat != null && plan.origin_lon != null) {
    pts.push({ lat: Number(plan.origin_lat), lon: Number(plan.origin_lon), ident: plan.dep || "", via: "DCT" });
  }
  (Array.isArray(plan.waypoints) ? plan.waypoints : []).forEach((w) => {
    if (!w || w.lat == null || w.lon == null) return;
    if (/^(TOC|TOD|TOPC|TOPD)$/i.test(String(w.ident || ""))) return;
    pts.push({ lat: Number(w.lat), lon: Number(w.lon), ident: w.ident, via: w.via || "DCT" });
  });
  if (plan.destination_lat != null && plan.destination_lon != null) {
    pts.push({ lat: Number(plan.destination_lat), lon: Number(plan.destination_lon), ident: plan.arr || "", via: "DCT" });
  }
  return pts.filter((p, i, all) => isFinite(p.lat) && isFinite(p.lon) &&
    (i === 0 || Math.abs(p.lat - all[i - 1].lat) > 1e-7 || Math.abs(p.lon - all[i - 1].lon) > 1e-7));
}

function segmentsToRoutePoints(rows) {
  return (Array.isArray(rows) ? rows : []).filter((r) => r && isFiniteCoord(r.lat, r.lon)).map((r) => ({
    lat: Number(r.lat), lon: Number(r.lon), ident: r.ident || "", via: "DCT",
    distance: parseApprox(r.distance) || null,
    track_mag: parseApprox(r.track_mag) || null,
    procApprox: true,
  }));
}

function routePlanSignature(plan) {
  if (!plan) return "";
  const count = Array.isArray(plan.waypoints) ? plan.waypoints.length : 0;
  const dep = plan.saida || {}, arr = plan.chegada || {};
  return [plan.id || "", plan.dep || "", plan.arr || "", plan.route || "", count,
    dep.pista || "", dep.sidIdent || "", dep.inserido ? "1" : "0",
    arr.pista || "", arr.starIdent || "", arr.aproximacaoIdent || "", arr.inserido ? "1" : "0"].join("|");
}

// ---------- Análise de relevo da rota (estimativa para simulação) ----------
// Os dados vêm de /api/terrain/analyze; nada aqui altera rota, posição ou
// limites oficiais. A falha de tile/rede apenas marca "Relevo indisponível".
const TERRAIN_ESTIMATE_NOTE = "Estimativa para simulação. Não substitui MORA/MEA oficiais.";

function terrainCruiseFl(plan) {
  if (!plan) return null;
  const ofp = plan.ofp || {};
  const s = ofp.summary || {};
  if (plan.cruise_alt != null) {
    const ft = Number(plan.cruise_alt);
    return isFinite(ft) && ft > 0 ? Math.round(ft / 100) : null;
  }
  const raw = plan.cruise_fl != null ? plan.cruise_fl
    : (s.initial_altitude || s.cruise_altitude || s.cruise_alt || "");
  if (raw === null || raw === undefined || raw === "") return null;
  const text = String(raw).trim();
  const numeric = Number(text.replace(/[^0-9.]/g, ""));
  if (!isFinite(numeric) || numeric <= 0) return null;
  return Math.round(/^FL/i.test(text) ? numeric : (numeric >= 1000 ? numeric / 100 : numeric));
}

function terrainPointRows(plan) {
  const rows = routeTableRows(plan);
  let index = 0;
  rows.forEach((row) => {
    row.terrainIndex = -1;
    row.terrainElev = "";
    row.terrainSuggested = "";
    row.terrainConflict = false;
    if (row.alternate || row.special || !isFiniteCoord(row.lat, row.lon)) return;
    row.terrainIndex = index++;
  });
  const result = state.terrain.result;
  const legs = result && Array.isArray(result.legs) ? result.legs : [];
  const cruiseFl = terrainCruiseFl(plan);
  rows.forEach((row) => {
    if (row.terrainIndex == null || row.terrainIndex <= 0) return;
    const leg = legs[row.terrainIndex - 1];
    if (!leg) return;
    row.terrainElev = leg.max_elev_ft == null ? "—" : fmtNumber(leg.max_elev_ft) + " ft";
    row.terrainSuggested = leg.suggested_fl == null ? "—" : "FL" + pad3(leg.suggested_fl);
    row.terrainConflict = cruiseFl != null && leg.suggested_fl != null &&
      Number(leg.suggested_fl) > cruiseFl;
  });
  return rows;
}

function cancelTerrainAnalysis() {
  if (state.terrain.pending && state.terrain.requestId) {
    api("/api/terrain/cancel", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: String(state.terrain.requestId) }),
    }).catch(() => {});
  }
  state.terrain.requestId += 1;
  state.terrain.pending = false;
  state.terrain.result = null;
  state.terrain.signature = "";
  state.terrain.legMapIndexes = [];
  state.terrain.profileLegs = [];
}

function terrainFailure(code, reason) {
  return { available: false, code, reason, legs: [] };
}

function requestTerrainAnalysis(plan) {
  if (!plan || routeState !== "c" || !state.terrain.enabled) return;
  const points = [];
  const legMapIndexes = [];
  terrainPointRows(plan).forEach((row) => {
    if (row.terrainIndex == null || row.terrainIndex < 0) return;
    points.push({ lat: Number(row.lat), lon: Number(row.lon), ident: row.ident || "" });
    legMapIndexes.push(row.mapIndex);
  });
  if (points.length < 2) {
    cancelTerrainAnalysis();
    state.terrain.result = terrainFailure("no_route",
      "Informe origem e destino para analisar o relevo.");
    renderTerrainSummary(plan);
    renderTerrainProfile(plan);
    renderRouteDrawer(plan);
    return;
  }
  const cruiseFl = terrainCruiseFl(plan);
  const signature = [routePlanSignature(plan), cruiseFl == null ? "" : cruiseFl,
    state.terrain.corridorNm, state.terrain.clearanceFt, state.terrain.highClearanceFt].join("|");
  if (signature === state.terrain.signature && (state.terrain.pending || state.terrain.result)) {
    renderTerrainSummary(plan);
    renderTerrainProfile(plan);
    return;
  }
  if (state.terrain.pending && state.terrain.requestId) {
    api("/api/terrain/cancel", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: String(state.terrain.requestId) }),
    }).catch(() => {});
  }
  const requestId = ++state.terrain.requestId;
  state.terrain.pending = true;
  state.terrain.signature = signature;
  state.terrain.legMapIndexes = legMapIndexes.slice(1);
  state.terrain.profileLegs = [];
  renderTerrainSummary(plan, true);
  renderTerrainProfile(plan);
  api("/api/terrain/analyze", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      points, request_id: String(requestId), cruise_fl: cruiseFl,
      corridor_nm: state.terrain.corridorNm, clearance_ft: state.terrain.clearanceFt,
      high_clearance_ft: state.terrain.highClearanceFt,
      high_threshold_ft: state.terrain.highThresholdFt,
    }),
  }).then((result) => {
    if (requestId !== state.terrain.requestId) return;
    state.terrain.pending = false;
    state.terrain.result = result && result.available
      ? result
      : terrainFailure("no_elevation", result && result.reason
        ? String(result.reason)
        : "Nenhuma elevação obtida nos tiles Terrarium nem no fallback Open-Meteo.");
    renderTerrainSummary(plan);
    renderTerrainProfile(plan);
    renderRouteDrawer(plan);
  }).catch((err) => {
    if (requestId !== state.terrain.requestId) return;
    state.terrain.pending = false;
    state.terrain.result = terrainFailure("request_error",
      "Falha ao obter elevação: " + (err && err.message ? err.message : "serviço de relevo indisponível"));
    renderTerrainSummary(plan);
    renderTerrainProfile(plan);
    renderRouteDrawer(plan);
  });
}

function renderTerrainSummary(plan, loading) {
  const el = document.getElementById("terrain-summary");
  if (!el) return;
  if (!plan || routeState !== "c" || !state.terrain.enabled) {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  el.classList.remove("hidden");
  if (loading) {
    el.className = "terrain-summary loading";
    el.textContent = "Analisando relevo…";
    return;
  }
  const result = state.terrain.result;
  if (!result || !result.available) {
    const titles = {
      no_route: "Plano sem rota",
      request_error: "Falha ao obter elevação",
      no_elevation: "Elevação não obtida",
      cancelled: "Análise cancelada",
    };
    const title = titles[result && result.code] || "Relevo indisponível";
    const reason = result && result.reason && result.reason !== title && result.reason !== "Relevo indisponível"
      ? ` · ${escHtml(result.reason)}` : "";
    el.className = "terrain-summary unavailable";
    el.innerHTML = `<strong>${escHtml(title)}</strong>${reason}` +
      `<span class="terrain-summary__note">${escHtml(TERRAIN_ESTIMATE_NOTE)}</span>`;
    return;
  }
  el.className = "terrain-summary";
  const conflict = result.conflict
    ? `<span class="terrain-conflict-chip">Nível abaixo do relevo estimado</span>` : "";
  const legLabel = result.peak_leg_label ? ` · trecho ${escHtml(result.peak_leg_label)}` : "";
  el.innerHTML =
    `<b>Elev. máx.</b> ${escHtml(fmtNumber(result.peak_elev_ft))} ft · ` +
    `<b>Alt. mín. sugerida</b> FL${pad3(result.suggested_fl)}` +
    `${legLabel} · faixa ±${escHtml(String(result.corridor_nm))} NM · ` +
    `folga ${escHtml(fmtNumber(result.clearance_ft))} ft` + conflict +
    `<span class="terrain-summary__note">${escHtml(TERRAIN_ESTIMATE_NOTE)}</span>`;
}

function highlightTerrainLeg(legIndex) {
  const raw = state.terrain.legMapIndexes[legIndex];
  const fallback = legIndex + 1;
  const mapIndex = raw == null || Number(raw) < 0 ? fallback : Number(raw);
  highlightRouteLeg(mapIndex);
  const leg = state.terrain.profileLegs[legIndex];
  if (!leg || !routeOverlays || !routeMap) return;
  if (isFiniteCoord(leg.peak_lat, leg.peak_lon)) {
    L.circleMarker([Number(leg.peak_lat), Number(leg.peak_lon)], {
      radius: 5, color: "#fbbf24", weight: 2, fillOpacity: 0.2,
    }).addTo(routeOverlays.hover);
  }
}

function onTerrainProfileMove(event) {
  const svg = document.getElementById("terrain-profile-svg");
  const tip = document.getElementById("terrain-profile-tip");
  const legs = state.terrain.profileLegs || [];
  if (!svg || !tip || !legs.length) return;
  const rect = svg.getBoundingClientRect();
  const viewX = (Number(event.clientX) - rect.left) / Math.max(1, rect.width) * 720;
  let best = null, bestDistance = Infinity;
  legs.forEach((leg) => {
    const distance = Math.abs(leg.x - viewX);
    if (distance < bestDistance) { bestDistance = distance; best = leg; }
  });
  if (!best) return;
  tip.classList.remove("hidden");
  tip.innerHTML = `<b>${escHtml(best.from || "?")} → ${escHtml(best.to || "?")}</b><br>` +
    `Elev. máx. ${escHtml(fmtNumber(best.max_elev_ft))} ft · ` +
    `Alt. mín. FL${pad3(best.suggested_fl)}<br>${escHtml(fmtNumber(best.distance_nm))} NM`;
  tip.style.left = Math.max(0, Math.min(rect.width - 210, event.clientX - rect.left + 8)) + "px";
  tip.style.top = Math.max(0, event.clientY - rect.top + 8) + "px";
  highlightTerrainLeg(best.index);
}

function onTerrainProfileLeave() {
  const tip = document.getElementById("terrain-profile-tip");
  if (tip) tip.classList.add("hidden");
  if (routeOverlays) routeOverlays.hover.clearLayers();
}

function onTerrainProfileClick(event) {
  const svg = document.getElementById("terrain-profile-svg");
  const legs = state.terrain.profileLegs || [];
  if (!svg || !legs.length) return;
  const rect = svg.getBoundingClientRect();
  const viewX = (Number(event.clientX) - rect.left) / Math.max(1, rect.width) * 720;
  let best = null, bestDistance = Infinity;
  legs.forEach((leg) => {
    const distance = Math.abs(leg.x - viewX);
    if (distance < bestDistance) { bestDistance = distance; best = leg; }
  });
  if (best) selectRouteRow(best.index + 1, true);
}

function renderTerrainProfile(plan) {
  const box = document.getElementById("terrain-profile");
  const svg = document.getElementById("terrain-profile-svg");
  const range = document.getElementById("terrain-profile-range");
  if (!box || !svg) {
    if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets(["perfil-vertical"]);
    return;
  }
  const result = state.terrain.result;
  if (!plan || routeState !== "c" || !state.terrain.enabled || state.terrain.pending ||
      !result || !result.available || !Array.isArray(result.legs) || !result.legs.length) {
    box.classList.add("hidden");
    state.terrain.profileLegs = [];
    if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets(["perfil-vertical"]);
    return;
  }
  const valid = result.legs.map((leg, i) => ({ ...leg, index: Number(leg.index ?? i) }))
    .filter((leg) => Number(leg.distance_nm) > 0 &&
      leg.max_elev_ft != null && isFinite(Number(leg.max_elev_ft)));
  if (!valid.length) {
    box.classList.add("hidden");
    state.terrain.profileLegs = [];
    return;
  }
  const W = 720, H = 110, left = 36, right = 12, top = 10, bottom = 26;
  let cum = 0;
  const legs = valid.map((leg) => {
    cum += Number(leg.distance_nm);
    return { ...leg, endNm: cum };
  });
  const total = Math.max(cum, 1);
  const suggestedFt = result.suggested_fl ? Number(result.suggested_fl) * 100 : 0;
  const maxFt = Math.max(1000, suggestedFt, ...legs.map((leg) => Number(leg.max_elev_ft))) * 1.08;
  const x = (nm) => left + (nm / total) * (W - left - right);
  const y = (ft) => H - bottom - (Number(ft) / maxFt) * (H - top - bottom);
  state.terrain.profileLegs = legs.map((leg) => ({ ...leg, x: x(leg.endNm) }));
  const line = [[x(0), y(legs[0].max_elev_ft)]]
    .concat(legs.map((leg) => [x(leg.endNm), y(leg.max_elev_ft)]))
    .map((point) => point.map((n) => n.toFixed(1)).join(",")).join(" ");
  const area = `M ${x(0).toFixed(1)} ${(H - bottom).toFixed(1)} L ` +
    line.split(" ").join(" L ") + ` L ${x(total).toFixed(1)} ${(H - bottom).toFixed(1)} Z`;
  const grid = [0, maxFt / 2, maxFt].map((ft) =>
    `<line x1="${left}" y1="${y(ft).toFixed(1)}" x2="${W - right}" y2="${y(ft).toFixed(1)}" ` +
    `stroke="#243247" stroke-width="1"/>` +
    `<text x="${left - 4}" y="${(y(ft) + 3).toFixed(1)}" text-anchor="end" ` +
    `fill="#8a9bb3" font-size="9">${Math.round(ft / 100)}</text>`
  ).join("");
  const tickStep = Math.max(1, Math.ceil(legs.length / 8));
  const ticks = legs.map((leg, index) => {
    if (index !== legs.length - 1 && index % tickStep !== 0) return "";
    const px = x(leg.endNm).toFixed(1);
    return `<line x1="${px}" y1="${top}" x2="${px}" y2="${H - bottom}" stroke="#243247" stroke-width="1"/>` +
      `<text x="${px}" y="${H - 8}" text-anchor="middle" fill="#8a9bb3" font-size="9">` +
      `${escHtml(String(leg.to || "").slice(0, 6))}</text>`;
  }).join("");
  const peaks = legs.map((leg) =>
    `<circle cx="${x(leg.endNm).toFixed(1)}" cy="${y(leg.max_elev_ft).toFixed(1)}" r="2.5" fill="#fbbf24"/>`
  ).join("");
  const suggested = suggestedFt
    ? `<line x1="${left}" y1="${y(suggestedFt).toFixed(1)}" x2="${W - right}" y2="${y(suggestedFt).toFixed(1)}" ` +
      `stroke="#f87171" stroke-width="1.4" stroke-dasharray="5 4"/>` +
      `<text x="${W - right}" y="${(y(suggestedFt) - 3).toFixed(1)}" text-anchor="end" ` +
      `fill="#fca5a5" font-size="9">FL${pad3(result.suggested_fl)}</text>`
    : "";
  svg.innerHTML = grid + ticks +
    `<path d="${area}" fill="rgba(45,212,191,.13)"/>` +
    `<polyline points="${line}" fill="none" stroke="#2dd4bf" stroke-width="2"/>` + peaks + suggested;
  if (range) range.textContent = `${fmtNumber(Math.round(total))} NM — ${legs.length} trecho(s)`;
  box.classList.remove("hidden");
  if (!svg.dataset.bound) {
    svg.dataset.bound = "1";
    svg.addEventListener("mousemove", onTerrainProfileMove);
    svg.addEventListener("mouseleave", onTerrainProfileLeave);
    svg.addEventListener("click", onTerrainProfileClick);
  }
  const tip = document.getElementById("terrain-profile-tip");
  if (tip) tip.classList.add("hidden");
  if (typeof monitorRefreshDataWidgets === "function") monitorRefreshDataWidgets(["perfil-vertical"]);
}

function drawRouteOnRouteMap(plan) {
  if (!routeMap || !planLayer) return;
  if (plan === undefined) plan = planStore.get();
  const signature = routePlanSignature(plan);
  const changed = signature !== lastRoutePlanSignature;
  lastRoutePlanSignature = signature;
  planLayer.clearLayers();
  clearRouteOverlays();
  const pts = safeFeature("procedureSegments", () => routePointsBasicFromPlan(plan),
    () => routePointsFromPlan(plan), "Procedimentos indisponíveis no mapa");
  if (state.simTrack.enabled) simTrackReset(pts);
  if (!pts.length) {
    routeMapFitted = false;
    try { routeMap.setView(EUROPA_CENTER, EUROPA_ZOOM); } catch (e) {}
    renderRouteDrawer(plan);
    return;
  }
  // Contexto explícito: o mesmo drawRoute atende ao mapa principal, ao mapa do
  // plano e aos widgets do Monitor, sem trocar variáveis globais.
  safeFeature("drawRoute", undefined,
    () => drawRoute(pts, {
      map: routeMap, layer: planLayer, plan, planStyle: true, variant: "plan",
      tocTod: activeTocTod(plan).points, fit: null,
    }),
    "Traçado da rota indisponível");
  if (typeof planRouteExtras !== "undefined" && planRouteExtras.attached) {
    safeFeature("planRouteExtras", undefined, () => {
      planRouteExtras.render(plan);
      return true;
    }, "ETOPS/SID/STAR indisponíveis no mapa do plano");
  }
  if (typeof planWeatherLayers !== "undefined" && planWeatherLayers.attached) {
    safeFeature("planWeatherPlan", undefined, () => {
      if (planWeatherLayers.enabled("metar")) planWeatherLayers.renderMetar();
      return true;
    }, "Meteo do mapa do plano indisponível");
  }
  if (changed) {
    const latlngs = pts.map((p) => [p.lat, p.lon]);
    const fit = () => {
      if (!routeMap) return;
      try {
        routeMap.invalidateSize();
        routeMap.fitBounds(latlngs, { padding: [30, 30], maxZoom: 12 });
        routeMapFitted = true;
      } catch (e) { /* mapa ainda sem tamanho */ }
    };
    fit();
    requestAnimationFrame(fit);
  }
  renderRouteDrawer(plan);
  bindMapFixClicks(pts);
  if (editorOpen) {
    renderEditorPanel(plan);
    updateEditorButtons();
    bindEditorMapEvents();
  }
}

function drawRouteOnMonitorMaps() {
  const maps = (typeof monitorState !== "undefined" && monitorState.maps) || {};
  Object.keys(maps).forEach((key) => {
    const m = maps[key];
    if (!m || !m._simnavRouteLayer) return;
    try { monitorDrawRoute(m, m._simnavRouteLayer); } catch (e) { /* mapa do Monitor */ }
  });
}

let planLayer = null;

// ---------- Route view (compatibilidade) ----------
// initRouteView, initRouteMap e drawRouteOnRouteMap agora vivem no bloco do store acima.

// Hook route map init into setTab for route view
const _origSetTabRoute = setTab;
// We'll patch setTab to init route map when route view shown

const _origRouteTableRows = routeTableRows;
routeTableRows = function (plan) {
  const rows = _origRouteTableRows(plan);
  const act = activeTocTod(plan);
  if (act.calc && act.calc.points && act.calc.points.length) {
    act.calc.points.forEach((pt) => {
      const row = rows.find((r) => r.special && r.ident === pt.ident);
      if (!row) return;
      row.lat = pt.lat;
      row.lon = pt.lon;
      row.distance = fmtNumber(Math.round(pt.distance));
      if (pt.time) row.time_total = String(Math.round(pt.time)) + " min";
      row.detail = (row.detail ? row.detail + " · " : "") + "Calculado";
    });
  }
  if (act.calc && act.calc.simbriefTip) {
    rows.filter((r) => r.special).forEach((r) => { r.title = act.calc.simbriefTip; });
  }
  const missing = plan && plan.airacMissing;
  if (missing && Array.isArray(missing.idents)) {
    rows.forEach((r) => {
      if (missing.idents.indexOf(String(r.ident).toUpperCase()) >= 0) {
        r.title = `${r.ident} não existe no AIRAC ${missing.cycle}`;
        r.airacMissing = true;
      }
    });
  }
  return rows;
};

function bootstrap() {
  initTabs();
  planLayerManager.initUI();
  initRouting();
  initA11y();
  initSearch();
  initChartSearch();
  initActions();
  setupViewer();
  loadConfig();
  loadAppAirac();
  refreshAiracCard();
  checkAirac(false);
  initConnIndicator();
  initTelemetryDebug();
  connectWS();
  loadSavedPlans();
  restorePlanRaw();
  setInterval(() => checkAirac(false), 10 * 60 * 1000);
  window.addEventListener("focus", () => checkAirac(false));
  window.addEventListener("beforeunload", stopTelemetryWS);
}

document.addEventListener("DOMContentLoaded", bootstrap);
