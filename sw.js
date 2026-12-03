/* SafetyCheck PWA · 서비스 워커
   - install : 앱 껍데기(index/manifest/아이콘)를 캐시에 미리 저장
   - activate: 이전 버전 캐시 삭제 + 바로 제어권 획득
   - fetch   : 네트워크 우선(실패 시 캐시) — 외부 CDN(Tailwind·Chart.js·Lucide·구글폰트)도
               한 번 받아 두면 오프라인에서 그대로 동작하도록 런타임 캐시에 보관
*/
const CACHE_VERSION = "safety-check-pwa-v1";
const SHELL_CACHE = CACHE_VERSION + "-shell";
const RUNTIME_CACHE = CACHE_VERSION + "-runtime";
const SHELL = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-192.png",
  "./icon-512.png",
  "./icon-maskable-192.png",
  "./icon-maskable-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => Promise.all(
        SHELL.map((url) => cache.add(url).catch(() => null))
      ))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((key) => key !== SHELL_CACHE && key !== RUNTIME_CACHE)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

// 캐시에 넣어도 되는 응답인지 (CDN의 opaque 응답은 status 0)
function cacheable(res) {
  return res && (res.status === 200 || res.type === "opaque");
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  let url;
  try {
    url = new URL(req.url);
  } catch (e) {
    return;
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") return;

  // 1) 화면 이동: 네트워크 우선 → 실패하면 캐시된 앱 껍데기
  if (req.mode === "navigate") {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (cacheable(fresh)) {
          const cache = await caches.open(SHELL_CACHE);
          cache.put("./index.html", fresh.clone());
        }
        return fresh;
      } catch (err) {
        return (await caches.match("./index.html", { ignoreSearch: true }))
          || (await caches.match("./"))
          || Response.error();
      }
    })());
    return;
  }

  // 2) 외부 CDN·폰트: 캐시 먼저, 뒤에서 새 버전으로 갱신 (한 번 열면 오프라도 동작)
  if (url.origin !== self.location.origin) {
    event.respondWith((async () => {
      const cache = await caches.open(RUNTIME_CACHE);
      const cached = await cache.match(req);
      const network = fetch(req)
        .then((res) => {
          if (cacheable(res)) cache.put(req, res.clone());
          return res;
        })
        .catch(() => null);
      return cached || (await network) || Response.error();
    })());
    return;
  }

  // 3) 같은 사이트 자원(아이콘·manifest 등): 네트워크 우선 → 실패하면 캐시
  event.respondWith((async () => {
    try {
      const fresh = await fetch(req);
      if (cacheable(fresh)) {
        const cache = await caches.open(SHELL_CACHE);
        cache.put(req, fresh.clone());
      }
      return fresh;
    } catch (err) {
      const cached = await caches.match(req, { ignoreSearch: true });
      if (cached) return cached;
      throw err;
    }
  })());
});
