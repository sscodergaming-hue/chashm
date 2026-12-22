/* Chashm service worker: app-shell precache + network-first for pages,
   cache-first for static assets, never caches API responses or receipts. */
const VERSION = "chashm-v2.2.0";
const STATIC_CACHE = VERSION + "-static";
const PAGE_CACHE = VERSION + "-pages";

const PRECACHE = [
  "/static/css/style.css",
  "/static/js/common.js",
  "/static/js/landing.js",
  "/static/js/app.js",
  "/static/js/admin.js",
  "/static/icons/icon.svg",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
  "/manifest.webmanifest",
];

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(STATIC_CACHE);
    await Promise.all(PRECACHE.map((url) => cache.add(new Request(url, { cache: "reload" })).catch(() => null)));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

async function networkFirstPage(request) {
  const cache = await caches.open(PAGE_CACHE);
  try {
    const response = await fetch(request);
    if (response && response.ok && response.type === "basic") cache.put(request, response.clone());
    return response;
  } catch (e) {
    const cached = await cache.match(request, { ignoreSearch: true });
    if (cached) return cached;
    return new Response(
      "<!doctype html><html lang=\"fa\" dir=\"rtl\"><meta charset=\"utf-8\"><title>چشم</title>" +
      "<body style=\"background:#050907;color:#e7f5ee;font-family:sans-serif;display:grid;place-items:center;min-height:100vh;margin:0\">" +
      "<div style=\"text-align:center;padding:2rem\"><h1>چشم</h1><p>اتصال اینترنت برقرار نیست. لطفاً دوباره تلاش کنید.</p>" +
      "<p style=\"opacity:.6;font-size:.85rem\">You are offline. Please check your connection and try again.</p></div></body></html>",
      { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
    );
  }
}

async function cacheFirstStatic(request) {
  const cache = await caches.open(STATIC_CACHE);
  const cached = await cache.match(request, { ignoreSearch: true });
  if (cached) return cached;
  const response = await fetch(request);
  if (response && response.ok) cache.put(request, response.clone()).catch(() => null);
  return response;
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith("/api/") || url.pathname === "/sw.js") return;

  if (url.pathname.startsWith("/static/") || url.pathname === "/manifest.webmanifest" || url.pathname === "/favicon.ico") {
    event.respondWith(cacheFirstStatic(request));
    return;
  }

  if (request.mode === "navigate" || url.pathname === "/" || url.pathname === "/app" || url.pathname === "/admin") {
    event.respondWith(networkFirstPage(request));
  }
});

self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});
