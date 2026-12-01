# GERAK — Enjin Automasi TUAH (n8n)

**Pembahagian tugas:** Hermes = **AKAL** (niat, pertimbangan, pemilihan alat). n8n = **GERAK**
(pelaksanaan deterministik, jadual, notifikasi). TUAH = **persona** yang menyampaikan hasil.

Dokumen ini mencatat apa yang **sebenarnya** dibina dan diuji, bukan rancangan.

---

## 1. Status workflow

| Kod | Nama | Status | Sebab |
|---|---|---|---|
| **GERAK-01** | Intelligent Command Router | **AKTIF & DIUJI** | Diterbitkan; token berfungsi; 5/5 denyutan hidup berjaya melalui aplikasi |
| GERAK-02 | Telegram Personal Assistant | **TERSEKAT** | Tiada kredensial Telegram pada instance (`list_credentials` = 1 rekod: DeepSeek sahaja) |
| GERAK-03 | Daily Morning Briefing | Boleh dibina | Bergantung pada GERAK-02 untuk penghantaran |
| GERAK-04 | Task & Reminder Management | Boleh dibina | Data table + polisi perkenan sudah ada |
| GERAK-05 | Gmail Intelligence | **TERSEKAT** | Tiada kredensial Gmail/OAuth |
| GERAK-06 | Google Calendar | **TERSEKAT** | Tiada kredensial Google Calendar/OAuth |
| GERAK-07 | Internship & Career Monitoring | Terhad | Perlukan sumber peluang kerja yang sah (API/suapan) |
| GERAK-08 | Personal Finance Monitoring | **TERSEKAT** | Perlukan penyedia harga berbayar/berkunci |
| GERAK-09 | Application Memory | Boleh dibina | Data table TUAH_* sudah wujud |
| GERAK-10 | Security, Approval & Audit | Separa | Audit insert sudah berjalan dalam GERAK-01 |

---

## 2. Seni bina

```
Pelayar TUAH (Balai Utama / Gerak)
      │  POST /api/gerak/arahan           (token tidak pernah sampai ke pelayar)
      ▼
backend/main.py ── polisi risiko ──► Benteng (perlu perkenan untuk arahan berisiko)
      │                                  │
      │ oto                              └─ giliran perkenan → diluluskan → diteruskan
      ▼
backend/gerak.py  ── HTTP POST + x-tuah-token ──►  n8n
                                                    /webhook/tuah/gerak-01
                                                      │
                             Terima Arahan (webhook, responseNode)
                                                      ▼
                             Ambil Konfigurasi (data table TUAH_Gerak_Konfigurasi)
                                                      ▼
                             Benteng - Sahkan & Fahami (Code: token, daftar arahan, sampul jawapan)
                                                      ▼
                             Halakan Jawapan (Switch: status == ok)
                                        ┌─────────────┴──────────────┐
                                   Jawab 200                    Jawab Ralat
                                        └─────────────┬──────────────┘
                                                      ▼
                                              Catat Audit (TUAH_Audit)
```

### Kenapa token dalam data table, bukan Header Auth?

n8n menyokong `authentication: headerAuth` pada nod webhook, tetapi ia memerlukan **kredensial**
(`httpHeaderAuth`) yang hanya boleh dicipta oleh manusia melalui UI. MCP n8n tidak menyediakan
alat mencipta kredensial. Jadi lapisan pertama menggunakan token yang disimpan dalam data table
`TUAH_Gerak_Konfigurasi` (baris `kunci = webhook_token`) dan disahkan dalam nod Code.

**Naik taraf yang disyorkan (defense in depth):** cipta kredensial *Header Auth* dalam UI n8n
(Header Name: `x-tuah-token`, Value: token yang sama), kemudian tukar nod webhook kepada
`authentication: headerAuth`. Nod Code boleh kekal sebagai lapisan kedua.

---

## 3. Kontrak (versi 1)

**Permintaan** — `POST https://n8n.demoappchat.com/webhook/tuah/gerak-01`

```http
Content-Type: application/json
x-tuah-token: <token>
```

```json
{ "command": "gerak.ping", "params": {}, "request_id": "tuah-ab12…", "source": "hermes-web" }
```

**Jawapan**

```json
{
  "ok": true, "kod": 200, "status": "ok",
  "command": "gerak.ping", "request_id": "tuah-ab12…",
  "workflow": "GERAK-01",
  "masa_myt": "1 Dis 2026, 2:00:32 PG MYT",
  "mesej": "Amanah telah disempurnakan.",
  "hasil": { "teras": "n8n", "autentikasi": "sah", "versi_kontrak": "1" },
  "log_id": "gerak01-1796061632405-eo65ep",
  "aktor": "hermes-web",
  "input_json": "{\"command\":\"gerak.ping\",\"params\":{…}}",
  "output_json": "{\"ok\":true,\"kod\":200,…}"
}
```

`input_json` dan `output_json` ditambah supaya setiap panggilan boleh diaudit semula:

| Medan | Kandungan |
|---|---|
| `input_json` | badan permintaan (JSON, potong 900 aksara) |
| `output_json` | sampul jawapan tanpa dua medan ini (JSON, potong 900 aksara) |

| Kod | Maksud | Bila |
|---|---|---|
| 200 | Berjaya | Arahan sah dan dilaksanakan |
| 400 | `arahan_kosong` | `command` tiada |
| 401 | `tidak_sah` | Header tiada atau token tidak sepadan |
| 404 | `arahan_tidak_dikenali` | Arahan bukan dalam daftar |
| 501 | `belum_dilaksanakan` | Arahan didaftar tetapi workflow sasarannya belum dibina |
| 503 | `belum_dikonfigurasi` | Token belum disimpan dalam data table |

Aplikasi TUAH memetakan kegagalan sambungan kepada **502** dan tamat masa kepada **504**
(“tidak dapat disahkan” — bukan “gagal”, kerana pelaksanaan mungkin sudah berlaku di n8n).

---

## 4. Arahan berdaftar

| Arahan | Risiko | Status |
|---|---|---|
| `gerak.ping` | auto | aktif |
| `gerak.senarai_arahan` | auto | aktif |
| `amanah.cipta` | perlu perkenan | belum |
| `taklimat.harian` | auto | belum |
| `notifikasi.hantar` | perlu perkenan | aktif (sendMessage terus; bukan webhook n8n) |
| `audit.senarai` | auto | belum |

**Menambah arahan baharu** memerlukan tiga tempat dikemas kini serentak:

1. `SENARAI` dalam nod Code *Benteng - Sahkan & Fahami* (n8n).
2. `ARAHAN` dalam `backend/gerak.py` (aplikasi) — termasuk `risiko`, yang menentukan sama ada
   Benteng meminta perkenan sebelum menghantar.
3. `tests/test_gerak.py` — ujian untuk laluan berjaya dan laluan ditolak.

---

## 5. Bukti pengesahan (bukan andaian)

| Semakan | Keputusan |
|---|---|
| `validate_workflow` | `valid: true`, `nodeCount: 7` |
| Pelaksanaan manual (dengan pin data) | 200 + audit baris 1; 401 + audit baris 2 |
| Webhook produksi, token betul | HTTP 200, `ok: true`, `autentikasi: sah` |
| Webhook produksi, tanpa token | HTTP 401, `status: tidak_sah` |
| Webhook produksi, arahan belum dibina | HTTP 501, `status: belum_dilaksanakan` |
| Aplikasi → n8n (`/api/gerak/arahan`) | 5/5 denyutan hidup HTTP 200, audit `ok` |
| Arahan berisiko (`notifikasi.hantar`) | `menunggu_perkenan`, Nadi → Menanti Perkenan |
| Ujian automatik | `67 passed` |

### GERAK-02 — notifikasi keluar

`notifikasi.hantar` menghantar mesej Telegram kepada Tuan melalui Bot API
(`sendMessage` sahaja, tiada `getUpdates`), jadi ia **tidak** menimbulkan konflik
pengundi dengan Hermes gateway atau UTUSAN.

Kredensial (dalam `tuah-ai/.env`, jangan dijejak ke git):

| Pemboleh ubah | Maksud |
|---|---|
| `TUAH_TELEGRAM_TOKEN` | token bot yang menghantar mesej |
| `TUAH_TELEGRAM_CHAT_ID` | chat Tuan (`529973951`) |

Tanpa kedua-duanya, arahan ini memulangkan **503** dengan mesej yang jelas dan
rekod `perkenan.gagal` dalam audit — ia tidak berpura-pura berjaya.
| Ujian automatik | `26 passed` |

---

## 6. Nota operasi

- **Menerbitkan/menyahaktifkan:** workflow kini *published*. Untuk menghentikan panggilan luar:
  `unpublish_workflow`, atau tukar token dalam data table + `.env`.
- **Putar token:** tulis nilai baharu pada baris `webhook_token` **dan** `TUAH_N8N_TOKEN` dalam
  `tuah-ai/.env`, kemudian mulakan semula pelayan.
- **Log audit:** data table `TUAH_Audit` (log_id, masa, workflow, command, status, butiran, aktor,
  **input**, **output**). Ditulis pada **setiap** panggilan, termasuk yang ditolak.
  `input` menyimpan badan permintaan dan `output` menyimpan sampul jawapan — kedua-duanya JSON
  potong 900 aksara, dijana dalam nod Code dan dipetakan oleh *Catat Audit*. Baris yang dicipta
  sebelum versi ini tidak mempunyai nilai bagi dua lajur tersebut.
- **Kegagalan sementara:** semasa ujian, satu siri permintaan mengalami tamat masa TLS ~20 s
  walaupun n8n memprosesnya. Arahan baca sahaja (`gerak.ping`, `gerak.senarai_arahan`) diulang
  sekali secara automatik; arahan yang mengubah data **tidak** diulang.
- **Had kadar MCP:** alat n8n MCP dihadkan (~100 panggilan / 150 s). Bina workflow satu demi satu.

---

## 7. Fail berkaitan

| Fail | Isi |
|---|---|
| `gerak/workflows/gerak-01.router.workflow.ts` | Sumber SDK n8n untuk GERAK-01 (boleh dijalankan semula melalui `create_workflow_from_code`) |
| `backend/gerak.py` | Klien HTTP, daftar arahan, pemetaan ralat |
| `backend/policy.py` | `gerak.arahan` → `perlu_perkenan` + pelaksana |
| `frontend/js/views.js` (modul Gerak) | Status sambungan, senarai arahan, hasil pelaksanaan |
| `tests/test_gerak.py` | 10 ujian klien + polisi |
| Data tables n8n | `TUAH_Gerak_Konfigurasi`, `TUAH_Audit` |
| Workflow n8n | `GERAK-01 Intelligent Command Router` — id `pcZV8FawnStfa4IJ`, folder `GERAK - TUAH Automation` (`yt9xdHzHMBuLvN5X`) |
