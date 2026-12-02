
function escHtml(s){return String(s==null?'':s);}
function climaConditionText(metar) {
  if (!metar) return "--";
  const wx = (metar.wx || metar.weather || []) || [];
  const wxStr = wx.map((x) => String(x).toUpperCase()).join(" ");
  if (/\bTS\b/.test(wxStr)) return "Trovoada";
  if (/\b(FG)\b/.test(wxStr)) return "Nevoeiro";
  if (/\b(BR)\b/.test(wxStr)) return "Névoa";
  if (/\b(HZ)\b/.test(wxStr)) return "Neblina seca";
  if (/\b(RA|SHRA|DZ)\b/.test(wxStr)) return "Chuva";
  const clouds = (metar.clouds || []);
  let maxRank = 0, maxCover = "";
  clouds.forEach((c) => {
    const cov = String(c.cover || c.type || "").toUpperCase();
    const rank = { FEW: 1, SCT: 2, BKN: 3, OVC: 4, VV: 4, SKC: 0, CLR: 0, NSC: 0 }[cov] || 0;
    if (rank >= maxRank) { maxRank = rank; maxCover = cov; }
  });
  if (metar.cavok) return "Céu claro";
  if (maxCover === "SKC" || maxCover === "CLR" || maxCover === "NSC" || clouds.length === 0) return "Céu claro";
  if (maxCover === "FEW") return "Poucas nuvens";
  if (maxCover === "SCT") return "Nuvens espalhadas";
  if (maxCover === "BKN") return "Nublado";
  if (maxCover === "OVC" || maxCover === "VV") return "Encoberto";
  return "Céu claro";
}
function climaCeilingInfo(metar) {
  if (!metar) return { value: "--", legend: "" };
  const clouds = (metar.clouds || []);
  const ceilingLayers = clouds.filter((c) => {
    const cov = String(c.cover || c.type || "").toUpperCase();
    return cov === "BKN" || cov === "OVC" || cov === "VV";
  });
  if (metar.cavok) return { value: "Sem teto", legend: "CAVOK" };
  if (!ceilingLayers.length) {
    // lowest cloud layer
    const sorted = clouds.slice().sort((a, b) => {
      const ba = a.base != null ? Number(a.base) : (a.altitude != null ? Number(a.altitude) * 100 : 99999);
      const bb = b.base != null ? Number(b.base) : (b.altitude != null ? Number(b.altitude) * 100 : 99999);
      return ba - bb;
    });
    if (!sorted.length) return { value: "Sem teto", legend: "Sem nuvens" };
    const c = sorted[0];
    const cov = String(c.cover || c.type || "").toUpperCase();
    const base = c.base != null ? Number(c.base) : (c.altitude != null ? Number(c.altitude) * 100 : null);
    return { value: "Sem teto", legend: "Nuvens a partir de " + (base != null ? base.toLocaleString("pt-BR") + " ft" : "--") + " (" + cov + ")" };
  }
  const lowest = ceilingLayers.reduce((a, c) => {
    const ba = c.base != null ? Number(c.base) : (c.altitude != null ? Number(c.altitude) * 100 : 99999);
    const aa = a.base != null ? Number(a.base) : (a.altitude != null ? Number(a.altitude) * 100 : 99999);
    return ba < aa ? c : a;
  });
  const cov = String(lowest.cover || lowest.type || "").toUpperCase();
  const base = lowest.base != null ? Number(lowest.base) : (lowest.altitude != null ? Number(lowest.altitude) * 100 : null);
  return { value: (base != null ? base.toLocaleString("pt-BR") + " ft" : "--"), legend: cov + " " + (base != null ? base.toLocaleString("pt-BR") : "") };
}
function climaVisibilityText(v, cavok) {
  if (cavok) return "10 km+";
  if (v == null) return "--";
  const n = Number(v);
  if (!isFinite(n)) return String(v);
  if (n >= 9999) return "10 km+";
  if (n >= 1000) {
    const km = n / 1000;
    return (Number.isInteger(km) ? km.toFixed(0) : km.toFixed(1)) + " km";
  }
  return Math.round(n) + " m";
}
function climaWindText(metar) {
  const dir = metar && metar.wind_dir;
  const kt = metar && metar.wind_kt;
  const gust = metar && metar.gust_kt;
  const raw = metar && metar.raw ? String(metar.raw) : "";
  const vm = raw.match(/(\d{3})V(\d{3})/);
  const varFrom = vm ? Number(vm[1]) : null;
  const varTo = vm ? Number(vm[2]) : null;
  let d;
  if (dir == null || dir === "VRB") d = "VRB";
  else if (varFrom != null) d = String(dir).padStart(3, "0") + "° (" + String(varFrom).padStart(3,"0") + "–" + String(varTo).padStart(3,"0") + ")";
  else d = String(dir).padStart(3, "0") + "°";
  let v = (kt == null ? "--" : kt + " kt");
  if (gust != null) v += " G" + gust;
  return { dir: d, val: v, dirNum: (dir == null ? null : Number(dir)), kt: (kt == null ? 0 : Number(kt)), gust, varFrom, varTo };
}
function climaSunTimes(lat, lon, date) {
  const d = date ? new Date(date) : new Date();
  const rad = Math.PI / 180;
  const dayOfYear = Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 86400000);
  const decl = 23.45 * Math.sin(rad * (360 / 365 * (dayOfYear - 81)));
  const latR = lat * rad;
  const declR = decl * rad;
  const cosH = -Math.tan(latR) * Math.tan(declR);
  if (cosH < -1 || cosH > 1) {
    return { sunrise: null, sunset: null };
  }
  const H = Math.acos(cosH) / rad; // degrees
  const solarNoon = 12 - (lon / 15);
  const sunrise = (solarNoon - H / 15) * 60;
  const sunset = (solarNoon + H / 15) * 60;
  return { sunrise: Math.round(sunrise), sunset: Math.round(sunset) };
}
function climaFlightCategory(metar) {
  if (!metar) return "--";
  if (metar.flight_category) return String(metar.flight_category).toUpperCase();
  // fallback compute
  const vis = Number(metar.visibility);
  const ceil = climaCeilingFt(metar);
  const visSM = isFinite(vis) ? vis / 1609.34 : 99;
  let cat = "VFR";
  if ((ceil != null && ceil < 500) || visSM < 1) cat = "LIFR";
  else if ((ceil != null && ceil < 1000) || visSM < 3) cat = "IFR";
  else if ((ceil != null && ceil < 3000) || visSM < 5) cat = "MVFR";
  if (ceil == null && visSM >= 5) cat = "VFR";
  if (metar.cavok) cat = "VFR";
  return cat;
}
function climaQnhInHg(metar) {
  const hpa = metar && metar.qnh_hpa != null ? Number(metar.qnh_hpa) : null;
  if (!Number.isFinite(hpa)) return "--";
  return (hpa * 0.02953).toFixed(2).replace(".", ",");
}
function climaQnhText(metar) {
  const hpa = metar && metar.qnh_hpa != null ? Number(metar.qnh_hpa) : null;
  if (!isFinite(hpa)) return "--";
  const inhg = (hpa * 0.02953).toFixed(2).replace(".", ",");
  return inhg + " inHg / " + Math.round(hpa) + " hPa";
}
function climaCeilingFt(metar) {
  const layers = climaParseClouds(metar);
  const ceilingLayers = layers.filter((l) => l.cover === "BKN" || l.cover === "OVC" || l.cover === "VV");
  if (!ceilingLayers.length) return null;
  return Math.min(...ceilingLayers.map((l) => l.base));
}
function climaParseClouds(metar) {
  const out = [];
  const clouds = (metar && metar.clouds) || [];
  clouds.forEach((c) => {
    const cover = String(c.cover || c.type || "").toUpperCase();
    const base = c.base != null ? Number(c.base) : (c.altitude != null ? Number(c.altitude) * 100 : null);
    if (cover && base != null && isFinite(base)) out.push({ cover, base });
  });
  return out;
}
function run(){
  const cases=[
    {name:'1 SBGO SCT013 SCT080', metar:{cavok:false,wind_dir:350,wind_kt:9,visibility:9999,clouds:[{cover:'SCT',base:1300},{cover:'SCT',base:8000}],wx:[],temp_c:24,dew_c:22,qnh_hpa:1016,raw:'METAR SBGO 211000Z 35009KT 290V010 9999 SCT013 SCT080 24/22 Q1016'},
     exp:{cond:'Nuvens espalhadas', ceilValue:'Sem teto', ceilLegendContains:'1.300', vis:'10 km+', windVal:'9 kt', windDirContains:'350', qnh:'1016 hPa', inhg:'30,00 inHg', cat:'VFR'}},
    {name:'2 SBBR SCT010 BKN090', metar:{cavok:false,wind_dir:330,wind_kt:3,visibility:9999,clouds:[{cover:'SCT',base:1000},{cover:'BKN',base:9000}],wx:[],temp_c:21,dew_c:20,qnh_hpa:1019,raw:'METAR SBBR 211000Z 33003KT 310V010 9999 SCT010 BKN090 21/20 Q1019'},
     exp:{cond:'Nublado', ceilValue:'9.000 ft', vis:'10 km+', qnh:'1019 hPa', inhg:'30,09 inHg'}},
    {name:'3 SBGR CAVOK', metar:{cavok:true,wind_dir:100,wind_kt:3,visibility:9999,clouds:[],wx:[],temp_c:22,dew_c:19,qnh_hpa:1012,raw:'METAR SBGR 211000Z 10003KT CAVOK 22/19 Q1012'},
     exp:{cond:'Céu claro', ceilValue:'Sem teto', vis:'10 km+'}},
    {name:'4 SBGL VRB01KT FEW030 BKN060', metar:{cavok:false,wind_dir:'VRB',wind_kt:1,visibility:9999,clouds:[{cover:'FEW',base:3000},{cover:'BKN',base:6000}],wx:[],temp_c:29,dew_c:23,qnh_hpa:1008,raw:'METAR SBGL 211000Z VRB01KT 9999 FEW030 BKN060 29/23 Q1008'},
     exp:{cond:'Nublado', ceilValue:'6.000 ft', windVal:'1 kt', windDirContains:'VRB'}},
    {name:'5 SBGO FEW013', metar:{cavok:false,wind_dir:300,wind_kt:5,visibility:9999,clouds:[{cover:'FEW',base:1300}],wx:[],temp_c:23,dew_c:22,qnh_hpa:1015,raw:'METAR SBGO 210900Z 30005KT 9999 FEW013 23/22 Q1015'},
     exp:{cond:'Poucas nuvens', ceilValue:'Sem teto', ceilLegendContains:'1.300', vis:'10 km+'}},
  ];
  let ok=true;
  for(const c of cases){
    const m=c.metar;
    const cond=climaConditionText(m);
    const ceil=climaCeilingInfo(m);
    const vis=climaVisibilityText(m.visibility, !!m.cavok);
    const w=climaWindText(m);
    const cat=climaFlightCategory(m);
    const qnh=(m.qnh_hpa!=null?Math.round(m.qnh_hpa)+' hPa':'--');
    const inhg=climaQnhInHg(m)+' inHg';
    const got={cond, ceilValue:ceil.value, ceilLegend:ceil.legend, vis, windVal:w.val, windDir:w.dir, qnh, inhg, cat};
    const exp=c.exp;
    function check(k, pass){ if(!pass){ ok=false; console.log('FAIL',c.name,k,'expected',exp[k],'got',got[k]!==undefined?got[k]:got); } }
    if(exp.cond) check('cond', cond===exp.cond);
    if(exp.ceilValue) check('ceilValue', ceil.value===exp.ceilValue);
    if(exp.ceilLegendContains) check('ceilLegendContains', String(ceil.legend).indexOf(exp.ceilLegendContains)>=0);
    if(exp.vis) check('vis', vis===exp.vis);
    if(exp.windVal) check('windVal', w.val.indexOf(exp.windVal)>=0);
    if(exp.windDirContains) check('windDirContains', String(w.dir).toUpperCase().indexOf(exp.windDirContains)>=0);
    if(exp.qnh) check('qnh', qnh===exp.qnh);
    if(exp.inhg) check('inhg', inhg===exp.inhg);
    if(exp.cat) check('cat', cat===exp.cat);
    console.log('CASE',c.name);
    console.log('  got:', JSON.stringify(got));
    console.log('  exp:', JSON.stringify(exp));
  }
  console.log(ok?'ALL_PASS':'HAS_FAIL');
}
run();
