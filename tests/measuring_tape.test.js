// Contrato da ferramenta Measuring Tape do mapa do Plano de Voo (etapa 56).
// Clique adiciona ponto, arrasto desenha a reta e mostra rumo + distância.
// Roda sem Playwright: `node tests/measuring_tape.test.js`.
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

const start = app.indexOf("const planMeasureTool = {");
const end = app.indexOf("const planNavLayers = {");
ok(start > 0 && end > start, "objeto da Measuring Tape não encontrado");
const context = {
  _haversineNm(lat1, lon1, lat2, lon2) {
    const r = Math.PI / 180;
    const dLat = (lat2 - lat1) * r, dLon = (lon2 - lon1) * r;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
    return 3440.065 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  },
  _bearingDeg(lat1, lon1, lat2, lon2) {
    const r = Math.PI / 180;
    const p1 = lat1 * r, p2 = lat2 * r, dl = (lon2 - lon1) * r;
    const y = Math.sin(dl) * Math.cos(p2);
    const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
    return (Math.atan2(y, x) / r + 360) % 360;
  },
  fmt(value, digits = 0) { return Number(value).toFixed(digits); },
  L: { DomEvent: { preventDefault(ev) { ev.__prevented = true; } } },
  document: { getElementById() { return null; } },
};
vm.runInNewContext(
  app.slice(start, end) + "\n;globalThis.__tool = planMeasureTool;",
  context
);
const tool = context.__tool;

ok(/^Rumo 90° · 60\.\d NM · 111\.\d km$/.test(tool.text({ lat: 0, lng: 0 }, { lat: 0, lng: 1 })),
  "a medição lateral de 1° no equador precisa dizer rumo 90°, NM antes de km");
ok(/^Rumo 270° · 60\.\d NM · 111\.\d km$/.test(tool.text({ lat: 0, lng: 1 }, { lat: 0, lng: 0 })),
  "a medição no sentido contrário precisa dizer rumo 270° com NM antes do km");
ok(/^Rumo 0° · 60\.\d NM · 111\.\d km$/.test(tool.text({ lat: 0, lng: 0 }, { lat: 1, lng: 0 })),
  "a medição para o norte precisa dizer rumo 0° e as duas unidades na ordem da aviação");

ok(app.includes('{ id: "ruler", label: "Measuring Tape", icon: "ruler", kind: "tool", on: false }'),
  "o chip da Measuring Tape precisa continuar com o rótulo aprovado");
ok(app.includes('planMeasureTool.setActive(!!on)'),
  "o chip precisa ativar e desativar a ferramenta de medição");
ok(app.includes("planMeasureTool.syncFromPrefs()"),
  "a preferência salva precisa sincronizar a ferramenta na abertura");
ok(app.includes('if (def.id === "ruler") { this.prefs.layers[def.id] = false; return; }'),
  "a ferramenta precisa abrir desarmada mesmo se a config antiga estiver ligada");
ok(app.includes("planMeasureTool.attach(routeMap)") && app.includes("planMeasureTool.detach()"),
  "a ferramenta precisa ser anexada e removida com o mapa do plano");
ok(app.includes('["click", click], ["mousemove", move], ["contextmenu", contextMenu],') &&
   app.includes('["touchstart", touchStart], ["touchmove", touchMove], ["touchend", touchEnd],'),
  "a ferramenta precisa ouvir clique, mouse, botão direito e toque (tablet)");
ok(app.includes('document.addEventListener("keydown", this.keyHandler)') &&
   app.includes('if (ev.key === "Escape" && this.active) this.setActive(false)'),
  "Esc precisa desativar a medição");
ok(app.includes("onContextMenu(ev, opts)") && app.includes("oe.__planEditorHandled = true") &&
   app.includes("Fita limpa. Use o menu para adicionar o ponto ou meça de novo."),
  "o botão direito precisa limpar a fita mantendo a ferramenta ativa");
ok(app.includes("showPlanContextMenu(ev, leg != null") && app.includes('{ kind: "map", latlng }') &&
   app.includes("planMeasureTool.onContextMenu(ev, { skipMenu: true })"),
  "o botão direito precisa abrir o menu de ponto no local medido, inclusive sobre trechos");

const oe = { preventDefault() {}, stopPropagation() {} };
tool.active = true;
tool.group = { clearLayers() { oe.cleared = true; } };
tool.anchor = { lat: -23.4, lng: -46.5 };
tool.count = 4;
tool.onContextMenu({ originalEvent: oe });
ok(tool.count === 0 && tool.anchor === null && oe.cleared && oe.__prevented &&
   tool.active === true,
"limpar com botão direito precisa apagar os trechos, impedir o menu e manter a ferramenta ativa");

ok(app.includes('host.classList.toggle("is-measuring", next)'),
  "o cursor de mais precisa ser ativado quando a ferramenta liga");
ok(app.includes("this.group = L.layerGroup().addTo(this.map)") &&
   app.includes("this.map.removeLayer(this.group)"),
  "a medição precisa criar e remover seu próprio grupo de desenhos");
ok(app.includes("exitAirportPickMode()") && app.includes("ferryState.pickTarget = null"),
  "ativar a medição precisa desarmar a escolha de aeroportos");
ok(app.includes("L.circleMarker(ll, {") && app.includes("this.anchor = ll"),
  "o clique precisa adicionar um ponto e guardá-lo como origem do trecho");
ok(app.includes('const PLAN_MEASURE_COLOR = "#d100b8"'),
  "a medição precisa usar a mesma magenta do traçado da rota");
ok(app.includes('color: "#ffffff", weight: 8, opacity: 0.85') &&
   app.includes("color: PLAN_MEASURE_COLOR, weight: 4, opacity: 1") &&
   app.includes('lineJoin: "round", lineCap: "round"'),
  "o trecho fechado precisa do halo branco 8 e da magenta 4 da rota");
ok(app.includes('color: PLAN_MEASURE_COLOR, weight: 3, dashArray: "5 6", opacity: 0.95') &&
   app.includes("this.tip.setLatLng(ll).setContent(text)"),
  "o arrasto precisa do tracejado magenta 3 da rota e atualizar rumo/distância em tempo real");
ok(app.includes("const km = nm * 1.852"), "a conversão de milhas náuticas para quilômetros ausente");
ok(app.includes("onTouchMove(ev)") && app.includes("mouseEventToContainerPoint") &&
   app.includes("containerPointToLatLng(point)") && app.includes("this.touchMoved = true"),
  "o arrasto com o dedo precisa alimentar o mesmo preview de rumo/distância");
ok(app.includes("onTouchEnd()") && app.includes("if (!this.touchMoved) return;") &&
   app.includes("Arraste o dedo até o próximo ponto"),
  "ao soltar o dedo após arrastar, o preview precisa ser limpo sem fechar trecho");
ok(app.includes("if (next) this.map.dragging.disable();") &&
   app.includes("else this.map.dragging.enable();") &&
   app.includes("if (this.map && this.map.dragging && this.active) this.map.dragging.enable();"),
  "durante a medição o arrasto precisa desenhar a fita, não mover o mapa");
ok(app.includes("Clique ou toque no mapa para marcar o primeiro ponto."),
  "o readout precisa orientar também quem usa o dedo");
ok(app.includes("plan-measure-label") && app.includes("this.count += 1") &&
   app.includes("iconSize: [176, 20], iconAnchor: [88, 10]"),
  "cada trecho fechado precisa de rótulo fixo largo o suficiente para km e NM");
ok(app.includes("this.readout(`Medindo: ${text}`, true)"),
  "a leitura numérica precisa acompanhar o movimento do mouse");
ok(app.includes('document.getElementById("plan-measure-readout")'),
  "o painel de leitura da medição precisa existir");
ok(app.includes("corridorCapture || airportPickTarget || ferryState.pickTarget ||") &&
   app.includes("planMeasureTool.active)) return"),
  "o long press de inserção de ponto precisa ser inibido durante a medição");
ok((app.match(/planMeasureTool\.active\) return/g) || []).length >= 2,
  "os seletores de aeroporto precisam ignorar cliques durante a medição");

ok(html.includes('id="plan-measure-readout"') && html.includes('class="pm-measure-readout hidden"'),
  "o readout da Measuring Tape precisa existir e começar oculto");
ok(css.includes(".plan-map.is-measuring .leaflet-grab") &&
   css.includes("cursor: crosshair !important"),
  "o cursor precisa virar seletor de sinal de mais quando a ferramenta está ativa");
ok(css.includes(".plan-map.is-measuring .leaflet-marker-icon") &&
   css.includes(".plan-map.is-measuring .leaflet-interactive") &&
   css.includes("pointer-events: none !important;"),
  "marcadores e rotas não podem capturar o clique durante a medição");
ok(css.includes(".plan-measure-label") && css.includes(".leaflet-tooltip.plan-measure-tip"),
  "o rótulo do trecho e a dica do cursor precisam ter estilo próprio");

ok(html.includes('id="plan-measure-help"') && html.includes('class="plan-measure-help hidden"'),
  "o cardzinho de ajuda da fita precisa existir e começar oculto");
ok(html.includes("limpa a fita e abre o menu para <b>adicionar o ponto medido</b> à rota") &&
   html.includes("<b>Esc</b> desarma a ferramenta") &&
   html.includes("toque de novo no chip <b>Measuring Tape</b>"),
  "o card precisa explicar o botão direito, Esc e o toque no tablet");
ok(app.includes('toolbar.addEventListener("mouseover"') &&
   app.includes('toolbar.addEventListener("mouseout"') &&
   app.includes('toolbar.addEventListener("focusin"') &&
   app.includes('toolbar.addEventListener("focusout"') &&
   app.includes('toolbar.addEventListener("touchend"'),
  "o card precisa aparecer no mouse/foco do chip e sumir ao sair ou tocar");
ok(app.includes("Botão direito limpa a fita e abre o menu para adicionar o ponto; Esc desarma; no tablet, toque no chip."),
  "o título do chip precisa trazer a mesma orientação como fallback");
ok(app.includes('"plan-map-toolbar", "plan-measure-readout", "plan-measure-help", "plan-map-legend",'),
  "chip, leitura e ajuda da régua precisam entrar no mapa em tela cheia");
ok(app.includes("Array.from(fullscreenOverlayHomes.entries()).reverse()"),
  "os overlays precisam voltar ao lugar na ordem inversa ao sair da tela cheia");
ok(css.includes(".plan-measure-help.hidden { display: none; }") &&
   css.includes("pointer-events: none"),
  "o cardzinho precisa ser ocultável e não bloquear o mapa");
ok(html.includes("&amp;pesq50") && !html.includes("&amp;pesq31") && !html.includes("&amp;pesq32") && !html.includes("&amp;pesq33") && !html.includes("&amp;pesq34") && !html.includes("&amp;pesq35") && !html.includes("&amp;pesq36") && !html.includes("&amp;pesq37") && !html.includes("&amp;pesq38") && !html.includes("&amp;pesq39") && !html.includes("&amp;pesq16") && !html.includes("&amp;pesq17") && !html.includes("&amp;pesq18") && !html.includes("&amp;pesq19") && !html.includes("&amp;pesq20") && !html.includes("&amp;pesq21") && !html.includes("&amp;pesq22") && !html.includes("&amp;pesq23") && !html.includes("&amp;pesq24") && !html.includes("&amp;pesq25") && !html.includes("&amp;pesq26") && !html.includes("&amp;pesq27") && !html.includes("&amp;pesq28") && !html.includes("&amp;pesq29") && !html.includes("&amp;pesq30"),
  "o cache-bust da etapa 61 ausente");

console.log(`OK: ${checks} checks OK — Measuring Tape.`);
