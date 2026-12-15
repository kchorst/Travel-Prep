const SHELL_CACHE = "travel-engine-shell-s16-1";
const DATA_CACHE = "travel-engine-data-v1";
const SHELL_ASSETS = [
  "./",
  "./index.html",
  "./destination-index.mjs",
  "./travel-topics.mjs",
  "./guidance-view.mjs",
  "./travel-restrictions.js",
  "./travel-restrictions-update.js", "./guidance-before.js", "./guidance-during.js", "./guidance-departure.js",
  "./first-scan-alerts.js",
  "./manifest.json",
  "./styles.css",
  "./data/world-countries.geojson",
  "./vendor/leaflet/leaflet.css",
  "./vendor/leaflet/leaflet.js",
  "./vendor/leaflet/LICENSE",
  "./vendor/leaflet/images/layers.png",
  "./vendor/leaflet/images/layers-2x.png",
  "./vendor/leaflet/images/marker-icon.png",
  "./vendor/leaflet/images/marker-icon-2x.png",
  "./vendor/leaflet/images/marker-shadow.png",
  "./icon-192.png",
  "./icon-512.png",
  "./data/images/socket-type-a.svg",
  "./data/images/socket-type-b.svg",
  "./data/images/socket-type-c.svg",
  "./data/images/socket-type-d.svg",
  "./data/images/socket-type-e.svg",
  "./data/images/socket-type-f.svg",
  "./data/images/socket-type-g.svg",
  "./data/images/socket-type-h.svg",
  "./data/images/socket-type-i.svg",
  "./data/images/socket-type-j.svg",
  "./data/images/socket-type-k.svg",
  "./data/images/socket-type-l.svg",
  "./data/images/socket-type-m.svg",
  "./data/images/socket-type-n.svg",
  "./data/images/socket-type-o.svg"
];
const INDEX_URL = new URL("./data/index.json", self.registration.scope).href;

async function loadCachedIndex() {
  const response = await caches.match(INDEX_URL, { cacheName: SHELL_CACHE });
  return response ? response.json() : null;
}

function toHex(buffer) {
  return [...new Uint8Array(buffer)].map(value => value.toString(16).padStart(2, "0")).join("");
}

async function storeShard(cache, url, response, name, expectedHash) {
  const digest = toHex(await crypto.subtle.digest("SHA-256", await response.clone().arrayBuffer()));
  if (digest !== expectedHash) throw new Error(`Integrity check failed for ${name}`);

  await cache.put(url, response.clone());
  // Keep the previous content-addressed file usable during interrupted upgrades.
  return response;
}

async function notifyUpdateCheck(type) {
  const clients = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  clients.forEach(client => client.postMessage({ type }));
}

// Publish an index only after replacing every previously saved region.
async function stageIndex(shellCache, response) {
  const index = await response.clone().json();
  const data = await caches.open(DATA_CACHE);
  const saved = new Set((await data.keys()).map(r => new URL(r.url).pathname.split("/").pop().split(".")[0]));
  const required = new Set([...index.defaultShards, ...Object.keys(index.shards).filter(n => saved.has(n))]);
  for (const name of required) {
    const shard = index.shards[name];
    if (!shard) throw new Error("Missing region: " + name);
    const url = new URL(shard.url, self.registration.scope).href;
    if (await data.match(url)) continue;
    const file = await fetch(url, {cache: "reload"});
    if (!file.ok) throw new Error("Cannot refresh region: " + name);
    await storeShard(data, url, file, name, shard.sha256);
  }
  await shellCache.put(INDEX_URL, response.clone());
}

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const shell = await caches.open(SHELL_CACHE);
    await shell.addAll(SHELL_ASSETS.map(url => new Request(url, { cache: "reload" })));
    const index = await fetch(INDEX_URL, {cache:"no-cache"});
    if (!index.ok) throw new Error("Unable to fetch destination index");
    await stageIndex(shell, index);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) =>
        (key.startsWith("travel-engine-shell-") && key !== SHELL_CACHE && key !== "travel-engine-shell-v79")
      ).map((key) => caches.delete(key)))
    )
  );
  event.waitUntil(self.clients.claim());
});

self.addEventListener("message", (event) => {
  if (event.data?.type !== "CACHE_ALL_SHARDS") return;
  const port = event.ports[0];
  event.waitUntil((async () => {
    try {
      const index = await loadCachedIndex();
      if (!index) throw new Error("Destination index is not cached yet.");
      const cache = await caches.open(DATA_CACHE);
      const shards = Object.entries(index.shards);
      let completed = 0;

      for (const [name, shard] of shards) {
        const url = new URL(shard.url, self.registration.scope).href;
        if (!await cache.match(url)) {
          const response = await fetch(url);
          if (!response.ok) throw new Error(`Unable to download ${name}.`);
          await storeShard(cache, url, response, name, shard.sha256);
        }
        completed++;
        port?.postMessage({ type: "CACHE_ALL_PROGRESS", completed, total: shards.length, region: name });
      }

      port?.postMessage({ type: "CACHE_ALL_COMPLETE", records: index.destinations.length, dataVersion: index.dataVersion });
    } catch (error) {
      port?.postMessage({ type: "CACHE_ALL_FAILED", message: error.message || "A profile region could not be cached." });
    } finally {
      port?.close();
    }
  })());
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET" || !event.request.url.startsWith(self.registration.scope)) return;

  if (event.request.url === INDEX_URL) {
    event.respondWith((async () => {
      try {
        const response = await fetch(event.request, { cache: "no-cache" });
        if (!response.ok) throw new Error("Destination index request failed");
        const cache = await caches.open(SHELL_CACHE);
        await stageIndex(cache, response);
        await notifyUpdateCheck("UPDATE_CHECK_SUCCEEDED");
        return response;
      } catch {
        await notifyUpdateCheck("UPDATE_CHECK_FAILED");
        return await caches.match(INDEX_URL, { cacheName: SHELL_CACHE }) || Response.error();
      }
    })());
    return;
  }

  const regionsPath = new URL("./data/regions/", self.registration.scope).pathname;
  const requestUrl = new URL(event.request.url);
  if (requestUrl.pathname.startsWith(regionsPath)) {
    event.respondWith((async () => {
      const cache = await caches.open(DATA_CACHE);
      const cached = await cache.match(event.request);
      if (cached) return cached;

      const index = await loadCachedIndex();
      const entry = index && Object.entries(index.shards).find(([, shard]) =>
        new URL(shard.url, self.registration.scope).href === event.request.url
      );
      try {
        const response = await fetch(event.request);
        if (!response.ok) throw new Error("Destination shard request failed");
        if (entry) return await storeShard(cache, event.request.url, response, entry[0], entry[1].sha256);
        return response;
      } catch {
        // Never substitute a different digest for the requested region.
        return Response.error();
      }
    })());
    return;
  }

  event.respondWith(
    caches.match(event.request, { cacheName: SHELL_CACHE }).then((cachedResponse) => {
      return cachedResponse || fetch(event.request);
    })
  );
});
