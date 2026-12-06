// Flight Data Recorder (FDR): cartão nas Configurações, botão no mapa,
// gravação no servidor e artefatos KML/CSV/relatório.
//   node tests/flight_recorder.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const read = (...parts) => fs.readFileSync(path.join(root, ...parts), "utf8");
const app = read("simnav", "static", "app.js");
const html = read("simnav", "static", "index.html");
const css = read("simnav", "static", "style.css");
const routes = read("simnav", "api", "routes.py");
const main = read("simnav", "main.py");
const config = read("simnav", "config.py");
const recorderPy = read("simnav", "recorder.py");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(fs.existsSync(path.join(root, "simnav", "recorder.py")),
  "módulo simnav/recorder.py não existe");
ok(html.includes('id="cfg-card-recorder"') && html.includes('id="cfg-recorder-toggle"') &&
  html.includes('id="cfg-recorder-open"') && !html.includes('id="cfg-recorder-recent"'),
  "cartão do FDR ausente ou ainda lista os últimos voos (redundante com Abrir FDR)");
ok(html.includes('id="cfg-card-recorder"') &&
  html.indexOf('id="cfg-card-recorder"') > html.indexOf('id="cfg-card-aeronave"') &&
  html.indexOf('id="cfg-card-recorder"') < html.indexOf('id="cfg-advanced"'),
  "FDR deve ficar depois do ícone da aeronave e antes do Avançado");
ok(html.includes('class="cfg-cat">Aeronave e gravação') &&
  html.includes("cone_gravador_de_voo_hd.svg"),
  "categoria/cartão não usam o ícone guardado do gravador");
ok(html.includes('src="assets/icons/cone_gravador_de_voo_hd.svg"') &&
  fs.existsSync(path.join(root, "simnav", "static", "assets", "icons",
    "cone_gravador_de_voo_hd.svg")),
  "ícone do gravador não está sendo usado");

ok(css.includes(".cfg-recorder__icon") && css.includes(".cfg-recorder.is-recording") &&
  css.includes(".pm-recorder-btn.is-recording") && css.includes(".rec-box__table") &&
  css.includes("@keyframes recorder-pulse"),
  "estilos do cartão/botão/folha do FDR ausentes");

ok(app.includes("async function toggleFlightRecorder()") &&
  app.includes('api("/api/recorder/start"') &&
  app.includes('api("/api/recorder/stop"') &&
  app.includes("async function openRecorderBox()") &&
  app.includes("async function openRecorderFlight("),
  "ações de iniciar/encerrar/abrir o FDR ausentes");
ok(app.includes('"pm-recorder-btn"') &&
  app.includes("if (opts.recorder !== false)") &&
  app.includes("updateRecorderButtons(recorderUi.status)"),
  "botão do FDR não foi adicionado ao mapa");
ok(app.includes('action === "recorder-view"') &&
  app.includes('action === "recorder-delete"') &&
  app.includes('ofpSheetMode === "recorder-detail"'),
  "navegação/exclusão do FDR na folha ausente");
ok(app.includes("function recorderMetadata()") &&
  app.includes("flight_number:") && app.includes("airac: String(appAirac"),
  "cabeçalho do voo (origem, destino, aeronave, matrícula, AIRAC) não é coletado");
ok(app.includes("max_samples=2000") && app.includes("/report") &&
  app.includes("/kml") && app.includes("/csv"),
  "folha do FDR não oferece detalhe, KML, CSV e relatório");
ok(app.includes("summary.touchdown") && app.includes("rec-box__landing") &&
  app.includes("Razão vertical no toque") && app.includes("Vento no toque") &&
  app.includes("Pista provável") && app.includes("Temperatura no toque") &&
  css.includes(".rec-box__landing-grid"),
  "detalhes do pouso (horário, pista, VS, vento e aeroporto) ausentes na folha");
ok(app.includes("Combustível inicial") && app.includes("Combustível final") &&
  app.includes("interruptedNote") && app.includes("somente o trecho gravado"),
  "resumo do FDR não separa combustível do trecho nem avisa interrupção");
ok(recorderPy.includes("find_touchdown") &&
  recorderPy.includes("nearest_airport") &&
  recorderPy.includes('"max_g"') &&
  recorderPy.includes('"touchdown", "touchdown"'),
  "servidor não detecta o toque no solo nem resolve o aeroporto de pouso");
ok(main.includes("navdb=navdb, airports=airports"),
  "gravador precisa das bases de aeroportos para identificar o pouso");
ok(recorderPy.includes("recover_interrupted") && recorderPy.includes('"interrupted"'),
  "gravação interrompida por reinício não é fechada ao iniciar o servidor");
ok(recorderPy.includes("prepare_resume") && recorderPy.includes("_try_resume") &&
  recorderPy.includes("RESUME_WINDOW_S"),
  "gravação no ar não é retomada quando a telemetria volta após um reinício");
ok(recorderPy.includes("LANDING_STOP_S") && recorderPy.includes("landing_at") &&
  recorderPy.includes("auto_stop"),
  "pouso não encerra a gravação sozinho depois da acomodação");
ok(recorderPy.includes("_flight_meta") && recorderPy.includes("airport_details") &&
  recorderPy.includes("Decolagem (UTC)") && recorderPy.includes("Pouso (UTC)") &&
  recorderPy.includes("arr_airport_name"),
  "relatório não lê aeronave, origem/destino e horários do metadado aninhado");

ok(main.includes("FlightRecorder") && main.includes("recorder.start_service()") &&
  main.includes("recorder.shutdown()"),
  "gravador não está ligado ao ciclo de vida do servidor");
ok(routes.includes('@router.post("/api/recorder/start")') &&
  routes.includes('@router.post("/api/recorder/stop")') &&
  routes.includes('"/api/recorder/flights/{flight_id}/kml"') &&
  routes.includes('"/api/recorder/flights/{flight_id}/csv"') &&
  routes.includes('"/api/recorder/flights/{flight_id}/report"'),
  "endpoints do FDR ausentes");
ok(config.includes('"recorder": {"dir": "recordings", "sample_hz": 1.0}'),
  "configuração padrão do gravador ausente");

ok(html.includes('<h2 class="cfg-card__title">Flight Data Recorder</h2>') &&
   html.includes('<span class="cfg-recorder__badge">FDR</span>') &&
   html.includes('>Abrir FDR</button>') && !/caixa preta/i.test(html),
  "Configurações precisa usar Flight Data Recorder/FDR, sem 'caixa preta'");
ok(app.includes('openSheet("recorder-list", "Flight Data Recorder"') &&
   app.includes('openSheet("recorder-detail", "Flight Data Recorder"') &&
   app.includes('"FDR iniciado"') && !/caixa preta/i.test(app),
  "folhas e avisos do FDR precisam usar o nome novo");
ok(recorderPy.includes("Flight Data Recorder (FDR)") &&
   recorderPy.includes('class="header-meta"') &&
   recorderPy.includes('class="airport-grid"') &&
   recorderPy.includes('class="airport-card"') &&
   !/caixa preta/i.test(recorderPy),
  "relatório precisa ter cabeçalho FDR e aeroportos lado a lado");

console.log(`${checks} checks OK · FDR`);
