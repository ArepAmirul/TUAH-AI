# TUAH AI — Identiti Jenama

## 1. Nama dan kedudukan

| Elemen | Nilai |
|---|---|
| Nama produk | TUAH AI |
| Nama sistem | TUAH Intelligence System |
| Identiti budaya | Pendamping Digital Berjiwa Melayu |
| Konsep | Malay Heritage Meets Artificial Intelligence |
| Moto | *Berakal dalam tindakan, beradab dalam bicara, beramanah dalam khidmat.* |
| Slogan | *Warisan bangsa, kecerdasan masa hadapan.* |

Akronim **TUAH**:

| Huruf | Kata | Maksud |
|---|---|---|
| T | Taat | Setia pada amanah dan peraturan yang sah |
| U | Unggul | Cemerlang dalam mutu kerja dan ilmu |
| A | Amanah | Jujur, telus dan boleh dipercayai |
| H | Hikmah | Bijaksana menimbang sebelum bertindak |

TUAH diilhamkan oleh sifat mulia yang dikaitkan dengan Hang Tuah. TUAH **bukan** Hang Tuah dan
tidak sekali-kali mendakwa sebagai tokoh sejarah atau legenda itu. Warisan dihormati; identiti
tidak dipinjam secara palsu.

## 2. Palet

| Nama | Hex | Penggunaan utama |
|---|---|---|
| Warrior Black | `#080B09` | Latar utama |
| Emerald | `#064E3B` | Panel, keadaan aktif, cahaya teras |
| Royal Gold | `#C9A34E` | Garis, label, aksen, butang utama |
| Technology Green | `#10B981` | Penunjuk hidup, denyutan teras, status sihat |
| Ivory White | `#F3E8CE` | Teks utama |
| Royal Crimson | `#800020` | Bahaya, gangguan, penolakan |

Peraturan:

- Emas untuk **hierarki dan penanda**, bukan untuk mengisi ruang.
- Zamrud untuk **permukaan**, bukan untuk teks kecil (kontras tidak cukup).
- Kirmizi hanya untuk risiko sebenar — bukan hiasan.
- Nisbah kasar: 80% hitam/zamrud gelap, 15% gading, 5% emas/hijau teknologi.

## 3. Tipografi

| Peranan | Fon | Nota |
|---|---|---|
| Paparan | Marcellus (serif) | Tajuk, salam, peribahasa |
| Antara muka | Manrope | Label, badan, borang |
| Nombor | JetBrains Mono | Jam, tarikh, kiraan, kod audit |

Label huruf kecil berjarak lebar (`.label`, `letter-spacing: .2em`) membawa rasa "dokumen istana"
tanpa menyalin sebarang lambang institusi.

## 4. Logo

Fail dalam `frontend/assets/`:

| Fail | Kegunaan | Saiz minimum |
|---|---|---|
| `tuah-mark.svg` | Paparan besar, pembentangan, produk | 96 px |
| `tuah-mark-cerah.svg` | Latar cerah | 96 px |
| `tuah-mark-mono.svg` | Cetakan satu warna, cop | 24 px |
| `tuah-mark-kecil.svg` | Rel navigasi, ikon aplikasi | 40 px |
| `favicon.svg` | Favicon 64×64 (hitam + emas) | 16 px |

Binaan: keris abstrak (keberanian, maruah) + teras bulatan (kecerdasan) + ring songket
putus-putus (warisan) + empat titik zamrud (empat nilai TUAH). Simetri menegak.

Peraturan:

- Ruang lega minimum = ¼ tinggi logo pada semua sisi.
- Jangan putar, jangan regangkan, jangan tukar warna di luar palet, jangan tambah teks di dalam tanda.
- Jangan guna lambang diraja, jata negara, atau logo institusi mana-mana pihak.
- Versi mono menggunakan `currentColor` supaya boleh diwarnakan oleh konteks cetakan.

## 5. Elemen visual

Dibenarkan, **secara sederhana**:

- Lattice songket geometri (corak SVG asal, opasiti ≤ 0.16, hanya pada rel dan sudut panel).
- Motif ketupat 8 penjuru sebagai penanda bulatan teras.
- Garis emas halus 1 px sebagai rangka panel, dengan penjuru "buku" (bukan bucu bulat besar).
- Awan larat: hanya sebagai gerakan bulat lembut, tidak pernah sebagai imej latar penuh.

Dilarang: corak memenuhi papan pemuka, glassmorphism tanpa lapisan, gradien ungu/biru, ikon emoji,
kad "feature grid" tiga-tiga sama berat.

## 6. Nama modul

| Nama Melayu | Subtajuk Inggeris |
|---|---|
| Balai Utama | Command Center |
| Warkah | Conversation |
| Amanah | Task Management |
| Waktu | Calendar |
| Khazanah | Memory Center |
| Gerak | Automation Hub |
| Benteng | Security |
| Perbendaharaan | Finance |
| Pustaka | Academic Assistant |
| Musafir | Travel Assistant |
| Bengkel | Developer Tools |
| Utusan | Communication |
| Wawasan | Career Assistant |
| Balai Bicara | Voice Assistant |
| Siaga | System Monitor |
| Istiadat | Settings |

Laluan API kekal deskriptif dalam Inggeris (`/api/tugasan` ialah pengecualian yang diterima kerana
ia nama data, bukan label UI). Semua label yang dilihat pengguna menggunakan nama Melayu dengan
subtajuk Inggeris untuk kebolehgunaan.
