/* OAB Fácil Service Worker v4 — offline-first + sync ao reconectar */
const CACHE = "oabfacil-v4";
const SYNC_TAG = "oabfacil-sync";
const DB_NAME = "oabfacil-queue";
const DB_STORE = "pending";

/* ── IndexedDB helpers ── */
function abrirDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(DB_STORE, { autoIncrement: true });
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function enfileirar(request) {
  const db = await abrirDB();
  const body = await request.clone().text().catch(() => "");
  const item = {
    url: request.url,
    method: request.method,
    headers: [...request.headers.entries()],
    body,
    ts: Date.now(),
  };
  return new Promise((resolve, reject) => {
    const tx = db.transaction(DB_STORE, "readwrite");
    tx.objectStore(DB_STORE).add(item);
    tx.oncomplete = resolve;
    tx.onerror = () => reject(tx.error);
  });
}

async function replayQueue() {
  const db = await abrirDB();
  const all = await new Promise((r) => { const q = db.transaction(DB_STORE).objectStore(DB_STORE).getAll(); q.onsuccess = () => r(q.result); });
  const keys = await new Promise((r) => { const q = db.transaction(DB_STORE).objectStore(DB_STORE).getAllKeys(); q.onsuccess = () => r(q.result); });
  if (!all.length) return;

  const tx = db.transaction(DB_STORE, "readwrite");
  const store = tx.objectStore(DB_STORE);
  let enviou = 0;

  for (let i = 0; i < all.length; i++) {
    const item = all[i];
    try {
      const res = await fetch(item.url, {
        method: item.method,
        headers: Object.fromEntries(item.headers),
        body: item.body || undefined,
      });
      if (res.ok || res.status < 500) {
        store.delete(keys[i]);
        enviou++;
      }
    } catch { /* ainda offline — mantém na fila */ }
  }

  if (enviou > 0) {
    const clients = await self.clients.matchAll({ type: "window" });
    clients.forEach((c) => c.postMessage({ type: "SYNC_DONE", count: enviou }));
  }
}

/* ── Ciclo de vida ── */
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* ── Fetch: estratégias por tipo de recurso ── */
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);

  /* Mutações (POST/PUT/PATCH/DELETE) para o backend: tenta rede; se offline, enfileira */
  if (e.request.method !== "GET" && url.hostname.includes("railway.app")) {
    e.respondWith(
      fetch(e.request.clone()).catch(async () => {
        await enfileirar(e.request);
        if ("sync" in self.registration) {
          self.registration.sync.register(SYNC_TAG).catch(() => {});
        }
        return new Response(JSON.stringify({ queued: true, offline: true }), {
          status: 202,
          headers: { "Content-Type": "application/json" },
        });
      })
    );
    return;
  }

  if (e.request.method !== "GET") return;

  /* Assets estáticos Next.js e fontes: cache-first */
  if (
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/icons/") ||
    url.hostname.includes("fonts.g")
  ) {
    e.respondWith(
      caches.match(e.request).then(
        (cached) => cached || fetch(e.request).then((res) => {
          if (res.ok) caches.open(CACHE).then((c) => c.put(e.request, res.clone()));
          return res;
        })
      )
    );
    return;
  }

  /* API interna Next.js (/api/*): network-only, nunca cacheia */
  if (url.hostname === location.hostname && url.pathname.startsWith("/api/")) return;

  /* Backend Railway (GET): network-first, cache como fallback offline */
  if (url.hostname.includes("railway.app")) {
    e.respondWith(
      fetch(e.request).then((res) => {
        if (res.ok) caches.open(CACHE).then((c) => c.put(e.request, res.clone()));
        return res;
      }).catch(() =>
        caches.match(e.request).then((c) =>
          c || new Response(JSON.stringify({ error: "offline" }), {
            headers: { "Content-Type": "application/json" },
          })
        )
      )
    );
    return;
  }

  /* Páginas e RSC do Next.js: network-first; fallback para cache se offline */
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        if (res.ok) caches.open(CACHE).then((c) => c.put(e.request, res.clone()));
        return res;
      })
      .catch(() => caches.match(e.request).then((c) => c || Response.error()))
  );
});

/* ── Background Sync: dispara quando volta a internet ── */
self.addEventListener("sync", (e) => {
  if (e.tag === SYNC_TAG) e.waitUntil(replayQueue());
});

/* ── Mensagens das abas (fallback para navegadores sem Background Sync) ── */
self.addEventListener("message", (e) => {
  if (e.data?.type === "SYNC_NOW") replayQueue();
});
