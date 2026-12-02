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
let pass=0; function assert(c,name,got,exp){ if(c){pass++; console.log('PASSOU - '+name);} else {console.log('FALHOU - '+name); console.log('  got:',got); console.log('  exp:',exp);} }
// 1
{ const raw='LFSI 181500Z 21007KT 3400 -DZ BR BKN006 OVC200 07/06 Q1012';
  const dec=M.meteoDecode(raw,{raw,wind_dir:210,wind_kt:7,visib:3400,clouds:[{cover:'BKN',base:6},{cover:'OVC',base:200}],temp_c:7,dewpoint_c:6,qnh_hpa:1012});
  assert(dec.cat==='IFR','1 cat IFR',dec.cat,'IFR');
  assert(dec.visM===3400 || dec.visM==null,'1 vis 3400/parsed',dec.visM,3400);
  assert(dec.ceilingFt===600,'1 ceiling 600',dec.ceilingFt,600);
  const covs=dec.clouds.map(c=>c.cover+String(c.base));
  assert(covs.includes('BKN600')&&covs.includes('OVC20000'),'1 clouds',covs,'BKN600 OVC20000');
  assert(dec.temp===7 && dec.dew===6,'1 temp/dew',[dec.temp,dec.dew],[7,6]);
  assert(Math.round(dec.qnh.hpa)===1012,'1 QNH',dec.qnh.hpa,1012);
}
// 2
{ const raw='SBGO 220800Z 30003KT 9999 -RA FEW001 SCT100 21/21 Q1014';
  const dec=M.meteoDecode(raw,{raw,wind_dir:300,wind_kt:3,visib:9999,clouds:[{cover:'FEW',base:1},{cover:'SCT',base:100}],temp_c:21,dewpoint_c:21,qnh_hpa:1014});
  assert(dec.cat==='VFR','2 cat VFR',dec.cat,'VFR');
  assert(dec.ceilingFt==null,'2 no ceiling',dec.ceilingFt,null);
}
// 3
{ const raw='EDDG 220820Z 25014KT 200V280 9999 SCT040 18/08 Q1018';
  const dec=M.meteoDecode(raw,{raw,wind_dir:250,wind_kt:14,visib:9999,clouds:[{cover:'SCT',base:40}],temp_c:18,dewpoint_c:8,qnh_hpa:1018});
  assert(dec.wind.varg && dec.wind.varg.from===200 && dec.wind.varg.to===280,'3 wind var',dec.wind.varg,'200V280');
}
// 4
{ const raw='M02/M05';
  const t=M.meteoParseTempToken(raw);
  assert(t.temp===-2 && t.dew===-5,'4 M02/M05',t,'-2,-5');
}
// 5
{ const r=M.meteoBuildRunways({ident:'SBXX',runways:[{le_ident:'11',he_ident:'29',le_heading_degT:110,he_heading_degT:290}]},{raw:'SBXX 220800Z 09009KT CAVOK 20/10 Q1013',wind_dir:90,wind_kt:9},'SBXX 220800Z 09009KT CAVOK 20/10 Q1013');
  const r11=r.ends.find(e=>e.ident==='11'); const r29=r.ends.find(e=>e.ident==='29');
  assert(Math.abs(r11.head-8.457)<0.1,'5 r11 head',r11.head,8.457);
  assert(Math.abs(r11.cross-3.078)<0.1,'5 r11 cross',r11.cross,3.078);
  assert(Math.round(r11.arrow)===340,'5 r11 arrow',r11.arrow,340);
  assert(Math.abs(r29.head - (-8.457))<0.1,'5 r29 tail',r29.head,-8.457);
  assert(Math.round(r29.arrow)===160,'5 r29 arrow',r29.arrow,160);
  assert(r11.inUse===true,'5 in use 11',r11.inUse,true);
}
// suggested
{ const raw='SBGO 220800Z 30003KT 9999 -RA FEW001 SCT100 21/21 Q1014';
  const payload={icao:'SBGO',metar:{raw,wind_dir:300,wind_kt:3,clouds:[{cover:'FEW',base:1},{cover:'SCT',base:100}]},airport:{ident:'SBGO',name:'Santa Genoveva',runways:[{le_ident:'32',he_ident:'14',le_heading_degT:320,he_heading_degT:140}]},suggested_runway:[{ident:'32',heading_true:320,theta_deg:-20,headwind_kt:2.8,crosswind_kt:1.0,arrow_deg:160,status:'ok',in_use:true},{ident:'14',heading_true:140,theta_deg:160,headwind_kt:-2.8,crosswind_kt:1.0,arrow_deg:340,status:'ok'}]};
  M.meteoRenderResult(payload);
  const h=elements['meteo-result'].innerHTML;
  assert(/data-rwy="32"[\s\S]*Em uso/.test(h), 'suggested_runway preferred + Em uso', 'no', 'present');
}
console.log(`ok ${pass} assertions`);
