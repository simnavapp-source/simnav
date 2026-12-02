const fs = require('fs');
const vm = require('vm');
const path = require('path');

const appPath = path.join(__dirname, '..', 'simnav', 'static', 'app.js');
const src = fs.readFileSync(appPath, 'utf8');

function extract(fnName) {
  const marker = 'function ' + fnName;
  const i = src.indexOf(marker);
  if (i < 0) throw new Error('not found ' + fnName);
  // extract balanced braces function
  let j = src.indexOf('{', i);
  let depth = 0;
  for (; j < src.length; j++) {
    if (src[j] === '{') depth++;
    else if (src[j] === '}') { depth--; if (depth === 0) { j++; break; } }
  }
  return src.slice(i, j);
}

const names = ['climaNormalizeDeg','climaRwyWind','climaTzForLatLon','climaSunTimes','climaFmtTimeInTz','climaSunsetHtml','climaFmtFt','climaCloudsText','climaVisibilityText','climaCeilingInfo'];
let code = '';
for (const n of names) { try { code += extract(n) + '\n'; } catch(e) { console.log('MISS', n, e.message); } }
// stubs used by functions
code = `
const metar=null, airport=null;
` + code + `
module.exports = { ${names.filter(n=>code.includes('function '+n)).join(',')} };
`;
const mod = { exports: {} };
const ctx = vm.createContext({ module: mod, exports: mod.exports, console, Intl, Date, Math, Number, String, isFinite });
vm.runInContext(code, ctx);
const M = mod.exports;

function approx(a,b,tol){ return Math.abs(a-b) <= tol; }
let pass=0, fail=0;
function check(name, got, exp, ok){ const good = typeof ok==='function'?ok(got,exp):JSON.stringify(got)===JSON.stringify(exp); console.log((good?'PASS':'FAIL'), name); console.log('  got:', got); console.log('  exp:', exp); if(good) pass++; else fail++; }

const c1 = M.climaRwyWind(340, 5, 290);
check('1 wind340 hdg290 rot', Math.round(c1.rot), 230, (g)=>approx(g,230,1));
check('1 color green', c1.color, '#22c55e');
check('1 proa', Math.round(c1.proa), 3, (g)=>approx(g,3,1));
check('1 cross', Math.round(c1.cross), 4, (g)=>approx(g,4,1));
check('1 side', c1.crossSide, 'direita');

const c2 = M.climaRwyWind(340, 5, 110);
check('2 wind340 hdg110 rot', Math.round(c2.rot), 50, (g)=>approx(g,50,1));
check('2 color red', c2.color, '#ef4444');
check('2 cauda', Math.round(c2.cauda), 3, (g)=>approx(g,3,1));
check('2 cross', Math.round(c2.cross), 4, (g)=>approx(g,4,1));
check('2 side', c2.crossSide, 'esquerda');

const c3 = M.climaRwyWind(100, 10, 100);
check('3 rot 180', Math.round(c3.rot), 180, (g)=>approx(g,180,1));
check('3 green', c3.color, '#22c55e');

const c4 = M.climaRwyWind(100, 10, 280);
check('4 rot 0', Math.round(c4.rot), 0, (g)=>approx(g,0,1)||approx(g,360,1));
check('4 red', c4.color, '#ef4444');

const c5a = M.climaRwyWind(340,5,290); const c5b = M.climaRwyWind(340,5,110);
const diff = Math.abs(((c5a.rot-c5b.rot)%360+360)%360);
check('5 opposite diff 180', Math.round(diff), 180, (g)=>approx(g,180,1)||approx(g,180,1));
const c5c = M.climaRwyWind(340,5,290); const c5d = M.climaRwyWind(340,5,290);
check('5 parallel same', Math.round(c5c.rot), Math.round(c5d.rot));

const all = [c1,c2,c3,c4,c5a,c5b].flatMap(c=>[c.proa,c.cauda,c.cross,c.rot]);
const has999 = all.some(v=>!isFinite(v) || Math.round(Math.abs(v))===999);
check('6 no 999/NaN', has999, false);

// Sunset SBBR 2026-11-21. Use noon UTC as "now" so it's before sunset; check local time in airport tz
const now = new Date('2026-11-21T15:16:00Z'); // 12:16 BRT, before sunset
const sun = M.climaSunsetHtml(null, {lat:-15.87, lon:-47.92}, now);
console.log('7 sunset raw:', sun);
const m = /(\d{2}:\d{2})/.exec(sun || '');
const hhmm = m ? m[1] : sun;
const okSun = hhmm.startsWith('18:3') || hhmm.startsWith('18:2') || hhmm.startsWith('18:4');
check('7 SBBR sunset ~18:3x', hhmm, '18:3x', ()=>okSun);
check('7 not 21:xx', /^21:/.test(hhmm), false);

// Extra: clouds/vis formatting
if (M.climaCloudsText) {
  const ct = M.climaCloudsText({clouds:[{cover:'FEW',base_ft:1000},{cover:'BKN',base_ft:9000}]});
  check('cloud fmt', ct, 'FEW 1.000 ft · BKN 9.000 ft');
}
if (M.climaVisibilityText) {
  check('vis 9999', M.climaVisibilityText(9999, false), '10 km+');
}

console.log(`\nSUMMARY pass=${pass} fail=${fail}`);
if (fail) process.exit(1);
