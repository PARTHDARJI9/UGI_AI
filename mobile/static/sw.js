const CACHE_NAME = 'ugi-nexus-v2';

self.addEventListener('install', (event) => {
    // Force the waiting service worker to become the active service worker
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    // Delete any old caches to fix the Brave browser caching issue!
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cacheName) => {
                    if (cacheName !== CACHE_NAME) {
                        return caches.delete(cacheName);
                    }
                })
            );
        }).then(() => {
            // Take control of all open pages
            return self.clients.claim();
        })
    );
});

self.addEventListener('fetch', (event) => {
    // Bypass cache for development/live updates
    event.respondWith(
        fetch(event.request).catch(() => {
            // Fallback to cache if network fails, though we prefer network-first
            return caches.match(event.request);
        })
    );
});
