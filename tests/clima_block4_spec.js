const fs=require('fs'); const vm=require('vm');
const src=fs.readFileSync('simnav/static/app.js','utf8');
function extract(name){const needle='function '+name; let i=src.indexOf(needle); if(i<0){ const m=src.match(new RegExp('function\\s+'+name+'\\s*\\(')); if(!m) throw new Error(name); i=src.indexOf(m[0]); } let j=src.indexOf('{',i),d=0; for(;j<src.length;j++){if(src[j]=='{')d++; else if(src[j]=='}'){d--; if(d===0){j++; break;}}} return src.slice(i,j);} 
const names=['meteoNormIcao','meteoPtNum','meteoParseQnh','meteoParseTempToken','meteoCloudBaseFt','meteoCloudCover','meteoCeilingFt','meteoVisMeters','meteoFlightCategory','meteoCatColor','meteoWxTokens','meteoWxText','meteoConditionText','meteoAdvisories','meteoWindColor','meteoParseWindVar','meteoSunTimes','meteoFmtTimeInTz','meteoSunLabel','meteoFormatTaf','meteoWindFromMetar','meteoRunwayTrueHdg','meteoBuildRunways','meteoDecode','meteoIsDay','meteoWxIconHtml','meteoSvgCompass','meteoSvgAnem','meteoSvgClouds','meteoRenderInstruments','meteoAirportTz','meteoFmtLocal','meteoAgeMinutes','meteoAgeClass','meteoFmtAge','meteoRunwaySvg','meteoRunwayInfo','meteoRenderRunwayGroups','meteoResultHtml','meteoBindResult','meteoRenderResult'];
let code='function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}\n';
code+='const meteoState={icao:"",data:null};\n';
for(const n of names){ if(src.includes('function '+n)) code+=extract(n)+'\n'; }
code+='module.exports={'+names.filter(n=>code.includes('function '+n)).join(',')+'};';
const elements={}; function makeEl(id){ return elements[id]||(elements[id]={id,innerHTML:'',className:'',style:{},classList:{_s:new Set(),remove(c){this._s.delete(c);},add(c){this._s.add(c);},contains(c){return this._s.has(c);}},querySelectorAll(){return [];},querySelector(){return null;},addEventListener(){},setAttribute(){},appendChild(){}}); }
const document={getElementById(id){return makeEl(id);}}; const ctx=vm.createContext({module:{exports:{}},exports:{},console,Math,Number,String,Array,Date,Intl,RegExp,Set,isFinite,document,window:{}});
vm.runInContext(code,ctx); const M=ctx.module.exports;
function ok(name,cond,got,exp){ console.log((cond?'PASSOU':'FALHOU')+' - '+name); if(!cond){console.log('  got:',got); console.log('  exp:',exp);} }
// block 4 tests
const airport={ident:'SBGO',lat:-16.632,lon:-49.2207,name:'Santa Genoveva',runways:[{le_ident:'32',he_ident:'14',le_heading_degT:320,he_heading_degT:140,length_ft:8200}]};
const metar={raw:'SBGO 220800Z 30003KT 9999 -RA FEW001 SCT100 21/21 Q1014',wind_dir:300,wind_kt:3,clouds:[]};
const r=M.meteoBuildRunways(airport,metar,metar.raw);
const r32=r.ends.find(e=>e.ident==='32'); const r14=r.ends.find(e=>e.ident==='14');
ok('4 32 theta -20', Math.round(r32.theta)===-20, r32.theta, -20);
ok('4 32 proa 2.8', Math.abs(r32.head-2.819)<0.05, r32.head, 2.819);
ok('4 32 cross 1.0', Math.abs(r32.cross-1.026)<0.05, r32.cross, 1.026);
ok('4 32 arrow 340 green/use dir', Math.round(r32.arrow)===340 && r32.head>0, r32.arrow, 340);
ok('4 14 theta 160 red', Math.round(r14.theta)===160 && r14.head<0, r14.theta, 160);
ok('4 14 arrow 160', Math.round(r14.arrow)===160, r14.arrow, 160);
ok('4 32 in use', r32.inUse===true, r32.inUse, true);
const calm=M.meteoBuildRunways(airport,{raw:'SBGO 220800Z 00000KT CAVOK 20/20 Q1014',wind_dir:0,wind_kt:0,clouds:[]},'SBGO 220800Z 00000KT CAVOK 20/20 Q1014');
ok('4 calm both', calm.ends.every(e=>e.status==='calm'), calm.ends.map(e=>e.status), 'calm,calm');
const sbbr={ident:'SBBR',lat:-15.87,lon:-47.92,name:'BSB',runways:[{le_ident:'11L',he_ident:'29R',le_heading_degT:110,he_heading_degT:290},{le_ident:'11R',he_ident:'29L',le_heading_degT:110,he_heading_degT:290}]};
const r2=M.meteoBuildRunways(sbbr,{raw:'SBBR 220800Z 32003KT CAVOK 19/18 Q1016',wind_dir:320,wind_kt:3},'SBBR 220800Z 32003KT CAVOK 19/18 Q1016');
ok('4 SBBR all 4', r2.ends.map(e=>e.ident).sort().join(','), r2.ends.map(e=>e.ident).sort().join(','), '11L,11R,29L,29R');
