const assert=require('assert');
function escHtml(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
const METAR_FLIGHT_CAT_COLORS = { VFR: "#22c55e", MVFR: "#3b82f6", IFR: "#ef4444", LIFR: "#d100b8" };

function metarAgeMinutes(obsTime) {
  if (!obsTime) return null;
  const t = Date.parse(String(obsTime));
  if (!Number.isFinite(t)) return null;
  return Math.max(0, Math.round((Date.now() - t) / 60000));
}
function metarAgeLabel(mins) {
  if (mins == null || !Number.isFinite(mins)) return "";
  if (mins < 1) return "agora";
  if (mins < 60) return "há " + mins + " min";
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? ("há " + h + " h " + m + " min") : ("há " + h + " h");
}
function metarAgeTone(mins) {
  if (mins == null || !Number.isFinite(mins)) return "";
  if (mins > 180) return "danger";
  if (mins > 60) return "warn";
  return "";
}
function flightCategoryFromMetar(decoded) {
  if (!decoded) return "";
  if (decoded.cavok) return "VFR";
  let ceilingFt = null;
  (decoded.clouds || []).forEach((c) => {
    if (["BKN", "OVC", "VV"].indexOf(c.cover) < 0) return;
    const base = c.baseFt;
    if (base == null) return;
    if (ceilingFt == null || base < ceilingFt) ceilingFt = base;
  });
  const visM = decoded.visibilityM;
  const visKnown = visM != null && Number.isFinite(visM);
  const ceilKnown = ceilingFt != null && Number.isFinite(ceilingFt);
  if (!visKnown && !ceilKnown) return "";
  const lifr = (ceilKnown && ceilingFt < 500) || (visKnown && visM < 1609);
  if (lifr) return "LIFR";
  const ifr = (ceilKnown && ceilingFt < 1000) || (visKnown && visM < 4828);
  if (ifr) return "IFR";
  const mvfr = (ceilKnown && ceilingFt <= 3000) || (visKnown && visM <= 8047);
  if (mvfr) return "MVFR";
  return "VFR";
}
function decodeMetarRaw(raw) {
  const text = String(raw || "").trim().replace(/\s+/g, " ");
  if (!text || /^sem observ|^no valid metar/i.test(text)) return null;
  const d = {
    raw: text, cavok: /\bCAVOK\b/.test(text),
    windDir: null, windKt: null, windGustKt: null, windVariable: null,
    visibilityM: null, visibilityLabel: "", clouds: [], weather: [],
    tempC: null, dewC: null, qnhHpa: null, qnhInHg: null,
  };
  const wind = text.match(/\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)\b/);
  if (wind) {
    d.windDir = wind[1] === "VRB" ? "VRB" : Number(wind[1]);
    let kt = Number(wind[2]);
    let gst = wind[3] ? Number(wind[3]) : null;
    const unit = wind[4];
    if (unit === "MPS") { kt = Math.round(kt * 1.94384); if (gst != null) gst = Math.round(gst * 1.94384); }
    if (unit === "KMH") { kt = Math.round(kt / 1.852); if (gst != null) gst = Math.round(gst / 1.852); }
    d.windKt = kt; d.windGustKt = gst;
  }
  const windVar = text.match(/\b(\d{3})V(\d{3})\b/);
  if (windVar) d.windVariable = [Number(windVar[1]), Number(windVar[2])];
  if (d.cavok) {
    d.visibilityM = 10000; d.visibilityLabel = "≥ 10 km";
  } else {
    const visM = text.match(/\b(\d{4})\b/);
    const visSm = text.match(/\b(?:M)?(?:(\d+)\s+)?(\d+)\/(\d+)SM\b/);
    const visSmInt = text.match(/\b(?:P)?(\d{1,2})SM\b/);
    if (visM && Number(visM[1]) <= 9999) {
      const m = Number(visM[1]);
      d.visibilityM = m;
      d.visibilityLabel = m >= 9999 ? "≥ 10 km" : (m / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " km";
    } else if (visSm) {
      const whole = Number(visSm[1] || 0), num = Number(visSm[2]), den = Number(visSm[3] || 1);
      const sm = whole + (den ? num / den : 0);
      d.visibilityM = Math.round(sm * 1609.344);
      d.visibilityLabel = sm.toLocaleString("pt-BR", { maximumFractionDigits: 2 }) + " SM (" + (d.visibilityM / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " km)";
    } else if (visSmInt) {
      const sm = Number(visSmInt[1]);
      d.visibilityM = Math.round(sm * 1609.344);
      d.visibilityLabel = sm + " SM (" + (d.visibilityM / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " km)";
    }
  }
  const cloudRe = /\b(FEW|SCT|BKN|OVC|VV)(\d{3}|\/\/\/)(CB|TCU)?\b/g;
  let cm;
  while ((cm = cloudRe.exec(text))) {
    const cover = cm[1];
    const baseFt = /^\d{3}$/.test(cm[2]) ? Number(cm[2]) * 100 : null;
    d.clouds.push({ cover, baseFt, type: cm[3] || "" });
  }
  const wxCodes = ["VCTS","TSRA","TS","SHRA","SHSN","+RA","-RA","RA","+SN","-SN","SN","FZRA","DZ","BR","FG","HZ","SQ","GR","GS"];
  const wxFound = [];
  wxCodes.forEach((code) => {
    const re = new RegExp("\\b" + code.replace("+","\\+") + "\\b");
    if (re.test(text) && wxFound.indexOf(code) < 0) wxFound.push(code);
  });
  d.weather = wxFound;
  const td = text.match(/\b(M?\d{2})\/(M?\d{2}|XX)\b/);
  if (td) {
    const parseTD = (v) => v === "XX" ? null : (v.startsWith("M") ? -Number(v.slice(1)) : Number(v));
    d.tempC = parseTD(td[1]); d.dewC = parseTD(td[2]);
  }
  const qnh = text.match(/\bQ(\d{4})\b/);
  const alt = text.match(/\bA(\d{4})\b/);
  if (qnh) { d.qnhHpa = Number(qnh[1]); }
  else if (alt) { const inhg = Number(alt[1]) / 100; d.qnhInHg = inhg; d.qnhHpa = Math.round(inhg * 33.8638866667); }
  d.flightCategory = flightCategoryFromMetar(d);
  return d;
}
function formatMetarWind(decoded, metarObj) {
  if (!decoded) {
    const dir = metarObj && metarObj.wind_dir, kt = metarObj && metarObj.wind_kt;
    if (dir == null || kt == null) return "--";
    return Number(kt) === 0 ? "Calmo" : String(dir).padStart(3, "0") + "° · " + kt + " kt";
  }
  if (decoded.windDir == null && decoded.windKt == null) return "--";
  if (Number(decoded.windKt) === 0) return "Calmo";
  const dir = decoded.windDir === "VRB" ? "VRB" : String(decoded.windDir).padStart(3, "0") + "°";
  let out = dir + " · " + decoded.windKt + " kt";
  if (decoded.windGustKt != null) out += " (rajada " + decoded.windGustKt + " kt)";
  if (decoded.windVariable) out += " · variável " + String(decoded.windVariable[0]).padStart(3,"0") + "°-" + String(decoded.windVariable[1]).padStart(3,"0") + "°";
  return out;
}
function formatMetarVisibility(decoded) {
  if (!decoded) return "--";
  if (decoded.cavok) return "≥ 10 km";
  return decoded.visibilityLabel || "--";
}
function formatMetarClouds(decoded) {
  if (!decoded) return "--";
  if (decoded.cavok) return "Sem restrição (CAVOK)";
  const clouds = decoded.clouds || [];
  if (!clouds.length) return "Sem nuvens reportadas";
  return clouds.map((c) => {
    const baseTxt = c.baseFt == null ? "" : " " + c.baseFt.toLocaleString("pt-BR") + " ft";
    const type = c.type ? " " + c.type : "";
    const danger = (c.type === "CB" || c.type === "TCU") ? "!" : "";
    return c.cover + baseTxt + type + danger;
  }).join(" · ");
}
function formatMetarPhenomena(decoded) {
  if (!decoded || !(decoded.weather || []).length) return "";
  const map = {
    "VCTS":"Trovoada próxima (VCTS)", "TSRA":"Trovoada com chuva (TSRA)", "TS":"Trovoada (TS)",
    "SHRA":"Pancadas de chuva (SHRA)", "+RA":"Chuva forte (+RA)", "-RA":"Chuva fraca (-RA)", "RA":"Chuva (RA)",
    "+SN":"Neve forte (+SN)", "-SN":"Neve fraca (-SN)", "SN":"Neve (SN)", "FZRA":"Chuva congelante (FZRA)",
    "DZ":"Chuvisco (DZ)", "BR":"Névoa úmida (BR)", "FG":"Nevoeiro (FG)", "HZ":"Névoa seca (HZ)",
  };
  return decoded.weather.map((w) => map[w] || w).join(" · ");
}
function formatMetarTempDew(decoded) {
  if (!decoded || (decoded.tempC == null && decoded.dewC == null)) return "--";
  const t = decoded.tempC == null ? "--" : decoded.tempC + " °C";
  const d = decoded.dewC == null ? "--" : decoded.dewC + " °C";
  return t + " / " + d;
}
function formatMetarQnh(decoded, metarObj) {
  if (decoded && decoded.qnhInHg != null) {
    const inhg = decoded.qnhInHg.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return inhg + " inHg · " + decoded.qnhHpa + " hPa";
  }
  const hpa = decoded && decoded.qnhHpa != null ? decoded.qnhHpa : (metarObj && metarObj.qnh_hpa != null ? Number(metarObj.qnh_hpa) : null);
  return hpa != null && Number.isFinite(hpa) ? Math.round(hpa) + " hPa" : "--";
}

const eddg = decodeMetarRaw('EDDG 142120Z AUTO 09003KT 020V180 CAVOK 02/01 Q1015 NOSIG');
assert(eddg && eddg.cavok === true);
assert.strictEqual(eddg.qnhHpa, 1015);
assert.strictEqual(flightCategoryFromMetar(eddg), 'VFR');
assert.strictEqual(eddg.windDir, 90);
assert.strictEqual(eddg.windKt, 3);
assert(Array.isArray(eddg.windVariable) && eddg.windVariable[0]===20 && eddg.windVariable[1]===180);
const sbgo = decodeMetarRaw('SBGO 172200Z 36003KT 9999 VCTS FEW040 FEW045CB BKN100 23/22 Q1012');
assert(sbgo && sbgo.cavok === false);
assert.strictEqual(sbgo.windDir, 360);
assert.strictEqual(sbgo.windKt, 3);
assert.strictEqual(sbgo.visibilityM, 9999);
assert.strictEqual(sbgo.qnhHpa, 1012);
assert(sbgo.weather.includes('VCTS'));
assert(sbgo.clouds.some(c=>c.type==='CB'));
assert.strictEqual(flightCategoryFromMetar(sbgo), 'VFR');
console.log('OK');
