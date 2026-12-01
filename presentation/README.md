# Pembentangan TUAH AI

Tiga format, satu kandungan:

| Fail | Kegunaan | Boleh sunting |
|---|---|---|
| `TUAH-AI-Presentation.pptx` | PowerPoint / Keynote / Google Slides / **Canva** | Ya — teks dan bentuk asli |
| `TUAH-AI-Presentation.pdf` | Projektor, hantar kepada pensyarah, cetak | Tidak (format tetap) |
| `TUAH-AI-Presentation.html` | Persembahan dalam pelayar (anak panah ←/→, Home/End, butang PDF) | Ya — sunting HTML atau `bina_deck.py` |

Penjana:

```bash
.venv/Scripts/python.exe presentation/bina_deck.py   # HTML + kandugan dek
.venv/Scripts/python.exe presentation/bina_pptx.py   # PPTX
```

## Membuka dalam Canva

1. Canva → **Projects** → **Upload** (atau butang **+** → *Import file*)
2. Pilih `TUAH-AI-Presentation.pptx`
3. Canva menukar setiap slaid kepada halaman yang boleh disunting (teks, bentuk, imej)

Nota Canva: fon Georgia/Segoe UI/Consolas akan digantikan dengan fon Canva yang berhampiran.
Jika mahu rupa tepat seperti PDF, pasang **Marcellus** dan **Manrope** (percuma, Google Fonts)
pada komputer dan gunakan format PPTX/HTML.

## Nota reka bentuk

- Saiz: 16:9 (PPT 13.333 × 7.5 inci; PDF 20 × 11.25 inci).
- Palet: Warrior Black `#080B09`, Royal Gold `#C9A34E`, Emerald `#064E3B`,
  Technology Green `#10B981`, Ivory `#F3E8CE`, Royal Crimson `#800020`.
- Fon dalam PPTX: **Georgia** (tajuk), **Segoe UI** (badan), **Consolas** (label) — dipilih kerana
  ia tersedia pada semua Windows. PDF/HTML menggunakan Marcellus + Manrope.
- Rajah seni bina pada slaid 4 dilukis dengan **bentuk PowerPoint asli** (kotak, penyambung, anak
  panah) — bukan imej — supaya boleh disunting dan tajam pada sebarang projektor.
- Tanda keris: `aset/keris.png` (daripada logo aplikasi, latar lutsinar).

## Kandungan slaid

1. Muka depan — nama projek, moto, tiga ahli dengan nombor matrik
2. Pernyataan masalah — siapa terlibat, apa masalah (M1–M4), apa kesan
3. Cadangan solusi — Taat/Unggul/Amanah/Hikmah, 16 modul, teknologi, status sebenar
4. Seni bina — enam lapisan, satu penulis data
5. Penutup — kata hikmah dan kata penutup
