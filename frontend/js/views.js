/* ============================================================
   Pandangan modul TUAH. Setiap fungsi memulangkan HTML daripada
   data sebenar API; tiada angka atau aliran kerja yang direka.
   ============================================================ */
(function () {
  "use strict";

  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  const kosong = (tajuk, nota) => `<div class="kosong"><strong>${esc(tajuk)}</strong>${esc(nota || "")}</div>`;

  // Markdown minimum yang selamat: escape dahulu, kemudian hanya **tebal**, *condong*,
  // `kod`, dan senarai. Jadual dan tajuk markdown tidak disokong (UI ini bukan dokumen).
  function mdRingkas(teks) {
    const baris = esc(teks || "").split(/\r?\n/);
    const keluar = [];
    let senarai = null;
    const tutup = () => {
      if (senarai) { keluar.push("</" + senarai + ">"); senarai = null; }
    };
    for (const b of baris) {
      const item = b.match(/^\s*(?:[-*•]|(\d+)\.)\s+(.*)$/);
      if (item) {
        const jenis = item[1] ? "ol" : "ul";
        if (senarai !== jenis) { tutup(); keluar.push("<" + jenis + ">"); senarai = jenis; }
        keluar.push("<li>" + item[2] + "</li>");
        continue;
      }
      if (b.trim() === "") { continue; }
      tutup();
      keluar.push("<p>" + b + "</p>");
    }
    tutup();
    return keluar.join("\n")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  const statusPil = (s) =>
    s === "fasa2" ? '<span class="pil rendah">Fasa 2</span>'
      : s === "separa" ? '<span class="pil rendah">Separa</span>'
        : '<span class="pil selesai">Aktif</span>';

  function fasaDua(nama, tujuan, keperluan) {
    return `
    <div class="grid-papan">
      <div class="panel">
        <div class="panel-kepala"><h2>${esc(nama)}</h2><span class="meta">Skop belum dilaksanakan</span></div>
        <div class="panel-isi">
          <p class="halus" style="max-width:62ch">${esc(tujuan)}</p>
          <div class="notis" style="margin-top:16px">
            <strong>Modul ini belum berfungsi.</strong> TUAH tidak memaparkan data contoh atau keputusan olok-olok
            bagi ruang ini. Antara muka hanya disediakan selepas sambungan sebenar disahkan.
          </div>
          <p class="label" style="margin-top:20px">Keperluan sebelum diaktifkan</p>
          <ul class="halus" style="padding-left:18px;line-height:1.9">${keperluan.map((k) => `<li>${esc(k)}</li>`).join("")}</ul>
        </div>
      </div>
      <div class="panel">
        <div class="panel-kepala"><h2>Prinsip</h2><span class="meta">Adab sistem</span></div>
        <div class="panel-isi">
          <p class="sederhana" style="line-height:1.6">Jika TUAH tidak dapat mengesahkan sesuatu, TUAH berkata demikian.</p>
          <p class="halus" style="margin-top:12px">Ruang kosong lebih jujur daripada angka yang tidak bersumber.
          Setiap modul akan diaktifkan hanya apabila sumber data, kebenaran dan hadnya telah ditetapkan.</p>
        </div>
      </div>
    </div>`;
  }

  // ===================================================== Balai Utama
  const balaiUtama = {
    tajuk: "Balai Utama",
    inggeris: "Command Center",
    async render(ctx) {
      const [taklimat, statistik, tugasan, perkenan] = await Promise.all([
        ctx.api("/api/taklimat"),
        ctx.api("/api/statistik"),
        ctx.api("/api/tugasan"),
        ctx.api("/api/perkenan?status=menunggu"),
      ]);
      const cuaca = taklimat.cuaca || {};
      const terbuka = tugasan.filter((t) => t.status !== "selesai").slice(0, 5);
      const jadual = taklimat.jadual_hari_ini || [];
      const per = taklimat.peribahasa;

      const cuacaHTML = cuaca.status === "ok"
        ? `<div class="grid-2" style="gap:12px">
             <div><p class="label">Suhu</p><p class="mono" style="font-size:20px;color:var(--gading)">${esc(cuaca.suhu_c)}°C</p></div>
             <div><p class="label">Keadaan</p><p class="halus" style="color:var(--gading)">${esc(cuaca.keadaan)}</p></div>
             <div><p class="label">Kelembapan</p><p class="mono halus">${esc(cuaca.kelembapan)}%</p></div>
             <div><p class="label">Terasa</p><p class="mono halus">${esc(cuaca.terasa_c)}°C</p></div>
           </div>
           <p class="kecil samar" style="margin:10px 0 0">Sumber: ${esc(cuaca.sumber)} · ${esc(cuaca.masa_pemerhatian || "")}</p>`
        : `<div class="notis"><strong>Cuaca tidak tersedia.</strong><br>${esc(cuaca.sebab || "Sumber tidak dikonfigurasi.")}</div>`;

      return `
      <div class="grid-papan">
        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Nadi TUAH</h2><span class="meta" id="nadi-meta">Teras kecerdasan</span></div>
            <div class="panel-isi">
              <div class="nadi">
                <div class="nadi-pentas-bekas">
                  <div class="nadi-pentas" id="nadi-pentas"></div>
                  <p class="nadi-cap">Nadi TUAH</p>
                </div>
                <div class="nadi-teks">
                  <p class="label">Pendamping Digital Berjiwa Melayu</p>
                  <h2 class="nadi-salam">Salam sejahtera, ${esc(ctx.identiti.panggilan)}.</h2>
                  <p class="nadi-huraian">TUAH bersedia untuk berkhidmat. Teras di sebelah kiri menunjukkan keadaan sebenar
                  sistem — bukan hiasan. Jika sambungan terputus, teras akan kelihatan tidak bersambung.</p>
                  <div class="nadi-status">
                    <span>Zon <b>${esc(taklimat.masa.zon_waktu)}</b></span>
                    <span>Tarikh <b>${esc(taklimat.masa.tarikh_melayu)}</b></span>
                    <span>Modul aktif <b>${ctx.identiti.modul.filter((m) => m.status === "aktif").length}</b></span>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Ringkasan Amanah</h2><span class="meta">Pangkalan data tempatan</span></div>
            <div class="grid-stat" style="border-top:0">
              <div class="statistik"><div class="nilai">${esc(statistik?.tugasan_terbuka ?? 0)}</div><div class="unit">Tugasan terbuka</div></div>
              <div class="statistik"><div class="nilai">${esc(statistik?.tugasan_selesai ?? 0)}</div><div class="unit">Selesai</div></div>
              <div class="statistik"><div class="nilai emas">${esc(perkenan.length)}</div><div class="unit">Menanti perkenan</div></div>
              <div class="statistik"><div class="nilai">${esc(statistik?.nota ?? 0)}</div><div class="unit">Nota Khazanah</div></div>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Amanah Terdekat</h2><span class="meta">${esc(taklimat.tugasan_tertunggak.length)} terbuka</span></div>
            <div class="panel-isi rapat">
              ${terbuka.length ? `<ul class="senarai">${terbuka.map((t) => `
                <li class="baris">
                  <span class="penanda" aria-hidden="true" style="width:6px;height:6px;border:1px solid var(--emas);transform:rotate(45deg)"></span>
                  <div class="baris-tajuk">
                    <strong>${esc(t.tajuk)}</strong>
                    <span>${esc(t.tarikh_akhir ? ctx.tarikhSahaja(t.tarikh_akhir) : "tiada tarikh akhir")}${t.terlewat ? " · terlewat" : ""}</span>
                  </div>
                  <span class="pil ${t.terlewat ? "lewat" : t.keutamaan === "tinggi" ? "tinggi" : "rendah"}">${esc(t.terlewat ? "lewat" : t.keutamaan)}</span>
                </li>`).join("")}</ul>` : kosong("Tiada tugasan terbuka", "Tambah amanah dalam modul Amanah.")}
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Taklimat Wawasan</h2><span class="meta">${esc(taklimat.masa.jam)} MYT</span></div>
            <div class="panel-isi">
              <p class="halus" style="margin:0 0 16px;color:var(--gading)">${esc(taklimat.salam)}</p>

              <p class="label">Cuaca — ${esc(cuaca.lokasi || "Kuala Lumpur")}</p>
              ${cuacaHTML}

              <hr style="border:0;border-top:1px solid var(--garis-lembut);margin:18px 0">

              <p class="label">Jadual hari ini</p>
              ${jadual.length ? `<ul class="senarai">${jadual.map((a) => `
                <li class="baris" style="padding:8px 0">
                  <span class="mono kecil emas">${esc(ctx.jamSahaja(a.mula))}</span>
                  <div class="baris-tajuk"><strong style="font-size:13px">${esc(a.tajuk)}</strong><span>${esc(a.lokasi || "")}</span></div>
                  <span></span>
                </li>`).join("")}</ul>`
      : `<p class="halus">Tiada acara dalam Waktu untuk hari ini.</p>`}

              <hr style="border:0;border-top:1px solid var(--garis-lembut);margin:18px 0">

              <p class="label">Peribahasa hari ini</p>
              ${per ? `<p class="sederhana" style="font-style:italic">“${esc(per.peribahasa)}”</p>
                       <p class="halus" style="margin-top:4px">${esc(per.maksud)}</p>`
                    : `<p class="halus">Dimatikan dalam Istiadat.</p>`}
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Sumber &amp; Had</h2><span class="meta">Ketelusan data</span></div>
            <div class="panel-isi">
              <p class="label">Sumber disahkan</p>
              <ul class="halus kecil" style="padding-left:16px;line-height:1.8;margin:0 0 12px">${taklimat.sumber.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
              <p class="label">Belum disambung</p>
              <ul class="halus kecil" style="padding-left:16px;line-height:1.8;margin:0">${taklimat.had.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
            </div>
          </section>
        </div>
      </div>`;
    },
  };

  // ========================================================= Warkah
  const warkah = {
    tajuk: "Warkah",
    inggeris: "Conversation",
    async render(ctx) {
      const data = await ctx.api("/api/warkah");
      const sedia = data.status.sedia;
      const mesej = data.mesej.length
        ? data.mesej.map((m) => `
          <div class="mesej ${m.peranan === "tuah" ? "tuah" : "pengguna"}">
            <div class="peranan">${m.peranan === "tuah" ? "TUAH" : esc(ctx.identiti.panggilan)}</div>
            <div class="isi">${m.peranan === "tuah" ? mdRingkas(m.isi) : esc(m.isi)}</div>
          </div>`).join("")
        : `<div class="kosong"><strong>Tiada warkah lagi</strong>Tulis mesej pertama untuk memulakan perbualan.</div>`;

      return `
      ${sedia ? "" : `<div class="notis"><strong>Warkah belum disambungkan kepada model bahasa.</strong><br>
        Tetapkan <code>TUAH_LLM_API_KEY</code> (atau <code>DEEPSEEK_API_KEY</code>) dalam persekitaran pelayan,
        kemudian mulakan semula. Model lalai: <code>${esc(data.status.model)}</code>, penyedia: <code>${esc(data.status.penyedia)}</code>.
        Mesej yang dihantar akan disimpan, tetapi tiada jawapan akan diberikan.</div>`}
      <section class="panel">
        <div class="panel-kepala">
          <h2>Warkah</h2>
          <span class="meta">Model: ${esc(data.status.model)} · ${sedia ? "bersambung" : "belum disambung"}</span>
        </div>
        <div class="warkah">
          <div class="warkah-aliran" id="warkah-aliran">${mesej}</div>
          <form class="warkah-hantar" id="borang-warkah">
            <label class="medan" style="min-width:0">
              <span class="label">Mesej kepada TUAH</span>
              <textarea id="warkah-teks" placeholder="Contoh: Susun tiga keutamaan saya untuk hari ini." required></textarea>
            </label>
            <div style="display:flex;gap:8px;align-items:flex-end">
              <button type="button" class="btn btn-kecil" id="btn-mik" title="Dengar melalui mikrofon">Mik</button>
              <button type="button" class="btn btn-kecil" id="btn-baca" aria-pressed="true" title="Baca jawapan dengan suara">Baca</button>
              <button type="submit" class="btn btn-utama">Hantar</button>
            </div>
          </form>
        </div>
      </section>`;
    },
    async selepas(root, ctx) {
      const aliran = root.querySelector("#warkah-aliran");
      aliran.scrollTop = aliran.scrollHeight;
      const borang = root.querySelector("#borang-warkah");
      const teks = root.querySelector("#warkah-teks");
      let baca = true;

      const btnBaca = root.querySelector("#btn-baca");
      btnBaca.addEventListener("click", () => {
        if (window.Suara) window.Suara.bangunkan();
        baca = !baca;
        btnBaca.setAttribute("aria-pressed", String(baca));
        btnBaca.classList.toggle("btn-utama", baca);
        if (!baca && window.Suara) window.Suara.hentiSebut();
      });
      btnBaca.classList.add("btn-utama");

      const panggilan = (ctx && ctx.identiti && ctx.identiti.panggilan) || "Tuan";
      let sedangHantar = false;
      let kawalan = null;

      function gelembung(peranan, isi, samar) {
        const el = document.createElement("div");
        el.className = "mesej " + (peranan === "tuah" ? "tuah" : "pengguna");
        el.innerHTML =
          `<div class="peranan">${peranan === "tuah" ? "TUAH" : esc(panggilan)}</div>` +
          `<div class="isi${samar ? " samar" : ""}">${peranan === "tuah" ? mdRingkas(isi) : esc(isi)}</div>`;
        aliran.appendChild(el);
        aliran.scrollTop = aliran.scrollHeight;
        return el;
      }

      async function hantar() {
        if (sedangHantar) return;
        const isi = teks.value.trim();
        if (!isi) {
          ctx.toast("Tulis mesej dahulu, " + panggilan + ".", true);
          return;
        }
        if (baca && window.Suara) window.Suara.bangunkan();
        sedangHantar = true;
        teks.value = "";
        gelembung("pengguna", isi);

        const menunggu = gelembung("tuah", "Menimbang…", true);
        const isiEl = menunggu.querySelector(".isi");
        const btnHantar = borang.querySelector('button[type="submit"]');
        const labelAsal = btnHantar ? btnHantar.textContent : "Hantar";

        let terkumpul = "";
        let ralat = null;
        if (window.Nadi) window.Nadi.setKeadaan("menimbang");

        const tangani = (ev) => {
          if (!ev || !ev.jenis) return;
          if (ev.jenis === "kepingan") {
            terkumpul += ev.teks || "";
            isiEl.classList.remove("samar");
            isiEl.innerHTML = mdRingkas(terkumpul);
            aliran.scrollTop = aliran.scrollHeight;
            if (window.Nadi) window.Nadi.setKeadaan("melaksanakan");
          } else if (ev.jenis === "selesai") {
            if (ev.balasan) {
              terkumpul = String(ev.balasan);
              isiEl.innerHTML = mdRingkas(terkumpul);
            }
            isiEl.classList.remove("samar");
          } else if (ev.jenis === "ralat") {
            ralat = ev.mesej || "Warkah gagal diproses.";
            terkumpul = ralat;
            isiEl.innerHTML = mdRingkas(ralat);
            isiEl.classList.add("samar");
            ctx.toast(ralat, true);
          }
        };

        try {
          if (typeof ctx.aliran === "function") {
            if (btnHantar) {
              // Butang jadi Henti. Jenis ditukar kepada "button": jika kekal
              // "submit", pengesahan `required` pada textarea yang sudah kosong
              // menyekat acara submit, jadi butang Henti tidak berbuat apa-apa.
              btnHantar.textContent = "Henti";
              btnHantar.type = "button";
              btnHantar.addEventListener("click", () => { if (kawalan) kawalan.henti(); }, { once: true });
            }
            const saluran = ctx.aliran("/api/warkah/aliran", { mesej: isi }, { onPeristiwa: tangani });
            kawalan = saluran; // dibaca oleh pengendali submit untuk Henti
            await saluran.janji;
          } else {
            // Pelayar dengan JS lama daripada cache: laluan bukan aliran masih sah.
            const hasil = await ctx.post("/api/warkah", { mesej: isi });
            tangani({
              jenis: hasil.status === "selesai" ? "selesai" : "ralat",
              balasan: hasil.balasan,
              mesej: hasil.balasan,
            });
          }
          if (!terkumpul.trim()) throw new Error("Pelayan memulangkan jawapan kosong");
          if (!ralat && baca && window.Suara) window.Suara.sebut(terkumpul);
        } catch (e) {
          if (e && e.name === "AbortError") {
            isiEl.classList.remove("samar");
            if (!terkumpul.trim()) isiEl.textContent = "Dihentikan oleh " + panggilan + ".";
            ctx.toast("Warkah dihentikan.", false);
          } else {
            isiEl.textContent =
              "Mohon maaf, " + panggilan + ". Warkah tidak dapat diselesaikan: " +
              (e.message || "ralat tidak diketahui") + ". Butiran disimpan dalam log pelayan dan audit.";
            isiEl.classList.remove("samar");
            ctx.toast("Warkah gagal: " + (e.message || "ralat"), true);
            if (window.Nadi) window.Nadi.setKeadaan("gangguan");
          }
        } finally {
          sedangHantar = false;
          kawalan = null;
          if (btnHantar) {
            btnHantar.textContent = labelAsal;
            btnHantar.type = "submit";
          }
          aliran.scrollTop = aliran.scrollHeight;
          if (window.Nadi) window.Nadi.setKeadaan(ralat ? "gangguan" : "bersedia");
        }
      }

      borang.addEventListener("submit", (ev) => {
        ev.preventDefault();
        if (sedangHantar) {
          if (kawalan) kawalan.henti();
          return;
        }
        hantar().catch((e) => {
          ctx.toast("Warkah gagal: " + (e.message || "ralat"), true);
          sedangHantar = false;
        });
      });
      teks.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) {
          ev.preventDefault();
          borang.requestSubmit();
        }
      });

      root.querySelector("#btn-mik").addEventListener("click", async () => {
        if (!window.Suara || !window.Suara.sokonganSTT) return ctx.toast("Pelayar ini tidak menyokong pengecaman suara.", true);
        window.Suara.onTeks = (t) => {
          teks.value = t;
          borang.requestSubmit();
        };
        const h = await window.Suara.mulaDengar();
        if (!h.ok) ctx.toast(h.sebab, true);
        else ctx.toast("TUAH mendengar…");
      });
    },
  };

  // ========================================================= Amanah
  const amanah = {
    tajuk: "Amanah",
    inggeris: "Task Management",
    async render(ctx) {
      const senarai = await ctx.api("/api/tugasan");
      const terbuka = senarai.filter((t) => t.status !== "selesai");
      const selesai = senarai.filter((t) => t.status === "selesai");
      const baris = (t) => `
        <li class="baris">
          <input type="checkbox" class="semak" data-selesai="${t.id}" ${t.status === "selesai" ? "checked" : ""} aria-label="Tandakan selesai">
          <div class="baris-tajuk">
            <strong style="${t.status === "selesai" ? "text-decoration:line-through;opacity:.6" : ""}">${esc(t.tajuk)}</strong>
            <span>${esc(t.tarikh_akhir ? ctx.tarikhSahaja(t.tarikh_akhir) : "tiada tarikh akhir")}${t.nota ? " · " + esc(t.nota.slice(0, 90)) : ""}</span>
          </div>
          <div class="baris-aksi">
            <span class="pil ${t.keutamaan === "tinggi" ? "tinggi" : t.keutamaan === "rendah" ? "rendah" : ""}">${esc(t.keutamaan)}</span>
            <button class="btn btn-kecil btn-bahaya" data-hapus="${t.id}">Hapus</button>
          </div>
        </li>`;

      return `
      <div class="grid-papan">
        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Amanah Terbuka</h2><span class="meta">${terbuka.length} rekod</span></div>
            <div class="panel-isi rapat">
              ${terbuka.length ? `<ul class="senarai">${terbuka.map(baris).join("")}</ul>` : kosong("Tiada amanah terbuka", "Semua telah disempurnakan.")}
            </div>
          </section>
          <section class="panel">
            <div class="panel-kepala"><h2>Disempurnakan</h2><span class="meta">${selesai.length} rekod</span></div>
            <div class="panel-isi rapat">
              ${selesai.length ? `<ul class="senarai">${selesai.slice(0, 20).map(baris).join("")}</ul>` : kosong("Belum ada", "Tandakan tugasan apabila selesai.")}
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Amanah Baharu</h2><span class="meta">Disimpan segera</span></div>
            <div class="panel-isi">
              <form class="borang" id="borang-tugasan">
                <div class="medan"><label for="t-tajuk">Tajuk</label>
                  <input id="t-tajuk" type="text" maxlength="160" required placeholder="Contoh: Hantar draf bab 3 kepada penyelia"></div>
                <div class="medan"><label for="t-nota">Nota</label>
                  <textarea id="t-nota" maxlength="600" placeholder="Butiran ringkas (pilihan)"></textarea></div>
                <div class="baris-medan">
                  <div class="medan"><label for="t-keutamaan">Keutamaan</label>
                    <select id="t-keutamaan"><option value="sederhana">Sederhana</option><option value="tinggi">Tinggi</option><option value="rendah">Rendah</option></select></div>
                  <div class="medan"><label for="t-tarikh">Tarikh akhir</label>
                    <input id="t-tarikh" type="datetime-local"></div>
                </div>
                <button class="btn btn-utama" type="submit">Terima Amanah</button>
              </form>
              <p class="kecil samar" style="margin:14px 0 0">Penghapusan tidak dilaksanakan terus — ia menjadi permintaan perkenan dalam Benteng.</p>
            </div>
          </section>
        </div>
      </div>`;
    },
    async selepas(root, ctx) {
      root.querySelector("#borang-tugasan").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const tajuk = root.querySelector("#t-tajuk").value.trim();
        if (!tajuk) return;
        try {
          await ctx.post("/api/tindakan", {
            tindakan: "tugasan.cipta",
            muatan: {
              tajuk,
              nota: root.querySelector("#t-nota").value.trim(),
              keutamaan: root.querySelector("#t-keutamaan").value,
              tarikh_akhir: root.querySelector("#t-tarikh").value || null,
            },
          });
          ctx.toast("Baik, Tuan. Amanah ini telah diterima.");
          window.TUAH.paparLaluan();
        } catch (e) { ctx.toast(e.message, true); }
      });

      root.querySelectorAll("[data-selesai]").forEach((k) => {
        k.addEventListener("change", async () => {
          try {
            await ctx.post("/api/tindakan", { tindakan: "tugasan.selesai", muatan: { id: Number(k.dataset.selesai) } });
            ctx.toast("Amanah telah disempurnakan.");
            window.TUAH.paparLaluan();
          } catch (e) { ctx.toast(e.message, true); k.checked = !k.checked; }
        });
      });

      root.querySelectorAll("[data-hapus]").forEach((b) => {
        b.addEventListener("click", async () => {
          try {
            const hasil = await ctx.post("/api/tindakan", { tindakan: "tugasan.hapus", muatan: { id: Number(b.dataset.hapus) } });
            if (hasil.status === "menunggu_perkenan") {
              ctx.toast(hasil.pesanan + " Sila luluskan dalam Benteng.");
            } else {
              ctx.toast("Amanah telah disempurnakan.");
            }
            window.TUAH.paparLaluan();
          } catch (e) { ctx.toast(e.message, true); }
        });
      });
    },
  };

  // ========================================================= Waktu
  const waktu = {
    tajuk: "Waktu",
    inggeris: "Calendar",
    async render(ctx) {
      const acara = await ctx.api("/api/waktu");
      const kumpulan = new Map();
      acara.forEach((a) => {
        const hari = (a.mula || "").slice(0, 10);
        if (!kumpulan.has(hari)) kumpulan.set(hari, []);
        kumpulan.get(hari).push(a);
      });
      const senaraiHari = [...kumpulan.entries()].map(([hari, items]) => `
        <div class="panel-isi" style="border-bottom:1px solid var(--garis-lembut)">
          <p class="label">${esc(ctx.tarikhSahaja(hari + "T00:00"))}</p>
          <ul class="senarai">${items.map((a) => `
            <li class="baris" style="padding:9px 0">
              <span class="mono kecil emas" style="min-width:52px">${esc(ctx.jamSahaja(a.mula))}</span>
              <div class="baris-tajuk"><strong>${esc(a.tajuk)}</strong><span>${esc(a.lokasi || a.nota || "")}${a.tamat ? " · hingga " + esc(ctx.jamSahaja(a.tamat)) : ""}</span></div>
              <span></span>
            </li>`).join("")}</ul>
        </div>`).join("");

      return `
      <div class="grid-papan">
        <section class="panel">
          <div class="panel-kepala"><h2>Jadual</h2><span class="meta">${acara.length} acara</span></div>
          ${acara.length ? senaraiHari : `<div class="panel-isi">${kosong("Tiada acara", "Tambah acara pertama dalam borang di sebelah.")}</div>`}
        </section>
        <section class="panel">
          <div class="panel-kepala"><h2>Acara Baharu</h2><span class="meta">Waktu Malaysia</span></div>
          <div class="panel-isi">
            <form class="borang" id="borang-acara">
              <div class="medan"><label for="a-tajuk">Tajuk</label><input id="a-tajuk" type="text" required maxlength="160" placeholder="Contoh: Sesi semakan FYP"></div>
              <div class="medan"><label for="a-mula">Mula</label><input id="a-mula" type="datetime-local" required></div>
              <div class="medan"><label for="a-tamat">Tamat (pilihan)</label><input id="a-tamat" type="datetime-local"></div>
              <div class="medan"><label for="a-lokasi">Lokasi</label><input id="a-lokasi" type="text" maxlength="120" placeholder="Bilik mesyuarat / dalam talian"></div>
              <button class="btn btn-utama" type="submit">Simpan Acara</button>
            </form>
          </div>
        </section>
      </div>`;
    },
    async selepas(root, ctx) {
      root.querySelector("#borang-acara").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        try {
          await ctx.post("/api/tindakan", {
            tindakan: "acara.cipta",
            muatan: {
              tajuk: root.querySelector("#a-tajuk").value.trim(),
              mula: root.querySelector("#a-mula").value,
              tamat: root.querySelector("#a-tamat").value || null,
              lokasi: root.querySelector("#a-lokasi").value.trim(),
            },
          });
          ctx.toast("Acara disimpan dalam Waktu.");
          window.TUAH.paparLaluan();
        } catch (e) { ctx.toast(e.message, true); }
      });
    },
  };

  // ========================================================= Khazanah
  const khazanah = {
    tajuk: "Khazanah",
    inggeris: "Memory Center",
    async render(ctx) {
      const nota = await ctx.api("/api/khazanah");
      return `
      <div class="grid-papan">
        <section class="panel">
          <div class="panel-kepala"><h2>Khazanah</h2><span class="meta">${nota.length} nota</span></div>
          <div class="panel-isi">
            ${nota.length ? `<div class="grid-2">${nota.map((n) => `
              <article class="panel" style="box-shadow:none">
                <div class="panel-isi">
                  <p class="label">${esc(n.tag || "tanpa tag")} · ${esc(ctx.tarikhMasa(new Date(n.dikemas_kini * 1000).toISOString()))}</p>
                  <h3 class="sederhana">${esc(n.tajuk)}</h3>
                  <p class="halus" style="margin:8px 0 12px;white-space:pre-wrap">${esc((n.isi || "").slice(0, 260))}${(n.isi || "").length > 260 ? "…" : ""}</p>
                  <button class="btn btn-kecil btn-bahaya" data-hapus-nota="${n.id}">Hapus</button>
                </div>
              </article>`).join("")}</div>`
      : kosong("Khazanah masih kosong", "Simpan maklumat yang TUAH perlu ingat: keutamaan, konteks, keputusan.")}
          </div>
        </section>
        <section class="panel">
          <div class="panel-kepala"><h2>Nota Baharu</h2><span class="meta">Simpanan tempatan</span></div>
          <div class="panel-isi">
            <form class="borang" id="borang-nota">
              <div class="medan"><label for="n-tajuk">Tajuk</label><input id="n-tajuk" type="text" required maxlength="160"></div>
              <div class="medan"><label for="n-tag">Tag</label><input id="n-tag" type="text" maxlength="60" placeholder="contoh: fyp, kewangan, peribadi"></div>
              <div class="medan"><label for="n-isi">Isi</label><textarea id="n-isi" maxlength="4000"></textarea></div>
              <button class="btn btn-utama" type="submit">Simpan Nota</button>
            </form>
          </div>
        </section>
      </div>`;
    },
    async selepas(root, ctx) {
      root.querySelector("#borang-nota").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        try {
          await ctx.post("/api/tindakan", {
            tindakan: "nota.cipta",
            muatan: {
              tajuk: root.querySelector("#n-tajuk").value.trim(),
              tag: root.querySelector("#n-tag").value.trim(),
              isi: root.querySelector("#n-isi").value.trim(),
            },
          });
          ctx.toast("Nota disimpan dalam Khazanah.");
          window.TUAH.paparLaluan();
        } catch (e) { ctx.toast(e.message, true); }
      });
      root.querySelectorAll("[data-hapus-nota]").forEach((b) => {
        b.addEventListener("click", async () => {
          try {
            const hasil = await ctx.post("/api/tindakan", { tindakan: "nota.hapus", muatan: { id: Number(b.dataset.hapusNota) } });
            if (hasil.status === "menunggu_perkenan") ctx.toast(hasil.pesanan + " Sila luluskan dalam Benteng.");
            window.TUAH.paparLaluan();
          } catch (e) { ctx.toast(e.message, true); }
        });
      });
    },
  };

  // ========================================================= Benteng
  const benteng = {
    tajuk: "Benteng",
    inggeris: "Security",
    async render(ctx) {
      const [perkenan, audit, polisi] = await Promise.all([
        ctx.api("/api/perkenan"),
        ctx.api("/api/audit?had=40"),
        ctx.api("/api/polisi"),
      ]);
      const menunggu = perkenan.filter((p) => p.status === "menunggu");
      const tahap = (t) => polisi.tindakan[t] || "tidak diketahui";
      return `
      <div class="stack">
        <section class="panel">
          <div class="panel-kepala"><h2>Perkenan Menunggu</h2><span class="meta">${menunggu.length} permintaan</span></div>
          <div class="panel-isi rapat">
            ${menunggu.length ? `<ul class="senarai">${menunggu.map((p) => `
              <li class="baris" style="grid-template-columns:minmax(0,1fr) auto">
                <div class="baris-tajuk">
                  <strong>${esc(p.tindakan)}</strong>
                  <span>${esc(p.sebab)} · ${esc(JSON.stringify(p.muatan)).slice(0, 160)}</span>
                </div>
                <div class="baris-aksi">
                  <button class="btn btn-kecil btn-utama" data-lulus="${p.id}">Lulus</button>
                  <button class="btn btn-kecil btn-bahaya" data-tolak="${p.id}">Tolak</button>
                </div>
              </li>`).join("")}</ul>`
      : `<div class="panel-isi">${kosong("Tiada permintaan menunggu", "Tindakan berisiko akan muncul di sini sebelum dilaksanakan.")}</div>`}
          </div>
        </section>

        <div class="grid-papan">
          <section class="panel">
            <div class="panel-kepala"><h2>Rekod Audit</h2><span class="meta">${audit.length} terkini</span></div>
            <div class="panel-isi rapat" style="max-height:460px;overflow:auto">
              ${audit.length ? `<table class="jadual"><thead><tr><th>Masa</th><th>Tindakan</th><th>Hasil</th></tr></thead><tbody>
                ${audit.map((a) => `<tr>
                  <td class="mono">${esc(new Date(a.masa * 1000).toLocaleString("ms-MY", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }))}</td>
                  <td>${esc(a.tindakan)}<br><span class="kecil samar">${esc((a.butiran || "").slice(0, 110))}</span></td>
                  <td class="mono ${a.hasil === "ok" ? "hijau" : a.hasil === "ditolak" ? "" : "emas"}">${esc(a.hasil)}</td>
                </tr>`).join("")}
              </tbody></table>` : kosong("Tiada rekod", "Audit akan diisi apabila tindakan dibuat.")}
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Polisi Tindakan</h2><span class="meta">Kebenaran lalai</span></div>
            <div class="panel-isi rapat">
              <table class="jadual"><tbody>
                ${Object.entries(polisi.tindakan).map(([t, v]) => `<tr>
                  <td>${esc(t)}</td>
                  <td style="text-align:right"><span class="pil ${v === "auto" ? "selesai" : ""}">${esc(v === "perlu_perkenan" ? "perlu perkenan" : v)}</span></td>
                </tr>`).join("")}
              </tbody></table>
              <div class="panel-isi"><p class="kecil samar" style="margin:0">${esc(polisi.nota)}</p></div>
            </div>
          </section>
        </div>
      </div>`;
    },
    async selepas(root, ctx) {
      root.querySelectorAll("[data-lulus],[data-tolak]").forEach((b) => {
        b.addEventListener("click", async () => {
          const id = b.dataset.lulus || b.dataset.tolak;
          const keputusan = b.dataset.lulus ? "lulus" : "tolak";
          try {
            const hasil = await ctx.post(`/api/perkenan/${id}/putus`, { keputusan });
            ctx.toast(keputusan === "lulus" ? "Perkenan diberikan. Tindakan dilaksanakan." : "Permintaan ditolak.");
            window.TUAH.paparLaluan();
          } catch (e) { ctx.toast(e.message, true); }
        });
      });
    },
  };

  // ========================================================= Gerak
  const gerak = {
    tajuk: "Gerak",
    inggeris: "Automation Hub",
    async render(ctx) {
      const s = await ctx.api("/api/gerak/status");
      const senarai = s.arahan || [];
      const aktif = senarai.filter((a) => a.status === "aktif");
      return `
      <div class="grid-papan">
        <div class="stack">
          <section class="panel">
            <div class="panel-kepala">
              <h2>Sambungan GERAK</h2>
              <span class="meta">${s.token_ditetapkan ? "Token ditetapkan" : "Belum dikonfigurasi"}</span>
            </div>
            <div class="panel-isi">
              <div class="grid-2" style="gap:14px">
                <div><p class="label">Teras pelaksanaan</p><p class="halus" style="color:var(--gading)">n8n · GERAK-01 Intelligent Command Router</p></div>
                <div><p class="label">Webhook</p><p class="mono kecil" style="word-break:break-all">${ctx.esc(s.url)}</p></div>
                <div><p class="label">Token</p><p class="halus">${s.token_ditetapkan ? '<span class="pil selesai">ditetapkan</span>' : '<span class="pil lewat">tiada</span>'}</p></div>
                <div><p class="label">Had masa</p><p class="mono kecil">${ctx.esc(s.timeout_s)} s</p></div>
              </div>
              <div style="display:flex;gap:8px;margin-top:18px;flex-wrap:wrap;align-items:center">
                <button class="btn" id="gerak-semak" ${s.token_ditetapkan ? "" : "disabled"}>Semak Denyutan</button>
                <span class="kecil samar" id="gerak-semak-status">${s.semakan ? (s.semakan.ok ? "Semakan terakhir: berjaya" : "Semakan terakhir: gagal") : "Belum disemak dalam sesi ini"}</span>
              </div>
              <div id="gerak-semak-hasil" style="margin-top:14px">${s.semakan && !s.semakan.ok ? `<div class="notis bahaya"><strong>Denyutan gagal.</strong><br>${ctx.esc(s.semakan.mesej || "Sebab tidak dinyatakan")}${s.semakan.kod ? ` (kod ${ctx.esc(s.semakan.kod)})` : ""}</div>` : ""}</div>
              <p class="kecil samar" style="margin-top:14px">${ctx.esc(s.nota)}</p>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Arahan Didaftarkan</h2><span class="meta">${aktif.length} aktif / ${senarai.length} jumlah</span></div>
            <div class="panel-isi rapat">
              <table class="jadual">
                <thead><tr><th>Arahan</th><th>Keterangan</th><th>Status</th><th></th></tr></thead>
                <tbody>
                ${senarai.map((a) => `
                  <tr>
                    <td class="mono kecil" style="white-space:nowrap">${ctx.esc(a.command)}</td>
                    <td class="kecil">${ctx.esc(a.keterangan)}</td>
                    <td><span class="pil ${a.status === "aktif" ? "selesai" : "rendah"}">${ctx.esc(a.status)}</span>
                        ${a.risiko === "perlu_perkenan" ? '<span class="pil lewat">perkenan</span>' : ""}</td>
                    <td style="text-align:right">
                      ${a.status === "aktif"
                        ? `<button class="btn btn-kecil" data-gerak="${ctx.esc(a.command)}" ${s.token_ditetapkan ? "" : "disabled"}>Jalankan</button>`
                        : ""}
                    </td>
                  </tr>`).join("")}
                </tbody>
              </table>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Hasil Pelaksanaan</h2><span class="meta">Jawapan sebenar daripada n8n</span></div>
            <div class="panel-isi" id="gerak-hasil">
              ${kosong("Belum ada arahan dijalankan", "Jalankan gerak.ping untuk mengesahkan sambungan.")}
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Kontrak</h2><span class="meta">GERAK v1</span></div>
            <div class="panel-isi">
              <p class="label">Permintaan</p>
              <pre class="mono kecil" style="white-space:pre-wrap;color:var(--tinta-lembut);margin:0 0 14px">POST ${ctx.esc(s.url)}
x-tuah-token: &lt;token&gt;

{ "command": "gerak.ping",
  "params": {},
  "request_id": "…",
  "source": "hermes-web" }</pre>
              <p class="label">Jawapan</p>
              <pre class="mono kecil" style="white-space:pre-wrap;color:var(--tinta-lembut);margin:0">&#123; "ok": true, "kod": 200,
  "status": "ok",
  "command": "gerak.ping",
  "workflow": "GERAK-01",
  "masa_myt": "…",
  "hasil": &#123; … &#125; &#125;</pre>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Persediaan</h2><span class="meta">Pemboleh ubah persekitaran</span></div>
            <div class="panel-isi">
              <ul class="halus kecil" style="padding-left:18px;line-height:1.9;margin:0 0 12px">
                <li><code>TUAH_N8N_BASE_URL</code> — hos n8n</li>
                <li><code>TUAH_N8N_WEBHOOK_PATH</code> — laluan webhook GERAK-01</li>
                <li><code>TUAH_N8N_TOKEN</code> — mesti sama dengan baris <code>webhook_token</code> dalam data table <code>TUAH_Gerak_Konfigurasi</code></li>
              </ul>
              <p class="kecil samar" style="margin:0">Nilai sebenar disimpan dalam <code>tuah-ai/.env</code> (diabaikan oleh git). TUAH tidak memaparkan token dalam antara muka.</p>
            </div>
          </section>
        </div>
      </div>`;
    },
    async selepas(root, ctx) {
      const kotak = root.querySelector("#gerak-hasil");
      const status = root.querySelector("#gerak-semak-status");
      const hasilSemak = root.querySelector("#gerak-semak-hasil");

      const tunjuk = (tajuk, data, ok) => {
        kotak.innerHTML = `
          <p class="label" style="margin-bottom:8px">${ctx.esc(tajuk)}</p>
          <pre class="mono kecil" style="white-space:pre-wrap;color:${ok ? "var(--gading)" : "var(--tinta-lembut)"};margin:0;max-height:340px;overflow:auto">${ctx.esc(JSON.stringify(data, null, 2))}</pre>`;
      };

      root.querySelector("#gerak-semak")?.addEventListener("click", async () => {
        status.textContent = "Menyemak…";
        try {
          const s = await ctx.api("/api/gerak/status?semak=1");
          const sem = s.semakan || {};
          status.textContent = "Semakan: " + (sem.ok ? "berjaya" : "gagal");
          hasilSemak.innerHTML = sem.ok
            ? `<div class="notis hijau"><strong>Sambungan sah.</strong><br>GERAK menjawab pada ${ctx.esc(sem.masa || "")}.</div>`
            : `<div class="notis bahaya"><strong>Denyutan gagal.</strong><br>${ctx.esc(sem.mesej || "Sebab tidak dinyatakan")}${sem.kod ? ` (kod ${ctx.esc(sem.kod)})` : ""}</div>`;
          tunjuk("Denyutan gerak.ping", sem, !!sem.ok);
        } catch (e) {
          status.textContent = "Semakan gagal";
          ctx.toast(e.message, true);
        }
      });

      root.querySelectorAll("[data-gerak]").forEach((b) => {
        b.addEventListener("click", async () => {
          const command = b.dataset.gerak;
          b.disabled = true;
          b.textContent = "Menghantar…";
          try {
            const hasil = await ctx.post("/api/gerak/arahan", { command, params: {} });
            if (hasil.status === "menunggu_perkenan") {
              ctx.toast(hasil.pesanan + " Sila luluskan dalam Benteng.");
              tunjuk(command + " — menunggu perkenan", hasil.perkenan, false);
            } else {
              ctx.toast(hasil.pesanan);
              tunjuk(command, hasil.hasil, hasil.status === "selesai");
            }
          } catch (e) {
            ctx.toast(e.message, true);
            tunjuk(command + " — gagal", { ralat: e.message }, false);
          } finally {
            b.disabled = false;
            b.textContent = "Jalankan";
          }
        });
      });
    },
  };

  // ================================================== Perbendaharaan
  const perbendaharaan = {
    tajuk: "Perbendaharaan",
    inggeris: "Finance",
    async render(ctx) {
      return `
      <div class="grid-papan">
        <section class="panel">
          <div class="panel-kepala"><h2>Senarai Pantau</h2><span class="meta">Belum dikonfigurasi</span></div>
          <div class="panel-isi">
            <p class="halus" style="max-width:62ch">Perbendaharaan memaparkan harga emas, mata wang dan senarai pantau hanya apabila
            penyedia harga yang sah disambungkan. TUAH tidak memaparkan harga anggaran atau harga lama tanpa tarikh.</p>
            <div class="notis bahaya" style="margin-top:16px">
              <strong>Tiada harga dipaparkan.</strong> Harga kewangan yang salah lebih merbahaya daripada harga yang tidak ada.
              Pemilik sistem mesti memilih penyedia dan menerima terma penggunaannya dahulu.
            </div>
            <p class="label" style="margin-top:20px">Cadangan penyedia</p>
            <ul class="halus kecil" style="padding-left:18px;line-height:1.9;margin:0">
              <li>Harga emas runcit Malaysia — penyedia tempatan berdaftar (contoh: harga jualan/belian balik peniaga emas).</li>
              <li>Kadar tukaran mata wang — API bank pusat atau penyedia berbayar dengan had kadar.</li>
              <li>Setiap harga mesti membawa tanda masa dan sumber dalam paparan.</li>
            </ul>
          </div>
        </section>
        <section class="panel">
          <div class="panel-kepala"><h2>Prinsip Syariah</h2><span class="meta">Nota</span></div>
          <div class="panel-isi">
            <p class="halus">Modul ini hanya alat maklumat. Ia tidak mengeluarkan fatwa dan tidak mengesyorkan instrumen kewangan.
            Sebarang keputusan pelaburan kekal pada Tuan, dengan rujukan kepada penasihat bertauliah.</p>
          </div>
        </section>
      </div>`;
    },
  };

  // ==================================================== Balai Bicara
  const balaiBicara = {
    tajuk: "Balai Bicara",
    inggeris: "Voice Assistant",
    async render(ctx) {
      const tetapan = await ctx.api("/api/tetapan");
      const stt = window.Suara && window.Suara.sokonganSTT;
      const tts = window.Suara && window.Suara.sokonganTTS;
      const melayu = window.Suara ? window.Suara.suaraMelayu() : [];
      const semua = window.Suara ? window.Suara.semuaSuara() : [];
      return `
      <div class="grid-papan">
        <div class="stack">
          <section class="panel">
            <div class="panel-kepala"><h2>Keupayaan Suara</h2><span class="meta">Web Speech API</span></div>
            <div class="panel-isi">
              <table class="jadual"><tbody>
                <tr><td>Pengecaman suara (STT)</td><td style="text-align:right"><span class="pil ${stt ? "selesai" : "lewat"}">${stt ? "tersedia" : "tidak disokong"}</span></td></tr>
                <tr><td>Sintesis suara (TTS)</td><td style="text-align:right"><span class="pil ${tts ? "selesai" : "lewat"}">${tts ? "tersedia" : "tidak disokong"}</span></td></tr>
                <tr><td>Suara Bahasa Melayu (ms-MY) dipasang</td><td style="text-align:right"><span class="pil ${melayu.length ? "selesai" : "lewat"}">${melayu.length ? melayu.length + " suara" : "tiada"}</span></td></tr>
                <tr><td>Jumlah suara sistem</td><td class="mono" style="text-align:right">${semua.length}</td></tr>
              </tbody></table>
              ${melayu.length ? "" : `<div class="notis" style="margin-top:14px"><strong>Tiada suara Bahasa Melayu dikesan.</strong>
                TUAH akan menggunakan suara sistem terdekat, dan sebutan istilah Melayu mungkin tidak tepat.
                Pasang pakej suara Bahasa Melayu dalam tetapan Windows (Masa &amp; Bahasa → Pertuturan) untuk hasil terbaik.</div>`}
              <p class="kecil samar" style="margin-top:14px">Sintesis menggunakan suara sistem yang berlesen dengan OS. TUAH tidak meniru suara individu sebenar.</p>
            </div>
          </section>

          <section class="panel">
            <div class="panel-kepala"><h2>Kebenaran Mikrofon</h2><span class="meta">Kawalan Tuan</span></div>
            <div class="panel-isi">
              <div class="grid-2">
                <div class="medan">
                  <label for="v-frasa">Frasa jaga</label>
                  <input id="v-frasa" type="text" value="${esc(tetapan.frasa_jaga)}" maxlength="40">
                </div>
                <div class="medan">
                  <label for="v-kadar">Kadar tutur (<span id="v-kadar-nilai">${esc(tetapan.kadar_suara)}</span>×)</label>
                  <input id="v-kadar" type="number" min="0.6" max="1.6" step="0.05" value="${esc(tetapan.kadar_suara)}">
                </div>
              </div>
              <div class="toggle" style="margin:16px 0">
                <input type="checkbox" id="v-berterusan" ${tetapan.mikrofon_berterusan === "true" ? "checked" : ""}>
                <label for="v-berterusan" class="halus" style="margin:0">Benarkan pemantauan mikrofon berterusan (wake phrase)</label>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button class="btn" id="v-mula">Mula Dengar</button>
                <button class="btn" id="v-henti">Henti</button>
                <button class="btn" id="v-uji">Uji Suara</button>
              </div>
              <div class="notis" style="margin-top:16px"><strong>Mikrofon tidak dihidupkan secara automatik.</strong>
                Pemantauan berterusan hanya bermula selepas Tuan menekan butang dan memberi kebenaran pelayar.
                Hentikan bila-bila masa dengan butang Henti.</div>
            </div>
          </section>
        </div>

        <section class="panel">
          <div class="panel-kepala"><h2>Frasa &amp; Contoh</h2><span class="meta">Adab suara</span></div>
          <div class="panel-isi">
            <p class="label">Frasa jaga dibenarkan</p>
            <ul class="halus" style="padding-left:18px;line-height:2;margin:0 0 16px">
              <li>“Hey TUAH”</li><li>“Salam, TUAH”</li><li>“TUAH, bersedia”</li>
            </ul>
            <p class="label">Contoh perintah</p>
            <ul class="halus" style="padding-left:18px;line-height:2;margin:0 0 16px">
              <li>“TUAH, apa taklimat hari ini?”</li>
              <li>“TUAH, senaraikan amanah yang belum selesai.”</li>
              <li>“TUAH, baca nota Khazanah tentang FYP.”</li>
            </ul>
            <p class="kecil samar">Frasa jaga dan kadar tutur disimpan melalui permintaan perkenan dalam Benteng.</p>
            <button class="btn btn-utama" id="v-simpan" style="margin-top:16px">Simpan Tetapan Suara</button>
          </div>
        </section>
      </div>`;
    },
    async selepas(root, ctx) {
      const frasa = root.querySelector("#v-frasa");
      const kadar = root.querySelector("#v-kadar");
      const nilai = root.querySelector("#v-kadar-nilai");
      const berterusan = root.querySelector("#v-berterusan");
      kadar.addEventListener("input", () => { nilai.textContent = kadar.value; });
      if (window.Suara) window.Suara.setKadar(kadar.value);

      root.querySelector("#v-mula").addEventListener("click", async () => {
        if (!window.Suara) return;
        if (berterusan.checked && !confirm("TUAH akan mendengar secara berterusan sehingga dihentikan. Teruskan?")) return;
        window.Suara.setFrasaJaga(frasa.value, berterusan.checked);
        window.Suara.onTeks = async (teks, k) => {
          const f = (k && k.jaga ? k.jaga : frasa.value).toLowerCase().trim();
          let ayat = teks;
          if (f && teks.toLowerCase().startsWith(f)) ayat = teks.slice(f.length).replace(/^[,.\s]+/, "");
          if (!ayat) return;
          ctx.toast("TUAH mendengar: " + ayat);
          try {
            const hasil = await ctx.post("/api/warkah", { mesej: ayat });
            window.Suara.sebut(hasil.balasan);
            if (hasil.status !== "selesai") ctx.toast(hasil.balasan, true);
          } catch (e) { ctx.toast(e.message, true); }
        };
        const h = await window.Suara.mulaDengar();
        ctx.toast(h.ok ? "TUAH mendengar. Sila bertutur." : h.sebab, !h.ok);
      });

      root.querySelector("#v-henti").addEventListener("click", () => {
        if (window.Suara) window.Suara.hentiDengar();
        ctx.toast("Mikrofon dimatikan.");
      });

      root.querySelector("#v-uji").addEventListener("click", () => {
        if (window.Suara) window.Suara.sebut("Salam sejahtera, Tuan. TUAH bersedia untuk berkhidmat.");
      });

      root.querySelector("#v-simpan").addEventListener("click", async () => {
        try {
          const hasil = await ctx.post("/api/tindakan", {
            tindakan: "tetapan.kemas",
            muatan: { tetapan: { frasa_jaga: frasa.value.trim(), kadar_suara: kadar.value, mikrofon_berterusan: berterusan.checked } },
          });
          if (hasil.status === "menunggu_perkenan") ctx.toast(hasil.pesanan + " Sila luluskan dalam Benteng.");
          else ctx.toast("Tetapan suara disimpan.");
        } catch (e) { ctx.toast(e.message, true); }
      });
    },
  };

  // ========================================================= Siaga
  const siaga = {
    tajuk: "Siaga",
    inggeris: "System Monitor",
    async render(ctx) {
      const [s, kesihatan] = await Promise.all([ctx.api("/api/siaga"), ctx.api("/api/kesihatan")]);
      const bar = (label, peratus, nota) => `
        <div style="margin-bottom:16px">
          <div style="display:flex;justify-content:space-between"><span class="label" style="margin:0">${esc(label)}</span><span class="mono kecil">${peratus == null ? "—" : esc(peratus) + "%"}</span></div>
          <div class="meter"><span style="width:${peratus == null ? 0 : Math.min(100, peratus)}%"></span></div>
          <p class="kecil samar" style="margin:4px 0 0">${esc(nota || "")}</p>
        </div>`;
      return `
      <div class="grid-papan">
        <section class="panel">
          <div class="panel-kepala"><h2>Kesihatan Hos</h2><span class="meta">${esc(s.sistem)}</span></div>
          <div class="panel-isi">
            ${s.psutil ? `
              ${bar("Penggunaan CPU", s.cpu_peratus, "psutil, sampel 0.2 saat")}
              ${bar("Penggunaan RAM", s.ram_peratus, s.ram_tersedia_gb + " GB tersedia")}
              ${bar("Cakera sistem", s.cakera_peratus, s.cakera_bebas_gb + " GB bebas")}
            ` : `<div class="notis"><strong>psutil tidak dipasang.</strong> Metrik CPU/RAM/cakera tidak tersedia.
                 Pasang dengan <code>uv pip install psutil</code>.</div>`}
            <table class="jadual" style="margin-top:8px"><tbody>
              <tr><td>Hos</td><td class="mono" style="text-align:right">${esc(s.hos)}</td></tr>
              <tr><td>Python</td><td class="mono" style="text-align:right">${esc(s.python)}</td></tr>
              <tr><td>Proses</td><td class="mono" style="text-align:right">${esc(s.proses ?? "—")}</td></tr>
              <tr><td>But sistem</td><td class="mono" style="text-align:right">${s.but_dalam_s ? Math.floor(s.but_dalam_s / 3600) + " jam" : "—"}</td></tr>
            </tbody></table>
          </div>
        </section>
        <section class="panel">
          <div class="panel-kepala"><h2>Perkhidmatan TUAH</h2><span class="meta">v${esc(kesihatan.versi)}</span></div>
          <div class="panel-isi">
            <table class="jadual"><tbody>
              <tr><td>API</td><td style="text-align:right"><span class="pil selesai">sihat</span></td></tr>
              <tr><td>Masa pelayan</td><td class="mono" style="text-align:right">${esc(Math.floor(kesihatan.masa_pelayan))} s</td></tr>
              <tr><td>Masa Malaysia</td><td class="mono" style="text-align:right">${esc(kesihatan.masa_myt.replace("T", " "))}</td></tr>
              <tr><td>Warkah (model bahasa)</td><td style="text-align:right"><span class="pil ${kesihatan.warkah.sedia ? "selesai" : "lewat"}">${kesihatan.warkah.sedia ? "sedia" : "belum dikonfigurasi"}</span></td></tr>
              <tr><td>Keadaan Nadi</td><td style="text-align:right"><span class="pil">${esc(kesihatan.keadaan.label)}</span></td></tr>
            </tbody></table>
            <p class="kecil samar" style="margin-top:12px">${esc(kesihatan.warkah.nota)}</p>
          </div>
        </section>
      </div>`;
    },
  };

  // ========================================================= Istiadat
  const istiadat = {
    tajuk: "Istiadat",
    inggeris: "Settings",
    async render(ctx) {
      const t = await ctx.api("/api/tetapan");
      return `
      <div class="grid-papan">
        <section class="panel">
          <div class="panel-kepala"><h2>Istiadat</h2><span class="meta">Perubahan melalui perkenan</span></div>
          <div class="panel-isi">
            <form class="borang" id="borang-tetapan">
              <div class="baris-medan">
                <div class="medan"><label for="s-panggilan">Sapaan kepada Tuan</label>
                  <input id="s-panggilan" type="text" maxlength="40" value="${esc(t.panggilan)}"></div>
                <div class="medan"><label for="s-bahasa">Bahasa lalai</label>
                  <select id="s-bahasa"><option value="ms" ${t.bahasa === "ms" ? "selected" : ""}>Bahasa Melayu Malaysia</option>
                  <option value="en" ${t.bahasa === "en" ? "selected" : ""}>English</option></select></div>
              </div>
              <div class="baris-medan">
                <div class="medan"><label for="s-waktu">Waktu Taklimat Wawasan</label>
                  <input id="s-waktu" type="time" value="${esc(t.waktu_taklimat)}"></div>
                <div class="medan"><label for="s-zon">Zon waktu</label>
                  <input id="s-zon" type="text" value="${esc(t.zon_waktu)}" readonly></div>
              </div>
              <div class="toggle"><input type="checkbox" id="s-peribahasa" ${t.peribahasa_harian === "true" ? "checked" : ""}>
                <label for="s-peribahasa" class="halus" style="margin:0">Sertakan peribahasa harian dalam Taklimat Wawasan</label></div>
              <div class="toggle"><input type="checkbox" id="s-cuaca" ${t.cuaca_aktif !== "false" ? "checked" : ""}>
                <label for="s-cuaca" class="halus" style="margin:0">Ambil cuaca sebenar daripada Open-Meteo</label></div>
              <button class="btn btn-utama" type="submit">Mohon Perkenan Simpan</button>
            </form>
          </div>
        </section>
        <section class="panel">
          <div class="panel-kepala"><h2>Identiti Sistem</h2><span class="meta">Brand</span></div>
          <div class="panel-isi">
            <p class="sederhana">TUAH AI</p>
            <p class="halus" style="margin:4px 0 14px">${esc(ctx.identiti.nama_sistem)} — ${esc(ctx.identiti.identiti_budaya)}</p>
            <p class="moto" style="font-size:13px">${esc(ctx.identiti.moto)}</p>
            <p class="kecil samar">${esc(ctx.identiti.slogan)}</p>
            <div class="grid-2" style="margin-top:16px;gap:10px">
              ${ctx.identiti.akronim.map((a) => `<div><span class="mono emas">${esc(a.huruf)}</span> <span class="halus kecil">${esc(a.kata)}</span></div>`).join("")}
            </div>
            <p class="kecil samar" style="margin-top:16px">Versi ${esc(ctx.identiti.versi)} · Bahasa lalai: ${esc(t.bahasa)}</p>
          </div>
        </section>
      </div>`;
    },
    async selepas(root, ctx) {
      root.querySelector("#borang-tetapan").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        try {
          const hasil = await ctx.post("/api/tindakan", {
            tindakan: "tetapan.kemas",
            muatan: {
              tetapan: {
                panggilan: root.querySelector("#s-panggilan").value.trim() || "Tuan",
                bahasa: root.querySelector("#s-bahasa").value,
                waktu_taklimat: root.querySelector("#s-waktu").value,
                peribahasa_harian: root.querySelector("#s-peribahasa").checked,
                cuaca_aktif: root.querySelector("#s-cuaca").checked,
              },
            },
          });
          if (hasil.status === "menunggu_perkenan") ctx.toast(hasil.pesanan + " Sila luluskan dalam Benteng.");
          else ctx.toast("Istiadat dikemas kini.");
        } catch (e) { ctx.toast(e.message, true); }
      });
    },
  };

  window.Views = {
    "balai-utama": balaiUtama,
    warkah: warkah,
    amanah: amanah,
    waktu: waktu,
    khazanah: khazanah,
    benteng: benteng,
    gerak: gerak,
    perbendaharaan: perbendaharaan,
    "balai-bicara": balaiBicara,
    siaga: siaga,
    istiadat: istiadat,
    pustaka: {
      tajuk: "Pustaka", inggeris: "Academic Assistant",
      async render() {
        return fasaDua("Pustaka", "Pembantu akademik untuk rujukan, nota kuliah dan semakan FYP — dengan sitasi yang boleh disemak.",
          ["Sambungan pustaka rujukan (contoh: arXiv, Crossref) dengan had kadar.",
           "Penyimpanan dokumen peribadi dan dasar privasi yang jelas.",
           "Pengesahan sitasi: setiap rujukan mesti boleh dibuka semula."]);
      },
    },
    musafir: {
      tajuk: "Musafir", inggeris: "Travel Assistant",
      async render() {
        return fasaDua("Musafir", "Perancangan perjalanan: jadual, bajet dan dokumen — tanpa membuat tempahan tanpa perkenan.",
          ["Penyedia carian penerbangan/hotel berbayar atau berdaftar.",
           "Polisi perkenan untuk sebarang pembelian.",
           "Penyimpanan dokumen perjalanan yang disulitkan."]);
      },
    },
    bengkel: {
      tajuk: "Bengkel", inggeris: "Developer Tools",
      async render() {
        return fasaDua("Bengkel", "Alat pembangun: semakan kod, ujian dan automasi repo.",
          ["Akses git/gh yang disahkan dengan token berasingan.",
           "Kotak pasir untuk menjalankan arahan terminal.",
           "Log audit penuh bagi setiap arahan yang dijalankan."]);
      },
    },
    utusan: {
      tajuk: "Utusan", inggeris: "Communication",
      async render() {
        return fasaDua("Utusan", "Draf dan hantar mesej merentas e-mel, Telegram dan WhatsApp.",
          ["Kelayakan SMTP/IMAP atau API platform yang disahkan.",
           "Polisi perkenan wajib sebelum sebarang penghantaran.",
           "Log penerima dan kandungan untuk semakan Tuan."]);
      },
    },
    wawasan: {
      tajuk: "Wawasan", inggeris: "Career Assistant",
      async render() {
        return fasaDua("Wawasan", "Peluang kerjaya, saringan permohonan dan penyediaan temuduga.",
          ["Sumber peluang kerja yang sah (API atau suapan rasmi).",
           "Penyimpanan resume yang disulitkan.",
           "Semakan manusia sebelum sebarang permohonan dihantar."]);
      },
    },
  };
})();
