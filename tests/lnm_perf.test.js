// Testes unitários do parser de arquivos .lnmperf do Little Navmap.
// Executa com: node tests/lnm_perf.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const appPath = path.join(__dirname, "..", "simnav", "static", "app.js");
const src = fs.readFileSync(appPath, "utf8");

function extractFunction(name) {
  const re = new RegExp("function\\s+" + name + "\\s*\\(");
  const m = re.exec(src);
  if (!m) throw new Error("Função não encontrada: " + name);
  let i = src.indexOf("{", m.index);
  let depth = 0, quote = null, line = false, block = false, template = false;
  for (; i < src.length; i++) {
    const ch = src[i], next = src[i + 1];
    if (line) { if (ch === "\n") line = false; continue; }
    if (block) { if (ch === "*" && next === "/") { block = false; i++; } continue; }
    if (template) {
      if (ch === "\\") { i++; continue; }
      if (ch === "`") template = false;
      continue;
    }
    if (quote) {
      if (ch === "\\") { i++; continue; }
      if (ch === quote) quote = null;
      continue;
    }
    if (ch === "/" && next === "/") { line = true; i++; continue; }
    if (ch === "/" && next === "*") { block = true; i++; continue; }
    if (ch === "'" || ch === '"') { quote = ch; continue; }
    if (ch === "`") { template = true; continue; }
    if (ch === "{") depth++;
    else if (ch === "}") { depth--; if (depth === 0) return src.slice(m.index, i + 1); }
  }
  throw new Error("Fim de arquivo antes de fechar: " + name);
}

function extractConst(name) {
  const re = new RegExp("const\\s+" + name + "\\s*=\\s*[^;]+;");
  const m = re.exec(src);
  if (!m) throw new Error("Constante não encontrada: " + name);
  return m[0];
}

const names = [
  "numOrNull", "newProfileId", "migratePerfilShape", "lnmNum", "lnmBool", "lnmDecodeXml",
  "lnmStripXmlComments", "lnmBlock", "lnmCollectTags", "lnmParseIni", "lnmParseXml",
  "fmtLnm", "parseLnmPerf",
];
const code = "(function(){\n" + extractConst("LNM_DENSITY_LB_GAL") + "\n" +
  names.map(extractFunction).join("\n") +
  "\nreturn { parseLnmPerf };\n})()";

const ctx = {
  cfgState: { migrationReport: { reservaMinDescartados: 0, perfisIncompletos: 0 } },
  console, Date, Math, Number, String, Array, Object, isFinite, JSON, RegExp, Error,
};
vm.createContext(ctx);
const lib = vm.runInContext(code, ctx);

function near(actual, expected, tol, label) {
  assert.ok(actual != null && Math.abs(actual - expected) <= tol,
    `${label}: esperado ${expected}, obtido ${actual}`);
}

// Formato INI antigo, com os valores reais do Zibo 737-800X.
const ini = `[Options]
Name=Boeing 737-800X
AircraftType=B738
FuelAsVolume=false
JetFuel=true

[Perf]
TaxiFuelLbsGal=330.693
ReserveFuelLbsGal=2204.62
ExtraFuelLbsGal=1102.31
ContingencyFuelPercent=5
ClimbVertSpeedFtPerMin=2212
ClimbSpeedKtsTAS=348
ClimbFuelFlowLbsGalPerHour=12083.5
CruiseSpeedKtsTAS=425
CruiseFuelFlowLbsGalPerHour=7290.69
DescentSpeedKtsTAS=285
DescentVertSpeedFtPerMin=-1805
DescentFuelFlowLbsGalPerHour=2610.27
`;
const a = lib.parseLnmPerf(ini, "737-800X.lnmperf");
assert.strictEqual(a.formato, "INI");
assert.strictEqual(a.perfil.nome, "Boeing 737-800X");
assert.strictEqual(a.perfil.icao, "B738");
assert.strictEqual(a.perfil.unidade, "lb");
assert.strictEqual(a.perfil.incompleto, false);
near(a.perfil.subida.ktas, 348, 0.001, "INI subida ktas");
near(a.perfil.subida.fpm, 2212, 0.001, "INI subida fpm");
near(a.perfil.cruzeiro.ktas, 425, 0.001, "INI cruzeiro ktas");
near(a.perfil.descida.fpm, 1805, 0.001, "INI descida fpm (módulo)");
near(a.perfil.combustivel.taxi, 330.693, 0.001, "INI táxi");
near(a.perfil.subida.consumoHora, 12083.5, 0.001, "INI fluxo de subida");
assert.ok(a.rows.some((r) => r.conversao.indexOf("sem conversão") >= 0), "INI deve dizer que não houve conversão");

// Formato XML novo, com a estrutura real do ToLiss A320 NEO.
const xml = `<?xml version="1.0" encoding="UTF-8"?>
<LittleNavmap>
  <Header><ProgramVersion>3.0.1-beta</ProgramVersion></Header>
  <AircraftPerf>
    <Options>
      <Name>ToLiss A320 NEO</Name>
      <AircraftType>A20N</AircraftType>
      <Description>Performance &amp; configuration</Description>
      <FuelAsVolume>0</FuelAsVolume>
      <JetFuel>1</JetFuel>
    </Options>
    <Perf>
      <ContingencyFuelPercent>5.0</ContingencyFuelPercent>
      <ExtraFuelLbsGal>2330.000</ExtraFuelLbsGal>
      <ReserveFuelLbsGal>2205.000</ReserveFuelLbsGal>
      <TaxiFuelLbsGal>400.223</TaxiFuelLbsGal>
      <Climb>
        <FuelFlowLbsGalPerHour>10000.000</FuelFlowLbsGalPerHour>
        <SpeedKtsTAS>365.000</SpeedKtsTAS>
        <VertSpeedFtPerMin>2000.000</VertSpeedFtPerMin>
      </Climb>
      <Cruise>
        <FuelFlowLbsGalPerHour>5450.000</FuelFlowLbsGalPerHour>
        <SpeedKtsTAS>450.000</SpeedKtsTAS>
      </Cruise>
      <Descent>
        <FuelFlowLbsGalPerHour>1650.000</FuelFlowLbsGalPerHour>
        <SpeedKtsTAS>300.000</SpeedKtsTAS>
        <VertSpeedFtPerMin>1500.000</VertSpeedFtPerMin>
      </Descent>
    </Perf>
  </AircraftPerf>
</LittleNavmap>`;
const b = lib.parseLnmPerf(xml, "A20N.lnmperf");
assert.strictEqual(b.formato, "XML");
assert.strictEqual(b.perfil.nome, "ToLiss A320 NEO");
assert.strictEqual(b.perfil.icao, "A20N");
near(b.perfil.subida.ktas, 365, 0.001, "XML subida ktas");
near(b.perfil.cruzeiro.ktas, 450, 0.001, "XML cruzeiro ktas");
near(b.perfil.descida.ktas, 300, 0.001, "XML descida ktas");
near(b.perfil.descida.fpm, 1500, 0.001, "XML descida fpm");
near(b.perfil.combustivel.extra, 2330, 0.001, "XML extra");
assert.ok(b.perfil.observacoes.indexOf("Performance & configuration") >= 0, "entidade XML deve ser decodificada");
assert.ok(b.chaves["Perf.Climb.SpeedKtsTAS"] === "365.000", "chave aninhada deve ser lida");

// Volumes em galões exigem conversão explícita com a densidade do combustível.
const volume = `[Options]
Name=RV10
AircraftType=RV10
FuelAsVolume=true
JetFuel=false

[Perf]
TaxiFuelLbsGal=10
ClimbFuelFlowLbsGalPerHour=100
ClimbSpeedKtsTAS=120
ClimbVertSpeedFtPerMin=800
CruiseSpeedKtsTAS=140
DescentSpeedKtsTAS=90
DescentVertSpeedFtPerMin=500
`;
const c = lib.parseLnmPerf(volume, "RV10.lnmperf");
near(c.perfil.combustivel.taxi, 60, 0.001, "avgás 10 gal -> 60 lb");
near(c.perfil.subida.consumoHora, 600, 0.001, "avgás 100 gal/h -> 600 lb/h");
assert.ok(c.rows.some((r) => r.conversao.indexOf("6,00 lb/gal (avgás)") >= 0),
  "prévia deve mostrar a conversão avgás");

console.log("lnm_perf.test.js: 3 formatos OK");
