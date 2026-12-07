// METAR de estação vizinha: quando o aeródromo não publica observação atual
// (PAML parou em 2014), o cartão deve mostrar a estação mais próxima e dizer
// claramente que os dados não são do campo. Roda sem servidor, extraindo as
// funções de renderização do app.js.
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const src = fs.readFileSync("simnav/static/app.js", "utf8");
function extract(name) {
  const marker = src.match(new RegExp("function " + name + "\\s*\\("));
  if (!marker) throw new Error("função ausente: " + name);
  let i = src.indexOf(marker[0]);
  let j = src.indexOf("{", i);
  let depth = 0;
  for (; j < src.length; j++) {
    if (src[j] === "{") depth++;
    else if (src[j] === "}") {
      depth--;
      if (depth === 0) {
        j++;
        break;
      }
    }
  }
  return src.slice(i, j);
}

const names = [
  "meteoNormIcao", "meteoPtNum", "meteoAgeMinutes", "meteoAgeClass",
  "meteoFmtAge", "meteoAirportTz", "meteoFmtLocal", "meteoParseQnh",
  "meteoParseTempToken", "meteoCloudBaseFt", "meteoCloudCover",
  "meteoCeilingFt", "meteoVisMeters", "meteoFlightCategory", "meteoCatColor",
  "meteoWxTokens", "meteoWxText", "meteoConditionText", "meteoAdvisories",
  "meteoWindColor", "meteoParseWindVar", "meteoSunTimes", "meteoFmtTimeInTz",
  "meteoSunLabel", "meteoFormatTaf", "meteoWindFromMetar",
  "meteoRunwayTrueHdg", "meteoRunwayCompare", "meteoBuildRunways", "meteoDecode", "meteoIsDay",
  "meteoWxIconHtml", "meteoRenderInstruments", "meteoSvgCompass",
  "meteoSvgAnem", "meteoSvgClouds", "meteoRunwaySvg", "meteoRunwayInfo",
  "meteoRenderRunwayGroups", "weatherSourceName", "meteoResultHtml",
];

let code =
  'function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;")' +
  '.replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}\n';
code += 'const meteoState={icao:"",data:null,loading:false,abort:null,lastFetchAt:0,cache:new Map(),recent:[],timer:null,sugAbort:null,sugTimer:null,windy:{}};\n';
code += "function meteoFetchJson(){return Promise.resolve({});}\n";
code += "function meteoLoad(){}\nfunction meteoAddRecent(){}\n";
for (const name of names) code += extract(name) + "\n";
code += "module.exports={" + names.join(",") + "};";

const document = {
  getElementById() { return null; },
  createElement() { return {}; },
};
const ctx = vm.createContext({
  module: { exports: {} }, exports: {}, console, Math, Number, String, Array,
  Date, Intl, RegExp, Set, isFinite, document, navigator: {}, window: {},
});
vm.runInContext(code, ctx);
const M = ctx.module.exports;

const airport = {
  ident: "PAML", name: "Manley Hot Springs Airport",
  lat: 64.99188, lon: -150.644102,
  runways: [{ le_ident: "18", he_ident: "36" }],
};
const nearest = {
  icao: "PATA",
  name: "Tanana/Calhoun Mem, AK, US",
  distance_km: 71.4,
  metar: {
    raw: "PATA 071052Z AUTO A2930 RMK AO2 SLPNO PWINO FZRANO TSNO $",
    obs_time: new Date().toISOString(),
    source: "aviationweather",
    clouds: [],
  },
};

const fallback = M.meteoResultHtml({
  icao: "PAML", metar: null, taf: null, airport,
  error: "stale-observation", nearest_station: nearest,
}, {});
assert(fallback.includes("METAR PATA"), "título deve usar a estação vizinha");
assert(fallback.includes("não publica METAR atual"), "cartão deve explicar a ausência");
assert(fallback.includes("PATA a 71 km"), "cartão deve mostrar a distância");
assert(fallback.includes("PATA 071052Z AUTO"), "cartão deve mostrar o METAR vizinho");
assert(!fallback.includes("NOSPECI LAST"), "nunca mostrar a observação de 2014");
assert(fallback.includes("meteo-fallback"), "aviso visual da estação vizinha ausente");

const empty = M.meteoResultHtml({
  icao: "PAML", metar: null, taf: null, airport, nearest_station: null,
}, {});
assert(empty.includes("Sem METAR para PAML"), "sem vizinha deve manter o vazio");

const direct = M.meteoResultHtml({
  icao: "SBSP",
  airport: { name: "Congonhas", lat: -23.62, lon: -46.65, runways: [] },
  metar: {
    raw: "SBSP 071100Z 12008KT 9999 SCT030 24/18 Q1015",
    obs_time: new Date().toISOString(),
    source: "aviationweather", clouds: [],
  },
  taf: null,
  nearest_station: nearest,
}, {});
assert(direct.includes("METAR SBSP"), "observação própria continua tendo prioridade");
assert(!direct.includes("não publica METAR atual"), "não avisar vizinha quando há METAR local");

console.log("OK  METAR vizinho: PAML usa PATA, com distância e aviso.");
