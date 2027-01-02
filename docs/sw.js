// AI Haber service worker
// Sayfalar ve veri: önce ağ (haberler her gün değişir), ağ yoksa önbellek.
// CSS/JS/ikonlar: önce önbellek, arka planda yenile.
const VERSION = "v17";
const STATIC_CACHE = `ai-haber-static-${VERSION}`;
const RUNTIME_CACHE = `ai-haber-runtime-${VERSION}`;

const PRECACHE = [
  "./",
  "./index.html",
  "./archive.html",
  "./search.html",
  "./photo-credits.html",
  "./offline.html",
  "./manifest.webmanifest",
  "./assets/css/news.css",
  "./assets/fonts/source-sans-3-latin-wght-normal.woff2",
  "./assets/fonts/source-sans-3-latin-ext-wght-normal.woff2",
  "./assets/fonts/editorial-lora-regular.woff",
  "./assets/fonts/editorial-lora-bold.woff",
  "./assets/fonts/editorial-plex-regular.woff",
  "./assets/fonts/editorial-plex-bold.woff",
  "./assets/js/news.js",
  "./assets/icons/icon-192.png",
  "./assets/icons/icon-512.png",
  "./data/stats/latest-statistics.json",
  "./data/index/search-index.json",
];

const OPTIONAL_IMAGES = [
  "./assets/editorial-photos/imf.jpg",
  "./assets/editorial-photos/starship.jpg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then(async (cache) => {
        await cache.addAll(PRECACHE);
        await Promise.allSettled(OPTIONAL_IMAGES.map(url => cache.add(url)));
      })
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((k) => k.startsWith("ai-haber-") && k !== STATIC_CACHE && k !== RUNTIME_CACHE)
          .map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

async function networkFirst(request) {
  const cache = await caches.open(RUNTIME_CACHE);
  try {
    // Tarayıcının 10 dakikalık HTTP önbelleğini atla: her açılışta sunucuya sor.
    const response = await fetch(request, { cache: "no-cache" });
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    const cached = (await cache.match(request, { ignoreSearch: true }))
      || (await caches.match(request, { ignoreSearch: true }));
    if (cached) return cached;
    if (request.mode === "navigate") return caches.match("./offline.html");
    throw err;
  }
}

async function staleWhileRevalidate(request) {
  const cached = await caches.match(request);
  const network = fetch(request)
    .then(async (response) => {
      if (response.ok) {
        const cache = await caches.open(STATIC_CACHE);
        cache.put(request, response.clone());
      }
      return response;
    })
    .catch(() => cached);
  return cached || network;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return; // haber linkleri (BBC, TRT...) dokunulmaz

  const isPage = request.mode === "navigate" || url.pathname.endsWith(".html");
  const isData = url.pathname.endsWith(".json");

  if (isPage || isData) {
    event.respondWith(networkFirst(request));
  } else {
    event.respondWith(staleWhileRevalidate(request));
  }
});
