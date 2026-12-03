// Painel de Voo: quatro quadros vazios, PFD vetorial e cache bust novo.
// Teste estático (sem Playwright): `node tests/painel_voo.test.js`.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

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

// ---------- identidade e rotas ----------
ok(html.includes('<span class="rail-label">Painel de Voo</span>'), "rail deveria dizer Painel de Voo");
ok(html.includes('<span class="app-label">Painel de Voo</span>'), "launcher deveria dizer Painel de Voo");
ok(html.includes('aria-label="Painel de Voo"'), "acessibilidade deveria dizer Painel de Voo");
ok(!html.includes("Dados do Voo"), "rótulo antigo Dados do Voo ainda aparece na interface");
ok(html.includes('data-route="#/painel-voo"'), "rota canônica #/painel-voo ausente");
ok(html.includes("navigate('#/painel-voo')"), "navegação canônica ausente");
ok(app.includes('"#/painel-voo": "instr"'), "alias canônico ausente no ROUTE_MAP");
ok(app.includes('"#/dados-voo": "instr"'), "hash antigo #/dados-voo deve ser mantido por compatibilidade");

// ---------- build/cache bust ----------
ok(html.includes("?v=20261125painel30"), "cache bust deveria ser 20261125painel30");
ok(app.includes('build: "painel30"'), "build do diagnóstico deveria ser painel30");
ok(!app.includes('"simnav.monitor.v1"'), "storage antigo do monitor ainda é usado pelo app");
ok(app.includes('MONITOR_STORAGE_KEY = "simnav.painel.v1"'), "storage novo do painel ausente");
ok(app.includes('MONITOR_STATE_KEY = "simnav.painel.estado.v1"'), "storage de estado do painel ausente");

// ---------- quatro quadros realmente vazios ----------
const defaultProfile = slice("const MONITOR_DEFAULT_PROFILE = {", "const MONITOR_WIDGETS = {");
const emptySlots = defaultProfile.match(/\{"id":[1-4],"paginas":\[\]\}/g) || [];
ok(emptySlots.length === 4, `default deveria ter 4 quadros vazios: ${emptySlots.length}`);
ok(!/paginas":\["relogio"\]/.test(defaultProfile), "default não deveria pré-preencher relógio");
ok(app.includes("slots.push({ id: idx, paginas: [] });"), "slots novos dos layouts deveriam nascer vazios");
ok(!app.includes('sl.paginas = ["relogio"]'), "validação ainda força widget no quadro vazio");
ok(app.includes("remBtn.disabled = slot.paginas.length === 0;"), "sidepanel deveria permitir remover o último widget");
ok(app.includes('page.className = "page page--empty";'), "página vazia não é renderizada");
ok(app.includes("mw-empty-card"), "cardzinho de adicionar conteúdo ausente");
ok(app.includes("monitorOpenSlotCatalog"), "catálogo rápido do quadro ausente");
ok(app.includes("monitorUpdateSlotChrome(ss)"), "cabeçalho do quadro não é atualizado ao reconstruir");

// ---------- PFD vetorial ao vivo ----------
const pfd = slice("function monitorRenderPfdWidget(inst) {", "function monitorRenderCombustivelWidget(inst) {");
ok(app.includes("function monitorPfdNum(value)"), "normalizador numérico do PFD ausente");
ok(app.includes("function monitorPfdTargetAltFt()"), "altitude alvo do PFD ausente");
ok(app.includes("function monitorPfdTape(opts)"), "fita do PFD ausente");
ok(pfd.includes('class="mw-pfd-svg"'), "SVG do PFD ausente");
ok(pfd.includes('width="100%" height="100%"'), "SVG do PFD precisa de width/height para ocupar o quadro");
ok(/pfdSky|pfdGround/.test(pfd), "horizonte colorido do PFD ausente");
ok(/indicated_airspeed_kt/.test(pfd) && /true_airspeed_kt/.test(pfd) && /groundspeed_kt/.test(pfd),
  "fita de velocidades IAS/TAS/GS incompleta");
ok(/altitude_msl_ft/.test(pfd) && /altitude_agl_ft/.test(pfd) && /vertical_speed_fpm/.test(pfd),
  "fita de altitude/VS incompleta");
ok(/heading_mag_deg/.test(pfd) && /track_deg/.test(pfd) && /qnh_hpa/.test(pfd) && /outside_temp_c/.test(pfd),
  "proa/QNH/OAT ausentes no PFD");
ok(pfd.includes("AGUARDANDO TELEMETRIA"), "estado sem telemetria ausente no PFD");
ok(pfd.includes("monitorPfdTargetAltFt()"), "alvo de cruzeiro não é usado pelo PFD");
ok(/\$\{targetBanner\}/.test(pfd) && pfd.includes('x="450.4" y="35" text-anchor="middle" fill="#ff00ff"') && !pfd.includes("ALVO DE CRUZEIRO"),
  "altitude selecionada deve ser texto magenta centralizado sobre a fita, sem rótulo");
ok(app.includes("if (n <= 100) n *= 100;"), "cruise_altitude em pés não pode ser multiplicado por 100");
ok(app.includes('monitorRefreshDataWidgets(["telemetria", "nav", "pfd", "combustivel", "motor", "ambiente", "sistemas", "voo-tempos", "clima-vento"])'),
  "PFD e os novos cartões não estão na atualização por telemetria");
ok(app.includes("function monitorPfdRefSpeed(s)") && app.includes("simnav.pfd.ref.v1"),
  "REF configurável do PFD ausente");
ok(app.includes("function monitorPfdBaroMode(s)"), "seletor STD/QNH do PFD ausente");
ok(pfd.includes("s.mach") && pfd.includes("M ${") && !pfd.includes("MACH ${"),
  "indicação Mach do PFD deve usar apenas o prefixo M");
ok(pfd.includes("baroMode") && pfd.includes("baroMode + \" \" + Math.round(qnh)") && pfd.includes("tapeY + tapeH + 30"),
  "ajuste barométrico abaixo da fita de altitude ausente");
ok(pfd.includes('String(Math.round(selSpeed)) + " KT"'), "velocidade selecionada sem unidade KT");
ok(pfd.includes("TRK ${padHeading(trk)}° | TAS") && pfd.includes("OAT ${fmtUnit(oat"),
  "grupos inferiores do PFD não foram reorganizados");
ok(pfd.includes("windArrow") && pfd.includes("rotate(${windDir.toFixed(1)} 342 465)"),
  "seta indicadora da direção do vento ausente");
ok(pfd.includes("vsiNeedle") && pfd.includes("vsiX + vsiW - 4") && pfd.includes('stroke-width="6"') && pfd.includes("vsiX + 17"),
  "ponteiro retangular da razão de subida com ponta fixa no zero ausente");
ok(pfd.includes('<text x="10" y="485">TRK') && pfd.includes('<text x="520" y="485" text-anchor="end">OAT'),
  "linha inferior precisa ficar abaixo do número 300 do arco de proa");
ok(pfd.includes("Math.sin(rad) * 150") && pfd.includes("Math.cos(rad) * 150"),
  "rótulos de bank precisam ficar fora da escada de pitch");
ok(pfd.includes("acx - 40") && pfd.includes("acx + 40") && pfd.includes("acy - 40") && pfd.includes("acy + 40") && !pfd.includes("acy - 34") && !pfd.includes("acy + 34"),
  "indicador de curva deve ser uma única cruz magenta centralizada");

// ---------- quadros limitados e redimensionáveis ----------
ok(css.includes("#view-instr {"), "estilos da tela ausentes");
ok(css.includes("#view-instr:not(.active) { display: none; }"), "tela inativa não pode interceptar cliques do launcher");
ok(css.includes("#view-instr.active { display: flex; }"), "tela ativa precisa manter o layout flex");
ok(/overflow:\s*hidden/.test(css.slice(css.indexOf("#view-instr {"), css.indexOf("#view-instr {") + 400)),
  "tela não contém os quadros");
ok(css.includes(".monitor.layout-2x2"), "grade 2x2 redimensionável ausente");
ok(css.includes(".monitor.layout-1x2"), "grade 1x2 ausente");
ok(css.includes(".monitor.layout-2x3"), "grade 2x3 ausente");
ok(css.includes(".monitor-resizer--v") && css.includes(".monitor-resizer--h"), "divisores arrastáveis ausentes");
ok(css.includes(".mw-slot-catalog"), "catálogo dentro do quadro sem estilo");
ok(css.includes(".mw-pfd-svg"), "SVG do PFD sem estilo de contenção");
ok(app.includes("monitorInvalidateSlotMaps()"), "mapas dos quadros não são invalidados ao redimensionar");
ok(app.includes('profile.grid[axis === "x" ? "col" : "row"]'), "redimensionamento não usa as mesmas chaves col/row lidas na montagem");
ok(app.includes("monitorSave();"), "redimensionamento não é persistido");

// ---------- painéis em vez de quadros (etapa 35) ----------
ok(!app.includes('"QUADRO " + slotState.id'), "o cabeçalho ainda chama o painel de quadro");
ok(!app.includes("Adicionar conteúdo ao quadro"), "acessibilidade ainda usa a palavra quadro");
ok(app.includes('slotState.slotEl.dataset.panelLabel = "PAINEL " + slotState.id'),
  "identificação PAINEL n existe só no DOM, para uso interno");
ok(app.includes("function monitorSlotWidgetTitle") && app.includes("titlePill.textContent = title") &&
  app.includes("titlePill.hidden = !title"),
  "cada painel deveria mostrar o titulo do widget ativo");
ok(app.includes('data-panel-label="PAINEL ${slotState.id}"') && app.includes("<span class=\"mw-empty-card__title\" hidden>"),
  "nome do painel fica oculto no cartão vazio");
ok(app.includes('aria-label="Toque para adicionar painel"'),
  "botão vazio só diz Toque para adicionar painel");
ok(css.includes("top: 50%; left: 50%; transform: translate(-50%, -50%)") && css.includes("min-height: 160px"),
  "cartão vazio precisa ser um retângulo menor com o '+' centralizado");
ok(app.includes('configBtn.className = "slot-config"') && app.includes('aria-label", "Configurar conteúdo"'),
  "botão de configuração do painel ausente ou com nome numerado");
ok(app.includes("header.appendChild(configBtn);") && !app.includes("actions.appendChild(configBtn);"),
  "engrenagem não foi padronizada no canto superior esquerdo");
ok(app.includes('expandBtn.disabled = false;') && !app.includes('expandBtn.classList.toggle("hidden", empty)'),
  "painel vazio continua sem botão de expandir");
ok(!app.includes('title.className = "mw-title"') && app.includes("const title = monitorSlotWidgetTitle(slotState);"),
  "widget nao deve duplicar o titulo dentro do conteudo");
ok(app.includes('class="mw-slot-catalog__save"') && app.includes("monitorSaveNow();"),
  "catálogo não tem botão Salvar que persiste imediatamente");
ok(app.includes('label.textContent = "Salvo"') && app.includes("setTimeout(() => menu.remove(), 450)"),
  "Salvar não dá confirmação visual antes de recolher a janela");
ok(app.includes("monitorArmDotsAutoHide(slotState)") && css.includes(".slot-dots.is-idle"),
  "pontinhos de página não têm auto-ocultação");
ok(app.includes("}, 2600);"), "pontinhos deveriam se recolher após a tela estabilizar");
ok(app.includes("if (timer) clearTimeout(timer);") && app.includes('e.target.closest("button")'),
  "pressão longa ainda pode abrir o painel de edição ao usar botões ou salvar");
ok(css.includes(".monitor > .monitor-slot.expanded[data-slot-id]") && css.includes("grid-column: 1 / -1"),
  "expansão em tela cheia não vale para qualquer painel");
ok(app.includes("// Vale também para o retângulo vazio: expandir é tela cheia para todos.") &&
  app.includes("if (!pages.length) return;") === false,
  "expansão em tela cheia ainda é negada a algum painel");
ok(app.includes('e.target.closest(".mw-empty-card")'),
  "clicar no convite de adicionar ainda expande o painel por engano");
ok(app.includes("function monitorFitSlotMaps") && app.includes("RouteStyle.fitOptions.monitor"),
  "mapa do painel não reenquadra a rota após expandir/recolher");
ok(app.includes('e.target.closest(".mw-map")) return') && app.includes("monitorSetInteractive(slotEl);"),
  "clique no mapa ainda expande o painel ou trava após recolher");
ok(app.includes('monitorDataInstances(["mapa"]).forEach'),
  "mapas em mais de um slot não são redesenhados");
const catalog = slice("const MONITOR_WIDGET_GROUPS = [", "const MONITOR_WIDGET_CATALOG = MONITOR_WIDGET_GROUPS.flatMap");
["voo-tempos", "clima-vento", "cartas-fixadas", "metar-alternativa", "nav", "ambiente", "motor", "combustivel"].forEach((id) =>
  ok(catalog.includes(`id:"${id}"`), `widget ${id} ausente no catálogo`));
ok(catalog.includes('label: "Navegação"') && catalog.includes('label: "Motor"') &&
  catalog.includes('label: "Combustível"') && catalog.includes('label: "Ambiente"') &&
  catalog.includes("hud: true"),
  "catálogo não agrupa as 4 categorias do HUD");
ok(!catalog.includes("carta-aproximacao") && !catalog.includes("carta-aeroporto"),
  "os widgets antigos de carta ainda estão no catálogo");
ok(catalog.includes('id:"cartas-fixadas", titulo:"Cartas"'),
  "o widget de cartas não foi renomeado para Cartas");
ok(app.includes("function monitorSlotViewPages") && app.includes("function monitorPinnedChartsSignature"),
  "o widget de cartas não guarda a escolha do piloto por página");
ok(app.includes("function monitorChartChooser") && app.includes("function monitorSetSlotChartKey") &&
  app.includes("function monitorChartLoad"),
  "Cartas não oferece a lista de pinadas nem abre a carta escolhida no card");
ok(app.includes("monitorNormalizeSlotPages") && app.includes('id === "carta-aproximacao"'),
  "perfis antigos com carta de aproximação/aeroporto não são migrados");
ok(app.includes('case "voo-tempos"') && app.includes('case "clima-vento"') && app.includes('case "cartas-fixadas"') &&
  app.includes('case "metar-alternativa"') && app.includes('case "nav"') && app.includes('case "ambiente"') && app.includes('case "motor"'),
  "novos widgets não estão no despachante de dados");
const metarCard = slice("// Prepara o METAR do plano para o mesmo decodificador", "function monitorRenderTafWidget(inst)");
ok(metarCard.includes("planStore.get()") && metarCard.includes("planRoleIcao(plan, role)"),
  "cartões METAR não leem origem/destino/alternativa do plano ativo");
ok(metarCard.includes("meteoResultHtml(payload") && metarCard.includes("monitorMetarDecodeInput(") &&
  metarCard.includes("meteoBindResult("),
  "cartão METAR não traz a tela de Clima para dentro do painel");
ok(metarCard.includes("ids: false") && metarCard.includes("compact: true"),
  "cartão METAR ainda pode duplicar os IDs globais da tela de Clima");
ok(metarCard.includes("info.__source") && !metarCard.includes("meteoLoad("),
  "cartão METAR não informa a fonte ou busca um aeroporto fora do plano");
const tempos = slice("function monitorRenderVooTemposWidget(inst) {", "function monitorRenderClimaVentoWidget(inst) {");
ok(tempos.includes("t.est_time_enroute") && tempos.includes("t.est_out") && tempos.includes("t.est_in"),
  "cartão de tempos deveria usar apenas os tempos publicados no OFP");
ok(!/Date\.now\(\)\s*-\s*/.test(tempos), "cartão de tempos não pode inventar um horômetro próprio");
ok(tempos.includes("x.time_leg"), "tempo entre fixos não está sendo lido do navlog");
const cartasFixadas = slice("function monitorChartChooser(inst) {", "function monitorRenderPerfilVerticalWidget(inst) {");
ok(cartasFixadas.includes("monitorPinnedCharts(planStore.get())") &&
  cartasFixadas.includes("Qual carta?"),
  "cartão de cartas não oferece só as cartas fixadas do plano para escolha");
ok(cartasFixadas.includes("pdfjsLib.getDocument({ url })") &&
  cartasFixadas.includes('stage.className = "mw-chart-stage"') &&
  cartasFixadas.includes("monitorChartRenderPage(inst)"),
  "a carta escolhida não está sendo renderizada dentro do quadro");
ok(cartasFixadas.includes("entry.chartKey = key") && cartasFixadas.includes("monitorSaveNow()"),
  "a escolha da carta não fica salva por página do painel");
ok(cartasFixadas.includes('stage.addEventListener("wheel"') &&
  cartasFixadas.includes("e.ctrlKey") && cartasFixadas.includes("monitorChartZoomAt") &&
  cartasFixadas.includes("Math.min(availW"),
  "o PDF no card não tem zoom com o mouse nem enquadra a página inteira");
ok(cartasFixadas.includes('"Adicionar outra carta"') && cartasFixadas.includes("monitorAddChartPage"),
  "a seta do card não adiciona outra página de carta");
ok(cartasFixadas.includes('mk("⟲", "Rotacionar 90° à esquerda"') &&
  cartasFixadas.includes("monitorChartRotate(inst, -1)") &&
  cartasFixadas.includes('mk("⟳", "Rotacionar 90° à direita"') &&
  cartasFixadas.includes("monitorChartRotate(inst, 1)") &&
  cartasFixadas.includes("rotation: inst.chartRotation"),
  "o card não permite girar a carta para os dois lados");
ok(cartasFixadas.includes('mk("+", "Adicionar outra carta"') &&
  (cartasFixadas.match(/mk\(/g) || []).length === 3 &&
  !cartasFixadas.includes('mk("−"') && !cartasFixadas.includes("Ampliar") &&
  !cartasFixadas.includes("Maximizar") && !cartasFixadas.includes("monitorChartMaximize"),
  "a barra do card ainda tem botões de zoom/maximizar em vez de só girar e adicionar");
ok(cartasFixadas.includes("function monitorChartInsets") &&
  cartasFixadas.includes("stage.style.padding") &&
  cartasFixadas.includes("stage.scrollLeft = canvas.offsetLeft") &&
  cartasFixadas.includes("stage.scrollTop = canvas.offsetTop"),
  "o card ainda usa uma moldura/transform que corta a folha em vez de área de rolagem");
ok(!cartasFixadas.includes('mk("Trocar"') && !cartasFixadas.includes("Escolher outra carta pinada"),
  "o card ainda oferece trocar a carta em vez de adicionar outra página");
ok(!app.includes("current.length > 6") && !app.includes("slot.paginas.length >= 6"),
  "o painel ainda limita a seis páginas");
ok(!cartasFixadas.includes("openChart(") && !cartasFixadas.includes("flightCharts.list"),
  "o cartão de cartas ainda abre o visualizador grande ou troca de carta por lá");
const cartasViews = slice("function monitorSlotViewPages(paginas, slotId)", "function monitorDataInstances(ids)");
ok(!cartasViews.includes("pinned.forEach") && cartasViews.includes("chartKey"),
  "Cartas ainda está escolhendo cartas automaticamente para cada página");
ok(html.includes('id="v-rotate-left"') && html.includes('title="Rotacionar 90° à esquerda"') &&
  html.includes('id="v-rotate"') && html.includes('title="Rotacionar 90° à direita"') &&
  html.includes('id="v-fit"') && html.includes('title="Maximizar"'),
  "o visualizador grande não tem maximizar e girar para os dois lados");
ok(app.includes("pdfRotation: 0") && app.includes("async function rotateChart") &&
  app.includes("const step = dir < 0 ? -90 : 90") &&
  app.includes('bind("v-rotate-left", () => rotateChart(-1))') &&
  app.includes('bind("v-rotate", () => rotateChart(1))') &&
  app.includes("rotation: state.pdfRotation"),
  "a rotação para esquerda/direita não foi ligada ao visualizador grande");
ok(app.includes("Math.max(0.05, Math.min(4, Math.min(w / viewport.width, h / viewport.height)))"),
  "o ajustar à tela do visualizador ainda limita a escala e corta a carta");
const openBtn = html.match(/<a id="v-open"[^>]*>([\s\S]*?)<\/a>/);
ok(openBtn && openBtn[1].replace(/<[^>]*>/g, "").trim() === "" &&
  html.includes("title=\"Imprimir ou salvar a carta\"") &&
  html.includes("M6 9V3h12v6") && !/>Abrir </.test(html),
  "o botão externo do visualizador deve mostrar só o ícone de impressora");
ok(html.includes("&amp;cartas7"), "cache-bust do painel não foi atualizado");

console.log(`OK: ${checks} verificações do Painel de Voo.`);
