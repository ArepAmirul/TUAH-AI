# Persediaan Telegram (UTUSAN) — TUAH AI

Panduan penuh: seni bina, penciptaan bot, keselamatan, ujian, dan penyelesaian masalah.

Versi ringkas untuk mesin ini:

```bat
start_tuah.bat        :: aplikasi TUAH (port 8765) — wajib dahulu
start_utusan.bat      :: bot Telegram UTUSAN
```

---

## 1. Status sebenar pada mesin ini

| Perkara | Keadaan |
|---|---|
| Bot yang sudah wujud | `@TuahIntelligenceBot` (id `9215819898`, nama paparan **TUAH**) |
| Siapa mengundi bot itu | Hermes gateway (proses berasingan daripada laman TUAH) |
| Token dalam `tuah-ai/.env` | **Belum ada** → UTUSAN sengaja enggan bermula |
| Kod UTUSAN | Siap dan diuji (22 ujian unit + 13 semakan integrasi langsung) |
| Mesej sebenar ke Telegram | **Berjaya** — satu mesej ujian dihantar kepada chat `529973951` (message_id 16) |

Oleh itu ada dua jalan, dan Tuan hanya perlu pilih satu:

| | **A. Hermes gateway** (sedia ada) | **B. UTUSAN** (bot kedua) |
|---|---|---|
| Bot | `@TuahIntelligenceBot` | Bot baharu daripada BotFather |
| Boleh mula | Sekarang | Selepas token dimasukkan |
| Menu butang sebaris | Tidak | Ya |
| Arahan `/amanah`, `/waktu`, … | Tidak (guna bahasa biasa) | Ya |
| Data dikongsi dengan laman web | Ya (melalui API) | Ya (melalui API) |
| Risiko dua pengundi | Tiada | Tiada (token berbeza) |

---

## 2. Jalan A — guna Hermes gateway (tiada kredensial baharu)

1. Muatkan skill `tuah-utus` dalam sesi Hermes (ia mengajar Hermes memanggil API TUAH).
2. Pastikan `start_tuah.bat` berjalan supaya `http://127.0.0.1:8765` hidup.
3. Dalam Telegram, tulis kepada `@TuahIntelligenceBot`, contoh:
   - "senaraikan tugasan saya" → Hermes membaca `/api/tugasan`
   - "cipta tugasan: hantar bab 3 pada Jumaat" → `POST /api/tindakan`
   - "apa taklimat hari ini" → `/api/taklimat`
4. Penghapusan dan perubahan tetapan akan berhenti pada perkenan Benteng; Hermes akan memberitahu
   `#id` permintaan supaya Tuan boleh luluskan di laman TUAH.

Tiada token baharu, tiada pengundi berganda, tiada perubahan konfigurasi Hermes.

---

## 3. Jalan B — jalankan UTUSAN (menu penuh)

### 3.1 Cipta bot

1. Telegram → **@BotFather** → `/newbot`
2. Nama: `TUAH Utusan` · Username: `TuahUtusanBot` (mesti berakhir `bot`, mesti belum digunakan)
3. Salin token yang diberi.

### 3.2 Isi `.env`

```dotenv
TELEGRAM_BOT_TOKEN=123456789:AA-contoh-token
TELEGRAM_ALLOWED_USERS=529973951
TUAH_API_BASE_URL=http://127.0.0.1:8765
```

Nama alias juga diterima: `TUAH_BOT_TOKEN` dan `TUAH_ALLOWED_USERS` (nama `TELEGRAM_*` diutamakan jika
kedua-duanya ada).

Semak tanpa memulakan bot:

```bat
.venv\Scripts\python.exe -m utusan.utama --semak
```

Output sebenar pada mesin ini:

```
SEMAK OK: bot @TuahIntelligenceBot (id 9215819898), 1 pengguna dibenarkan
SEMAK OK: TUAH sihat · Warkah sedia
SEMAK PERHATIAN: token ini milik bot yang sedang diundi Hermes gateway — UTUSAN tidak boleh mula bersama-sama.
```

- ID berangka: hantar `/start` kepada **@userinfobot**.
- Jangan guna token `@TuahIntelligenceBot` — UTUSAN akan menolak permulaan dengan mesej jelas
  kerana Hermes sedang mengundi bot itu.

### 3.3 Mula

```bat
start_tuah.bat
start_utusan.bat
```

Kemudian `/start` dalam bot baharu. Menu muncul serta-merta.

### 3.4 Henti

```bat
stop_utusan.bat
```

---

## 4. Keupayaan

| Keupayaan | Status | Nota |
|---|---|---|
| Perbualan AI (Warkah) | Berfungsi | Melalui `POST /api/warkah`; persona TUAH |
| Cipta / senarai / siapkan tugasan | Berfungsi | Muncul serta-merta di laman TUAH |
| Hapus tugasan | Perlu perkenan | Butang 🗑 → giliran Benteng |
| Kalendar, taklimat, nota, audit, siaga | Berfungsi | Data sebenar, bukan contoh |
| GERAK (n8n) | Berfungsi untuk `gerak.ping` | GERAK-02..10 belum dibina |
| PDF | Berfungsi | `pypdf`; imbasan tanpa lapisan teks dilaporkan gagal |
| Nota suara | Belum | Tiada penyedia STT; bot memaklumkan, tidak meneka |
| Gambar | Belum | Model teks sahaja |
| Bahasa Inggeris | Berfungsi | Tulis dalam bahasa Inggeris; Warkah membalas mengikut bahasa soalan |

---

## 5. Keselamatan

- **Allowlist berangka** (`TELEGRAM_ALLOWED_USERS`). Kosong = bot tidak bermula.
- **Sembang peribadi sahaja** secara lalai (`TUAH_UTUSAN_ALLOW_GROUPS=0`).
- **Had kadar** 25 mesej/minit setiap pengguna.
- **Satu pengundi**: perbandingan token dengan Hermes + fail kunci `data/utusan.lock`.
- **Perkenan**: tiada tindakan merosakkan melalui Telegram tanpa kelulusan Benteng.
- **Tiada shell**: UTUSAN tidak mempunyai laluan menjalankan arahan sistem.
- **Escaping HTML**: teks model di-escape sebelum dihantar ke Telegram.
- **Audit**: setiap tulisan melalui API direkod dalam jadual `audit` TUAH; log bot dalam
  `data/utusan.log` (tidak mengandungi token).

---

## 6. Penyelesaian masalah

| Gejala | Punca | Penyelesaian |
|---|---|---|
| `409 Conflict: terminated by other getUpdates request` | Dua pengundi token sama | Hentikan satu: `stop_utusan.bat` atau matikan Telegram dalam gateway Hermes |
| `BLOCKER: token ini sedang diundi oleh Hermes gateway` | Perlindungan terbina | Cipta bot kedua, atau (selepas menghentikan gateway) `TUAH_UTUSAN_ALLOW_SHARED_TOKEN=1` |
| Bot senyap selepas mula | Token salah / disekat | Semak `data/utusan.log`, uji `getMe` |
| "Aplikasi TUAH tidak dapat dihubungi" | Port 8765 mati | Jalankan `start_tuah.bat` |
| Jawapan kosong | Penyedia model menolak | `/status` di laman TUAH; semak kunci dalam `.env` |
| PDF "tiada lapisan teks" | Imbasan/OCR | OCR belum disambungkan |

---

### Keputusan yang belum diambil

Token yang Tuan berikan ialah token `@TuahIntelligenceBot` — bot yang sama yang diundi Hermes
gateway (PID gateway `19168`). Ia **tidak** boleh diundi oleh dua proses. Pilihan:

1. **Kekalkan Hermes** sebagai otak Telegram (status sekarang). Guna skill `tuah-utus`. Tiada menu butang.
2. **UTUSAN mengambil alih** bot itu: matikan platform Telegram dalam Hermes, mulakan
   `start_utusan.bat`. Tuan mendapat menu dan 14 arahan, tetapi Hermes tidak lagi menjawab di Telegram
   (Warkah UTUSAN menggunakan DeepSeek, bukan alat Hermes).
3. **Bot kedua** (disyorkan): kedua-duanya berjalan serentak, tiada pertukaran.

## 7. Ujian

```bash
.venv/Scripts/python.exe -m pytest -q               # 58 ujian
.venv/Scripts/python.exe -m utusan.uji_langsung     # 13 semakan integrasi langsung
```

`uji_langsung` menggunakan penghala dan API sebenar tetapi transport Telegram palsu: ia mencipta
tugasan sebenar, memaparkan senarai, meminta perkenan, meluluskannya, memadam data ujian, dan
mendapat jawapan Warkah sebenar. **Tiada mesej dihantar ke Telegram.**
