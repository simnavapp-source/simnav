// Setas de vento do METAR: SVG vetorial desenhado pelo usuário.
//   node tests/wind_arrow_spec.js
const fs = require("fs");
const vm = require("vm");

const src = fs.readFileSync("simnav/static/app.js", "utf8");
function extract(name) {
  const m = src.match(new RegExp("function " + name + "\\s*\\("));
  if (!m) throw new Error("função não encontrada: " + name);
  let i = src.indexOf(m[0]);
  let j = src.indexOf("{", i), d = 0;
  for (; j < src.length; j++) {
    if (src[j] === "{") d++;
    else if (src[j] === "}") { d--; if (d === 0) { j++; break; } }
  }
  return src.slice(i, j);
}

let code = 'function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}\n';
code += 'function meteoRunwayInfo(){return "";}\n';
code += extract("meteoRunwaySvg") + "\n";
code += "module.exports={meteoRunwaySvg};";
const mod = { exports: {} };
vm.runInNewContext(code, { module: mod, exports: mod.exports, console, Math, Number, String, Array, Date, RegExp });
const { meteoRunwaySvg } = mod.exports;

let checks = 0;
function ok(name, cond, got, exp) {
  console.log((cond ? "PASSOU" : "FALHOU") + " - " + name);
  checks++;
  if (!cond) { console.log("  got:", got); console.log("  exp:", exp); process.exitCode = 1; }
}

const cases = [
  ["proa (verde)", { status: "ok", head: 8, ident: "05", arrow: 30 }, "vento-proa.svg", 30],
  ["cauda (vermelha)", { status: "ok", head: -7, ident: "23", arrow: 210 }, "vento-cauda.svg", 210],
  ["calmo", { status: "calm", head: null, ident: "05", arrow: null }, "vento-neutro.svg", 0],
  ["inválido", { status: "invalid", head: null, ident: "05", arrow: null }, "vento-neutro.svg", 0],
];
for (const [name, end, file, rot] of cases) {
  const html = meteoRunwaySvg(end);
  ok(`${name}: usa ${file}`, html.includes(`href="/assets/wind-arrows/${file}?v=20261125wind1"`), html.slice(html.indexOf("<image"), html.indexOf("<image") + 150), file);
  ok(`${name}: mantém rotação ${rot}°`, html.includes(`transform:rotate(${rot}deg)`), html.slice(html.indexOf("<g style"), html.indexOf("<g style") + 90), `rotate(${rot}deg)`);
  ok(`${name}: seta aponta na mesma ponta`, html.includes("rotate(90) scale(0.05385) translate(-390 -81)"), html.slice(html.indexOf("<g transform"), html.indexOf("<g transform") + 110), "transform da ponta");
}

for (const file of ["vento-proa.svg", "vento-cauda.svg", "vento-neutro.svg"]) {
  const p = "simnav/static/assets/wind-arrows/" + file;
  const okFile = fs.existsSync(p);
  ok(`${file} existe`, okFile, p, "arquivo presente");
  if (okFile) {
    const s = fs.readFileSync(p, "utf8");
    ok(`${file} é vetorial`, s.includes("<path d=") && s.includes("<linearGradient"), s.slice(0, 160), "path + gradiente");
  }
}
for (const file of ["vento-proa.png", "vento-cauda.png"]) {
  ok(`fonte ${file} preservada`, fs.existsSync("simnav/static/assets/wind-arrows/" + file), file, "PNG original");
}

console.log(`${checks} verificações OK`);
