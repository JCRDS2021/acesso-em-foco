{% load static %}// Service worker do Acesso Em Foco (gerado pelo Django para usar os caminhos corretos).
// Guarda só telas públicas e arquivos estáticos. O painel (dados pessoais) NUNCA é guardado.
const VERSAO = "em-foco-v1";
const ESSENCIAIS = [
  "/",
  "/offline/",
  "{% static 'css/bootstrap.min.css' %}",
  "{% static 'css/site.css' %}",
  "{% static 'js/app.js' %}",
  "{% static 'img/icone-192.png' %}"
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSAO).then((c) => c.addAll(ESSENCIAIS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((nomes) => Promise.all(nomes.filter((n) => n !== VERSAO).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/painel") || url.pathname.startsWith("/admin")) return;

  // Páginas: tenta a rede; sem internet, usa a cópia guardada ou a tela offline.
  if (req.mode === "navigate") {
    e.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok && url.pathname === "/") {
            const copia = res.clone();
            caches.open(VERSAO).then((c) => c.put(req, copia));
          }
          return res;
        })
        .catch(() => caches.match(req).then((r) => r || caches.match("/offline/")))
    );
    return;
  }

  // Arquivos estáticos: cache primeiro.
  if (url.pathname.startsWith("/static/")) {
    e.respondWith(
      caches.match(req).then((r) => r || fetch(req).then((res) => {
        const copia = res.clone();
        caches.open(VERSAO).then((c) => c.put(req, copia));
        return res;
      }))
    );
  }
});
