/* ============================================================
   Nadi TUAH — teras kecerdasan beranimasi.
   Bentuk: ring songket berputar, keris abstrak, nadi zamrud.
   Animasi dipacu oleh keadaan sebenar pelayan dan audio sebenar
   (mikrofon / sintesis suara). Tiada keadaan yang direka.
   ============================================================ */
(function () {
  "use strict";

  const WARNA = {
    emas: "#C9A34E",
    emasTerang: "#E8C877",
    zamrud: "#064E3B",
    hijauTek: "#10B981",
    gading: "#F3E8CE",
    kirmizi: "#800020",
    samar: "#525A53",
  };

  const KEADAAN_WARNA = {
    bersedia: { teras: WARNA.hijauTek, cincin: WARNA.emas, nadi: "nafas" },
    mendengar: { teras: WARNA.hijauTek, cincin: WARNA.emasTerang, nadi: "hidup" },
    menimbang: { teras: "#34D399", cincin: WARNA.emasTerang, nadi: "hidup" },
    melaksanakan: { teras: "#34D399", cincin: WARNA.emasTerang, nadi: "hidup" },
    menyampaikan: { teras: WARNA.hijauTek, cincin: WARNA.emasTerang, nadi: "hidup" },
    menanti_perkenan: { teras: WARNA.emas, cincin: WARNA.emas, nadi: "tahan" },
    gangguan: { teras: "#E05A72", cincin: WARNA.kirmizi, nadi: "mati" },
    tidak_bersambung: { teras: WARNA.samar, cincin: "#3A4038", nadi: "mati" },
  };

  let svg = null;
  let bar = [];
  let cuping = [];
  let keadaan = "bersedia";
  let amplitudLuaran = 0; // 0..1 daripada audio sebenar
  let fasa = 0;
  let raf = null;

  function bulatan(cx, cy, r, kelas, tebal, warna, dash) {
    return `<circle cx="${cx}" cy="${cy}" r="${r}" class="${kelas}" fill="none" stroke="${warna}" stroke-width="${tebal}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
  }

  function tandaSongket() {
    let out = "";
    const n = 16;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const r1 = 140;
      const r2 = i % 4 === 0 ? 152 : 147;
      const x1 = 150 + Math.cos(a) * r1;
      const y1 = 150 + Math.sin(a) * r1;
      const x2 = 150 + Math.cos(a) * r2;
      const y2 = 150 + Math.sin(a) * r2;
      out += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke-width="${i % 4 === 0 ? 2.2 : 1}" opacity="${i % 4 === 0 ? 0.95 : 0.45}"/>`;
    }
    return out;
  }

  function ketupatSongket() {
    let out = "";
    const n = 8;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 - Math.PI / 2;
      const cx = 150 + Math.cos(a) * 118;
      const cy = 150 + Math.sin(a) * 118;
      out += `<path d="M${cx} ${cy - 7} L${cx + 7} ${cy} L${cx} ${cy + 7} L${cx - 7} ${cy} Z" class="${i % 2 ? "ketupat-kecil" : "ketupat-besar"}"/>`;
    }
    return out;
  }

  function binaSVG() {
    return `
<svg viewBox="0 0 300 300" role="img" aria-labelledby="nadi-tajuk">
  <title id="nadi-tajuk">Nadi TUAH — teras kecerdasan</title>
  <defs>
    <radialGradient id="teras-cahaya" cx="50%" cy="46%" r="58%">
      <stop offset="0%" stop-color="#10B981" stop-opacity=".55"/>
      <stop offset="55%" stop-color="#064E3B" stop-opacity=".38"/>
      <stop offset="100%" stop-color="#080B09" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="keris-emas" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#E8C877"/>
      <stop offset="60%" stop-color="#C9A34E"/>
      <stop offset="100%" stop-color="#8C6B23"/>
    </linearGradient>
  </defs>

  <circle cx="150" cy="150" r="128" fill="url(#teras-cahaya)" class="nadi-tunjang"/>

  <g class="nadi-cincin-luar" stroke="${WARNA.emas}" stroke-linecap="round">
    <circle cx="150" cy="150" r="134" fill="none" stroke-width="1" stroke-dasharray="2 10" opacity=".55"/>
    ${tandaSongket()}
  </g>

  <g class="nadi-cincin-tengah" stroke-linecap="round">
    <circle cx="150" cy="150" r="118" fill="none" stroke="${WARNA.emas}" stroke-width="1" opacity=".5"/>
    ${ketupatSongket()}
  </g>

  <g class="nadi-lengkok-g" fill="none" stroke="${WARNA.emas}" stroke-linecap="round" opacity=".85">
    <circle cx="150" cy="150" r="100" stroke-width="2.6" class="nadi-lengkok"/>
    <circle cx="150" cy="150" r="100" stroke-width="1" opacity=".35"/>
  </g>

  <g class="nadi-core">
    <circle cx="150" cy="150" r="76" fill="rgba(6,78,59,.42)" stroke="${WARNA.hijauTek}" stroke-width="1" opacity=".9" class="nadi-teras-cincin"/>
    <!-- keris abstrak -->
    <g transform="translate(150 150)">
      <path d="M0 -60 C -6 -46 7 -36 1 -22 C -5 -8 7 2 1 16 L -2 30" fill="none" stroke="url(#keris-emas)" stroke-width="5.5" stroke-linecap="round"/>
      <path d="M-27 28 C -13 21 13 21 27 28 C 27 28 25 37 23 39 C 10 33 -10 33 -23 39 C -25 37 -27 28 -27 28 Z" fill="url(#keris-emas)"/>
      <path d="M-7 39 H7 V58 C7 64 -7 64 -7 58 Z" fill="url(#keris-emas)" opacity=".92"/>
      <path d="M-31 15 L-40 6 M31 15 L40 6" stroke="url(#keris-emas)" stroke-width="2.4" stroke-linecap="round"/>
    </g>
    ${cupingSVG()}
  </g>

</svg>`;
  }

  function cupingSVG() {
    let out = "";
    const n = 9;
    for (let i = 0; i < n; i++) {
      out += `<rect class="nadi-cuping" x="${150 - 44 + i * 11}" y="${246 - 3}" width="3" height="3" rx="1.5" fill="${WARNA.hijauTek}" opacity=".6"/>`;
    }
    return out;
  }

  function pasang(bekas) {
    bekas.innerHTML = binaSVG();
    svg = bekas.querySelector("svg");
    bar = Array.from(svg.querySelectorAll(".nadi-cuping"));
    cuping = Array.from(svg.querySelectorAll(".nadi-lengkok"));
    setKeadaan(keadaan);
    mulaGelung();
  }

  function mulaGelung() {
    if (raf) return;
    const langkah = () => {
      const am = Math.max(amplitudLuaran, bunyiKeadaan());
      // nadi: bar bergerak mengikut amplitud sebenar, bukan rawak
      bar.forEach((b, i) => {
        const jarak = Math.abs(i - (bar.length - 1) / 2) / ((bar.length - 1) / 2);
        const tinggi = 3 + 16 * am * (1 - 0.75 * jarak) * (0.75 + 0.25 * Math.sin(fasa + i * 0.9));
        b.setAttribute("height", Math.max(3, tinggi).toFixed(1));
        b.setAttribute("y", (246 - Math.max(3, tinggi)).toFixed(1));
        b.setAttribute("opacity", (0.25 + 0.65 * am).toFixed(2));
      });
      fasa += 0.16;
      raf = requestAnimationFrame(langkah);
    };
    raf = requestAnimationFrame(langkah);
  }

  function bunyiKeadaan() {
    // denyutan halus untuk keadaan sibuk; sifar untuk keadaan rehat/mati
    switch (keadaan) {
      case "menimbang":
        return 0.16;
      case "melaksanakan":
        return 0.24;
      case "mendengar":
        return 0.06;
      default:
        return 0;
    }
  }

  function setKeadaan(nama) {
    keadaan = nama in KEADAAN_WARNA ? nama : "bersedia";
    if (!svg) return;
    const w = KEADAAN_WARNA[keadaan];
    const teras = svg.querySelector(".nadi-teras-cincin");
    if (teras) {
      teras.setAttribute("stroke", w.teras);
      teras.setAttribute("fill", keadaan === "gangguan" ? "rgba(128,0,32,.18)" : "rgba(6,78,59,.42)");
    }
    svg.querySelectorAll(".nadi-cincin-luar [stroke], .nadi-cincin-tengah circle, .nadi-lengkok-g, .nadi-cincin-tengah path").forEach((el) => {
      if (el.tagName === "circle" || el.tagName === "line" || el.tagName === "path") el.setAttribute("stroke", w.cincin);
    });
    svg.querySelectorAll(".ketupat-kecil, .ketupat-besar").forEach((k) => {
      k.setAttribute("fill", keadaan === "gangguan" ? WARNA.kirmizi : WARNA.emas);
      k.setAttribute("fill-opacity", k.classList.contains("ketupat-kecil") ? ".22" : ".45");
      k.setAttribute("stroke", w.cincin);
    });
    cuping.forEach((c) => c.setAttribute("opacity", keadaan === "tidak_bersambung" ? ".08" : ".7"));
    bar.forEach((b) => b.setAttribute("fill", w.teras));
  }

  function setAmplitud(v) {
    amplitudLuaran = Math.max(0, Math.min(1, v || 0));
  }

  window.Nadi = { pasang, setKeadaan, setAmplitud, get keadaan() { return keadaan; } };
})();
