// Plano de Voo: ordem e rótulos dos cartões iniciais, ID do SimBrief apenas
// nas configurações e nome da ferramenta de medida do mapa.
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

const stateA = html.slice(html.indexOf('id="route-state-a"'), html.indexOf('id="choice-status"'));
ok(stateA.indexOf('id="choice-manual"') < stateA.indexOf('id="choice-ferry"') &&
   stateA.indexOf('id="choice-ferry"') < stateA.indexOf('id="choice-simbrief"'),
  "a ordem precisa ser Criar Plano de Voo, Planejar Translado e Importar SimBrief");
ok(stateA.includes("<span class=\"plan-action__title\">Criar Plano de Voo</span>") &&
   html.includes('<div class="route-title">Criar Plano de Voo</div>') &&
   app.includes('<div class="plan-head__route">Criar Plano de Voo</div>'),
  "o cartão e os cabeçalhos manuais precisam se chamar Criar Plano de Voo");
ok(stateA.includes("<span class=\"plan-action__title\">Voo de Traslado</span>") &&
   html.includes('<div class="route-title">Voo de Traslado</div>'),
  "o cartão e o cabeçalho precisam se chamar Voo de Traslado");
ok(stateA.includes("<span class=\"plan-action__title\">Importar SimBrief</span>") &&
   !stateA.includes("Importar do SimBrief"),
  "o último cartão precisa se chamar Importar SimBrief");

const hint = stateA.slice(stateA.indexOf('id="choice-sb-hint"'), stateA.indexOf("</span>", stateA.indexOf('id="choice-sb-hint"')));
ok(hint.includes("Traz o seu último OFP") && !hint.includes("ID ") && !hint.includes("Configure"),
  "a listagem não pode mostrar o ID do SimBrief");
ok(app.includes('function updateSimbriefHint()') &&
   app.includes('hint.textContent = "Traz o seu último OFP"') &&
   !app.includes('hint.textContent = id ? "ID " + id'),
  "a dica do SimBrief precisa ser fixa, sem consultar nem exibir o ID");

const cfgCard = html.slice(html.indexOf('id="cfg-card-simbrief"'), html.indexOf('id="cfg-card-interface"'));
ok(cfgCard.includes('id="sb-id"') && !cfgCard.includes('id="sb-name"') &&
   !cfgCard.includes("Username") && !cfgCard.includes("alias no SimBrief"),
  "nas configurações deve existir somente o Pilot ID");
ok(app.includes('return String(sb.userid || "").trim()') &&
   !app.includes("sb.username") && !app.includes("v.username") &&
   app.includes("simbrief: { userid: v.userid }") &&
   app.includes("/api/simbrief/import?userid=${encodeURIComponent(sb.userid || \"\")}"),
  "o fluxo do SimBrief precisa usar somente o Pilot ID");

ok(app.includes('{ id: "ruler", label: "Measuring Tape", icon: "ruler", kind: "tool", on: false }') &&
   !app.includes('label: "Régua"'),
  "a ferramenta de medida do mapa precisa se chamar Measuring Tape");
ok(html.includes("&amp;pesq50") && !html.includes("&amp;pesq31") && !html.includes("&amp;pesq32") && !html.includes("&amp;pesq33") && !html.includes("&amp;pesq34") && !html.includes("&amp;pesq35") && !html.includes("&amp;pesq36") && !html.includes("&amp;pesq37") && !html.includes("&amp;pesq38") && !html.includes("&amp;pesq39") && !html.includes("&amp;pesq16") && !html.includes("&amp;pesq17") && !html.includes("&amp;pesq18") && !html.includes("&amp;pesq19") && !html.includes("&amp;pesq20") && !html.includes("&amp;pesq21") && !html.includes("&amp;pesq22") && !html.includes("&amp;pesq23") && !html.includes("&amp;pesq24") && !html.includes("&amp;pesq25") && !html.includes("&amp;pesq26") && !html.includes("&amp;pesq27") && !html.includes("&amp;pesq28") && !html.includes("&amp;pesq29") && !html.includes("&amp;pesq30"),
  "o cache-bust das alterações de Plano de Voo ausente");

ok(app.includes('data-foot="generate-ofp"') &&
   app.includes("Gerar plano de voo") &&
   app.includes("function generatePlanOfp(plan)") &&
   !app.includes("data-foot=\"generate-ofp\"></button>"),
  "a geração local do plano de voo precisa estar no rodapé");
ok(app.includes("Nenhuma carta encontrada") && app.includes("data && data.country") &&
   app.includes("CHART_STATUS_LABELS[country.status]"),
  "a ausência de cartas precisa mostrar o contexto do país/portal");

// Fluxo explícito: Autoroute/rota apenas desenham; o OFP só nasce no clique.
const autoFn = app.slice(app.indexOf("async function buildAutoPlanFromAirports()"),
  app.indexOf("async function submitManualPlanFromForm()"));
ok(autoFn.includes("autoPreviewPlan = preview") &&
   autoFn.includes("drawRouteOnRouteMap(preview)") &&
   !autoFn.includes("buildManualOfp(") && !autoFn.includes("planStore.set("),
  "inserir a rota não pode gerar o plano/OFP automaticamente");
const autorouteFn = app.slice(app.indexOf("async function runAutoroute()"),
  app.indexOf("// Autoroute dedicado ao corredor visual"));
ok(autorouteFn.includes("await buildAutoPlanFromAirports()") &&
   !autorouteFn.includes("submitManualPlanFromForm()"),
  "o botão verde do topo precisa apenas desenhar a rota");
ok(app.includes('data-foot="generate-manual"') &&
   app.includes('if (routeState === "b")') &&
   app.includes("Gerar plano de voo"),
  "o rodapé do formulário precisa oferecer o gerador explícito");
ok(css.includes(".plan-foot-primary { flex: 0 0 auto;") &&
   css.includes("height: 44px; padding: 0 16px") ,
  "as ações do rodapé precisam ter o mesmo tamanho, sem o botão Gerar gigante");

console.log(`OK: ${checks} verificações de rótulos do Plano de Voo.`);
