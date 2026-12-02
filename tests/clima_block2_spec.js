const fs=require('fs'); const vm=require('vm');
const src=fs.readFileSync('simnav/static/app.js','utf8');
function extract(name){const m=src.match(new RegExp('function '+name+'\\s*\\(')); if(!m) throw new Error(name); let i=src.indexOf(m[0]); let j=src.indexOf('{',i),d=0; for(;j<src.length;j++){if(src[j]==='{')d++; else if(src[j]==='}'){d--; if(d===0){j++; break;}}} return src.slice(i,j);} 
const names=['meteoPtNum','meteoAirportTz','meteoSunTimes','meteoFmtTimeInTz','meteoIsDay','meteoWxTokens','meteoCloudCover','meteoWxIconHtml'];
let code='function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}\n';
for(const n of names){ code+=extract(n)+'\n'; }
code+='module.exports={'+names.join(',')+'};';
const mod={exports:{}}; const ctx=vm.createContext({module:mod,exports:mod.exports,console,Math,Number,String,Array,Date,Intl,RegExp,Set,isFinite});
vm.runInContext(code,ctx); const M=mod.exports;
function ok(name,cond,got,exp){ console.log((cond?'PASSOU':'FALHOU')+' - '+name); if(!cond){console.log('  got:',got); console.log('  exp:',exp);} }
const iconDir='simnav/static/assets/metar-icons';

const raw2='SBGO 220800Z 30003KT 9999 -RA FEW001 SCT100 21/21 Q1014';
const html=M.meteoWxIconHtml(raw2,M.meteoWxTokens(raw2),[{cover:'FEW',base:100},{cover:'SCT',base:10000}],-16.632,-49.2207,'2026-11-22T08:00:00Z');
ok('2 -RA data-wx RA light', /data-wx="RA"/.test(html)&&/data-int="light"/.test(html), html.slice(0,180), 'RA light');
ok('2 -RA usa rain.webp', html.includes('data-icon="rain.webp"')&&html.includes('srcset="/assets/metar-icons/rain.webp"'), html.slice(0,180), 'rain.webp');
ok('2 -RA mantém GIF como fallback', html.includes('src="/assets/metar-icons/Chuva%20RA.gif"'), html.slice(0,180), 'GIF fallback');
const heavy=M.meteoWxIconHtml('METAR X 220800Z 00000KT 9999 +RA SCT010 20/20 Q1012',M.meteoWxTokens('+RA'),[{cover:'SCT',base:1000}],0,0,'2026-11-22T12:00:00Z');
ok('2 +RA mantém wx RA com intensidade forte', /data-wx="RA"/.test(heavy)&&/data-int="heavy"/.test(heavy), heavy.slice(0,180), 'RA heavy');
ok('2 +RA usa o mesmo WebP', heavy.includes('data-icon="rain.webp"'), heavy.slice(0,180), 'rain.webp');
const cavok=M.meteoWxIconHtml('SBBR 220800Z 32003KT CAVOK 19/18 Q1016',[] ,[], -15.87,-47.92,'2026-11-22T15:00:00Z');
ok('2 CAVOK dia usa clear-day.webp', /data-wx="SUN"/.test(cavok)&&cavok.includes('data-icon="clear-day.webp"'), cavok.slice(0,180), 'clear-day.webp');
const night=M.meteoWxIconHtml('SBBR 220800Z 32003KT CAVOK 19/18 Q1016',[] ,[], -15.87,-47.92,'2026-11-22T23:00:00Z');
ok('2 CAVOK noite usa clear-night.webp', /data-wx="MOON"/.test(night)&&night.includes('data-icon="clear-night.webp"'), night.slice(0,180), 'clear-night.webp');

const cases=[
  ['TS','TSRA','thunderstorm.webp'],
  ['GR','GR','hail.webp'],
  ['SN','SN','snow.webp'],
  ['RA','RA','rain.webp'],
  ['DZ','DZ','drizzle.webp'],
  ['FG','FG','fog.webp'],
  ['BR','BR','fog.webp'],
  ['HZ','HZ','haze-dust.webp'],
  ['FU','FU','haze-dust.webp'],
  ['BKN','BKN','cloudy.webp'],
  ['OVC','OVC','cloudy.webp'],
  ['FEW','FEW','partly-cloudy.webp'],
  ['SCT','SCT','partly-cloudy.webp'],
];
for(const [token,tokens,icon] of cases){
  const clouds=['BKN','OVC','FEW','SCT'].includes(token)?[{cover:token,base:1000}]:[];
  const out=M.meteoWxIconHtml(`METAR X 220800Z 00000KT 9999 ${tokens} 20/20 Q1012`,[tokens],clouds,-15.8,-47.9,'2026-11-22T15:00:00Z');
  ok(`2 ${token} -> ${icon}`, out.includes(`data-icon="${icon}"`)&&fs.existsSync(`${iconDir}/${icon}`), out.slice(0,180), icon);
}
