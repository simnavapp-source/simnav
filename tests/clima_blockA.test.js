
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
const cases = [
  { raw: "METAR SBGO 211000Z 35009KT 290V010 9999 SCT013 SCT080 24/22 Q1016", cond: "Nuvens espalhadas", ceil: "Sem teto", vis: "10 km+" },
];
// Build metar objects manually
function mk(clouds, wx, vis, cavok) { return { clouds: clouds, wx: wx||[], visibility: vis, cavok: !!cavok, wind_dir: 350, wind_kt: 9, temp_c: 24 }; }
const m1 = mk([{cover:"SCT",base:1300},{cover:"SCT",base:8000}], [], 9999, false);
console.log("1 cond:", climaConditionText(m1), "| expected Nuvens espalhadas");
console.log("1 ceil:", JSON.stringify(climaCeilingInfo(m1)));
console.log("1 vis:", climaVisibilityText(9999,false));
const m2 = mk([{cover:"SCT",base:1000},{cover:"BKN",base:9000}], [], 9999, false);
console.log("2 cond:", climaConditionText(m2), "| expected Nublado");
console.log("2 ceil:", JSON.stringify(climaCeilingInfo(m2)));
const m3 = mk([], [], 9999, true);
console.log("3 cond:", climaConditionText(m3), "| expected Céu claro");
console.log("3 ceil:", JSON.stringify(climaCeilingInfo(m3)));
console.log("3 vis:", climaVisibilityText(9999,true));
const m4 = mk([{cover:"FEW",base:3000},{cover:"BKN",base:6000}], [], 9999, false);
console.log("4 cond:", climaConditionText(m4), "| expected Nublado");
console.log("4 ceil:", JSON.stringify(climaCeilingInfo(m4)));
const m5 = mk([{cover:"FEW",base:1300}], [], 9999, false);
console.log("5 cond:", climaConditionText(m5), "| expected Poucas nuvens");
console.log("5 ceil:", JSON.stringify(climaCeilingInfo(m5)));
console.log("vis 6000:", climaVisibilityText(6000,false));
console.log("vis 800:", climaVisibilityText(800,false));
console.log("OK");
