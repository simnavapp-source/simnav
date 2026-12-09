// Interface do gerador de traslado (ferry flight).
// Roda sem Playwright: `node tests/ferry_ui.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('id="choice-ferry"') &&
   html.includes("<span class=\"plan-action__title\">Voo de Traslado</span>"),
  "cartão 'Voo de Traslado' ausente na tela inicial");
ok(html.includes('id="route-state-f"'), "estado do traslado ausente");
ok(html.includes('id="ferry-profile"') && html.includes('id="ferry-autonomy-hint"'),
  "seleção de perfil/autonomia ausente");
ok(html.includes('id="ferry-profile-gate"') && html.includes('id="ferry-setup-profile"'),
  "aviso para cadastrar aeronave ausente");
ok(html.indexOf('id="ferry-profile"') < html.indexOf('id="ferry-profile-gate"') &&
  html.indexOf('id="ferry-profile"') < html.indexOf('id="ferry-planner"'),
  "o seletor de aeronave não pode ficar dentro do painel que some quando o perfil está incompleto");
ok(html.includes('id="ferry-ready-profiles"') && app.includes("data-ferry-use"),
  "atalhos para perfis prontos ausentes no bloqueio");
ok(app.includes("firstReady") && app.includes("populateFerryProfileSelect(res.profile.id)"),
  "o seletor não prefere um perfil pronto nem acompanha o perfil recém-salvo");
ok(!html.includes('id="ferry-autonomy"') && !html.includes('id="ferry-runway"') &&
  !html.includes('id="ferry-paved"'),
  "autonomia/pista ainda são campos manuais");
ok(html.includes('id="ferry-profile-filters"') && html.includes('id="ferry-international"') &&
  html.includes('id="ferry-avoid"'),
  "filtros derivados do perfil/país ausentes");
ok(html.includes('id="ferry-dep-list"') && html.includes('id="ferry-arr-list"'),
  "autocomplete de origem/destino ausente");
ok(!html.includes('id="ferry-map"') && html.includes('data-ferry-pick="dep"') &&
  html.includes("Escolher no mapa do plano"),
  "o mapinha do traslado deve sair; a escolha passa a ser no mapa do plano");
ok(html.includes('id="ferry-generate"') && html.includes('id="ferry-results"'),
  "botão/resultado do gerador ausentes");

ok(app.includes('["a", "b", "c", "f"].forEach'), "showRouteState não conhece o estado f");
ok(app.includes("function ferryAutonomyForProfile(") && app.includes("c.capacidadeKg"),
  "autonomia derivada do perfil ausente");
ok(app.includes("if (!(ferryAutonomyForProfile(perfil) > 0))") &&
  app.includes('faltam.push("consumo de cruzeiro com TAS ou autonomia declarada")'),
  "o status de traslado pronto precisa exigir autonomia realmente calculável");
ok(app.includes("function publishedFerryRange(profile)") &&
  app.includes('const own = numOrNull(p.combustivel && p.combustivel.rangePublicadoNm)') &&
  app.includes('const tabela = WIKITABLE_PUBLIC_SPECS[normAircraftCode(p.icao)]') &&
  app.includes('Math.min(range, publicRange.nm)'),
  "o alcance publicado precisa limitar o traslado quando a autonomia declarada estiver vazia");
ok(app.includes('profileField("pf-range"') &&
  app.includes('rangePublicadoNm: numOrNull(val("pf-range"))') &&
  app.includes('Nunca é preenchido pela busca') &&
  app.includes('Alcance limitado ao dado público'),
  "o alcance público vai em campo próprio e aparece como limite no traslado");
ok(app.includes("function ferryProfileFilters(") && app.includes("operacoes.surfaces") &&
  app.includes("minRunwayFt"),
  "filtros de pista do perfil ausentes");
ok(app.includes("function initFerryPlanPreview(") && app.includes("ferryState.previewLayer") &&
  app.includes("function renderFerryMap("),
  "prévia da malha no mapa grande do plano ausente");
const ferryMapBody = app.slice(app.indexOf("function renderFerryMap("), app.indexOf("function renderFerryResult("));
ok(ferryMapBody.includes("drawRoute(") && ferryMapBody.includes("planStyle: true") &&
  ferryMapBody.includes('via: "DCT"') && ferryMapBody.includes("map: routeMap") &&
  ferryMapBody.includes("airportMode: true"),
  "a malha DCT deve ser desenhada no mapa do plano com o visual magenta do plano");
ok(app.includes("const airportMode") && app.includes("if (!airportMode) points.forEach(") &&
  app.includes('role === "escala"') && app.includes("data-airport-icao"),
  "os pontos da malha devem ser aeroportos (hover/clique), não waypoints");
ok(html.includes('id="ferry-save"') && html.includes('id="ferry-load"') &&
  app.includes('FERRY_SAVE_KEY = "simnav.ferry.saved.v1"') &&
  app.includes("function saveFerryPlan(") && app.includes("function loadFerryPlan("),
  "salvar/carregar escala ausente");
ok(app.includes("const fromMemory") && app.includes("recuperada da sessão") &&
  app.includes("result: ferryState.result"),
  "Carregar escala deve recuperar a malha viva em memória, sem exigir salvamento");
ok(app.includes("function clearFerryPlan(") && app.includes("Limpar o traslado?") &&
  app.includes('action === "clear")') &&
  app.includes('if (routeState === "f") clearFerryPlan(true)') &&
  app.includes('if (routeState === "f") clearFerryPlan(false)') &&
  app.includes("clearPlan(false, { keepRouteState: true, keepStorage: true })"),
  "a lixeira na tela de traslado deve limpar malha/rota e permanecer no traslado");
ok(!ferryMapBody.includes("L.polyline") && !ferryMapBody.includes("L.circleMarker") &&
  !ferryMapBody.includes("procApprox"),
  "a prévia não deve criar polylines/fixos próprios");
ok(app.includes('routeMap.on("click"') && app.includes('routeState !== "f"'),
  "Escolher no mapa deve usar o mapa do plano somente no estado de traslado");
ok(app.includes('"/api/ferry/plan"') && app.includes("surfaces: f.surfaces") &&
  app.includes("fuel_type: f.fuelType"),
  "frontend não envia superfícies/tipo de combustível do perfil ao gerador");
ok(app.includes('id="pf-combustivel-tipo"') && app.includes('value="avgas"') &&
  app.includes("fuelType: p.combustivel.tipo"),
  "tipo de combustível (jet/avgas) não está no cadastro da aeronave");
ok(app.includes('"/api/route/autoroute"') && app.includes('provider: "routefinder"'),
  "rotas das pernas não usam o Autoroute");
ok(app.includes('const route = cleanRouteForSimbrief(resp.route || "");'),
  "rotas das pernas não removem SID/STAR (rota é rota, procedimento é procedimento)");
ok(app.includes("function openFerryLegInPlan(") && app.includes('showRouteState("b")'),
  "abertura da perna no plano manual ausente");
const openLegBody = app.slice(app.indexOf("async function openFerryLegInPlan("), app.indexOf("async function generateFerryPlan("));
ok(openLegBody.includes("ferryState.previewLayer.clearLayers()") &&
  openLegBody.includes("Carregar escala"),
  "abrir uma perna deve limpar a prévia da malha e avisar que dá para carregá-la depois");
ok(app.includes("leg.alternate") && app.includes('setAirportFieldFromPlan("alt"'),
  "alternativa automática da perna ausente");
ok(app.includes('id="pf-capacidade"') || app.includes('"pf-capacidade"'),
  "campo de capacidade de combustível ausente no perfil");
ok(!app.includes("criar plano de voo automático para o traslado"),
  "gerador não deve criar OFP automaticamente");
ok(html.includes('id="ferry-pax"') && html.includes('id="ferry-cargo"') &&
   html.includes('id="ferry-payload-hint"'),
  "campos locais de passageiros/carga do traslado ausentes");
ok(app.includes("function ferryPayloadForPlan(") && app.includes("payload zero") &&
   app.includes("p.pesos && p.pesos.paxWgt"),
  "o cálculo do payload do traslado precisa usar o peso do cadastro sem alterá-lo");
ok(openLegBody.includes("clearAutoOfpFieldsForFerry()") &&
   openLegBody.includes('set("ofp-payload"') && openLegBody.includes('set("ofp-cargo"'),
  "abrir uma perna precisa zerar/aplicar o payload local no formulário");
const payloadBody = app.slice(app.indexOf("function ferryPayloadForPlan("), app.indexOf("// @ifr-fuel-rules-end"));
ok(app.includes("ferryPayloadForPlan(profile") && !payloadBody.includes("cfgState.perfis"),
  "o payload do traslado não pode gravar no perfil salvo");
ok(app.includes('pax: ferryState.payload.pax_count') &&
   app.includes('cargo_extra_kg: ferryState.payload.cargo_kg'),
  "os extras informados no traslado precisam constar no pedido/resultado");
ok(app.includes("pax: val(\"ferry-pax\")") && app.includes("cargo: val(\"ferry-cargo\")"),
  "salvar/carregar escala precisa preservar passageiros e carga extra");

ok(html.includes('id="ferry-ifr-rule"') && html.includes('id="ferry-ifr-engine"') &&
   html.includes("A mesma escolha vale para cada perna aberta no planejamento IFR"),
  "a regra IFR de combustível precisa estar também no painel de traslado");
ok(app.includes("function ferryIfrRuleForResult(") &&
   app.includes("detectIfrFuelRuleForEndpoints(result && result.dep, result && result.arr"),
  "o traslado precisa detectar a regra oficial por origem/destino");
ok(openLegBody.includes("const val = (id) =>") &&
   openLegBody.includes('set("route-ifr-rule", val("ferry-ifr-rule") || "auto")') &&
   openLegBody.includes('set("route-ifr-engine", val("ferry-ifr-engine") || "auto")'),
  "abrir uma perna precisa levar a regra do traslado para o plano IFR");
ok(app.includes('ifrRule: val("ferry-ifr-rule") || "auto"') &&
   app.includes('set("ferry-ifr-rule", dataLoaded.ifrRule || "auto")'),
  "salvar/carregar escala precisa preservar a regra IFR escolhida");
ok(app.includes("function vfrReserveMinutesFor(") &&
   app.includes('return dayNight === "diurno" ? 30 : 45;') &&
   app.includes("A regra IFR de combustível não é aplicada"),
  "o plano VFR manual usa 30/45 min VFR e não recebe os mínimos IFR");

ok(html.includes('id="ferry-print"') && html.includes("Imprimir planejamento") &&
   html.includes('stroke-linejoin="round"') &&
   app.includes('document.getElementById("ferry-print")') &&
   app.includes("function printFerryPlan(") && !app.includes("data-ferry-print"),
  "o botão de impressão precisa ficar ao lado de Carregar escala, com ícone de impressora");
ok(app.includes("function ferryRouteSvg(") &&
   app.includes("<polyline points='\" + line + \"'") &&
   app.includes("Traçado DCT entre escalas") &&
   app.includes("130 + pts.length * 26") && app.includes("occupied.reduce") &&
   app.includes("paint-order='stroke fill'"),
  "o PDF do traslado precisa desenhar a rota com rótulos legíveis e sem truncamento");
ok(app.includes("<th>Acumulado</th><th>ETE</th><th>Uso do range</th>") &&
   app.includes("Escalas · primeiro ao último aeroporto"),
  "o PDF do traslado precisa descrever cada perna com distância, ETE e uso do range");
ok(app.includes("Regra IFR de combustível</h2>") &&
   app.includes("cell(\"Origem da escolha\"") && app.includes("cell(\"Reserva final\""),
  "o PDF do traslado precisa registrar a regra oficial e sua origem");
ok(app.includes(".ferry-map{display:block;width:100%;height:auto") &&
   app.includes("simnavPrintHtml(html)") && app.includes("simnav-print-frame"),
  "o traçado impresso precisa caber na página e imprimir na própria janela");

ok(app.includes('if (key === "dep" && /^[A-Z0-9]{4}$/.test(q))') &&
   app.includes('document.getElementById("ferry-arr")') &&
   app.includes("document.activeElement === els.input"),
  "a origem do traslado precisa saltar para o destino ao completar 4 caracteres");
ok(app.includes('const nextId = id === "route-orig" ? "route-dest" : "route-alt";') &&
   app.includes("code.length === 4"),
  "no planejamento normal: origem → destino → alternativa ao completar 4 caracteres");
ok(app.includes('radius: 10, color: "#ffffff", weight: 2, fillColor: endpointColor, fillOpacity: 1, zIndexOffset: 800') &&
   app.includes('radius: 10, color: "#ffffff", weight: 2, fillColor: destColor, fillOpacity: 1, zIndexOffset: 800') &&
   app.includes('fillColor: "#f59e0b", fillOpacity: 1, zIndexOffset: 800'),
  "origem verde, destino vermelho e alternativa âmbar precisam ficar acima dos outros pontos");

ok(html.includes('id="ferry-via"') && html.includes("Escala preferida (ICAO, opcional)"),
  "o campo de escala preferida do traslado está ausente");
ok(app.includes("function ferryResultHasStop(") &&
   app.includes("function mergeFerryResults(") &&
   app.includes("function planFerryWithVia(") &&
   app.includes("function ferryPostPlan("),
  "o traslado precisa combinar as pernas da escala preferida");
ok(app.includes('const viaRaw = val("ferry-via")') &&
   app.includes("planFerryWithVia(result, payload, via)") &&
   app.includes('arr: via') && app.includes('dep: via'),
  "gerar escalas precisa dividir o pedido em origem → escala → destino");
ok(app.includes("ferryResultHasStop(direct, via)") &&
   app.includes("já está na malha direta") &&
   app.includes("a malha direta foi mantida"),
  "a malha direta precisa ser usada quando já contém a escala, com aviso em caso de falha");
ok(app.includes('via: val("ferry-via")') &&
   app.includes('set("ferry-via", dataLoaded.via || "")') &&
   app.includes('"ferry-avoid", "ferry-via"'),
  "salvar/carregar/limpar escala precisa preservar a escala preferida");

ok(html.includes("?v=20261125painel30") && html.includes("&amp;fuel30") &&
   app.includes('build: "painel30"'),
  "cache bust/build não foi atualizado");

console.log(`${checks} checks OK`);
