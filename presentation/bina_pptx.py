"""Penjana PowerPoint TUAH AI (16:9, boleh sunting penuh).

Jalankan:  .venv/Scripts/python.exe presentation/bina_pptx.py
Hasil:     presentation/TUAH-AI-Presentation.pptx

Semua teks ialah kotak teks sebenar dan rajah seni bina dilukis dengan bentuk
asli PowerPoint — bukan imej — supaya boleh disunting dalam PowerPoint, Keynote,
Google Slides atau diimport ke Canva.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

AKAR = Path(__file__).resolve().parent
KERIS = AKAR / "aset" / "keris.png"

# ------------------------------------------------------------------ palet
HITAM = RGBColor(0x08, 0x0B, 0x09)
PERMUKAAN = RGBColor(0x11, 0x1A, 0x15)
PERMUKAAN_2 = RGBColor(0x0C, 0x12, 0x10)
EMAS = RGBColor(0xC9, 0xA3, 0x4E)
EMAS_CERAH = RGBColor(0xE8, 0xC8, 0x77)
GADING = RGBColor(0xF3, 0xE8, 0xCE)
TINTA = RGBColor(0xDC, 0xD5, 0xC2)
LEMBUT = RGBColor(0x9F, 0xAA, 0x9E)
SAMAR = RGBColor(0x6C, 0x7A, 0x6D)
HIJAU = RGBColor(0x10, 0xB9, 0x81)
ZAMRUD = RGBColor(0x06, 0x4E, 0x3B)
KIRMIZI = RGBColor(0x80, 0x00, 0x20)

PAPARAN = "Georgia"      # tersedia pada semua Windows; ganti dengan Marcellus jika dipasang
BODY = "Segoe UI"
MONO = "Consolas"

AHLI = [
    ("01", "MUHAMMAD ARIF AMIRUL\nBIN ZARI KAMALUDIN", "S23A0166"),
    ("02", "MAHADI SHAABAN\nBIN ZAHIRUDDIN", "S23A0140"),
    ("03", "AZMEEL NAIM\nBIN SHAHRUL NEZAM", "S23B0138"),
]

MODUL = {
    "TERAS": ["Balai Utama", "Warkah", "Amanah", "Waktu", "Khazanah"],
    "PERLINDUNGAN": ["Benteng", "Siaga", "Istiadat"],
    "BIDANG": ["Gerak", "Perbendaharaan", "Pustaka", "Musafir", "Bengkel", "Utusan", "Wawasan", "Balai Bicara"],
}


# ------------------------------------------------------------------ alat
def tapak(prs):
    kosong = prs.slide_layouts[6]
    return prs.slides.add_slide(kosong)


def _isi_latar(slide) -> None:
    for bentuk, warna, garis in [((0, 0, 13.333, 7.5), HITAM, None)]:
        s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bentuk[0]), Inches(bentuk[1]),
                                   Inches(bentuk[2]), Inches(bentuk[3]))
        s.fill.solid()
        s.fill.fore_color.rgb = warna
        s.line.fill.background()
        s.shadow.inherit = False
    bingkai = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.32), Inches(0.32), Inches(12.69), Inches(6.86))
    bingkai.fill.background()
    bingkai.line.color.rgb = RGBColor(0x3A, 0x33, 0x22)
    bingkai.line.width = Pt(0.75)
    bingkai.shadow.inherit = False


def teks(slide, x, y, w, h, baris, saiz=12, warna=TINTA, fon=BODY, bold=False, italic=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spasi=1.15, jidar=0.0):
    """Satu kotak teks. `baris` boleh str atau senarai dict {t, saiz, warna, fon, bold, italic, spasi, jarak}."""
    kotak = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = kotak.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(jidar)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(baris, str):
        baris = [{"t": baris}]
    # Baris baharu dipecahkan kepada perenggan — PowerPoint tidak memecahkannya dalam satu run.
    perenggan = []
    for b in baris:
        for seg in str(b["t"]).split("\n"):
            perenggan.append((seg, b))
    for i, (seg, b) in enumerate(perenggan):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = b.get("align", align)
        p.line_spacing = b.get("spasi", spasi)
        r = p.add_run()
        r.text = seg
        f = r.font
        f.size = Pt(b.get("saiz", saiz))
        f.bold = b.get("bold", bold)
        f.italic = b.get("italic", italic)
        f.name = b.get("fon", fon)
        f.color.rgb = b.get("warna", warna)
    return kotak


def kotak(slide, x, y, w, h, isi=PERMUKAAN, garis=None, tebal=0.75, bulat=False, lutsinar=False):
    bentuk = MSO_SHAPE.ROUNDED_RECTANGLE if bulat else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(bentuk, Inches(x), Inches(y), Inches(w), Inches(h))
    if lutsinar:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = isi
    if garis:
        s.line.color.rgb = garis
        s.line.width = Pt(tebal)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if bulat:
        s.adjustments[0] = 0.08
    return s


def kotak_teks(slide, x, y, w, h, isi, saiz=10, warna=GADING, garis=None, isi_warna=PERMUKAAN,
               fon=BODY, bold=False, bulat=True, anchor=MSO_ANCHOR.MIDDLE):
    kotak(slide, x, y, w, h, isi=isi_warna, garis=garis, bulat=bulat)
    teks(slide, x + 0.04, y, w - 0.08, h, isi, saiz=saiz, warna=warna, fon=fon, bold=bold,
         align=PP_ALIGN.CENTER, anchor=anchor)


def panah(slide, x1, y1, x2, y2, warna=EMAS, tebal=1.1):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = warna
    c.line.width = Pt(tebal)
    ln = c.line._get_or_add_ln()
    hujung = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(hujung)
    return c


def label(slide, x, y, w, isi):
    teks(slide, x, y, w, 0.22, isi, saiz=7.6, warna=EMAS, fon=MONO)


# ------------------------------------------------------------------ slaid
def slaid_muka(prs):
    s = tapak(prs)
    _isi_latar(s)
    teks(s, 0.85, 0.92, 7.0, 0.3, "PROJEK INOVASI DIGITAL · 2026", saiz=9, warna=EMAS, fon=MONO)
    teks(s, 0.85, 1.28, 3.9, 1.5, "TUAH", saiz=96, warna=GADING, fon=PAPARAN, spasi=0.95)
    teks(s, 4.78, 1.28, 1.9, 1.5, "AI", saiz=96, warna=EMAS, fon=PAPARAN, spasi=0.95)
    teks(s, 0.85, 2.86, 6.6, 0.9, "TUAH Intelligence System —\nPendamping Digital Berjiwa Melayu",
         saiz=17, warna=TINTA, spasi=1.35)
    teks(s, 0.85, 3.82, 7.4, 0.9,
         "“Berakal dalam tindakan, beradab dalam bicara,\nberamanah dalam khidmat.”",
         saiz=13, warna=EMAS_CERAH, fon=PAPARAN, italic=True, spasi=1.4)

    if KERIS.exists():
        s.shapes.add_picture(str(KERIS), Inches(9.6), Inches(1.25), width=Inches(2.9))
    teks(s, 9.5, 4.25, 3.1, 0.7, "Warisan bangsa,\nkecerdasan masa hadapan.",
         saiz=11, warna=LEMBUT, fon=PAPARAN, italic=True, align=PP_ALIGN.CENTER, spasi=1.4)

    for i, (no, nama, id_) in enumerate(AHLI):
        x = 0.85 + i * 3.95
        garis = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(5.42),
                                       Inches(x + 3.55), Inches(5.42))
        garis.line.color.rgb = RGBColor(0x4A, 0x40, 0x28)
        garis.line.width = Pt(0.75)
        teks(s, x, 5.5, 0.45, 0.3, no, saiz=8.5, warna=EMAS, fon=MONO)
        teks(s, x + 0.5, 5.48, 3.05, 0.75, nama, saiz=11, warna=GADING, bold=True, spasi=1.25)
        teks(s, x + 0.5, 6.22, 2.0, 0.25, id_, saiz=9, warna=SAMAR, fon=MONO)


def _tajuk(s, eyebrow, tajuk):
    teks(s, 0.85, 0.55, 8.0, 0.25, eyebrow, saiz=9, warna=EMAS, fon=MONO)
    teks(s, 0.85, 0.85, 11.6, 1.2, tajuk, saiz=27, warna=GADING, fon=PAPARAN, spasi=1.2)


def slaid_masalah(prs):
    s = tapak(prs)
    _isi_latar(s)
    _tajuk(s, "01 · PERNYATAAN MASALAH",
           [{"t": "Alat sudah banyak — yang kurang ialah "},
            {"t": "satu pendamping.", "italic": True, "warna": EMAS_CERAH}])

    teks(s, 0.85, 2.05, 4.2, 0.25, "SIAPA YANG TERLIBAT", saiz=8.5, warna=SAMAR, fon=MONO)

    aktor = [
        ("Pelajar & individu", "mengurus tugasan, jadual dan nota"),
        ("Profesional muda", "memerlukan ringkasan dan peringatan pantas"),
        ("Pentadbir data", "bertanggungjawab ke atas privasi dan jejak tindakan"),
        ("Pengendali sistem", "menyelenggara automasi dan integrasi"),
    ]
    for i, (nama, sub) in enumerate(aktor):
        y = 2.38 + i * 0.62
        kotak(s, 0.85, y, 0.01, 0.46, isi=EMAS)
        teks(s, 1.02, y - 0.02, 3.9, 0.5,
             [{"t": nama, "saiz": 11, "warna": GADING, "bold": True},
              {"t": sub, "saiz": 9, "warna": LEMBUT}], spasi=1.15)

    teks(s, 5.35, 2.05, 5.0, 0.25, "APA MASALAHNYA", saiz=8.5, warna=SAMAR, fon=MONO)

    masalah = [
        ("M1", "Maklumat berselerak", "Tugasan di satu aplikasi, jadual di satu lagi, nota di tempat ketiga — konteks hilang setiap kali bertukar alat."),
        ("M2", "Alat AI tidak berakar budaya", "Pembantu sedia ada berbahasa Inggeris dahulu, jawapan generik, tiada adab dan konteks Melayu."),
        ("M3", "Automasi terlalu teknikal", "Untuk menyambung e-mel, kalendar dan peringatan, pengguna perlu faham API, token dan aliran kerja."),
        ("M4", "Tiada jejak kepercayaan", "Jawapan AI tidak boleh disahkan dan tiada audit — sukar mempercayainya untuk tugasan penting."),
    ]
    for i, (kod, tajuk, huraian) in enumerate(masalah):
        y = 2.38 + i * 0.6
        teks(s, 5.35, y, 0.42, 0.25, kod, saiz=9, warna=EMAS, fon=MONO)
        teks(s, 5.8, y - 0.05, 6.7, 0.6,
             [{"t": tajuk, "saiz": 11, "warna": GADING, "fon": PAPARAN},
              {"t": huraian, "saiz": 8.8, "warna": LEMBUT}], spasi=1.15)

    kotak(s, 0.85, 4.86, 11.63, 1.36, isi=RGBColor(0x16, 0x07, 0x0B), garis=RGBColor(0x4A, 0x18, 0x24))
    kotak(s, 0.85, 4.86, 0.045, 1.36, isi=KIRMIZI)
    teks(s, 1.1, 5.02, 1.25, 0.25, "APA KESANNYA", saiz=8.5, warna=RGBColor(0xE4, 0xA9, 0xB2), fon=MONO)
    kesan = [
        ("Masa", "Konteks disusun semula setiap hari; kerja berulang tanpa nilai tambah."),
        ("Risiko", "Tugasan tertangguh dan janji terlepas kerana jadual tidak bersatu."),
        ("Keputusan", "Pilihan dibuat atas maklumat yang tidak dapat disahkan."),
        ("Privasi", "Data peribadi tersebar merentas banyak perkhidmatan asing tanpa kawalan."),
    ]
    for i, (lbl, isi) in enumerate(kesan):
        x = 2.5 + i * 2.48
        teks(s, x, 5.02, 2.3, 0.25, lbl.upper(), saiz=8, warna=RGBColor(0xE4, 0xA9, 0xB2), fon=MONO)
        teks(s, x, 5.3, 2.3, 0.8, isi, saiz=8.6, warna=TINTA, spasi=1.25)


def slaid_solusi(prs):
    s = tapak(prs)
    _isi_latar(s)
    _tajuk(s, "02 · CADANGAN SOLUSI",
           [{"t": "TUAH AI — satu pendamping digital,"},
            {"t": "berakal dan beramanah."}])

    teks(s, 0.85, 2.05, 5.9, 1.15,
         "Perbualan, tugasan, jadual, memori dan automasi disatukan dalam satu sistem yang berjalan "
         "di komputer sendiri. Setiap tindakan berisiko menunggu perkenan; setiap tindakan diaudit.",
         saiz=10.5, warna=TINTA, spasi=1.4)

    pilar = [
        ("T", "Taat", "Patuh pada kebenaran dan peraturan; tiada tindakan di luar batas."),
        ("U", "Unggul", "16 modul dalam satu antara muka, disokong automasi n8n."),
        ("A", "Amanah", "Tiada dakwaan tanpa bukti; sistem enggan memaparkan data yang tidak disahkan."),
        ("H", "Hikmah", "Konteks Melayu, taklimat harian, peribahasa yang disahkan sahaja."),
    ]
    for i, (huruf, nama, isi) in enumerate(pilar):
        y = 3.32 + i * 0.6
        kotak_teks(s, 0.85, y, 0.42, 0.42, huruf, saiz=14, warna=EMAS, fon=PAPARAN,
                   garis=RGBColor(0x4A, 0x40, 0x28), isi_warna=HITAM, bulat=False)
        teks(s, 1.42, y - 0.03, 5.3, 0.55,
             [{"t": nama, "saiz": 11.5, "warna": GADING, "fon": PAPARAN},
              {"t": isi, "saiz": 8.8, "warna": LEMBUT}], spasi=1.2)

    tek = [("FastAPI", "teras API"), ("SQLite", "satu sumber data"), ("DeepSeek", "model bahasa"),
           ("Hermes", "AKAL / alat"), ("n8n", "GERAK"), ("Telegram", "UTUSAN")]
    garis_y = 5.82
    g = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.85), Inches(garis_y), Inches(6.75), Inches(garis_y))
    g.line.color.rgb = RGBColor(0x35, 0x2E, 0x1E)
    for i, (nama, sub) in enumerate(tek):
        x = 0.85 + (i % 3) * 2.0
        y = 5.95 + (i // 3) * 0.5
        teks(s, x, y, 1.9, 0.2, nama, saiz=9, warna=EMAS, fon=MONO)
        teks(s, x, y + 0.2, 1.9, 0.2, sub, saiz=8, warna=SAMAR)

    teks(s, 7.35, 2.05, 5.1, 0.25, "ENAM BELAS MODUL", saiz=8.5, warna=SAMAR, fon=MONO)
    y = 2.38
    for kumpulan, senarai in MODUL.items():
        teks(s, 7.35, y, 5.1, 0.2, kumpulan, saiz=7.5, warna=SAMAR, fon=MONO)
        baris_x, baris_y = 7.35, y + 0.22
        for nama in senarai:
            lebar = max(0.95, 0.105 * len(nama) + 0.3)
            if baris_x + lebar > 12.48:
                baris_x, baris_y = 7.35, baris_y + 0.34
            kotak_teks(s, baris_x, baris_y, lebar, 0.27, nama, saiz=8.4, warna=TINTA,
                       garis=RGBColor(0x2E, 0x33, 0x2B), isi_warna=PERMUKAAN)
            baris_x += lebar + 0.08
        y = baris_y + 0.52

    kotak(s, 7.35, 5.34, 5.13, 1.28, isi=PERMUKAAN_2, garis=RGBColor(0x33, 0x2C, 0x1C))
    teks(s, 7.5, 5.44, 4.8, 0.9,
         [{"t": "STATUS SEBENAR", "saiz": 7.5, "warna": SAMAR, "fon": MONO},
          {"t": "Berfungsi: Warkah, Amanah, Waktu, Khazanah, Taklimat, Benteng, Gerak-01, Utusan.",
           "saiz": 8.6, "warna": LEMBUT},
          {"t": "Fasa 2: Pustaka, Musafir, Bengkel, Wawasan, Perbendaharaan — dibina hanya apabila sumber "
                "data yang sah disambungkan.", "saiz": 8.6, "warna": LEMBUT}], spasi=1.2, jidar=0.02)


def slaid_seni_bina(prs):
    s = tapak(prs)
    _isi_latar(s)
    teks(s, 0.85, 0.5, 8.0, 0.25, "03 · SENI BINA SOLUSI", saiz=9, warna=EMAS, fon=MONO)
    teks(s, 0.85, 0.78, 9.0, 0.55, "Enam lapisan, satu penulis data.", saiz=27, warna=GADING, fon=PAPARAN)

    X0, W = 1.95, 10.4          # kotak bermula selepas lorong label
    XL = 0.72                    # lorong label
    h = 0.5

    def band(y, nama):
        label(s, XL, y - 0.24, 1.02, nama)

    def kotak_band(x, y, w, hh, tajuk, sub="", nada="biasa"):
        garis = {"biasa": RGBColor(0x2E, 0x33, 0x2B), "utama": RGBColor(0x1F, 0x6B, 0x50),
                 "emas": RGBColor(0x6E, 0x59, 0x2A), "malap": RGBColor(0x24, 0x28, 0x22)}[nada]
        isi = {"biasa": PERMUKAAN, "utama": RGBColor(0x0A, 0x2C, 0x22),
               "emas": RGBColor(0x1E, 0x18, 0x0B), "malap": RGBColor(0x0E, 0x12, 0x0F)}[nada]
        kotak(s, x, y, w, hh, isi=isi, garis=garis)
        teks(s, x + 0.14, y + 0.07, w - 0.28, 0.22, tajuk, saiz=10.5, warna=GADING, bold=True)
        if sub:
            teks(s, x + 0.14, y + 0.29, w - 0.28, 0.2, sub, saiz=8, warna=SAMAR)

    # Permukaan
    y1 = 1.62
    band(y1, "PERMUKAAN")
    kotak_band(X0, y1, 3.4, h, "Laman TUAH", "16 modul · Nadi TUAH · suara", "utama")
    kotak_band(X0 + 3.5, y1, 3.4, h, "Telegram (UTUSAN)", "14 arahan · menu · PDF", "utama")
    kotak_band(X0 + 7.0, y1, 3.4, h, "Suara", "STT / TTS sistem")

    # Kawalan
    y2 = 2.34
    band(y2, "KAWALAN")
    kotak_band(X0, y2, 10.4, h, "BENTENG — polisi tindakan · perkenan · audit",
               "auto / perlu_perkenan / ditolak · setiap tindakan direkod", "emas")

    # Teras
    y3 = 3.06
    band(y3, "TERAS APLIKASI")
    kotak(s, X0, y3, W, 0.82, isi=RGBColor(0x0A, 0x2C, 0x22), garis=RGBColor(0x1F, 0x6B, 0x50))
    teks(s, X0 + 0.14, y3 + 0.07, 4.0, 0.22, "FastAPI · 127.0.0.1:8765", saiz=10.5, warna=GADING, bold=True)
    teks(s, X0 + 0.14, y3 + 0.28, 4.0, 0.2, "one service · one writer", saiz=8, warna=SAMAR)
    for i, nama in enumerate(["Warkah", "Amanah", "Waktu", "Khazanah", "Taklimat", "Nadi"]):
        kotak_teks(s, X0 + 0.14 + i * 1.71, y3 + 0.5, 1.58, 0.25, nama, saiz=8.4, warna=TINTA,
                   garis=RGBColor(0x2C, 0x5A, 0x45), isi_warna=RGBColor(0x07, 0x12, 0x0E))

    # Kecerdasan
    y4 = 4.14
    band(y4, "KECERDASAN")
    kotak_band(X0, y4, 5.15, h, "DeepSeek API", "warkah · persona Melayu · prompt sistem")
    kotak_band(X0 + 5.25, y4, 5.15, h, "Hermes Agent (AKAL)", "alat, skill, memori")

    # Automasi
    y5 = 4.86
    band(y5, "AUTOMASI")
    kotak_band(X0, y5, 5.15, h, "n8n — GERAK-01", "webhook bertoken · 2 arahan aktif · audit", "emas")
    kotak_band(X0 + 5.25, y5, 5.15, h, "GERAK-02 … GERAK-10", "belum dibina — kredensial diperlukan", "malap")

    # Data
    y6 = 5.58
    band(y6, "DATA")
    kotak(s, X0, y6, W, h, isi=RGBColor(0x0A, 0x22, 0x1A), garis=RGBColor(0x5A, 0x49, 0x24))
    teks(s, X0 + 0.14, y6 + 0.07, 3.2, 0.22, "SQLite — tuah.db", saiz=10.5, warna=GADING, bold=True)
    teks(s, X0 + 0.14, y6 + 0.29, 3.2, 0.2, "satu sumber kebenaran", saiz=8, warna=SAMAR)
    for i, nama in enumerate(["tugasan", "khazanah", "waktu", "audit", "perkenan", "warkah"]):
        teks(s, X0 + 3.4 + i * 1.2, y6 + 0.16, 1.1, 0.2, nama, saiz=8.2, warna=LEMBUT, fon=MONO)

    # Anak panah + label
    for x, label_teks in [(X0 + 1.7, "HTTP"), (X0 + 5.2, "HTTP")]:
        panah(s, x, y1 + h + 0.04, x, y2 - 0.04)
        teks(s, x + 0.08, y1 + h + 0.06, 1.0, 0.18, label_teks, saiz=7.5, warna=SAMAR, fon=MONO)
    panah(s, X0 + 5.2, y2 + h + 0.04, X0 + 5.2, y3 - 0.04)
    teks(s, X0 + 5.28, y2 + h + 0.04, 1.4, 0.18, "setiap tindakan", saiz=7.5, warna=SAMAR, fon=MONO)
    panah(s, X0 + 2.2, y3 + 0.86, X0 + 2.2, y4 - 0.04)
    teks(s, X0 + 2.28, y3 + 0.9, 1.6, 0.18, "permintaan model", saiz=7.5, warna=SAMAR, fon=MONO)
    panah(s, X0 + 7.6, y3 + 0.86, X0 + 7.6, y4 - 0.04)
    panah(s, X0 + 2.2, y4 + h + 0.04, X0 + 2.2, y5 - 0.04)
    teks(s, X0 + 2.28, y4 + h + 0.04, 1.4, 0.18, "POST + token", saiz=7.5, warna=SAMAR, fon=MONO)
    panah(s, X0 + 7.6, y5 + h + 0.04, X0 + 7.6, y6 - 0.04)
    teks(s, X0 + 7.68, y5 + h + 0.04, 1.6, 0.18, "tulis melalui API", saiz=7.5, warna=SAMAR, fon=MONO)

    g = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.85), Inches(6.28), Inches(12.48), Inches(6.28))
    g.line.color.rgb = RGBColor(0x35, 0x2E, 0x1E)
    nota = [("AKAL", "Hermes / DeepSeek memutuskan"), ("TANGAN", "GERAK (n8n) melaksanakan"),
            ("BENTENG", "perkenan dan audit sebelum kesan")]
    for i, (tebal, isi) in enumerate(nota):
        x = 0.85 + i * 4.0
        teks(s, x, 6.4, 1.0, 0.2, tebal, saiz=7.5, warna=EMAS, fon=MONO)
        teks(s, x + 0.75, 6.4, 3.1, 0.2, isi, saiz=9, warna=LEMBUT)


def slaid_penutup(prs):
    s = tapak(prs)
    _isi_latar(s)
    teks(s, 0.85, 0.62, 11.6, 0.25, "PENUTUP", saiz=9, warna=EMAS, fon=MONO, align=PP_ALIGN.CENTER)
    teks(s, 0.9, 1.05, 11.5, 1.45,
         "“TUAH AYAM NAMPAK DI KAKI,\nTUAH MANUSIA TIADA SIAPA YANG TAHU.”",
         saiz=30, warna=EMAS_CERAH, fon=PAPARAN, align=PP_ALIGN.CENTER, spasi=1.35)
    teks(s, 1.4, 2.62, 10.5, 0.6,
         "Nasib makhluk boleh dilihat pada zahirnya; keupayaan manusia hanya terbukti melalui amanah, "
         "adab dan tindakan.", saiz=11, warna=LEMBUT, align=PP_ALIGN.CENTER, spasi=1.35)

    g = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(6.42), Inches(3.42), Inches(6.92), Inches(3.42))
    g.line.color.rgb = RGBColor(0x4A, 0x40, 0x28)

    teks(s, 1.5, 3.62, 10.35, 1.0,
         "TUAH AI bukan mesin yang menuruti arahan semata-mata. Ia pendamping yang menimbang sebelum "
         "bertindak, berbicara dengan adab, dan menjaga amanah — kerana kepercayaan tidak boleh didakwa, "
         "ia mesti dibuktikan.", saiz=12, warna=TINTA, align=PP_ALIGN.CENTER, spasi=1.45)
    teks(s, 1.5, 4.72, 10.35, 0.35,
         "Berakal dalam tindakan, beradab dalam bicara, beramanah dalam khidmat.",
         saiz=12.5, warna=EMAS, fon=PAPARAN, italic=True, align=PP_ALIGN.CENTER)

    gk = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(1.5), Inches(5.5), Inches(11.85), Inches(5.5))
    gk.line.color.rgb = RGBColor(0x35, 0x2E, 0x1E)
    if KERIS.exists():
        s.shapes.add_picture(str(KERIS), Inches(1.5), Inches(5.62), width=Inches(0.42))
    teks(s, 2.05, 5.7, 7.6, 0.25, "ARIF AMIRUL · MAHADI SHAABAN · AZMEEL NAIM",
         saiz=8.5, warna=SAMAR, fon=MONO)
    teks(s, 9.9, 5.7, 1.95, 0.25, "TERIMA KASIH", saiz=8.5, warna=EMAS, fon=MONO, align=PP_ALIGN.RIGHT)


def bina() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slaid_muka(prs)
    slaid_masalah(prs)
    slaid_solusi(prs)
    slaid_seni_bina(prs)
    slaid_penutup(prs)
    laluan = AKAR / "TUAH-AI-Presentation.pptx"
    prs.save(str(laluan))
    return laluan


if __name__ == "__main__":
    p = bina()
    print(f"ditulis: {p} ({p.stat().st_size} bait)")
