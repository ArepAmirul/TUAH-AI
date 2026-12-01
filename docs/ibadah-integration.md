# Integrasi Ibadah — Waktu Solat, Kiblat dan Doa-Doa

Dokumen ini merekodkan seni bina, keputusan integrasi dan had sebenar tiga modul
Ibadah dalam TUAH AI. Ia ditulis berdasarkan respons **sebenar** penyedia pada
1 Disember 2026, bukan andaian daripada dokumentasi.

---

## 1. Ringkasan

| Modul | Penyedia | Data | Cache pelayan |
|---|---|---|---|
| Waktu Solat | `solat.my/api` | Waktu solat JAKIM e-Solat mengikut zon | 3 jam (harian), 12 jam (bulanan), 24 jam (zon) |
| Kiblat | `api.aladhan.com/v1` | Bearing great-circle ke Kaabah | 30 hari |
| Doa-Doa | `api.opendua.org/v2` | Hisn al-Muslim (267 entri) | 7 hari (entri), 6 jam (bab), 30 minit (carian) |

Semua panggilan keluar diasingkan dalam [`backend/ibadah.py`](../backend/ibadah.py).
`backend/main.py` hanya mendedahkan laluan HTTP dan memetakan ralat.

Prinsip yang dipegang sepanjang integrasi:

> Jika TUAH tidak dapat mengesahkan sesuatu, TUAH berkata demikian.

Tiada waktu solat contoh, tiada koordinat rekaan, tiada teks doa yang ditulis
semula dan tiada "kompas langsung" palsu apabila sensor tidak tersedia.

---

## 2. Bentuk respons penyedia (disahkan langsung)

### 2.1 solat.my

```
GET https://solat.my/api/locations
→ [{"state":"Johor","code":"JHR01","location":"Pulau Aur",
    "latitude":"2.444152","longitude":"104.524746"}, …]   (219 lokasi, 60 zon)

GET https://solat.my/api/detect?latitude=3.1390&longitude=101.6869
→ {"zone":"WLY01","name":"Kuala Lumpur","state":"Kuala Lumpur","distanceKm":0.0}

GET https://solat.my/api/daily/WLY01
→ {"prayerTime":[{"hijri":"1448-06-21","date":"01-Dis-2026","day":"Tuesday",
    "imsak":"05:42:00","fajr":"05:52:00","syuruk":"07:03:00","dhuha":"07:28:00",
    "dhuhr":"13:05:00","asr":"16:27:00","maghrib":"19:02:00","isha":"20:16:00"}],
   "status":"OK!","serverTime":"2026-12-01T12:16:53+08:00","zone":"WLY01",
   "bearing":"292&#176; 31&#8242; 16&#8243;","locations":[…]}

GET https://solat.my/api/monthly/WLY01/12
→ {"prayerTime":[ … 31 baris … ], "periodType":"month"}
```

Perkara yang ditemui semasa integrasi:

- Parameter `?date=` pada `/daily` **diabaikan** — ia sentiasa memulangkan hari ini.
  Oleh itu Subuh esok diambil daripada `/monthly` apabila semua solat hari ini
  sudah berlalu.
- `/monthly/{zon}/{bulan}` hanya menyokong **tahun semasa**; `/monthly/{zon}/{bulan}/{tahun}`
  memulangkan 404 HTML dan `/yearly/{zon}/2025` memulangkan `"status":"NO_RECORD!"`.
- Zon tidak sah → HTTP 404 `{"error":"Zon 'XXX99' tidak sah"}`.
- Koordinat di luar Malaysia → HTTP 422 `{"error":"Location is outside Malaysia"}`.
- `bearing` mengandungi entiti HTML (`&#176;`) — dipaparkan sebagai rujukan mentah
  sahaja; bearing kiblat yang digunakan oleh TUAH datang daripada AlAdhan.

### 2.2 AlAdhan

```
GET https://api.aladhan.com/v1/qibla/3.1390/101.6869
→ {"code":200,"status":"OK",
   "data":{"latitude":3.139,"longitude":101.6869,"direction":292.5377222881698}}
```

- AlAdhan **tidak menolak** koordinat tidak sah (`/qibla/999/999` memulangkan 200).
  Oleh itu koordinat disahkan dalam TUAH sebelum panggilan dibuat.
- Had kadar: 12 permintaan/saat (`RateLimit-Limit`), jauh melebihi keperluan.
- Bearing 292.54° untuk Kuala Lumpur disahkan sepadan dengan rujukan kompas biasa.

### 2.3 OpenDua

```
GET https://api.opendua.org/v2
→ {"apiVersion":"2.0.0","dataVersion":"0.0.4","counts":{"collections":1,
   "chapters":132,"entries":267,"duas":262,"recordings":249}, …}

GET /v2/collections
→ {"items":[{"id":"hisn-al-muslim","title":"Hisn al-Muslim",
   "chapterCount":132,"entryCount":267}]}

GET /v2/collections/hisn-al-muslim/chapters
→ {"items":[{"id":"chapter-000001","number":1,
   "title":"Supplications for when you wake up","entryCount":4}, …]}

GET /v2/collections/hisn-al-muslim/chapters/chapter-000001/entries
→ {"items":[{"id":"entry-000001","slug":"when-you-wake-up-1","title":"…",
   "type":"invocation","sourceReference":"1"}, …]}      ← tanpa teks doa

GET /v2/entries/entry-000001
→ {"id":"entry-000001","sourceReference":"1","tags":["sleep-and-waking"],
   "references":[],
   "variations":[{"id":"standard","steps":[
      {"type":"recitation","items":[{"dua":{
          "id":"dua-000001","arabic":"الْحَمْدُ …","transliteration":"Al-ḥamdu …",
          "translation":"All praise is for Allah …","references":[]}}],
       "recordings":[{"url":"https://audio.opendua.org/…/OD-001.mp3",
                      "durationSeconds":16}]}]}]}
```

Perkara penting:

- **ID bab ialah slug** (`chapter-000001`), bukan nombor `1`. Meminta `/chapters/1`
  memulangkan `chapter_not_found`.
- Senarai entri **tidak mengandungi teks doa**; teks hanya ada pada `/v2/entries/{id}`.
  Ini bermakna setiap bab memerlukan 1 + N permintaan.
- Sesetengah entri mempunyai langkah `instruction` (teks arahan) sebelum `recitation`;
  kedua-duanya dipaparkan, dengan `arahan` berasingan daripada `dua`.
- `references` dan darjat kesahihan selalunya kosong. TUAH **tidak mengisi** ruang itu.
- Tiada parameter bahasa Melayu; teks sumber dalam bahasa Inggeris/Arab dipaparkan
  seperti asal. TUAH tidak menterjemah semula.
- User-Agent `Python-urllib/3.x` ditolak dengan 403 oleh Cloudflare; TUAH menghantar
  `User-Agent: TUAH-AI/1.0 (modul Ibadah)`.
- Had 60 permintaan/minit per IP (dokumentasi). TUAH menggunakan baldi token 40/minit.

---

## 3. Laluan API TUAH

| Laluan | Parameter | Keterangan |
|---|---|---|
| `GET /api/ibadah/lokasi` | — | 60 zon JAKIM, dikumpul mengikut negeri |
| `GET /api/ibadah/waktu-solat` | `latitude`,`longitude` **atau** `zon`; `segarkan=1` | Waktu hari ini + solat seterusnya + baki saat |
| `GET /api/ibadah/waktu-solat/bulanan` | `zon`, `bulan` 1–12 | Jadual sebulan tahun semasa |
| `GET /api/ibadah/kiblat` | `latitude`, `longitude` | Bearing 0–360° + mata angin |
| `GET /api/ibadah/doa/koleksi` | — | Senarai koleksi OpenDua |
| `GET /api/ibadah/doa/kategori/{koleksi}` | — | Senarai bab (132) |
| `GET /api/ibadah/doa/kategori/{koleksi}/{kategori}` | `mula`, `had` (1–24) | Entri bab, teks penuh |
| `GET /api/ibadah/doa/entri/{entri}` | — | Satu entri |
| `GET /api/ibadah/doa/carian` | `q` (≥2 aksara), `had` | Carian + hidrasi teks |
| `GET /api/ibadah/doa/tag` | — | Tag koleksi (belum digunakan dalam UI) |

### Bentuk ralat

Semua ralat penyedia dipetakan kepada satu bentuk:

```json
{"detail": {
  "mesej": "solat.my tidak menjawab dalam had masa.",
  "sumber": "solat.my",
  "butiran": "Pelayan penyedia lambat atau rangkaian tersekat.",
  "cuba_lagi": true,
  "retry_after": null
}}
```

| Keadaan | Status TUAH |
|---|---|
| Koordinat tiada / tidak lengkap | 400 |
| Koordinat di luar julat, zon salah format, carian terlalu pendek | 422 |
| Lokasi di luar Malaysia | 422 + arahan pilih zon manual |
| Zon tidak dijumpai (404 penyedia) | 404 dengan mesej penyedia |
| Had masa penyedia | 504 |
| Penyedia 5xx / JSON rosak / struktur tidak dijangka | 502 |
| Had kadar (429 penyedia atau baldi token) | 503 + `retry_after` |

Tiada respons "berjaya" palsu dihasilkan dalam mana-mana cabang ralat.

---

## 4. Cache dan had kadar

Cache dalam ingatan (bukan SQLite, bukan cakera) dengan kunci eksplisit:

```
solat:lokasi
solat:detect:{lat:.3f},{lon:.3f}
solat:harian:{zon}
solat:bulanan:{zon}:{bulan}
kiblat:{lat:.5f},{lon:.5f}
doa:koleksi
doa:kategori:{koleksi}
doa:senarai:{koleksi}:{kategori}
doa:entri:{id}
doa:carian:{q}:{had}
doa:tag
```

- Maksimum 512 entri; entri luput dibuang dahulu, kemudian yang paling hampir luput.
- **Single-flight**: permintaan serentak untuk kunci yang sama hanya menghantar satu
  panggilan hulu.
- Setiap respons menyertakan `dari_cache: true|false` supaya antara muka (dan ujian)
  boleh mengesahkan cache benar-benar berfungsi.
- Butang **Segarkan** menghantar `segarkan=1` yang mengosongkan cache sebelum memuat
  semula — pengguna tidak terperangkap dengan data 3 jam.
- Koordinat pengguna **tidak** disimpan pada pelayan. Ia hanya hidup dalam
  `sessionStorage` pelayar (30 minit) dan dihantar sebagai parameter setiap permintaan.
- OpenDua: baldi token 40/minit (lebih rendah daripada 60/minit dokumentasi). Apabila
  token habis di tengah hidrasi bab, TUAH memulangkan entri yang sudah diperoleh dan
  menandakan `had_kadar: true`; antara muka memaparkan notis jujur, bukan bab kosong.

---

## 5. Keputusan antara muka

### Waktu Solat

- GPS diminta **sekali** setiap sesi. Selepas ditolak, TUAH tidak mengulangi permintaan;
  ia memaparkan pemilih 60 zon JAKIM (dikumpul mengikut negeri).
- Zon manual disimpan dalam `localStorage` dan mengatasi GPS sehingga pengguna menekan
  "Kesan lokasi GPS" (yang membersihkan zon).
- Kuala Lumpur bukan lokasi kekal. Tanpa GPS dan tanpa zon, skrin hanya memaparkan
  pemilih zon — tiada waktu contoh.
- `Syuruk` ditanda **bukan fardu** dan dipisahkan secara visual daripada lima solat wajib.
- "Sedang berlangsung" datang daripada pelayan (`kini`), bukan tekaan pelayar.
- Kiraan detik berjalan daripada `seterusnya.baki_saat` yang dihantar pelayan, kemudian
  memuat semula pandangan apabila sampai sifar supaya solat seterusnya dikira semula.
- Jadual bulanan dimuatkan atas permintaan dan menandakan baris hari ini.

### Kiblat

- Bearing dikira daripada koordinat sebenar (AlAdhan). Jika hanya zon diketahui, TUAH
  menggunakan **pusat zon** dan melabelkannya sebagai anggaran.
- Rose kompas berputar mengikut `DeviceOrientation` apabila bacaan benar-benar diterima.
  Jarum kiblat dilukis pada bearing di dalam rose, jadi ia bertemu penunjuk atas apabila
  peranti menghala ke kiblat.
- iOS: butang "Aktifkan kompas sensor" memanggil `DeviceOrientationEvent.requestPermission()`
  daripada klik pengguna (syarat Safari).
- Jika tiada bacaan dalam 2.5 saat, TUAH menyatakan dengan jelas bahawa kad itu **statik**
  dan bukan bacaan sensor. Ia tidak beranimasi untuk meniru kompas hidup.
- Kalibrasi (gerakan angka 8, jauhkan logam) dipaparkan sebagai arahan, bukan hiasan.

### Doa-Doa

- Teks Arab dipaparkan dengan `dir="rtl" lang="ar"` dan fon Amiri (fallback Naskh/Georgia).
  TUAH tidak mengubah satu huruf pun daripada `arabic` yang diterima.
- Transliterasi dan terjemahan asal dikekalkan; tiada terjemahan baharu dicipta.
- Nombor rujukan (`sourceReference`) dan tag dipaparkan seperti dalam sumber. Tiada darjat
  kesahihan direka apabila `references` kosong.
- Carian menggunakan `/v2/search`, kemudian menghidrasi teks penuh (maksimum 10 hasil).
- Bab dengan lebih 8 entri memaparkan butang "Muat lagi" (halaman 8) supaya setiap
  permintaan kekal dalam bajet had kadar.
- Simpanan doa menggunakan `localStorage` (`tuah.doa.simpanan`), bukan pelayan. Tab
  "Simpanan" membaca semula daripada storan itu.
- Salin membina teks Arab + transliterasi + terjemahan + sumber, dengan fallback
  `execCommand` apabila `navigator.clipboard` disekat.
- Keadaan memuat (rangka skeleton), ralat (dengan butang cuba lagi), kosong dan had kadar
  semuanya dipaparkan secara eksplisit.
- Atribusi OpenDua + lesen data dipaparkan dalam panel "Sumber & Lesen".

---

## 6. Privasi dan keselamatan

- Tiada kunci API diperlukan untuk ketiga-tiga penyedia.
- Tiada kredensial baharu dalam `.env`; `.env.example` tidak berubah.
- Koordinat tidak ditulis ke SQLite, log audit atau mana-mana fail. Ia hanya melalui
  parameter pertanyaan ke pelayan TUAH, kemudian ke penyedia.
- Semua input pengguna (zon, id koleksi, id bab, carian) disahkan sebelum digunakan
  dalam URL; id hanya menerima `[A-Za-z0-9_-]`.
- `segarkan=1` mengosongkan cache global — ia tidak membenarkan pengguna memilih URL
  hulu sewenang-wenangnya.

---

## 7. Had yang diketahui

1. **Tahun jadual bulanan**: solat.my hanya menyediakan tahun semasa. Tiada pelayaran
   tahun lalu/depan.
2. **Subuh esok** diambil daripada jadual bulanan. Pada 31 Disember, jadual Januari
   tahun berikutnya belum wujud, jadi kiraan detik dipaparkan sebagai tidak tersedia
   sehingga hari berganti.
3. **Kompas sensor** bergantung pada perkakasan dan kebenaran pelayar. Desktop dan
   kebanyakan pelayar tanpa sensor akan kekal statik — ini dinyatakan, bukan disamarkan.
4. **Ketepatan zon pusat**: arah kiblat berubah ~0.5° setiap 50 km. Pemilih zon hanya
   anggaran apabila GPS tiada.
5. **Bahasa kandungan**: OpenDua menyediakan teks Arab, transliterasi dan terjemahan
   Inggeris. TUAH tidak menterjemah semula ke Bahasa Melayu.
6. **Had kadar OpenDua** boleh menyebabkan sebahagian bab dimuatkan separa
   (`had_kadar: true`). Muat semula selepas seminit akan melengkapkannya.
7. **Gema cache**: data solat boleh ketinggalan sehingga 3 jam melainkan `segarkan=1`
   digunakan. Waktu solat JAKIM sendiri jarang berubah dalam tempoh itu.

---

## 8. Ujian

`tests/test_ibadah.py` (38 ujian) menggunakan `httpx.MockTransport`, jadi tiada
panggilan rangkaian sebenar:

- pengumpulan zon mengikut negeri, cache, dan `dari_cache`;
- laluan GPS (detect → daily) dan laluan zon manual (huruf kecil → huruf besar);
- koordinat hilang, bukan nombor, di luar julat, dan lokasi di luar Malaysia;
- had masa (504), gangguan 5xx (502), 429 (503 + `retry_after`), cubaan semula
  sambungan, JSON/struktur tidak sah, tarikh tidak dapat dibaca;
- jadual bulanan dan bulan tidak sah;
- kiblat: bearing, mata angin, koordinat salah, `direction` bukan nombor;
- doa: koleksi, bab, hidrasi entri, pemeliharaan teks Arab, halaman `mula`/`had`,
  carian, id tidak sah, had token, entri tanpa teks;
- kontrak frontend: tiga pandangan didaftarkan, `dir="rtl"`, amaran kompas statik,
  storan simpanan, kumpulan nav Ibadah, kelas CSS.

Pengesahan manual dalam pelayar (Chrome, 1440×1000 dan 390×844):

| Senario | Keputusan |
|---|---|
| GPS dibenarkan (KL) | Zon WLY01, 6 waktu, kiraan detik berjalan |
| GPS ditolak | Pemilih zon, tiada waktu contoh |
| Zon manual JHR02 | Kota Tinggi, waktu Johor, kekal selepas muat semula |
| Butang Segarkan | Data dimuat semula daripada solat.my |
| Jadual bulanan | 31 baris, hari ini ditanda |
| Kompas (desktop) | Rose statik + amaran jelas, bearing 292.54° |
| Doa bab 1 / bab 27 | 4 / 24 entri, "Muat lagi" berfungsi |
| Carian "sleep" | 20 padanan, 10 dipaparkan |
| Simpanan | Disimpan dalam localStorage, tab Simpanan memaparkan semula |
| Konsol pelayar | Tiada ralat |
