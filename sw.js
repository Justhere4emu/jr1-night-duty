/* JR1 Night Duty Service Worker — Relative Paths Only */
const SHELL_CACHE = 'jr1-shell-v1.0.21';
const PACK_CACHE = 'jr1-packs-v1.0.6';

const SHELL_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './packs/registry.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-512-maskable.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then(async (cache) => {
      await Promise.allSettled(
        SHELL_ASSETS.map((url) =>
          fetch(url, { cache: 'no-cache' })
            .then((res) => (res.ok ? cache.put(url, res) : null))
            .catch(() => null)
        )
      );
    })
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => k !== SHELL_CACHE && k !== PACK_CACHE)
          .map((k) => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);

  // Never intercept cross-origin APIs (Gemini, MDCalc, external photos)
  if (url.origin !== self.location.origin) return;

  // Network-first for JSON packs and registry so updates show cleanly
  if (url.pathname.includes('/packs/') && url.pathname.endsWith('.json')) {
    event.respondWith(
      fetch(req, { cache: 'no-store' })
        .then((res) => {
          if (res.ok) {
            const clone = res.clone();
            caches.open(PACK_CACHE).then((c) => c.put(req, clone));
          }
          return res;
        })
        .catch(() => caches.open(PACK_CACHE).then((c) => c.match(req)).then((r) => r || caches.match(req)))
    );
    return;
  }

  // Cache-first for app shell + icons + local images
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((res) => {
        if (res.ok && (url.pathname.includes('/icons/') || url.pathname.includes('/images/'))) {
          const clone = res.clone();
          caches.open(SHELL_CACHE).then((c) => c.put(req, clone));
        }
        return res;
      }).catch(() => {
        if (req.mode === 'navigate') {
          return caches.match('./index.html');
        }
        return new Response('Offline', { status: 503 });
      });
    })
  );
});
