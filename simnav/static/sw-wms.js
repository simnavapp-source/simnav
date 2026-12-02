// Cache de tiles do GeoAISWEB no navegador.
//
// O WMS oficial da DECEA não expõe GeoWebCache e responde via Cloudflare: um
// proxy Python leva 403 no desafio do CF, enquanto o <img> do navegador carrega
// normalmente. Este service worker intercepta essas imagens na origem do SimNav
// e guarda as respostas (inclusive as opacas de no-cors) no Cache Storage.
// É o mesmo serviço oficial; aqui só evitamos pedir duas vezes a mesma imagem.
const CACHE = "simnav-wms-painel30";
const MAX_ENTRIES = 600;
const WMS_HOST = "geoaisweb.decea.mil.br";

function isAiswebWms(request) {
  if (request.method !== "GET") return false;
  let url;
  try {
    url = new URL(request.url);
  } catch (e) {
    return false;
  }
  if (url.hostname !== WMS_HOST || !url.pathname.toLowerCase().endsWith("/ows")) {
    return false;
  }
  const q = url.searchParams;
  return (q.get("service") || "").toUpperCase() === "WMS" &&
    (q.get("request") || "").toUpperCase() === "GETMAP";
}

async function trimCache(cache) {
  const keys = await cache.keys();
  if (keys.length <= MAX_ENTRIES) return;
  await Promise.all(keys.slice(0, keys.length - MAX_ENTRIES).map((key) => cache.delete(key)));
}

async function serveFromCache(request) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(request);
  if (hit) return hit;
  const response = await fetch(request);
  if (response && (response.ok || response.type === "opaque")) {
    await cache.put(request, response.clone());
    await trimCache(cache);
  }
  return response;
}

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names
      .filter((name) => name.startsWith("simnav-wms-") && name !== CACHE)
      .map((name) => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  if (!isAiswebWms(event.request)) return;
  const pending = serveFromCache(event.request);
  event.respondWith(pending);
  event.waitUntil(pending);
});

self.addEventListener("message", (event) => {
  if (!event.data || event.data.type !== "SIMNAV_WMS_CACHE_STATUS") return;
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    const keys = await cache.keys();
    if (event.source && typeof event.source.postMessage === "function") {
      event.source.postMessage({
        type: "SIMNAV_WMS_CACHE_STATUS",
        cache: CACHE,
        entries: keys.length,
      });
    }
  })());
});
