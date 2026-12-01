"""Penjana dek pembentangan TUAH AI (HTML 1920×1080).

Jalankan:  .venv/Scripts/python.exe presentation/bina_deck.py
Hasil:     presentation/TUAH-AI-Presentation.html
"""
from __future__ import annotations

from pathlib import Path

AKAR = Path(__file__).resolve().parent

AHLI = [
    ("01", "MUHAMMAD ARIF AMIRUL BIN ZARI KAMALUDIN", "S23A0166"),
    ("02", "MAHADI SHAABAN BIN ZAHIRUDDIN", "S23A0140"),
    ("03", "AZMEEL NAIM BIN SHAHRUL NEZAM", "S23B0138"),
]

MODUL = {
    "Teras": ["Balai Utama", "Warkah", "Amanah", "Waktu", "Khazanah"],
    "Perlindungan": ["Benteng", "Siaga", "Istiadat"],
    "Bidang": ["Gerak", "Perbendaharaan", "Pustaka", "Musafir", "Bengkel", "Utusan", "Wawasan", "Balai Bicara"],
}

TEKNOLOGI = [
    ("FastAPI", "teras API"),
    ("SQLite", "satu sumber data"),
    ("DeepSeek", "model bahasa"),
    ("Hermes", "AKAL / alat"),
    ("n8n", "GERAK"),
    ("Telegram", "UTUSAN"),
]


def svg_marka(saiz: int = 96, warna: str = "#C9A34E") -> str:
    """Tanda keris asal (sama seperti favicon aplikasi)."""
    return f'''<svg viewBox="0 0 64 64" width="{saiz}" height="{saiz}" aria-hidden="true">
  <circle cx="32" cy="32" r="29" fill="none" stroke="{warna}" stroke-width="1.2" stroke-dasharray="2 6" opacity=".5"/>
  <circle cx="32" cy="32" r="22" fill="none" stroke="#10B981" stroke-width=".9" opacity=".45"/>
  <path d="M32 11c-3 7 4 11 1 17s4 9 1 14" stroke="{warna}" stroke-width="3.6" fill="none" stroke-linecap="round"/>
  <path d="M20 44c8-4 16-4 24 0 0 0-.7 5-2 6-7-3-13-3-20 0-1.3-1-2-6-2-6z" fill="{warna}"/>
  <path d="M28 50h8v8c0 3-8 3-8 0z" fill="{warna}" opacity=".9"/>
  <circle cx="32" cy="8" r="1.6" fill="#10B981"/>
</svg>'''


def arkitektur() -> str:
    """Rajah seni bina: enam lapisan penuh lebar, satu arah tulisan, data di dasar."""
    W, H = 1712, 620
    el = []

    def label(y, teks):
        el.append(
            f'<text x="0" y="{y - 9}" class="lap-label">{teks}</text>'
            f'<line x1="0" y1="{y - 2}" x2="176" y2="{y - 2}" class="lap-garis"/>'
        )

    def kotak(x, y, w, h, tajuk, sub="", nada="biasa"):
        kelas = {"biasa": "kotak", "utama": "kotak utama", "malas": "kotak malap", "emas": "kotak emas"}[nada]
        el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" class="{kelas}"/>')
        el.append(f'<text x="{x + 22}" y="{y + 32}" class="kotak-tajuk">{tajuk}</text>')
        if sub:
            el.append(f'<text x="{x + 22}" y="{y + 56}" class="kotak-sub">{sub}</text>')

    def anak(x, y1, y2, teks="", sisi="kanan"):
        anchor = "start" if sisi == "kanan" else "end"
        dx = 12 if sisi == "kanan" else -12
        el.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" class="anak" marker-end="url(#hujung)"/>')
        if teks:
            el.append(
                f'<text x="{x + dx}" y="{(y1 + y2) / 2 + 5}" class="anak-label" text-anchor="{anchor}">{teks}</text>'
            )

    # PERMUKAAN
    y = 12
    label(y, "PERMUKAAN")
    kotak(200, y, 480, 70, "Laman TUAH", "16 modul · Nadi TUAH · suara pelayar", "utama")
    kotak(696, y, 480, 70, "Telegram (UTUSAN)", "14 arahan · menu butang · PDF", "utama")
    kotak(1192, y, 520, 70, "Suara", "STT / TTS sistem pengendalian", "biasa")

    # KAWALAN
    y = 108
    label(y, "KAWALAN")
    kotak(200, y, 1512, 70, "BENTENG — polisi tindakan · perkenan · audit",
          "auto / perlu_perkenan / ditolak · setiap tindakan direkod", "emas")

    # TERAS
    y = 204
    label(y, "TERAS APLIKASI")
    el.append(f'<rect x="200" y="{y}" width="1512" height="112" rx="3" class="kotak utama"/>')
    el.append(f'<text x="222" y="{y + 30}" class="kotak-tajuk">FastAPI · 127.0.0.1:8765</text>')
    el.append(f'<text x="222" y="{y + 52}" class="kotak-sub">one service · one writer</text>')
    for i, nama in enumerate(["Warkah", "Amanah", "Waktu", "Khazanah", "Taklimat", "Nadi"]):
        x = 222 + i * 248
        el.append(f'<rect x="{x}" y="{y + 66}" width="228" height="34" rx="2" class="cip"/>')
        el.append(f'<text x="{x + 114}" y="{y + 88}" class="cip-teks">{nama}</text>')

    # KECERDASAN
    y = 342
    label(y, "KECERDASAN")
    kotak(200, y, 740, 70, "DeepSeek API", "warkah · persona Melayu · prompt sistem")
    kotak(956, y, 756, 70, "Hermes Agent (AKAL)", "alat, skill, memori — laluan naik taraf")

    # AUTOMASI
    y = 438
    label(y, "AUTOMASI")
    kotak(200, y, 740, 70, "n8n — GERAK-01", "webhook bertoken · 2 arahan aktif · audit", "emas")
    kotak(956, y, 756, 70, "GERAK-02 … GERAK-10", "belum dibina — kredensial diperlukan", "malas")

    # DATA
    y = 534
    label(y, "DATA")
    el.append(f'<rect x="200" y="{y}" width="1512" height="70" rx="3" class="kotak data"/>')
    el.append(f'<text x="222" y="{y + 30}" class="kotak-tajuk">SQLite — tuah.db</text>')
    el.append(f'<text x="222" y="{y + 52}" class="kotak-sub">satu sumber kebenaran</text>')
    for i, nama in enumerate(["tugasan", "khazanah", "waktu", "audit", "perkenan", "warkah"]):
        x = 610 + i * 182
        el.append(f'<text x="{x}" y="{y + 30}" class="data-teks">{nama}</text>')

    # ANAK PANAH
    anak(440, 82, 108, "HTTP")
    anak(936, 82, 108, "HTTP")
    anak(956, 178, 204, "setiap tindakan")
    anak(570, 316, 342, "permintaan model")
    anak(1334, 316, 342, "pilihan", "kiri")
    anak(570, 412, 438, "POST + token")
    anak(1334, 508, 534, "tulis melalui API", "kiri")

    return f'''<svg viewBox="0 0 {W} {H}" class="rajah" role="img" aria-label="Seni bina TUAH AI">
  <defs>
    <marker id="hujung" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#C9A34E" opacity=".7"/>
    </marker>
  </defs>
  {''.join(el)}
</svg>'''


def muka_depan() -> str:
    ahli = "".join(
        f'''<div class="ahli">
             <span class="ahli-no">{no}</span>
             <div>
               <p class="ahli-nama">{nama}</p>
               <p class="ahli-id">{id_}</p>
             </div>
           </div>'''
        for no, nama, id_ in AHLI
    )
    return f'''
<section class="slide muka" data-tajuk="Muka Depan">
  <div class="muka-kiri">
    <p class="eyebrow">PROJEK INOVASI DIGITAL · 2026</p>
    <h1 class="muka-tajuk">TUAH<span class="emas">AI</span></h1>
    <p class="muka-sub">TUAH Intelligence System — Pendamping Digital Berjiwa Melayu</p>
    <p class="muka-moto">“Berakal dalam tindakan, beradab dalam bicara,<br>beramanah dalam khidmat.”</p>
    <div class="ahli-baris">{ahli}</div>
  </div>
  <div class="muka-kanan">
    <div class="muka-marka">{svg_marka(300)}</div>
    <p class="muka-cap">Warisan bangsa,<br>kecerdasan masa hadapan.</p>
  </div>
</section>'''


def muka_masalah() -> str:
    aktor = [
        ("Pelajar &amp; individu", "mengurus tugasan, jadual dan nota"),
        ("Profesional muda", "memerlukan ringkasan dan peringatan pantas"),
        ("Pentadbir data", "bertanggungjawab ke atas privasi dan jejak tindakan"),
        ("Pengendali sistem", "menyelenggara automasi dan integrasi"),
    ]
    masalah = [
        ("M1", "Maklumat berselerak", "Tugasan di satu aplikasi, jadual di satu lagi, nota di tempat ketiga — konteks hilang setiap kali bertukar alat."),
        ("M2", "Alat AI tidak berakar budaya", "Pembantu sedia ada berbahasa Inggeris dahulu, jawapan generik, tiada adab dan konteks Melayu."),
        ("M3", "Automasi terlalu teknikal", "Untuk menyambung e-mel, kalendar dan peringatan, pengguna perlu faham API, token dan aliran kerja."),
        ("M4", "Tiada jejak kepercayaan", "Jawapan AI tidak boleh disahkan dan tiada audit — sukar mempercayainya untuk tugasan penting."),
    ]
    kesan = [
        ("Masa", "Konteks disusun semula setiap hari; kerja berulang yang tidak menambah nilai."),
        ("Risiko", "Tugasan tertangguh dan janji terlepas kerana jadual tidak bersatu."),
        ("Keputusan", "Pilihan dibuat atas maklumat yang tidak dapat disahkan."),
        ("Privasi", "Data peribadi tersebar merentas banyak perkhidmatan asing tanpa kawalan."),
    ]
    baris_aktor = "".join(
        f'<div class="aktor"><span class="aktor-titik"></span><div><p class="aktor-nama">{n}</p><p class="aktor-sub">{s}</p></div></div>'
        for n, s in aktor
    )
    baris_masalah = "".join(
        f'<div class="masalah"><span class="masalah-kod">{k}</span><div><h3>{t}</h3><p>{d}</p></div></div>'
        for k, t, d in masalah
    )
    baris_kesan = "".join(
        f'<div class="kesan"><p class="kesan-label">{l}</p><p class="kesan-teks">{t}</p></div>' for l, t in kesan
    )
    return f'''
<section class="slide" data-tajuk="Masalah">
  <header class="kepala">
    <p class="eyebrow">01 · PERNYATAAN MASALAH</p>
    <h2>Pengguna tidak kekurangan alat.<br>Mereka kekurangan <em>satu</em> pendamping.</h2>
  </header>
  <div class="grid-masalah">
    <div class="kol-aktor">
      <p class="label">SIAPA YANG TERLIBAT</p>
      {baris_aktor}
    </div>
    <div class="kol-masalah">
      <p class="label">APA MASALAHNYA</p>
      {baris_masalah}
    </div>
  </div>
  <div class="jalur-kesan">
    <p class="label leret">APA KESANNYA</p>
    <div class="kesan-baris">{baris_kesan}</div>
  </div>
</section>'''


def muka_solusi() -> str:
    pilar = [
        ("T", "Taat", "Patuh pada kebenaran dan peraturan; tiada tindakan di luar batas."),
        ("U", "Unggul", "16 modul dalam satu antara muka, disokong automasi n8n."),
        ("A", "Amanah", "Tiada dakwaan tanpa bukti; sistem enggan memaparkan data yang tidak disahkan."),
        ("H", "Hikmah", "Konteks Melayu, taklimat harian, peribahasa yang disahkan sahaja."),
    ]
    pilar_html = "".join(
        f'<div class="pilar"><span class="pilar-huruf">{h}</span><div><p class="pilar-nama">{n}</p><p class="pilar-teks">{t}</p></div></div>'
        for h, n, t in pilar
    )
    kumpulan = ""
    for kump, senarai in MODUL.items():
        cip = "".join(f'<span class="cip-modul">{m}</span>' for m in senarai)
        kumpulan += f'<div class="kumpulan-modul"><p class="label kecil">{kump.upper()}</p><div class="cip-baris">{cip}</div></div>'
    tek = "".join(
        f'<div class="tek"><p class="tek-nama">{n}</p><p class="tek-sub">{s}</p></div>' for n, s in TEKNOLOGI
    )
    return f'''
<section class="slide" data-tajuk="Penyelesaian">
  <header class="kepala">
    <p class="eyebrow">02 · CADANGAN SOLUSI</p>
    <h2>TUAH AI — satu pendamping digital,<br>berakal dan beramanah.</h2>
  </header>
  <div class="grid-solusi">
    <div class="sol-kiri">
      <p class="lead">Perbualan, tugasan, jadual, memori dan automasi disatukan dalam satu sistem yang berjalan
      di komputer sendiri. Setiap tindakan berisiko menunggu perkenan; setiap tindakan direkod dalam audit.</p>
      <div class="pilar-baris">{pilar_html}</div>
      <div class="tek-baris">{tek}</div>
    </div>
    <div class="sol-kanan">
      <p class="label">ENAM BELAS MODUL</p>
      {kumpulan}
      <div class="nota-jujur">
        <p class="label kecil">STATUS SEBENAR</p>
        <p><b>Berfungsi:</b> Warkah, Amanah, Waktu, Khazanah, Taklimat, Benteng, Gerak-01, Utusan.</p>
        <p><b>Fasa 2:</b> Pustaka, Musafir, Bengkel, Wawasan, Perbendaharaan — dibina hanya apabila
        sumber data yang sah disambungkan.</p>
      </div>
    </div>
  </div>
</section>'''


def muka_seni_bina() -> str:
    return f'''
<section class="slide" data-tajuk="Seni Bina">
  <header class="kepala sempit">
    <p class="eyebrow">03 · SENI BINA SOLUSI</p>
    <h2>Enam lapisan, satu penulis data.</h2>
  </header>
  <div class="rajah-bekas">{arkitektur()}</div>
  <div class="rajah-nota">
    <span><b>AKAL</b> — Hermes / DeepSeek memutuskan</span>
    <span><b>TANGAN</b> — GERAK (n8n) melaksanakan</span>
    <span><b>BENTENG</b> — perkenan dan audit sebelum kesan</span>
  </div>
</section>'''


def muka_penutup() -> str:
    return f'''
<section class="slide penutup" data-tajuk="Penutup">
  <div class="penutup-dalam">
    <p class="eyebrow">PENUTUP</p>
    <blockquote class="hikmah">“TUAH AYAM NAMPAK DI KAKI,<br>TUAH MANUSIA TIADA SIAPA YANG TAHU.”</blockquote>
    <p class="hikmah-maksud">Nasib makhluk boleh dilihat pada zahirnya; keupayaan manusia hanya terbukti
    melalui amanah, adab dan tindakan.</p>
    <div class="penutup-garis"></div>
    <p class="penutup-teks">TUAH AI bukan mesin yang menuruti arahan semata-mata. Ia pendamping yang
    menimbang sebelum bertindak, berbicara dengan adab, dan menjaga amanah — kerana kepercayaan
    tidak boleh didakwa, ia mesti dibuktikan.</p>
    <p class="penutup-moto">Berakal dalam tindakan, beradab dalam bicara, beramanah dalam khidmat.</p>
    <div class="penutup-kaki">
      <span>{svg_marka(44)}</span>
      <span class="penutup-nama">Arif Amirul · Mahadi Shaaban · Azmeel Naim</span>
      <span class="penutup-thanks">Terima kasih</span>
    </div>
  </div>
</section>'''


HTML = f'''<!doctype html>
<html lang="ms">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TUAH AI — Pembentangan</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Marcellus&family=Manrope:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {{
  --hitam: #080B09;
  --permukaan: #0C1210;
  --permukaan-2: #111A15;
  --emas: #C9A34E;
  --emas-cerah: #E8C877;
  --zamrud: #064E3B;
  --hijau: #10B981;
  --gading: #F3E8CE;
  --tinta: #DCD5C2;
  --tinta-lembut: #9FAA9E;
  --tinta-samar: #6C7A6D;
  --kirmizi: #800020;
  --garis: rgba(201, 163, 78, .2);
  --garis-lembut: rgba(243, 232, 206, .08);
  --paparan: "Marcellus", Georgia, serif;
  --ui: "Manrope", "Segoe UI", system-ui, sans-serif;
  --mono: "JetBrains Mono", ui-monospace, monospace;
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: #050706; }}
body {{
  font-family: var(--ui);
  color: var(--tinta);
  -webkit-font-smoothing: antialiased;
}}
.pentas {{ position: fixed; inset: 0; display: grid; place-items: center; overflow: hidden; }}
.dek {{ position: relative; width: 1920px; height: 1080px; transform-origin: center center; }}

/* ---------------------------------------------------------------- slaid */
.slide {{
  position: absolute; inset: 0;
  width: 1920px; height: 1080px;
  padding: 88px 104px 76px;
  background:
    radial-gradient(1200px 700px at 82% -10%, rgba(6, 78, 59, .45), transparent 68%),
    radial-gradient(900px 600px at 4% 108%, rgba(201, 163, 78, .08), transparent 70%),
    var(--hitam);
  display: none;
  overflow: hidden;
}}
.slide.aktif {{ display: block; }}
.slide::before {{
  content: ""; position: absolute; inset: 44px;
  border: 1px solid var(--garis);
  pointer-events: none;
}}
.slide::after {{
  content: ""; position: absolute; inset: 0;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='56' viewBox='0 0 56 56'%3E%3Cg fill='none' stroke='%23C9A34E' stroke-width='.7'%3E%3Cpath d='M28 2 54 28 28 54 2 28Z'/%3E%3Cpath d='M28 14 42 28 28 42 14 28Z'/%3E%3Cpath d='M28 22 34 28 28 34 22 28Z'/%3E%3C/g%3E%3C/svg%3E");
  background-size: 56px 56px;
  opacity: .07;
  mask-image: linear-gradient(200deg, #000, transparent 46%);
  pointer-events: none;
}}

.slide > * {{ position: relative; z-index: 1; }}

/* --------------------------------------------------------- tipografi */
.eyebrow {{
  font-family: var(--mono); font-size: 17px; letter-spacing: .3em;
  text-transform: uppercase; color: var(--emas); opacity: .85; margin: 0 0 22px;
}}
h1, h2, h3, p, blockquote {{ margin: 0; }}
h2 {{
  font-family: var(--paparan); font-weight: 400; font-size: 60px; line-height: 1.16;
  color: var(--gading); letter-spacing: .01em; max-width: 1500px;
}}
h2 em {{ font-style: italic; color: var(--emas-cerah); }}
.label {{
  font-family: var(--mono); font-size: 14px; letter-spacing: .24em; text-transform: uppercase;
  color: var(--tinta-samar); margin: 0 0 18px;
}}
.label.kecil {{ font-size: 12.5px; margin-bottom: 12px; }}
.label.leret {{ margin: 0; }}
.lead {{ font-size: 26px; line-height: 1.55; color: var(--tinta); max-width: 60ch; }}
.kepala {{ margin-bottom: 46px; }}
.kepala.sempit {{ margin-bottom: 26px; }}

/* ------------------------------------------------------------- muka */
.muka {{ display: none; }}
.muka.aktif {{ display: grid; grid-template-columns: 1fr 520px; gap: 40px; align-items: center; }}
.muka-kiri {{ padding-top: 20px; height: 100%; display: flex; flex-direction: column; }}
.muka-tajuk {{
  font-family: var(--paparan); font-size: 190px; line-height: .92; letter-spacing: .06em;
  color: var(--gading); margin: 6px 0 18px;
}}
.muka-tajuk .emas {{ color: var(--emas); margin-left: 22px; }}
.muka-sub {{ font-size: 30px; color: var(--tinta); max-width: 30ch; line-height: 1.45; }}
.muka-moto {{
  font-family: var(--paparan); font-style: italic; font-size: 25px; line-height: 1.6;
  color: rgba(201, 163, 78, .92); margin-top: 26px;
}}
.ahli-baris {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 30px; margin-top: auto; padding-bottom: 12px; }}
.ahli {{ display: grid; grid-template-columns: 38px 1fr; gap: 12px; border-top: 1px solid var(--garis); padding-top: 16px; }}
.ahli-no {{ font-family: var(--mono); font-size: 13px; color: var(--emas); letter-spacing: .1em; padding-top: 4px; }}
.ahli-nama {{ font-size: 20px; line-height: 1.35; color: var(--gading); font-weight: 500; letter-spacing: .01em; }}
.ahli-id {{ font-family: var(--mono); font-size: 14px; color: var(--tinta-samar); margin-top: 6px; letter-spacing: .08em; }}
.muka-kanan {{ display: flex; flex-direction: column; align-items: center; gap: 26px; }}
.muka-marka svg {{ width: 300px; height: 300px; }}
.muka-cap {{
  font-family: var(--paparan); font-size: 22px; line-height: 1.6; text-align: center;
  color: var(--tinta-lembut); letter-spacing: .02em;
}}

/* ---------------------------------------------------------- masalah */
.grid-masalah {{ display: grid; grid-template-columns: 470px 1fr; gap: 64px; }}
.aktor {{ display: grid; grid-template-columns: 12px 1fr; gap: 14px; padding: 16px 0; border-bottom: 1px solid var(--garis-lembut); }}
.aktor-titik {{ width: 7px; height: 7px; margin-top: 9px; border: 1px solid var(--emas); transform: rotate(45deg); }}
.aktor-nama {{ font-size: 21px; color: var(--gading); font-weight: 500; }}
.aktor-sub {{ font-size: 17px; color: var(--tinta-lembut); margin-top: 4px; line-height: 1.45; }}
.masalah {{ display: grid; grid-template-columns: 64px 1fr; gap: 16px; padding: 14px 0; border-bottom: 1px solid var(--garis-lembut); }}
.masalah:first-of-type {{ border-top: 1px solid var(--garis-lembut); }}
.masalah-kod {{ font-family: var(--mono); font-size: 15px; color: var(--emas); letter-spacing: .1em; padding-top: 3px; }}
.masalah h3 {{ font-family: var(--paparan); font-size: 27px; color: var(--gading); margin-bottom: 6px; }}
.masalah p {{ font-size: 19px; line-height: 1.5; color: var(--tinta-lembut); max-width: 70ch; }}
.jalur-kesan {{
  margin-top: 32px; padding: 20px 26px; border: 1px solid var(--garis);
  border-left: 3px solid var(--kirmizi);
  background: linear-gradient(90deg, rgba(128, 0, 32, .16), rgba(128, 0, 32, 0) 70%);
  display: grid; grid-template-columns: 190px 1fr; gap: 26px; align-items: start;
}}
.kesan-baris {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 26px; }}
.kesan-label {{ font-family: var(--mono); font-size: 13px; letter-spacing: .18em; text-transform: uppercase; color: #E4A9B2; }}
.kesan-teks {{ font-size: 17.5px; line-height: 1.45; color: var(--tinta); margin-top: 8px; }}

/* ----------------------------------------------------------- solusi */
.grid-solusi {{ display: grid; grid-template-columns: 1.05fr 1fr; gap: 62px; align-items: center; }}
.pilar-baris {{ margin-top: 34px; display: grid; gap: 20px; }}
.pilar {{ display: grid; grid-template-columns: 46px 1fr; gap: 16px; align-items: start; }}
.pilar-huruf {{
  font-family: var(--paparan); font-size: 34px; color: var(--emas);
  border: 1px solid var(--garis); width: 46px; height: 46px; display: grid; place-items: center;
}}
.pilar-nama {{ font-family: var(--paparan); font-size: 23px; color: var(--gading); }}
.pilar-teks {{ font-size: 18.5px; line-height: 1.5; color: var(--tinta-lembut); margin-top: 4px; }}
.tek-baris {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 54px; border-top: 1px solid var(--garis); padding-top: 22px; }}
.tek-nama {{ font-family: var(--mono); font-size: 16px; color: var(--emas); letter-spacing: .06em; }}
.tek-sub {{ font-size: 14px; color: var(--tinta-samar); margin-top: 3px; }}
.kumpulan-modul {{ margin-bottom: 18px; }}
.cip-baris {{ display: flex; flex-wrap: wrap; gap: 8px; }}
.cip-modul {{
  font-size: 16.5px; padding: 9px 13px; border: 1px solid var(--garis-lembut);
  color: var(--tinta); background: rgba(17, 26, 21, .8);
}}
.nota-jujur {{ margin-top: 26px; border-top: 1px solid var(--garis); padding-top: 18px; }}
.nota-jujur p {{ font-size: 17px; line-height: 1.55; color: var(--tinta-lembut); }}
.nota-jujur b {{ color: var(--gading); font-weight: 600; }}

/* ------------------------------------------------------- seni bina */
.rajah-bekas {{ margin-top: 4px; }}
.rajah {{ width: 100%; height: auto; display: block; }}
.kotak {{ fill: rgba(17, 26, 21, .92); stroke: rgba(243, 232, 206, .14); stroke-width: 1; }}
.kotak.utama {{ fill: rgba(6, 78, 59, .34); stroke: rgba(16, 185, 129, .38); }}
.kotak.emas {{ fill: rgba(201, 163, 78, .1); stroke: rgba(201, 163, 78, .5); }}
.kotak.malap {{ fill: rgba(17, 26, 21, .5); stroke: rgba(243, 232, 206, .08); }}
.kotak.data {{ fill: rgba(6, 78, 59, .22); stroke: rgba(201, 163, 78, .3); }}
.kotak-tajuk {{ font-family: var(--ui); font-size: 21.5px; font-weight: 600; fill: var(--gading); }}
.kotak-tajuk-putar {{ font-family: var(--ui); font-size: 18px; font-weight: 600; fill: var(--emas); }}
.kotak-sub {{ font-family: var(--ui); font-size: 16px; fill: var(--tinta-samar); }}
.cip {{ fill: rgba(8, 11, 9, .55); stroke: rgba(201, 163, 78, .3); }}
.cip-teks {{ font-family: var(--mono); font-size: 14.5px; fill: var(--tinta); text-anchor: middle; }}
.lap-label {{ font-family: var(--mono); font-size: 12.5px; letter-spacing: .22em; fill: var(--emas); opacity: .8; }}
.lap-garis {{ stroke: rgba(201, 163, 78, .35); stroke-width: 1; }}
.anak {{ stroke: rgba(201, 163, 78, .55); stroke-width: 1.6; }}
.anak.putus {{ stroke-dasharray: 5 5; opacity: .7; }}
.anak-label {{ font-family: var(--mono); font-size: 12.5px; fill: var(--tinta-samar); }}
.data-teks {{ font-family: var(--mono); font-size: 15px; fill: var(--tinta-lembut); }}
.rajah-nota {{ display: flex; gap: 44px; margin-top: 20px; padding-top: 14px; border-top: 1px solid var(--garis-lembut); }}
.rajah-nota span {{ font-size: 16px; color: var(--tinta-lembut); }}
.rajah-nota b {{ font-family: var(--mono); font-size: 13px; letter-spacing: .14em; color: var(--emas); margin-right: 6px; }}

/* --------------------------------------------------------- penutup */
.penutup {{ text-align: center; }}
.penutup.aktif {{ display: grid; place-items: center; }}
.penutup-dalam {{ max-width: 1360px; margin: 0 auto; padding-top: 30px; }}
.hikmah {{
  font-family: var(--paparan); font-size: 62px; line-height: 1.35; color: var(--emas-cerah);
  margin: 10px 0 26px; letter-spacing: .02em;
}}
.hikmah-maksud {{ font-size: 22px; color: var(--tinta-lembut); line-height: 1.6; max-width: 74ch; margin: 0 auto; }}
.penutup-garis {{ width: 120px; height: 1px; background: var(--garis); margin: 40px auto; }}
.penutup-teks {{ font-size: 24px; line-height: 1.65; color: var(--tinta); max-width: 76ch; margin: 0 auto; }}
.penutup-moto {{
  font-family: var(--paparan); font-style: italic; font-size: 26px; color: var(--emas);
  margin-top: 34px;
}}
.penutup-kaki {{
  display: flex; align-items: center; justify-content: center; gap: 22px;
  margin-top: 48px; padding-top: 22px; border-top: 1px solid var(--garis-lembut);
}}
.penutup-nama {{ font-size: 15px; letter-spacing: .08em; color: var(--tinta-samar); text-transform: uppercase; }}
.penutup-thanks {{ font-family: var(--mono); font-size: 13px; letter-spacing: .2em; text-transform: uppercase; color: var(--emas); margin-left: auto; }}

/* ------------------------------------------------------------ kawalan */
.kawalan {{
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 20;
  display: flex; align-items: center; justify-content: center; gap: 18px;
  padding: 10px 18px; font-family: var(--mono); font-size: 12px; letter-spacing: .16em;
  color: var(--tinta-samar); background: linear-gradient(180deg, rgba(5, 7, 6, 0), rgba(5, 7, 6, .9));
}}
.kawalan button {{
  font-family: var(--mono); font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
  color: var(--gading); background: transparent; border: 1px solid var(--garis);
  padding: 7px 12px; cursor: pointer; min-height: 34px;
}}
.kawalan button:hover {{ border-color: var(--emas); color: var(--emas); }}
.kiraan {{ color: var(--emas); }}

@media print {{
  @page {{ size: 1920px 1080px; margin: 0; }}
  html, body {{ background: #080B09; }}
  .pentas {{ position: static; display: block; }}
  .dek {{ transform: none !important; zoom: 1 !important; width: auto; height: auto; }}
  .slide {{
    display: block !important; position: relative; inset: auto;
    page-break-after: always; break-after: page;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .kawalan {{ display: none !important; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
</head>
<body>
<div class="pentas"><div class="dek" id="dek">
{muka_depan()}
{muka_masalah()}
{muka_solusi()}
{muka_seni_bina()}
{muka_penutup()}
</div></div>

<div class="kawalan">
  <button id="undur" aria-label="Slaid sebelumnya">&#8592; Sebelum</button>
  <span class="kiraan" id="kiraan">01 / 05</span>
  <button id="maju" aria-label="Slaid seterusnya">Seterusnya &#8594;</button>
  <button id="cetak" title="Cetak atau simpan sebagai PDF">PDF</button>
</div>

<script>
(function () {{
  const dek = document.getElementById("dek");
  const slaid = Array.from(dek.querySelectorAll(".slide"));
  const kiraan = document.getElementById("kiraan");
  let kini = Number(localStorage.getItem("tuah-slaid") || 0);
  if (!Number.isFinite(kini) || kini < 0 || kini >= slaid.length) kini = 0;

  function papar(i) {{
    kini = Math.max(0, Math.min(slaid.length - 1, i));
    slaid.forEach((s, n) => s.classList.toggle("aktif", n === kini));
    kiraan.textContent = String(kini + 1).padStart(2, "0") + " / " + String(slaid.length).padStart(2, "0");
    localStorage.setItem("tuah-slaid", String(kini));
    if (location.hash !== "#" + (kini + 1)) history.replaceState(null, "", "#" + (kini + 1));
  }}

  function skala() {{
    const s = Math.min(window.innerWidth / 1920, (window.innerHeight - 52) / 1080);
    // zoom (bukan transform) supaya susun atur mengikut saiz sebenar — transform
    // menyebabkan slaid terkeluar dari pusat pada tetingkap kecil.
    dek.style.zoom = s;
    dek.style.transform = "none";
  }}

  document.getElementById("maju").addEventListener("click", () => papar(kini + 1));
  document.getElementById("undur").addEventListener("click", () => papar(kini - 1));
  document.getElementById("cetak").addEventListener("click", () => window.print());

  document.addEventListener("keydown", (e) => {{
    if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") {{ e.preventDefault(); papar(kini + 1); }}
    if (e.key === "ArrowLeft" || e.key === "PageUp") {{ e.preventDefault(); papar(kini - 1); }}
    if (e.key === "Home") papar(0);
    if (e.key === "End") papar(slaid.length - 1);
  }});

  window.addEventListener("resize", skala);
  const dariHash = Number((location.hash || "").replace("#", ""));
  papar(Number.isFinite(dariHash) && dariHash >= 1 ? dariHash - 1 : kini);
  skala();
  window.dekPapar = papar;
}})();
</script>
</body>
</html>
'''

laluan = AKAR / "TUAH-AI-Presentation.html"
laluan.write_text(HTML, encoding="utf-8")
print(f"ditulis: {laluan} ({len(HTML)} bait)")
