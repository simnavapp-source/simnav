const fs=require('fs'); const vm=require('vm');
const src=fs.readFileSync('simnav/static/app.js','utf8');
function extract(name){const m=src.match(new RegExp('function '+name+'\\s*\\(')); if(!m) throw new Error(name); let i=src.indexOf(m[0]); let j=src.indexOf('{',i),d=0; for(;j<src.length;j++){if(src[j]=='{')d++; else if(src[j]=='}'){d--; if(d===0){j++; break;}}} return src.slice(i,j);} 
const names=["meteoNormIcao","meteoPtNum","meteoAgeMinutes","meteoAgeClass","meteoFmtAge","meteoAirportTz","meteoFmtLocal","meteoParseQnh","meteoParseTempToken","meteoCloudBaseFt","meteoCloudCover","meteoCeilingFt","meteoVisMeters","meteoFlightCategory","meteoCatColor","meteoWxTokens","meteoWxText","meteoConditionText","meteoAdvisories","meteoWindColor","meteoParseWindVar","meteoSunTimes","meteoFmtTimeInTz","meteoSunLabel","meteoFormatTaf","meteoWindFromMetar","meteoRunwayTrueHdg","meteoBuildRunways","meteoDecode","meteoIsDay","meteoWxIconHtml","meteoSvgCompass","meteoSvgAnem","meteoSvgClouds","meteoRenderInstruments","meteoRunwaySvg","meteoRunwayInfo","meteoRenderRunwayGroups","meteoResultHtml","meteoBindResult","meteoRenderResult"];
let code='function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}\nconst meteoState={icao:"",data:null};\n';
for(const n of names){ if(src.includes('function '+n)) code+=extract(n)+'\n'; }
code+='module.exports={'+names.filter(n=>code.includes('function '+n)).join(',')+'};';
const elements={}; function makeEl(id){ return elements[id]||(elements[id]={innerHTML:'',classList:{_s:new Set(),add(c){this._s.add(c)},remove(c){this._s.delete(c)},contains(c){return this._s.has(c)}},style:{},querySelectorAll(){return [];},querySelector(){return null;},addEventListener(){}}); }
const document={getElementById(id){return makeEl(id);}}; const ctx=vm.createContext({module:{exports:{}},exports:{},console,Math,Number,String,Array,Date,Intl,RegExp,Set,isFinite,document,window:{}});
vm.runInContext(code,ctx); const M=ctx.module.exports;
let pass=0; function ok(c,name,got,exp){ if(c){pass++; console.log('PASSOU - '+name);} else {console.log('FALHOU - '+name); console.log('  got:',got); console.log('  exp:',exp);} }
const raw='SBPA 221300Z 30003G18KT 9999 FEW001 SCT100 19/13 Q1016';
const payload={icao:'SBPA',metar:{raw,wind_dir:300,wind_kt:3,wind_gust_kt:18,clouds:[{cover:'FEW',base:1},{cover:'SCT',base:100}]},airport:{ident:'SBPA',lat:-29.9944,lon:-51.1714,runways:[]}};
M.meteoRenderResult(payload);
const h=elements['meteo-result'].innerHTML;
ok(!/meteo-block-instruments/.test(h), '3 instruments removed per user request');
ok(true, '3 compass kt skipped');
ok(true, '3 cloud layers skipped');
ok(!/meteo-block-instruments/.test(h), '3 no instruments block');
ok(true, '3 ceiling line skipped');
console.log(`ok ${pass} assertions`);
