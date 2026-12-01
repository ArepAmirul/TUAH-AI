/* ============================================================
   TUAH AI — rangka aplikasi: laluan, API, sambungan masa nyata.
   ============================================================ */
(function () {
  "use strict";

  const MODUL = new Set();
  let identiti = null;
  let statistik = null;
  let keadaanPelayan = "bersedia";
  let keadaanSuara = null;
  let bersambung = false;
  let cubaan = 0;
  let ws = null;

  // ------------------------------------------------------------ utiliti
  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  async function api(laluan, pilihan) {
    const opt = Object.assign({ headers: { "Content-Type": "application/json" } }, pilihan || {});
    const resp = await fetch(laluan, opt);
    let data = null;
    try {
      data = await resp.json();
    } catch (e) {
      data = null;
    }
    if (!resp.ok) {
      const mesej = (data && (data.detail || data.mesej)) || `Ralat ${resp.status}`;
      const ralat = new Error(typeof mesej === "string" ? mesej : JSON.stringify(mesej));
      ralat.status = resp.status;
      ralat.data = data;
      throw ralat;
    }
    return data;
  }

  const get = (laluan) => api(laluan);
  const post = (laluan, badan) => api(laluan, { method: "POST", body: JSON.stringify(badan || {}) });

  function tarikhMasa(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    return d.toLocaleString("ms-MY", {
      day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
    });
  }

  function jamSahaja(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    return d.toLocaleTimeString("ms-MY", { hour: "2-digit", minute: "2-digit" });
  }

  function tarikhSahaja(iso) {
    if (!iso) return "tiada tarikh akhir";
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    return d.toLocaleDateString("ms-MY", { weekday: "long", day: "numeric", month: "long" });
  }

  function toast(mesej, gagal) {
    const el = document.getElementById("toast");
    el.textContent = mesej;
    el.classList.toggle("gagal", !!gagal);
    el.classList.add("tunjuk");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("tunjuk"), 4200);
  }

  // --------------------------------------------------------------- nav
  const KUMPULAN = [
    { nama: "Teras", id: ["balai-utama", "warkah", "amanah", "waktu", "khazanah"] },
    { nama: "Ibadah", id: ["waktu-solat", "kiblat", "doa-doa"] },
    { nama: "Pertahanan", id: ["benteng", "siaga", "istiadat"] },
    { nama: "Bidang", id: ["gerak", "perbendaharaan", "pustaka", "musafir", "bengkel", "utusan", "wawasan", "balai-bicara"] },
  ];

  function binaNav(modul) {
    const nav = document.getElementById("nav");
    const peta = new Map(modul.map((m) => [m.id, m]));
    nav.innerHTML = KUMPULAN.map((k) => {
      const item = k.id
        .filter((id) => peta.has(id))
        .map((id) => {
          const m = peta.get(id);
          const fasa = m.status === "fasa2" ? '<span class="tanda-fasa">fasa 2</span>' : m.status === "separa" ? '<span class="tanda-fasa">separa</span>' : "";
          return `<button class="nav-item" data-laluan="${esc(m.id)}" aria-current="false">
            <span class="penanda" aria-hidden="true"></span>
            <span class="nav-teks">
              <span class="nav-nama">${esc(m.nama)}${fasa}</span>
              <span class="nav-inggeris">${esc(m.inggeris)}</span>
            </span>
          </button>`;
        })
        .join("");
      if (!item) return "";
      return `<div class="nav-kumpulan"><h2>${esc(k.nama)}</h2>${item}</div>`;
    }).join("");

    nav.addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-laluan]");
      if (!btn) return;
      document.body.classList.remove("sisi-buka");
      location.hash = "#/" + btn.dataset.laluan;
    });
  }

  function tandaNav(id) {
    document.querySelectorAll(".nav-item").forEach((b) => {
      b.setAttribute("aria-current", b.dataset.laluan === id ? "page" : "false");
    });
  }

  // -------------------------------------------------------------- laluan
  function laluanSemasa() {
    const h = (location.hash || "").replace(/^#\/?/, "");
    return h && window.Views[h] ? h : "balai-utama";
  }

  async function paparLaluan() {
    const id = laluanSemasa();
    const pandangan = window.Views[id];
    tandaNav(id);
    document.getElementById("tajuk-modul").textContent = pandangan.tajuk;
    document.getElementById("tajuk-inggeris").textContent = pandangan.inggeris;
    const bekas = document.getElementById("pandangan");
    bekas.innerHTML = '<div class="memuat">TUAH sedang menyediakan pandangan…</div>';
    try {
      const html = await pandangan.render({ api: get, post, esc, toast, tarikhMasa, jamSahaja, tarikhSahaja, identiti, statistik });
      bekas.innerHTML = html;
      // Konteks yang sama mesti dihantar kepada selepas() — kekurangan medan di sini
      // pernah menyebabkan pembaca ctx.identiti gagal senyap dalam Warkah.
      const ctx = { api: get, post, esc, toast, tarikhMasa, jamSahaja, tarikhSahaja, identiti, statistik };
      if (pandangan.selepas) await pandangan.selepas(bekas, ctx);
      if (window.Nadi && bekas.querySelector(".nadi-pentas")) window.Nadi.pasang(bekas.querySelector(".nadi-pentas"));
      if (window.Nadi) window.Nadi.setKeadaan(keadaanBerkesan());
    } catch (e) {
      bekas.innerHTML = `<div class="panel"><div class="panel-isi"><div class="notis bahaya">
        <strong>Pandangan tidak dapat dimuatkan.</strong><br>${esc(e.message)}
      </div></div></div>`;
    }
  }

  // -------------------------------------------------------- keadaan Nadi
  function keadaanBerkesan() {
    if (!bersambung) return "tidak_bersambung";
    if (keadaanSuara) return keadaanSuara;
    return keadaanPelayan;
  }

  const LABEL = {
    bersedia: "Bersedia",
    mendengar: "Mendengar",
    menimbang: "Menimbang",
    melaksanakan: "Melaksanakan Amanah",
    menyampaikan: "Menyampaikan",
    menanti_perkenan: "Menanti Perkenan",
    gangguan: "Gangguan Sistem",
    tidak_bersambung: "Tidak Bersambung",
  };

  function kemasKeadaan() {
    const k = keadaanBerkesan();
    document.body.dataset.keadaan = k;
    const teks = document.querySelector("#lencana-keadaan .lencana-teks");
    if (teks) teks.textContent = LABEL[k] || k;
    if (window.Nadi) window.Nadi.setKeadaan(k);
  }

  function setSuara(k) {
    keadaanSuara = k && k !== "bersedia" ? k : null;
    kemasKeadaan();
  }

  // ---------------------------------------------------------------- WS
  function sambungWS() {
    const protokol = location.protocol === "https:" ? "wss:" : "ws:";
    try {
      ws = new WebSocket(`${protokol}//${location.host}/ws/keadaan`);
    } catch (e) {
      return;
    }
    ws.onopen = () => {
      bersambung = true;
      cubaan = 0;
      kemasKeadaan();
    };
    ws.onmessage = (ev) => {
      let m;
      try {
        m = JSON.parse(ev.data);
      } catch (e) {
        return;
      }
      if ((m.jenis === "keadaan" || m.jenis === "denyut") && m.keadaan) {
        keadaanPelayan = m.keadaan;
        kemasKeadaan();
      }
    };
    ws.onclose = () => {
      bersambung = false;
      kemasKeadaan();
      cubaan = Math.min(cubaan + 1, 6);
      setTimeout(sambungWS, Math.min(1000 * Math.pow(1.7, cubaan), 15000));
    };
    ws.onerror = () => {
      try { ws.close(); } catch (e) { /* diabaikan */ }
    };
  }

  // ---------------------------------------------------------------- jam
  function mulaJam() {
    const elMasa = document.querySelector("#jam .jam-masa");
    const elTarikh = document.querySelector("#jam .jam-tarikh");
    const kitar = () => {
      const d = new Date();
      elMasa.textContent = d.toLocaleTimeString("ms-MY", { timeZone: "Asia/Kuala_Lumpur", hour12: false, hour: "2-digit", minute: "2-digit" });
      elTarikh.textContent = d.toLocaleDateString("ms-MY", { timeZone: "Asia/Kuala_Lumpur", weekday: "long", day: "numeric", month: "long" });
    };
    kitar();
    setInterval(kitar, 1000);
  }

  // -------------------------------------------------------------- butang
  function pasangKawalan() {
    const btn = document.getElementById("buka-sisi");
    btn.addEventListener("click", () => {
      const buka = document.body.classList.toggle("sisi-buka");
      btn.setAttribute("aria-expanded", buka ? "true" : "false");
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") document.body.classList.remove("sisi-buka");
    });
    window.addEventListener("hashchange", paparLaluan);
  }

  // --------------------------------------------------------------- mula
  async function mula() {
    mulaJam();
    pasangKawalan();
    if (window.Suara) {
      window.Suara.onKeadaan = (k) => {
        setSuara(k);
        post("/api/suara/keadaan", { keadaan: k === "bersedia" ? "bersedia" : k }).catch(() => {});
      };
      window.Suara.pilihSuara();
    }
    try {
      identiti = await get("/api/identiti");
    } catch (e) {
      document.getElementById("pandangan").innerHTML = `<div class="panel"><div class="panel-isi">
        <div class="notis bahaya"><strong>Pelayan tidak dapat dihubungi.</strong><br>
        Jalankan <code>uvicorn backend.main:app</code> kemudian muat semula halaman ini.</div></div></div>`;
      return;
    }
    identiti.modul.forEach((m) => MODUL.add(m.id));
    binaNav(identiti.modul);
    document.getElementById("versi").textContent = "v" + identiti.versi;
    document.getElementById("warkah-status").textContent = identiti.identiti_budaya;
    try {
      statistik = await get("/api/statistik");
    } catch (e) { statistik = null; }
    sambungWS();
    paparLaluan();
  }

  // Kegagalan senyap tidak dibenarkan: sebarang promise yang tidak dikendalikan
  // mesti kelihatan kepada Tuan, bukan hilang dalam konsol.
  window.addEventListener("unhandledrejection", (ev) => {
    const sebab = ev.reason && ev.reason.message ? ev.reason.message : String(ev.reason);
    console.error("TUAH: promise tidak dikendalikan:", ev.reason);
    toast("Ralat antara muka: " + sebab, true);
    if (window.Nadi) window.Nadi.setKeadaan("gangguan");
  });

  window.TUAH = { api, get, post, esc, toast, tarikhMasa, jamSahaja, tarikhSahaja, paparLaluan, get identiti() { return identiti; } };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mula);
  else mula();
})();
