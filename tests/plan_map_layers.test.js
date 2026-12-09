// Validação estática da etapa 2: barra de chips, gerenciador central de camadas,
// preferências persistidas e tema claro/escuro do mapa do Plano de Voo.
// Não depende de Playwright; roda com `node tests/plan_map_layers.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const routeStyle = fs.readFileSync(path.join(root, "simnav", "static", "route-style.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

const start = app.indexOf("const PLAN_ICON_PATHS = {");
const end = app.indexOf("function planMapPrefsFromStorage()");
ok(start > 0 && end > start, "registro declarativo de camadas não encontrado no app.js");
const snippet = app.slice(start, end);
const context = {};
vm.runInNewContext(
  snippet + "\n;globalThis.__decl = { PLAN_LAYER_DEFS, PLAN_WEATHER_DEFS, pmIcon, PLAN_ICON_PATHS };",
  context
);
const { PLAN_LAYER_DEFS, PLAN_WEATHER_DEFS, pmIcon, PLAN_ICON_PATHS } = context.__decl;

const expectedIds = [
  "route", "etops", "airports", "navaids", "ndb", "fixes", "ruler", "airways",
  "oceanic", "fir", "uir", "airspace", "theme",
];
ok(PLAN_LAYER_DEFS.length === expectedIds.length, "quantidade de chips diferente do esperado");
ok(expectedIds.every((id) => PLAN_LAYER_DEFS.some((d) => d.id === id)), "chips obrigatórios ausentes");
ok(PLAN_LAYER_DEFS.every((d) => /^[A-Za-zÀ-ÿ0-9 /().-]+$/.test(d.label)), "rótulo com ícone unicode");

ok(!PLAN_LAYER_DEFS.some((d) => d.id === "nats" || d.id === "pacots"),
  "NATS/PACOTS não podem voltar como camadas de mapa sem fonte integrada");
const oceanic = PLAN_LAYER_DEFS.find((d) => d.id === "oceanic");
ok(oceanic && oceanic.kind === "vector" &&
  oceanic.external === "https://www.flycharts.app/oceanictracks",
  "chip NATS/PACOTS deve desenhar tracks e manter link de consulta");
ok(app.includes('class="airport-gear-btn pm-external-btn"') &&
  app.includes('rel="noopener noreferrer"'),
  "link externo do chip NATS/PACOTS ausente ou sem rel seguro");
ok(css.includes(".plan-oceanic-label") && css.includes(".pm-toolbar a.airport-gear-btn"),
  "CSS do overlay/consulta NATS/PACOTS ausente");
ok(css.includes("--maptool-h: 36px") && css.includes("--maptool-radius: 14px") &&
  css.includes("--maptool-active: #279653"),
  "tokens visuais da toolbar (altura, raio e verde ativo) ausentes");
ok(css.includes("font: 600 12px/1 var(--maptool-font)") &&
  css.includes("background: var(--maptool-active); border-color: var(--maptool-active-line); color: #fff;"),
  "toolbar deve usar IBM Plex Sans/600 e preenchimento verde no ativo");
ok(html.includes("IBM+Plex+Sans") && html.includes("wght@500;600"),
  "IBM Plex Sans não carregada");
ok(css.includes("--maptool-idle") && css.includes(".maptool-dock.is-collapsed .maptool-items"),
  "toolbar recolhível/inativa sem fundo cinza definido");
ok(app.includes('setupMapToolbarDock($("map-layers"), "map")') &&
  app.includes('setupMapToolbarDock(host, "plan")'),
  "toolbar flutuante não inicializada nos dois mapas");
// Arrastar o mapa não pode soltar o pino da toolbar (a fita métrica depende
// disso para continuar a medição sem reabrir a barra a cada ajuste de mapa).
ok(app.includes("const dragged = pressStart && ev.detail !== 0") &&
  app.includes("if (dragged) return;"),
  "arrastar o mapa não pode desbloquear/recolher a toolbar fixada");

const airways = PLAN_LAYER_DEFS.find((d) => d.id === "airways");
ok(airways.filter === "airways" && airways.minZoom === 6, "filtro/gate de aerovias ausente");
ok(
  PLAN_LAYER_DEFS.filter((d) => ["nav", "vector"].includes(d.kind)).length === 10,
  "grupos vetoriais esperados: etops, oceanic, airports, navaids, ndb, fixes, airways, fir, uir, airspace"
);
ok(!PLAN_LAYER_DEFS.some((d) => d.id === "procedures"),
  "SID/STAR não é chip de camada; o overlay segue o procedimento escolhido");

const EXPECTED_WEATHER_IDS = [
  "metar", "rainviewer", "significant", "sigmet", "tfr", "windbarbs",
  "jetstream", "turbulence", "icing", "reflectivity", "cloudcover", "isa",
  "mslp", "tropopause", "visibility", "convective", "highcloud", "midcloud", "lowcloud",
];
ok(PLAN_WEATHER_DEFS.filter((d) => d.group === "active").length === EXPECTED_WEATHER_IDS.length,
  "todas as camadas com fonte gratuita devem estar ativas no painel");
ok(PLAN_WEATHER_DEFS.filter((d) => d.group === "locked").length === 0, "painel não pode ter camadas bloqueadas");
ok(!PLAN_WEATHER_DEFS.some((d) => d.id === "verticalvelocity"), "velocidade vertical não tem API keyless e deve ser descartada");
ok(app.includes('class="pm-filter-group"'), "chip de Aerovias e select não estão agrupados");
ok(css.includes(".pm-filter-group") && css.includes("width: 72px"), "select High/Low/All não está compacto");

Object.keys(PLAN_ICON_PATHS).forEach((name) => {
  const svg = pmIcon(name, 14);
  ok(/^<svg width="14" height="14"/.test(svg), `ícone ${name} sem width/height explícitos`);
  ok(!/[^\x00-\x7F]/.test(svg), `ícone ${name} contém unicode`);
});
ok(PLAN_ICON_PATHS.airports.includes('fill="currentColor"') &&
   PLAN_ICON_PATHS.airports.includes('stroke="none"') &&
   PLAN_ICON_PATHS.airports.includes("fill-rule=\"evenodd\"") &&
   !PLAN_ICON_PATHS.airports.includes("-color.svg") &&
   !app.includes("airports: '<path d=\"M3 20h18"),
  "a barra precisa usar o aeroporto com pista em currentColor, sem cor própria e sem o desenho preenchido");

["plan-map-toolbar", "plan-weather-rail", "plan-weather-panel", "plan-weather-groups", "plan-weather-close"].forEach((id) => {
  ok(html.includes(`id="${id}"`), `elemento #${id} ausente do index.html`);
});
ok(html.includes("<span>Camadas Meteorológicas</span>"), "título do painel meteorológico ausente");
ok(!html.includes("Navigraph Charts") && !html.includes("BLOQUEADOS"), "painel ainda menciona Navigraph ou itens bloqueados");
ok(html.includes('data-pm-panel="map"') && html.includes('data-pm-panel="layers"'), "botões mapa/camadas ausentes");
const svgTags = html.match(/<svg\b[^>]*>/g) || [];
ok(svgTags.length > 0, "nenhum svg encontrado no index.html");
svgTags.forEach((tag) => {
  ok(/\bwidth=/.test(tag) && /\bheight=/.test(tag), "svg do index.html sem width/height");
});

[
  "const planLayerManager = {",
  "initUI()", "syncToolbar()", "renderWeatherPanel()", "showWeatherPanel(show)",
  "mount(map)", "unmount()", "applyLayer(def)", "setEnabled(id, on)", "setFilter(name, value)",
  "setTheme(theme)", "applyTheme(theme)", "applyPreferences(raw)", "persist()",
].forEach((needle) => ok(app.includes(needle), `método do gerenciador ausente: ${needle}`));
ok(app.includes("body: JSON.stringify({ map: { plan: prefs } })"), "preferências não gravadas em map.plan");
ok(app.includes("clearTimeout(this.persistTimer)") && app.includes("}, 250);"), "persistência sem debounce entre toggles");
ok(app.includes('zoomPosition: "topleft", fullscreen: true'), "zoom/fullscreen do topo esquerdo ausentes");
ok(app.includes("planLayerManager.mount(routeMap)"), "gerenciador não montado em initRouteMap");
ok(app.includes("planLayerManager.applyPreferences(mp.plan || planMapPrefsFromStorage())"), "preferências não restauradas em loadConfig");
ok(app.includes("planLayerManager.initUI()"), "barra não inicializada no bootstrap");

[".pm-toolbar", ".pm-chip", ".pm-rail__btn", ".pm-weather-panel", ".pm-weather-panel__body",
  ".plan-screen.theme-dark", ".leaflet-tile-pane"].forEach((needle) => {
  ok(css.includes(needle), `regra CSS ausente: ${needle}`);
});

// Rota: um único módulo de estilo compartilhado por plano, SimBrief, Monitor
// e espelho. Halo fino magenta, setas, triângulos e rótulos preservados.
ok(html.includes("route-style.js?v=") && html.indexOf("route-style.js") < html.indexOf("app.js?v="),
  "módulo único de estilo não carregado antes do app.js");
ok(app.includes("function drawRoute(points, options)"), "drawRoute com opções não encontrado");
ok(app.includes('const ctxMap = (options && options.map) || state.map;') &&
  app.includes('const ctxLayer = (options && options.layer) || state.routeLayer;') &&
  app.includes('const ctxPlan = options && Object.prototype.hasOwnProperty.call(options, "plan")'),
  "desenho da rota ainda acoplado a globais");
ok(app.includes('const planStyle = !!(options && (options.planStyle || options.variant === "plan"));'),
  "variante de estilo do mapa ausente");
ok(routeStyle.includes('casing: { color: "#a02c30", weight: 6, opacity: 0.35 }'),
  "halo fino do módulo de rota ausente");
ok(routeStyle.includes('line: { color: "#e8575a", weight: 4, opacity: 0.95 }'),
  "linha magenta refinada do módulo de rota ausente");
ok(routeStyle.includes('fix: { color: "#d100b8", strokeWidth: 2, tipClass: "fix-label-tip" }'),
  "marcador magenta do módulo de rota ausente");
ok(app.includes('fixLabelClass = style.fix.tipClass'), "rótulo de fixo não usa a paleta compartilhada");
ok(app.includes('airportLabelClass = style.labels.airport'), "rótulo de aeroporto não usa a paleta compartilhada");
ok(!app.includes('planStyle ? "#0b1220"') && !app.includes('planStyle ? "#ffffff"'),
  "estilo preto/branco da etapa 3 ainda presente");
ok(!app.includes('className: "fix-square"') && app.includes('className: "fix-tri",'),
  "marcador quadrado da etapa 3 ainda presente");
ok(app.includes('const routePane = RouteStyle.ensurePane(ctxMap);') &&
  routeStyle.includes('zIndex: 450'), "rota não está acima das aerovias");
ok(app.includes('pane: routePane, color: casingColor') && app.includes('pane: routePane, color: lineColor'),
  "casing/linha não usam a paleta compartilhada");
ok(routeStyle.includes('alternate: { color: "#7b8794", weight: 2, opacity: 0.85, dashArray: "4 5", marker: "#f59e0b" }'),
  "rota alternativa cinza pontilhada ausente no módulo compartilhado");
ok(app.includes('variant: "plan"') && app.includes('variant: "monitor"') &&
  app.includes("RouteStyle.pointsFromPlan(plan, true)"),
  "Monitor/espelho não usam o mesmo algoritmo e pontos do plano");
ok(app.includes("tocTod: activeTocTod(plan).points") && !app.includes("const prevMap = state.map"),
  "TOC/TOD ou contexto explícito da rota ausente");

// Rótulos de trecho: distância, proa e aerovia no ponto médio.
ok(!app.includes("if (planStyle) continue;"), "rótulos de distância/proa ainda suprimidos no plano");
ok(app.includes('const rowByPoint = {};') && app.includes("rowByPoint[normIdent(b.ident)]"),
  "rótulos não usam a mesma fonte da tabela do plano");
ok(app.includes("(planStyle ? '<div class=\"seg-aw\"></div>' : '')"), "aerovia ausente no rótulo do trecho");
ok(app.includes("const aw = (row && row.airway ? String(row.airway) : (segAw[i] || \"DCT\"))"),
  "aerovia do trecho não usa a coluna Aerovia da tabela com fallback DCT");
ok(app.includes("const detailed = !planStyle || zoom >= 8;") &&
  app.includes('distEl.style.display = detailed ? "" : "none";'),
  "declutter por zoom dos rótulos de trecho ausente");
ok(app.includes('const minLen = planStyle ? (detailed ? 70 : 45) : 70;') &&
  app.includes("if (planStyle && mapEl)"),
  "declutter/aerovia vazou para o Monitor");
ok(app.includes("if (detailed) distEl.innerHTML"), "distância/proa não aparecem em zoom médio/alto");
ok(app.includes(".plan-aw-rot span, .plan-aw-label span"), "anti-colisão com aerovias do fundo ausente");
ok(css.includes(".seg-aw") && css.includes("background: rgba(255,255,255,.82)"),
  "rótulo de trecho sem fundo semitransparente/aerovia estilizada");

// Etapa 4: navdata no mapa do plano reaproveitando os grupos do gerenciador.
ok(app.includes("const planNavLayers = {"), "consumidor de navdata do mapa do plano ausente");
ok(app.includes('NAV_LAYERS: ["airports", "navaids", "fixes", "airways"]'), "camadas de navdata esperadas ausentes");
ok(app.includes('`/api/navdata/geo?bbox=${bbox}&zoom=${zoom}&layers=${this.NAV_LAYERS.join(",")}`'),
  "endpoint /api/navdata/geo não reutilizado no mapa do plano");
ok(app.includes("setTimeout(() => this.refresh(), 250)"), "debounce de pan/zoom ausente");
ok(app.includes("if (seq !== this.seq || !this.attached) return;"), "guarda de requisições obsoletas ausente");
ok(app.includes("planLayerManager.groups"), "grupos do gerenciador não reaproveitados");
ok(app.includes("planLayerManager.renderer()"), "renderer Canvas compartilhado não usado");
ok(app.includes("planNavLayers.attach(routeMap)"), "navdata não anexada em initRouteMap");
ok(app.includes("planNavLayers.detach()"), "navdata não destacada em destroyRouteMap");
ok(app.includes("planLayerManager.handlers.filter.airways = (value) => this.applyAirwayFilter(value)"),
  "filtro High/Low/All não conectado ao gerenciador");
[">= 9", ">= 10", ">= 12"].forEach((gate) =>
  ok(app.includes(`zoom ${gate}`), `gate de declutter ${gate} ausente`));
ok(app.includes('"Dados de navegação indisponíveis no mapa do plano. "') &&
  app.includes("A API não respondeu; os últimos dados desenhados foram mantidos."),
  "degradação graciosa de navdata ausente com texto completo");
ok(app.includes("viewportCache: new Map()"), "cache de viewport da navdata ausente");
ok(app.includes('${escHtml(String(f.fix1 || ""))} &rarr; ${escHtml(String(f.fix2 || ""))}') &&
  app.includes('f.direction === "one-way" ? "Sentido único" : "Bidirecional"'),
  "tooltip de aerovia não mostra extremos/direção");
ok(app.includes("function refreshGeo()") && app.includes("function renderGeo(data)"),
  "consumidor original de /api/navdata/geo da aba #mapa foi alterado/removido");
ok(css.includes(".leaflet-tooltip.plan-nav-tip"), "CSS das etiquetas de navdata ausente");

// Etapa 5: aerovias com rótulos rotacionados, seta de direção e FL em tooltip.
ok(app.includes("segmentAngle(f, readable)"), "cálculo do ângulo da aerovia ausente");
ok(app.includes("pointAt(f, t)"), "interpolação do ponto do rótulo/seta ausente");
ok(app.includes('className: "plan-aw-rot"'), "rótulo rotacionado de aerovia ausente");
ok(app.includes('className: "plan-aw-arrow"'), "seta de direção de aerovia ausente");
ok(app.includes('<svg width="14" height="14" viewBox="0 0 14 14" fill="none"'), "SVG da seta sem width/height explícitos");
ok(app.includes("FL${pad3(f.min_fl)}–FL${pad3(f.max_fl)}"), "tooltip com FL mín/máx ausente");
ok(app.includes("zoom >= 7 ? this.near(visible, this.map.getCenter(), zoom >= 10 ? 80 : 40) : []"),
  "declutter por zoom das aerovias ausente");
ok(app.includes("const labelled = new Set();"), "deduplicação de rótulos de aerovia ausente");
ok(app.includes("const [alat, alon] = ll(a);"), "proximidade de segmentos de aerovia não suportada");
ok(css.includes(".plan-aw-rot span") && css.includes(".plan-aw-arrow svg"),
  "CSS dos rótulos/setas de aerovia ausente");

// Etapa 6: FIR/UIR locais, ETOPS e SID/STAR; NATS/PACOTS viraram overlay + link.
ok(app.includes("const planAirspaceLayers = {"), "serviço FIR/UIR ausente");
ok(app.includes('fetch("data/fir-uir.json")'), "GeoJSON local de FIR/UIR não carregado");
ok(app.includes('split(["lower", "both"])') && app.includes('split(["upper", "both"])'),
  "separação FIR/UIR por UL_VISIBLE ausente");
ok(app.includes('fillOpacity: 0.1') && app.includes('fillOpacity: 0.07'),
  "preenchimento translúcido de FIR/UIR ausente");
ok(app.includes("planAirspaceLayers.attach(routeMap)") && app.includes("planAirspaceLayers.detach()"),
  "serviço FIR/UIR não anexado/destacado");
ok(app.includes("const planRouteExtras = {"), "serviço de ETOPS/SID/STAR ausente");
ok(app.includes("renderEtops()") && app.includes("renderProcedures()"), "renderizações de ETOPS/SID/STAR ausentes");
ok(app.includes("`/api/procedures?icao=${encodeURIComponent(job.icao)}`"),
  "endpoint /api/procedures não reutilizado");
ok(app.includes('dashArray: "4 5"'), "trechos ETOPS sem cobertura pontilhados ausentes");
ok(app.includes("activeProfileForPlan(plan)") && app.includes("etopsthreshold") &&
  app.includes("(perfil)"), "ETOPS deve usar o limiar configurado no perfil");
ok(app.includes("ETOPS_OEI_FACTOR") && app.includes("etopsAirportAdequate") &&
  app.includes("minRunwayFt") && app.includes("rwy_ft") && app.includes("surface"),
  "ETOPS deve considerar velocidade OEI e adequação de pista");
ok(app.includes("ETOPS_SAMPLE_STEP_NM") && app.includes("pointOnTrack(points, cumulative"),
  "ETOPS deve amostrar a rota inteira, não só o meio");
ok(app.includes("Sem alternativa ETOPS") && app.includes("gaps.forEach"),
  "ETOPS deve marcar trechos sem alternativa");
ok(app.includes('profileField("pf-oei-speed"') &&
  app.includes('["pf-oei-speed", "oei_tas_kt"]') &&
  app.includes("profileSb.oei_tas_kt"),
  "campo Velocidade OEI do perfil não alimenta o ETOPS");
ok(app.includes("const planOceanicTracks = {") && app.includes("api.flycharts.app/track"),
  "overlay NATS/PACOTS não busca a fonte FlyCharts/FAA");
ok(app.includes("parseCoord") && app.includes("/api/navdata/resolve"),
  "overlay NATS/PACOTS não resolve waypoints nomeados/coordenadas");
ok(app.includes("trackTokens(") && app.includes("p0_code") && app.includes("p1_code"),
  "overlay NATS/PACOTS deve incluir as pontas publicadas da track");
ok(app.includes("planOceanicTracks.ensure()") && app.includes("planOceanicTracks.updateChip()"),
  "overlay NATS/PACOTS não é carregado/atualizado com o chip");
ok(app.includes("procCache: new Map()"), "cache de procedimentos ausente");
ok(app.includes("planRouteExtras.render(plan)"), "ETOPS/SID/STAR não renderizados na troca de plano");
ok(app.includes("planRouteExtras.renderEtops()"), "ETOPS não atualizado com a navdata");
const firPath = path.join(root, "simnav", "static", "data", "fir-uir.json");
ok(fs.existsSync(firPath), "arquivo simnav/static/data/fir-uir.json ausente");
if (fs.existsSync(firPath)) {
  const fir = JSON.parse(fs.readFileSync(firPath, "utf8"));
  ok(fir.type === "FeatureCollection" && fir.features.length === 110, "GeoJSON de FIR/UIR inesperado");
  ok(fir.features.every((f) => f.properties && f.properties.UL_VISIBLE), "feição FIR/UIR sem UL_VISIBLE");
  ok(fir.features.every((f) => f.geometry && /Polygon/.test(f.geometry.type)), "geometria FIR/UIR inválida");
}
ok(fs.existsSync(path.join(root, "simnav", "static", "data", "README.md")), "attribution do GeoJSON ausente");

// Espaços aéreos: camada própria com snapshot DECEA, tipificação e filtro.
ok(app.includes("const airspaceBR = {") && app.includes('fetch("data/airspaces-br.json")'),
  "camada de espaços aéreos/DECEA não carregada");
ok(app.includes("AIRSPACE_TYPES") && app.includes("AIRSPACE_DEFAULT_TYPES") &&
  app.includes("data-airspace-filter-gear") && app.includes("airspace-pop"),
  "tipificação/filtro/popup dos espaços aéreos ausentes");
ok(html.includes("data-airspace-toggle") && html.includes("data-airspace-filter-gear"),
  "chips de espaços aéreos ausentes no mapa principal");
ok(css.includes(".airspace-filter-pop") && css.includes(".airspace-pop__grid"),
  "visual do filtro/popup de espaços aéreos ausente");
const airspacePath = path.join(root, "simnav", "static", "data", "airspaces-br.json");
ok(fs.existsSync(airspacePath), "arquivo simnav/static/data/airspaces-br.json ausente");
if (fs.existsSync(airspacePath)) {
  const airspaces = JSON.parse(fs.readFileSync(airspacePath, "utf8"));
  ok(airspaces.type === "FeatureCollection" && airspaces.features.length > 1000,
    "GeoJSON de espaços aéreos inesperado");
  ok(["FIR", "TMA", "CTR", "CTA", "ATZ", "P", "R", "D", "ADIZ"].every(
    (code) => airspaces.counts && airspaces.counts[code] > 0),
  "tipos essenciais de espaço aéreo ausentes");
  ok(airspaces.features.every((f) => f.properties && f.properties.p &&
    f.properties.id && f.properties.lo && f.properties.hi && Array.isArray(f.properties.b)),
  "feição de espaço aéreo sem tipificação/limites/bbox");
  ok(airspaces.features.every((f) => f.geometry && f.geometry.type === "Polygon"),
    "geometria de espaço aéreo inválida");
  ok(airspaces.disclaimer && /classe ICAO/i.test(airspaces.disclaimer),
    "ressalva da classe ICAO ausente no snapshot");
}

// Camadas meteorológicas: apenas fontes 100% gratuitas, sem itens bloqueados.
const activeWeather = PLAN_WEATHER_DEFS.filter((d) => d.group === "active");
const lockedWeather = PLAN_WEATHER_DEFS.filter((d) => d.group === "locked");
ok(activeWeather.every((d) => d.kind === "wx" && d.available === true), "camada ativa sem origem gratuita declarada");
ok(lockedWeather.length === 0, "painel ainda contém camadas bloqueadas");
ok(activeWeather.map((d) => d.id).join(",") === EXPECTED_WEATHER_IDS.join(","), "camadas ativas inesperadas");
ok(activeWeather.every((d) => /^(aviationweather\.gov(?: \([^)]+\))?|RainViewer|FAA ArcGIS|Open-Meteo)$/.test(d.source)),
  "fonte gratuita inesperada");
ok(activeWeather.filter((d) => d.opacity !== undefined).length === 13, "camadas novas sem opacidade declarada");
ok(app.includes("function planLayerDef(id)"), "lookup unificado de camadas ausente");
ok(app.includes('kind: "wx"'), "tipo wx não registrado no gerenciador");
ok(app.includes("const planWeatherLayers = {"), "serviço meteorológico do mapa ausente");
ok(app.includes('"/api/plan-weather/radar"') && app.includes('"/api/plan-weather/significant"') &&
  app.includes('"/api/plan-weather/tfr"') && app.includes('/api/plan-weather/wind?${params}'),
  "endpoints proxy de meteorologia não utilizados");
ok(app.includes('"/api/plan-weather/gairmet"') && app.includes('/api/plan-weather/fields?${params}') &&
  app.includes("renderHazards()") && app.includes("renderFields()") && app.includes("renderConvective()") &&
  app.includes("renderReflectivity(v)"), "novas camadas gratuitas não conectadas ao proxy/cache");
ok(app.includes("scheduleFields(immediate)") && app.includes("clearTimeout(this.fieldTimer)") &&
  app.includes("if (seq !== this.fieldSeq || !this.attached || !data) return;"),
  "cache/debounce das novas camadas ausente");
ok(app.includes("this.pending[key] = api(url).catch(() => null)"), "cache de promises meteorológicas ausente");
ok(app.includes("if (value && value.available !== false) this.data[key] = value;"), "resultados indisponíveis não são cacheados");
ok(app.includes("planWeatherLayers.attach(routeMap)") && app.includes("planWeatherLayers.detach()"),
  "serviço meteorológico não anexado/destacado");
ok(app.includes("planWeatherLayers.ensure(id)"), "ativação de camada meteorológica não conectada");
ok(app.includes("planWeatherLayers.onZoomEnd()"), "atualização de wind barbs por zoom ausente");
ok(app.includes("map.on(\"moveend\", this.moveHandler)") && app.includes("this.map.off(\"moveend\", this.moveHandler)"),
  "atualização de clima/TFR por pan ausente");
ok(app.includes("coordInView(points)") && app.includes("south <= b.getNorth() + 1"),
  "interseção bbox de polígono ausente");
ok(app.includes("onLayerDisabled(id)") && app.includes("if (id === \"rainviewer\") { this.clearRadar(); return; }") &&
  app.includes("if (id === \"windbarbs\")") && app.includes("if (id === \"metar\")"),
  "limpeza das camadas ao desativar ausente");
ok(app.includes("clearRadar()") && app.includes("group.removeLayer(this.radarLayer)"), "radar não é removido do grupo");
ok(app.includes("dashArray: umbrella ? \"5 4\" : undefined"), "visão guarda-chuva de clima significativo ausente");
ok(app.includes("AIRMET ativos:"), "contagem de AIRMET sem coordenadas não informada");
ok(app.includes("this.metarRetries < 4") && app.includes("this.metarTimer = setTimeout"),
  "nova tentativa de METAR após reload ausente");
ok(app.includes("if (!data) return data;"), "degradação de radar sem apagar camada anterior ausente");
ok(app.includes("L.tileLayer(") && app.includes("/256/{z}/{x}/{y}/2/1_1.png"), "camada de radar RainViewer ausente");
ok(app.includes("attribution: \"Radar: RainViewer\""), "atribuição do radar ausente");
ok(app.includes("plan-wind-barb") && app.includes('<svg width="20" height="20"'), "wind barb sem SVG com width/height");
ok(app.includes("this.hazardColor(item.hazard)"), "coloração por perigo de SIGMET ausente");
ok(app.includes("planLayerManager.group(\"tfr\")"), "grupo de TFR não utilizado");
ok(app.includes('role="button" tabindex="0" aria-pressed="false"'), "item do painel sem estado ligado/desligado");
ok(!app.includes('aria-disabled="${locked}"') && !app.includes("is-locked") && !css.includes(".pm-weather-item.is-locked"),
  "itens bloqueados/cadeados ainda presentes no painel");
ok(app.includes("aria-pressed", "String(on)"), "estado ligado/desligado do painel não exposto");
ok(css.includes(".pm-weather-item.is-toggle.on") && css.includes(".plan-wind-barb"), "CSS da etapa 7 ausente");
const pyWeather = fs.readFileSync(path.join(root, "simnav", "planweather.py"), "utf8");
[
  "RAINVIEWER_META", "AVIATION_BASE", "TFR_QUERY", "OPEN_METEO", "GAIRMET", "FIELD_VARIABLES",
  "async def radar(self)", "async def significant(self)", "async def tfr(self)", "async def wind(self, lats: List[float], lons: List[float])",
  "async def gairmet(self)", "async def fields(self, lats: List[float], lons: List[float])",
  'return {"available": False', "def _simplify(", "def _cloud_top_fl(", "MAX_WIND_POINTS = 60",
].forEach((needle) => ok(pyWeather.includes(needle), `backend meteorológico ausente: ${needle}`));
ok(!pyWeather.includes("api_key") && !pyWeather.includes("subscription"), "backend exige chave/assinatura paga");
const routeSrc = fs.readFileSync(path.join(root, "simnav", "api", "routes.py"), "utf8");
["/api/plan-weather/radar", "/api/plan-weather/significant", "/api/plan-weather/tfr", "/api/plan-weather/wind",
  "/api/plan-weather/gairmet", "/api/plan-weather/fields", "PlanWeatherClient(",
].forEach((needle) => ok(routeSrc.includes(needle), `endpoint ausente: ${needle}`));

// Etapa 8: acessibilidade/HTML, attribution localizada e controles por tela.
function auditSvg(source, label) {
  const tags = source.match(/<svg\b[^>]*>/g) || [];
  ok(tags.length > 0, `nenhum svg em ${label}`);
  const count = (tag, attr) =>
    (tag.match(new RegExp("(^|\\s)" + attr + "\\s*=", "g")) || []).length;
  tags.forEach((tag) => {
    ok(count(tag, "width") === 1 && count(tag, "height") === 1, `svg em ${label} sem width/height únicos`);
  });
}
auditSvg(app, "app.js");
auditSvg(html, "index.html");
["↗", "‹", "↑"].forEach((glyph) => {
  ok(!app.includes(glyph) && !html.includes(glyph), `ícone unicode ${glyph} ainda presente`);
});
ok((app.match(/&copy; Colaboradores do OpenStreetMap/g) || []).length === 1,
  "atribuição OSM deve existir uma única vez (constante compartilhada)");
ok(!app.includes("attribution: \"&copy; OpenStreetMap contributors\""), "atribuição antiga ainda presente");
ok(app.includes("tile.openstreetmap.org") && app.includes("tile.opentopomap.org") &&
  app.includes("tiles.maps.eox.at"), "registro de fontes gratuitas incompleto");
ok(!app.includes("server.arcgisonline.com") && !app.includes("basemaps.cartocdn.com") &&
  !app.includes("api_key"), "fonte que exige chave/API ainda em uso");
ok(app.includes("maxNativeZoom: 19") && app.includes("maxNativeZoom: 17") &&
  app.includes("maxNativeZoom: 18") && app.includes("maxNativeZoom: 14"),
  "teto de detalhe por fonte ausente");
ok(app.includes("map.setMaxZoom(def.maxZoom)"), "zoom máximo do mapa não acompanha a fonte");
ok((app.match(/maxNativeZoom: 7/g) || []).length === 2 &&
  !app.includes("maxZoom: 10"), "radar ainda pede zooms não suportados pelo RainViewer");
ok(css.includes(".leaflet-tile-pane { filter: none; }"), "filtro antigo ainda apaga as cores do radar");
ok(app.includes('zoomPosition: "topleft", fullscreen: true'), "controles do plano não estão no topo esquerdo");
ok(app.includes("const controlPosition = opts.zoomPosition || \"bottomright\""), "Monitor deve manter controles em bottomright");
const zoomToFullscreen = app.slice(
  app.indexOf('L.control.zoom({ position: controlPosition }).addTo(map);'),
  app.indexOf("if (opts.fullscreen) {")
);
ok(zoomToFullscreen.length > 0 && zoomToFullscreen.includes("pm-crosshair-btn") &&
  zoomToFullscreen.includes("data-follow-crosshair") &&
  zoomToFullscreen.includes("opts.crosshair !== false"),
  "mira deve ficar entre o zoom e o fullscreen (logo abaixo do −)");
ok(app.includes("mountRouteMap(mapDiv, { interactive: true, crosshair: false })"),
  "Monitor não deve receber a mira de follow");
ok(css.includes(".back-btn svg, .chart-back svg, #map-mode svg, #chart-links svg"),
  "alinhamento dos ícones SVG de navegação ausente");
ok(app.includes("const UI_ICON_PATHS = {") && app.indexOf("const UI_ICON_PATHS") < app.indexOf("const PLAN_ICON_PATHS"),
  "ícones de navegação inicial não foram movidos para o topo");
ok(app.includes("uiIcon(\"back\")") && app.includes("uiIcon(\"external\")"), "ícones de navegação não usam uiIcon");

// Nuvens: heatmap contínuo, seletor de nível, legenda e tooltip sem rótulos soltos.
ok(app.includes('const CLOUD_LEVEL_IDS = ["lowcloud", "midcloud", "highcloud"]'),
  "níveis de nuvens não enumerados");
ok(app.includes("renderCloudLevel(id, group, points, opacity)") &&
  app.includes("L.imageOverlay(url, bounds"), "heatmap contínuo de nuvens ausente");
ok(app.includes("Cobertura de nuvens (%)") && app.includes("0%") && app.includes("100%") &&
  app.includes("pm-cloud-legend__ramp"), "legenda 0-100% do heatmap ausente");
ok(app.includes("data-plan-cloud-level") && app.includes("setCloudLevel(id)"),
  "seletor de nível da camada de nuvens ausente");
ok(!app.includes("const text = `FL${fl}` + (isFinite(cover)"),
  "rótulos soltos FL<nível> <percentual>% ainda são gerados");
ok(app.includes("Cobertura de nuvens ${spec.label}") && app.includes("&middot;"),
  "tooltip com FL/percentual do ponto ausente");
ok(!app.includes("plan-cloud-top") || !app.includes("wxLabelIcon(`FL"),
  "legado de rótulos de topo de nuvem ainda em uso");

// Campos contínuos despoluídos: raster/contorno compartilhado, legenda,
// inspetor único e números apenas como exceção controlada.
ok(app.includes("const WX_FIELD_SPECS = {") && app.includes("wxInterpolate(points, lat, lon"),
  "registro compartilhado de campos/interpolação ausente");
ok(!app.includes("renderFieldPoint(id, group, p, op, zoom)"),
  "gerador antigo de rótulos soltos ainda existe");
ok(!/`TROP FL\$\{/.test(app) && !/`\$\{kt\}kt`/.test(app) && !/`TOP FL\$\{/.test(app),
  "rótulos poluentes TROP/kt/TOP ainda são gerados");
ok(app.includes("renderJetContours(group, points, box)") && app.includes("const thresholds = [60, 80, 100, 120]"),
  "isotacas do jet stream ausentes");
ok(app.includes("L.polygon(coords, {") && !/`TOP FL\$\{fl\}/.test(app),
  "topos convectivos ainda usam etiqueta em vez de mancha");
ok(html.includes('id="plan-wx-legends"') && css.includes(".pm-legend-panel"),
  "painel de legendas no canto inferior esquerdo ausente");
ok(app.includes('data-legend-toggle') && app.includes("aria-expanded="),
  "legenda recolhível ausente");
ok(app.includes('map.on("click", this.clickHandler)') && app.includes('map.on("mousemove", this.hoverHandler)'),
  "inspetor de clique/hover ausente");
ok(app.includes("Previsão: ${escHtml(String(time))}") && app.includes("&middot; ${Math.round(dir)}°"),
  "inspetor não mostra horário/direção de todas as camadas ativas");
ok(app.includes("if (!prefs.showValues || zoom < 8") && app.includes("route.some(") &&
  app.includes("placed.some((q) => planLabelOverlaps"),
  "números opcionais sem gate de zoom/anti-colisão");
ok(app.includes("showValues: false, valueLayer: \"visibility\"") &&
  app.includes('data-plan-show-values') && app.includes("data-plan-value-layer"),
  "toggle 'Mostrar valores' não está desligado por padrão ou falta seletor de camada");
ok(app.includes("data-plan-jet-level") && app.includes("levels: [{ id: \"250\"") &&
  PLAN_WEATHER_DEFS.every((d) => d.info && d.info.length > 20),
  "seletor de nível do jet stream ou explicações (i) ausentes");
ok(app.includes("if (nm < 1) return \"#dc2626\"") && app.includes("if (nm < 5) return \"#ca8a04\""),
  "faixas de visibilidade divergentes da legenda");
ok(!/plan-jet-barb[\s\S]{0,300}`\$\{Math\.round\(kt\)\}kt`/.test(app),
  "barbelas do jet stream ainda mostram número por padrão");

// Etapa 9: biblioteca de cenários removida; nada de scenery/scenarios pode restar.
["cfg-card-cenarios", "cfg-scn-auto", "cfg-scn-root", "cfg-scn-updated", "cfg-scn-warning",
  "cfg-scn-scan", "cfg-scn-reload", "cfg-scn-cancel", "cfg-scn-progress", "cfg-scn-bar",
  "cfg-scn-list"].forEach((id) => ok(!html.includes(`id="${id}"`), `controle de cenário remanescente: #${id}`));
ok(!html.includes('data-layer="scenery"'), "chip 'Cenário do aeroporto' ainda presente no mapa");
ok(!app.includes("sceneryUI") && !app.includes("bindSceneryPopup") &&
  !app.includes("sceneryDetailCache") && !app.includes("cfg-scn-"),
  "código da biblioteca de cenários ainda está no app.js");
ok(!css.includes(".scn-"), "CSS da biblioteca de cenários ainda está presente");
["/api/scenery/status", "/api/scenery/progress", "/api/scenery/scan", "/api/scenery/cancel",
  "/api/scenery/sources/{source_id}", "/api/scenery/reorder", "/api/scenery/airport/{icao}",
  "/api/scenery/duplicate", "/api/scenery/near"].forEach((endpoint) =>
  ok(!routeSrc.includes(endpoint), `endpoint de cenários não removido: ${endpoint}`));
const configSrc = fs.readFileSync(path.join(root, "simnav", "config.py"), "utf8");
ok(!configSrc.includes('"scenarios": {') && !configSrc.includes('"auto_detect": True'),
  "configuração antiga de cenários ainda está nos defaults");
ok(!configSrc.includes('"scenery": False'), "camada scenery ainda está nos defaults do backend");
ok(configSrc.includes("_drop_legacy_scenarios"), "preferências antigas de cenários não são ignoradas na leitura");

// Etapa 10: análise de relevo (AWS Terrarium) integrada ao plano de voo.
["cfg-card-terrain", "cfg-terrain-enabled", "cfg-terrain-corridor", "cfg-terrain-clearance",
  "cfg-terrain-high-clearance", "route-level", "route-terrain-hint", "terrain-summary", "terrain-profile",
  "terrain-profile-svg", "terrain-profile-range", "terrain-profile-tip"].forEach((id) =>
  ok(html.includes(`id="${id}"`), `elemento de relevo ausente: #${id}`));
ok(html.includes('id="cfg-terrain-corridor"') && html.includes('<option value="5">±5 NM</option>') &&
  html.includes('<option value="10" selected>±10 NM</option>') &&
  html.includes('<option value="20">±20 NM</option>'), "faixa lateral 5/10/20 NM ausente");
ok(html.includes("Estimativa para simulação. Não substitui MORA/MEA oficiais."),
  "aviso fixo de estimativa ausente no plano manual");
ok(app.includes('const TERRAIN_ANALYSIS_ATTRIBUTION') &&
  app.includes("Mapzen/AWS Terrain Tiles") && app.includes("Open-Meteo Elevation (CC BY 4.0)"),
  "atribuição completa dos dados de relevo ausente");
ok(!app.includes('class="plan-foot-attr"') &&
  !app.includes("${escHtml(TERRAIN_ANALYSIS_ATTRIBUTION)}"),
  "atribuição de relevo ainda aparece no rodapé do plano");
ok(app.includes('key: "terrainElev", label: "Elev. máx. (ft)"') &&
  app.includes('key: "terrainSuggested", label: "Alt. mín. sugerida"'),
  "colunas de elevação e altitude mínima ausentes na tabela do plano");
ok(app.includes("simnav.route.columns.v2"), "versão das colunas da tabela não foi atualizada");
ok(app.includes("function requestTerrainAnalysis(plan)") &&
  app.includes('api("/api/terrain/analyze"') && app.includes('api("/api/terrain/cancel"'),
  "cálculo/cancelamento da análise de relevo não conectado");
ok(app.includes("Relevo indisponível") && app.includes("cancelTerrainAnalysis()"),
  "falha de relevo ou cancelamento de cálculo antigo não tratados");
ok(app.includes("function renderTerrainProfile(plan)") &&
  app.includes("function onTerrainProfileMove(event)") && app.includes("highlightTerrainLeg("),
  "perfil vertical com hover/destaque no mapa ausente");
ok(app.includes("terrain-conflict") && css.includes(".route-table tr.terrain-conflict"),
  "destaque vermelho de conflito ausente");
ok(app.includes('"/api/terrain/analyze"') && routeSrc.includes('"/api/terrain/analyze"') &&
  routeSrc.includes('"/api/terrain/cancel"'), "endpoints de relevo ausentes no backend");
ok(configSrc.includes('"terrain": {') && configSrc.includes('"corridor_nm": 10') &&
  configSrc.includes('"clearance_ft": 1000'), "configuração padrão de relevo ausente");
ok(app.includes("state.terrain.enabled = v.terrainEnabled") &&
  app.includes('state.terrain.signature = ""') && app.includes("requestTerrainAnalysis(activePlan)"),
  "salvar configuração de relevo não recalcula a análise ativa");
ok(app.includes("index: Number(leg.index ?? i)") && app.includes("Number(raw) < 0 ? fallback : Number(raw)"),
  "índice do perfil/destaque do mapa não preserva o trecho original");

console.log(`${checks} checks OK`);
