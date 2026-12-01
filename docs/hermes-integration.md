# Integrasi Hermes — status sebenar dan laluan naik taraf

Dokumen ini menjawab satu soalan dengan tepat: **siapa yang berfikir apabila Tuan menulis dalam
Warkah?**

## 1. Keadaan sekarang (disahkan, bukan andaian)

```
Pelayar (Warkah) → FastAPI /api/warkah → backend/chat.py → https://api.deepseek.com/v1/chat/completions
```

| Soalan | Jawapan |
|---|---|
| Adakah Warkah bercakap terus dengan DeepSeek? | **Ya.** `backend/chat.py` membina permintaan `/chat/completions` serasi OpenAI. |
| Adakah Warkah melalui Hermes Agent? | **Tidak.** Hermes tidak berada dalam laluan permintaan. |
| Adakah ada penyesuai (adapter)? | Tidak. Hanya pemboleh ubah persekitaran `TUAH_LLM_BASE_URL`, `TUAH_LLM_MODEL`, `TUAH_LLM_API_KEY`. |
| Apa yang Warkah dapat daripada persona? | Prompt sistem dalam `backend/personality.py` (identiti TUAH, protokol bahasa, peribahasa disahkan, peraturan keras) + ringkasan konteks sebenar (masa MYT, tugasan terbuka, bilangan perkenan). |
| Apa yang Warkah **tidak** dapat? | Alat Hermes (terminal, fail, web, browser), skill, memori jangka panjang Hermes, kebolehan merancang berbilang langkah. |

Maksudnya: Warkah sekarang ialah **chatbot berpersona yang jujur**, bukan ejen. Ia tidak boleh
menjalankan alat, dan ia diminta (dalam prompt) supaya tidak mendakwa telah melakukannya.

## 2. Laluan integrasi yang disokong (tanpa menulis semula aplikasi)

Hermes menyediakan **API Server** serasi OpenAI. Disebut dalam dokumentasi rasmi:
<https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server>

```bash
# 1. Aktifkan dalam ~/.hermes/.env
API_SERVER_ENABLED=true
API_SERVER_KEY=<kunci-pilihan-anda>

# 2. Jalankan
hermes api-server        # (semak `hermes --help` untuk nama arahan tepat pada versi anda)
# Pendengar lalai: http://localhost:8642/v1
```

Kemudian dalam `tuah-ai/.env`:

```
TUAH_LLM_BASE_URL=http://localhost:8642/v1
TUAH_LLM_MODEL=hermes-agent
TUAH_LLM_API_KEY=<API_SERVER_KEY yang sama>
```

**Tiada perubahan kod diperlukan** — `backend/chat.py` sudah bercakap dalam protokol serasi OpenAI.
Selepas itu Warkah memperoleh alat, skill, memori dan penaakulan Hermes, sementara persona TUAH
kekal melalui prompt sistem yang dihantar oleh aplikasi.

### Kesan dan risiko yang mesti diterima

| Perkara | Kesan |
|---|---|
| Kelajuan | Hermes boleh menjalankan alat dahulu → jawapan lebih lambat daripada DeepSeek terus. Had masa klien ialah 90 s. |
| Kebenaran | Hermes boleh menjalankan alat pada mesin ini (terminal, fail). Polisi perkenan TUAH **tidak** automatik terpakai di dalam Hermes. |
| Kos | Permintaan menggunakan model yang dikonfigurasi untuk Hermes, bukan `TUAH_LLM_MODEL` DeepSeek. |
| Ketersediaan | Jika Hermes tidak berjalan, Warkah gagal — jadi ini patut diuji di samping laluan DeepSeek. |
| Log | Perbualan akan muncul dalam dua sistem (SQLite TUAH + sesi Hermes). |

## 3. Cadangan berperingkat (jangan lompat terus)

1. **Sekarang (selesai):** Warkah → DeepSeek, persona penuh, ralat dipetakan, audit direkod.
2. **Fasa 2:** Tambah suis dalam Istiadat: `penyedia_warkah = deepseek | hermes`. Simpan kedua-dua
   konfigurasi; uji kedua-dua laluan dengan satu ujian yang sama.
3. **Fasa 3:** Bila Hermes disahkan stabil, jadikan Hermes lalai dan kekalkan DeepSeek sebagai
   sandaran automatik apabila denyutan Hermes gagal.
4. **Fasa 4:** Pindahkan modul GERAK supaya keputusan pemilihan arahan dibuat oleh Hermes, manakala
   n8n kekal sebagai pelaksana deterministik.

Langkah 2 memerlukan perubahan pada `backend/chat.py` (memilih penyedia), `backend/main.py`
(keadaan kesihatan setiap penyedia) dan Istiadat (UI). Ia **tidak** dijalankan sekarang kerana
arahan asal: jangan mengubah seni bina sebelum perbualan asas dipulihkan — dan perbualan asas kini
dipulihkan.
