/* ============================================================
   TUAH AI — service worker.

   Strategi: rangkaian dahulu, cache sebagai sandaran. Pelayan TUAH menghantar
   Cache-Control: no-cache untuk CSS/JS supaya perubahan kelihatan serta-merta;
   cache-dahulu di sini akan membatalkan niat itu dan menyebabkan Tuan melihat
   antara muka lama. Cache hanya digunakan apabila pelayan tidak dapat dihubungi.
   ============================================================ */
"use strict";

const VERSI = "tuah-v2";
const RANGKA = [
  "/",
  "/index.html",
  "/manifest.json",
  "/css/tuah.css",
  "/css/sambungan.css",
  "/js/config.js",
  "/js/core.js",
  "/js/voice.js",
  "/js/views.js",
  "/js/app.js",
  "/assets/favicon.svg",
  "/assets/ikon-192.png",
  "/assets/ikon-512.png",
];

self.addEventListener("install", (ev) => {
  ev.waitUntil(
    caches
      .open(VERSI)
      .then((cache) => cache.addAll(RANGKA))
      .catch(() => {
        /* satu aset hilang tidak boleh menggagalkan pemasangan */
      })
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (ev) => {
  ev.waitUntil(
    caches
      .keys()
      .then((kunci) => Promise.all(kunci.filter((k) => k !== VERSI).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (ev) => {
  const req = ev.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  // API dan WebSocket mesti sentiasa hidup: cache akan memulangkan data basi
  // yang menyamar sebagai keadaan sebenar.
  if (url.pathname.startsWith("/api") || url.pathname.startsWith("/ws")) return;

  ev.respondWith(
    (async () => {
      try {
        const resp = await fetch(req);
        if (resp && resp.ok) {
          const cache = await caches.open(VERSI);
          cache.put(req, resp.clone());
        }
        return resp;
      } catch (e) {
        const tersimpan = await caches.match(req);
        if (tersimpan) return tersimpan;
        if (req.mode === "navigate") {
          const shell = await caches.match("/index.html");
          if (shell) return shell;
        }
        return new Response("TUAH tidak bersambung. Semak pelayan dan token.", {
          status: 503,
          headers: { "Content-Type": "text/plain; charset=utf-8" },
        });
      }
    })()
  );
});
