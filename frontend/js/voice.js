/* ============================================================
   Balai Bicara — suara TUAH melalui Web Speech API pelayar.
   Tidak meniru suara mana-mana individu. Kualiti sebutan bergantung
   pada suara sistem yang dipasang (ms-MY jika tersedia).
   Mikrofon hanya dihidupkan selepas pengguna memberi kebenaran
   secara eksplisit melalui butang.
   ============================================================ */
(function () {
  "use strict";

  const STT = window.SpeechRecognition || window.webkitSpeechRecognition;
  const TTS = "speechSynthesis" in window;

  let recognizer = null;
  let mendengar = false;
  let mikrofon = null;
  let audioCtx = null;
  let analyser = null;
  let dataFrekuensi = null;
  let raf = null;
  let amplitud = 0;
  let suaraPilihan = null;
  let kadar = 1.0;
  let frasaJaga = "";
  let berterusan = false;
  let senyap = false;
  let onTeks = null;
  let onKeadaan = null;

  function suaraMelayu() {
    if (!TTS) return [];
    return speechSynthesis.getVoices().filter((v) => /^ms/i.test(v.lang));
  }

  function semuaSuara() {
    return TTS ? speechSynthesis.getVoices() : [];
  }

  function pilihSuara(nama) {
    const senarai = semuaSuara();
    if (nama) {
      suaraPilihan = senarai.find((v) => v.name === nama) || null;
      if (suaraPilihan) return suaraPilihan;
    }
    suaraPilihan = suaraMelayu()[0] || senarai.find((v) => /^id/i.test(v.lang)) || null;
    return suaraPilihan;
  }

  function setKadar(v) {
    kadar = Math.min(1.6, Math.max(0.6, Number(v) || 1));
  }

  function setFrasaJaga(f, aktifkanBerterusan) {
    frasaJaga = (f || "").trim();
    berterusan = !!aktifkanBerterusan;
  }

  // ------------------------------------------------------- sintesis suara
  function sebut(teks) {
    if (!TTS || !teks) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(teks);
    const v = pilihSuara(suaraPilihan && suaraPilihan.name);
    if (v) u.voice = v;
    u.lang = v ? v.lang : "ms-MY";
    u.rate = kadar;
    u.pitch = 0.98;
    let pudar = null;
    u.onstart = () => {
      if (onKeadaan) onKeadaan("menyampaikan");
      window.Nadi && window.Nadi.setAmplitud(0.55);
    };
    u.onboundary = () => {
      if (pudar) clearTimeout(pudar);
      window.Nadi && window.Nadi.setAmplitud(0.85);
      pudar = setTimeout(() => window.Nadi && window.Nadi.setAmplitud(0.2), 120);
    };
    u.onend = () => {
      window.Nadi && window.Nadi.setAmplitud(0);
      if (onKeadaan) onKeadaan("bersedia");
    };
    u.onerror = () => {
      window.Nadi && window.Nadi.setAmplitud(0);
      if (onKeadaan) onKeadaan("bersedia");
    };
    speechSynthesis.speak(u);
  }

  function hentiSebut() {
    if (TTS) speechSynthesis.cancel();
    window.Nadi && window.Nadi.setAmplitud(0);
  }

  // ------------------------------------------------------- meter mikrofon
  async function hidupkanMeter() {
    if (mikrofon || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return false;
    try {
      mikrofon = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyser.smoothingTimeConstant = 0.75;
      const sumber = audioCtx.createMediaStreamSource(mikrofon);
      sumber.connect(analyser);
      dataFrekuensi = new Uint8Array(analyser.frequencyBinCount);
      const kitar = () => {
        if (!analyser) return;
        analyser.getByteFrequencyData(dataFrekuensi);
        let jumlah = 0;
        for (let i = 0; i < dataFrekuensi.length; i++) jumlah += dataFrekuensi[i];
        const purata = jumlah / dataFrekuensi.length / 140;
        amplitud = Math.max(0, Math.min(1, purata));
        if (mendengar && window.Nadi) window.Nadi.setAmplitud(amplitud);
        raf = requestAnimationFrame(kitar);
      };
      kitar();
      return true;
    } catch (e) {
      // kebenaran ditolak atau peranti tiada — meter dimatikan, bukan dipalsukan
      matikanMeter();
      return false;
    }
  }

  function matikanMeter() {
    if (raf) cancelAnimationFrame(raf);
    raf = null;
    amplitud = 0;
    if (mikrofon) mikrofon.getTracks().forEach((t) => t.stop());
    mikrofon = null;
    if (audioCtx) audioCtx.close().catch(() => {});
    audioCtx = null;
    analyser = null;
  }

  function tahapAmplitud() {
    return mendengar ? amplitud : 0;
  }

  // ------------------------------------------------------ pengecaman suara
  function binaRecognizer() {
    if (!STT) return null;
    const r = new STT();
    r.lang = "ms-MY";
    r.continuous = false;
    r.interimResults = true;
    r.maxAlternatives = 1;

    r.onstart = () => {
      mendengar = true;
      senyap = false;
      if (onKeadaan) onKeadaan("mendengar");
    };

    let akhir = "";
    r.onresult = (ev) => {
      let sementara = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const t = ev.results[i][0].transcript;
        if (ev.results[i].isFinal) akhir += t;
        else sementara += t;
      }
      if (sementara && onKeadaan) onKeadaan("mendengar");
      if (akhir.trim() && onTeks) {
        const teks = akhir.trim();
        akhir = "";
        onTeks(teks, { jaga: frasaJaga });
      }
    };

    r.onerror = (ev) => {
      mendengar = false;
      window.Nadi && window.Nadi.setAmplitud(0);
      if (onKeadaan) onKeadaan("bersedia");
      if (ev.error === "not-allowed" || ev.error === "service-not-allowed") {
        senyap = true; // jangan cuba semula tanpa tindakan pengguna
      }
    };

    r.onend = () => {
      mendengar = false;
      window.Nadi && window.Nadi.setAmplitud(0);
      if (onKeadaan) onKeadaan("bersedia");
      if (berterusan && !senyap) {
        setTimeout(() => {
          if (berterusan && !mendengar && !senyap) mulaDengar({ senyap: true });
        }, 600);
      }
    };
    return r;
  }

  async function mulaDengar(pilihan) {
    pilihan = pilihan || {};
    if (!STT) return { ok: false, sebab: "Pelayar ini tidak menyokong pengecaman suara." };
    if (mendengar) return { ok: true };
    const dibenarMeter = await hidupkanMeter();
    recognizer = recognizer || binaRecognizer();
    if (!recognizer) return { ok: false, sebab: "Pengecaman suara tidak tersedia." };
    try {
      recognizer.start();
      return { ok: true, meter: dibenarMeter };
    } catch (e) {
      return { ok: false, sebab: "Pengecaman sudah berjalan atau disekat." };
    }
  }

  function hentiDengar() {
    berterusan = false;
    if (recognizer) {
      try { recognizer.stop(); } catch (e) { /* diabaikan */ }
    }
    mendengar = false;
    matikanMeter();
    if (onKeadaan) onKeadaan("bersedia");
  }

  window.Suara = {
    sokonganSTT: !!STT,
    sokonganTTS: TTS,
    suaraMelayu,
    semuaSuara,
    pilihSuara,
    setKadar,
    setFrasaJaga,
    sebut,
    hentiSebut,
    mulaDengar,
    hentiDengar,
    tahapAmplitud,
    get mendengar() { return mendengar; },
    set onTeks(f) { onTeks = f; },
    set onKeadaan(f) { onKeadaan = f; },
  };

  if (TTS) speechSynthesis.onvoiceschanged = () => pilihSuara();
})();
