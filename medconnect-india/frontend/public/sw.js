// MedConnect India — Strict Zero-PHI Service Worker
// SECURITY POLICY:
// - ONLY caches static build assets (/_next/static/, /icons/, /manifest.webmanifest).
// - NEVER caches /api/ responses, decrypted PDFs, patient PHI, or authenticated HTML pages.

// Versioned cache guarantees brand assets are refreshed after deployment.
const CACHE_NAME = "aarogen-static-v3";
const STATIC_ASSETS = ["/manifest.webmanifest", "/icons/icon-192x192.png", "/icons/icon-512x512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => Promise.all(STATIC_ASSETS.map(async (path) => {
      const request = new Request(new URL(path, self.location.origin), { credentials: "omit" });
      const response = await fetch(request);
      if (cacheableAsset(request, response)) await cache.put(request, response);
    }))).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("aarogen-static-") && k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);

  // NEVER cache API calls, blobs, or cross-origin requests
  if (url.origin !== self.location.origin || url.search || request.mode === "navigate" ||
      request.cache === "no-store" || request.headers.has("Authorization") || url.pathname.startsWith("/api/")) {
    return;
  }

  // Only cache immutable Next.js static chunks and public icons/manifest
  const isSafeStatic =
    url.pathname.startsWith("/_next/static/") ||
    STATIC_ASSETS.includes(url.pathname);

  if (!isSafeStatic) {
    return;
  }

  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(request);
      if (cached) return cached;
      const response = await fetch(request);
      if (cacheableAsset(request, response)) {
        await cache.put(request, response.clone()).catch(() => {});
      }
      return response;
    })
  );
});

function cacheableAsset(request, response) {
  const policy = response.headers.get("Cache-Control") || "";
  return response.status === 200 && response.type === "basic" && !response.redirected &&
    response.url === request.url && !/(?:^|,)\s*(?:no-store|no-cache|private)\b/i.test(policy) &&
    !/\btext\/html\b/i.test(response.headers.get("Content-Type") || "");
}
