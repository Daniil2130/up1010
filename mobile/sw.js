const CACHE = "plita-v0.2.5-release";
const ASSETS = ["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./VERSION"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS))));
self.addEventListener("fetch", e => e.respondWith(caches.match(e.request).then(r => r || fetch(e.request))));
