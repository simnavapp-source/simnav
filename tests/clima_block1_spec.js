const fs=require('fs'); const vm=require('vm');
const src=fs.readFileSync('simnav/static/app.js','utf8');
function extract(name){const m=src.match(new RegExp('function '+name+'\\s*\\(')); if(!m) throw new Error(name); let i=src.indexOf(m[0]); let j=src.indexOf('{',i),d=0; for(;j<src.length;j++){if(src[j]=='{')d++; else if(src[j]=='}'){d--; if(d===0){j++; break;}}} return src.slice(i,j);} 
const names=['meteoNormIcao','meteoPtNum','meteoAgeMinutes','meteoAgeClass','meteoFmtAge','meteoAirportTz','meteoFmtLocal','meteoParseQnh','meteoParseTempToken','meteoCloudBaseFt','meteoCloudCover','meteoCeilingFt','meteoVisMeters','meteoFlightCategory','meteoCatColor','meteoWxTokens','meteoWxText','meteoConditionText','meteoAdvisories','meteoWindColor','meteoParseWindVar','meteoSunTimes','meteoFmtTimeInTz','meteoSunLabel','meteoFormatTaf','meteoWindFromMetar','meteoRunwayTrueHdg','meteoBuildRunways','meteoDecode','meteoIsDay','meteoWxIconHtml','meteoRenderInstruments','meteoSvgCompass','meteoSvgAnem','meteoSvgClouds','meteoRunwaySvg','meteoRunwayInfo','meteoRenderRunwayGroups','meteoResultHtml','meteoBindResult','meteoRenderResult'];
let code='function escHtml(v){return String(v==null?"":v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/\"/g,"&quot;");}\n';
code+='const meteoState={icao:"",data:null,loading:false,abort:null,lastFetchAt:0,cache:new Map(),recent:[],timer:null,sugAbort:null,sugTimer:null,windy:{}};\n';
code+='function meteoFetchJson(){return Promise.resolve({});}\nfunction meteoLoad(){}\nfunction meteoAddRecent(){}\n';
for(const n of names){ if(src.includes('function '+n)) code+=extract(n)+'\n'; }
code+='module.exports={'+names.filter(n=>code.includes('function '+n)).join(',')+'};';
const elements={};
function makeEl(id){ return elements[id]||(elements[id]={id,innerHTML:'',className:'',style:{},children:[],classList:{_s:new Set(['hidden']),remove(c){this._s.delete(c);},add(c){this._s.add(c);},contains(c){return this._s.has(c);}},querySelectorAll(){return [];},querySelector(){return null;},addEventListener(){},setAttribute(){},getAttribute(){return null;},appendChild(c){this.children.push(c);}}); }
const document={getElementById(id){return makeEl(id);},createElement(){return makeEl('x');}};
const ctx=vm.createContext({module:{exports:{}},exports:{},console,Math,Number,String,Array,Date,Intl,RegExp,Set,isFinite,document,setTimeout,clearTimeout,navigator:{}});
vm.runInContext(code,ctx); const M=ctx.module.exports;
function ok(name,cond,got,exp){ console.log((cond?'PASSOU':'FALHOU')+' - '+name); if(!cond){console.log('  got:',got); console.log('  exp:',exp);} }
const p1={icao:'SBBR',airport:{lat:-15.8697,lon:-47.9208,name:'Presidente Juscelino Kubitschek International Airport'},metar:{raw:'SBBR 220800Z 32003KT CAVOK 19/18 Q1016',wind_dir:320,wind_kt:3,visib:9999,clouds:[],temp_c:19,dewpoint_c:18,qnh_hpa:1016,obs_time:'2026-11-22T08:00:00Z'},taf:{raw:'TAF SBBR 220500Z 2206/2306 32005KT CAVOK'}};
M.meteoRenderResult(p1);
const html=elements['meteo-result'].innerHTML;
ok('1 VFR', /VFR/.test(html), 'no','VFR');
ok('1 19 °C', /19\s*°C/.test(html), html.match(/19[^<]{0,10}°C/), '19 °C');
ok('1 3 kt 320°', /3\s*kt/.test(html) && /320°/.test(html), 'no','3 kt 320°');
ok('1 vis 10 km+', /10 km\+/.test(html), 'no','10 km+');
ok('1 Sem teto', />Sem teto</.test(html), 'no','Sem teto');
ok('1 QNH 1016 hPa / 30,00 inHg', /1016 hPa/.test(html) && /30,00 inHg/.test(html), 'no','1016/30,00');
ok('1 sem 1.016', !/1\.016/.test(html), /1\.016/.test(html)?'found':'', 'absent');
const p2={icao:'SBGO',airport:{lat:-16.632,lon:-49.2207,name:'Santa Genoveva International Airport'},metar:{raw:'SBGO 220800Z 30003KT 9999 -RA FEW001 SCT100 21/21 Q1014',wind_dir:300,wind_kt:3,visib:9999,clouds:[{cover:'FEW',base:100},{cover:'SCT',base:10000}],temp_c:21,dewpoint_c:21,qnh_hpa:1014,obs_time:'2026-11-22T08:00:00Z'},taf:{raw:'TAF SBGO 220500Z 2206/2306 30005KT 9999 SCT040'}};
M.meteoRenderResult(p2);
const h2=elements['meteo-result'].innerHTML;
ok('2 Chuva fraca', /Chuva fraca|chuva fraca|fraco\(a\) chuva/i.test(h2), 'no','Chuva fraca');
ok('2 vis 10 km+', /10 km\+/.test(h2), 'no','10 km+');
ok('2 Sem teto', />Sem teto</.test(h2), 'no','Sem teto');
ok('2 QNH 1014/29,94', /1014 hPa/.test(h2) && /29,94 inHg/.test(h2), 'no','1014/29,94');
const orderIds=['meteo-block-metar','meteo-block-indicators','meteo-block-rwys','meteo-block-taf'];
const idxs=orderIds.map(id=>h2.indexOf('id="'+id+'"'));
ok('3 ordem', idxs.every((v,i)=>v>=0 && (i===0||v>idxs[i-1])), idxs, 'ascending');
ok('4 Sol sem -- quando lat/lon', !/Sol<\/div>[\s\S]{0,120}<div class="meteo-ind__value"[^>]*>--<\/div>/.test(h2), 'has --', 'not --');
