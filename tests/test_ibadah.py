"""Ujian modul Ibadah: waktu solat, kiblat dan doa.

Semua ujian menggunakan `httpx.MockTransport` — tiada panggilan rangkaian
sebenar, jadi keputusan stabil dan penyedia luar tidak dibebani. Bentuk
respons yang ditiru diambil daripada respons sebenar solat.my, AlAdhan dan
OpenDua pada Disember 2026.
"""
from __future__ import annotations

import time
from pathlib import Path

import httpx
import pytest

from backend import ibadah

AKAR = Path(__file__).resolve().parent.parent

SOLAT = "https://solat.my/api"
ALADHAN = "https://api.aladhan.com/v1"
OPENDUA = "https://api.opendua.org"


# --------------------------------------------------------------- perkakas
class Penyedia:
    """Transport tiruan yang merekod setiap URL yang diminta."""

    def __init__(self, peta: dict[str, object]) -> None:
        self.peta = peta
        self.panggilan: list[str] = []

    def __call__(self) -> httpx.AsyncClient:
        def pengendali(request: httpx.Request) -> httpx.Response:
            url = str(request.url)
            self.panggilan.append(url)
            for corak, jawapan in self.peta.items():
                if corak in url:
                    if isinstance(jawapan, Exception):
                        raise jawapan
                    status, data, headers = jawapan  # type: ignore[misc]
                    return httpx.Response(status, json=data, headers=headers or {})
            return httpx.Response(404, json={"error": "tidak dijumpai"})

        return httpx.AsyncClient(transport=httpx.MockTransport(pengendali))


@pytest.fixture(autouse=True)
def _bersih(monkeypatch):
    ibadah.kosongkan_cache()
    ibadah._baldi_opendua._token = ibadah.KAPASITI_TOKEN
    ibadah._baldi_opendua._kali = time.monotonic()
    yield
    ibadah.kosongkan_cache()


@pytest.fixture()
def penyedia(monkeypatch):
    def pasang(peta: dict[str, object]) -> Penyedia:
        p = Penyedia(peta)
        monkeypatch.setattr(ibadah, "_buat_klien", p)
        return p

    return pasang


LOKASI = [
    {"state": "Kuala Lumpur", "code": "WLY01", "location": "Kuala Lumpur", "latitude": "3.139003", "longitude": "101.686855"},
    {"state": "Putrajaya", "code": "WLY01", "location": "Putrajaya", "latitude": "2.926361", "longitude": "101.696445"},
    {"state": "Selangor", "code": "SGR01", "location": "Hulu Langat", "latitude": "3.113", "longitude": "101.815"},
]

HARIAN = {
    "prayerTime": [
        {
            "hijri": "1448-06-21",
            "date": "01-Dis-2026",
            "day": "Tuesday",
            "imsak": "05:42:00",
            "fajr": "05:52:00",
            "syuruk": "07:03:00",
            "dhuha": "07:28:00",
            "dhuhr": "13:05:00",
            "asr": "16:27:00",
            "maghrib": "19:02:00",
            "isha": "20:16:00",
        }
    ],
    "status": "OK!",
    "serverTime": "2026-12-01T12:00:00+08:00",
    "periodType": "today",
    "zone": "WLY01",
    "bearing": "292&#176; 31&#8242; 16&#8243;",
    "locations": LOKASI[:2],
}

DETECT = {"zone": "WLY01", "name": "Kuala Lumpur", "state": "Kuala Lumpur", "distanceKm": 0.4}

ENTRI = {
    "id": "entry-000001",
    "slug": "when-you-wake-up-1",
    "title": "Supplications for when you wake up (1 of 4)",
    "type": "invocation",
    "collectionId": "hisn-al-muslim",
    "chapterId": "chapter-000001",
    "sourceReference": "1",
    "tags": ["sleep-and-waking"],
    "references": [],
    "variations": [
        {
            "id": "standard",
            "steps": [
                {
                    "type": "recitation",
                    "items": [
                        {
                            "dua": {
                                "id": "dua-000001",
                                "arabic": "الْحَمْدُ للَّهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا، وَإِلَيْهِ النُّشُورُ",
                                "transliteration": "Al-ḥamdu li-llāhi alladhī aḥyānā baʿda mā amātanā, wa ilayhi an-nushūr",
                                "translation": "All praise is for Allah who gave us life after having taken it from us and unto Him is the resurrection.",
                                "references": [],
                            }
                        }
                    ],
                    "recordings": [
                        {"id": "recording-000001", "reciterId": "reciter-0001", "url": "https://audio.opendua.org/hisn/v0.0.2/OD-001.mp3", "durationSeconds": 16}
                    ],
                }
            ],
        }
    ],
}


# --------------------------------------------------------------- lokasi
def test_lokasi_dikumpul_mengikut_negeri(klien, penyedia):
    p = penyedia({f"{SOLAT}/locations": (200, LOKASI, {})})
    data = klien.get("/api/ibadah/lokasi").json()
    assert data["jumlah_zon"] == 2  # WLY01 dan SGR01
    wly = next(z for z in data["zon"] if z["kod"] == "WLY01")
    assert wly["lokasi"] == ["Kuala Lumpur", "Putrajaya"]
    assert wly["negeri"] == "Kuala Lumpur"
    assert [n["nama"] for n in data["negeri"]] == ["Kuala Lumpur", "Selangor"]
    assert data["sumber"]["data"] == "JAKIM e-Solat"
    assert len(p.panggilan) == 1


def test_lokasi_dicache(klien, penyedia):
    p = penyedia({f"{SOLAT}/locations": (200, LOKASI, {})})
    klien.get("/api/ibadah/lokasi")
    kedua = klien.get("/api/ibadah/lokasi").json()
    assert kedua["dari_cache"] is True
    assert len(p.panggilan) == 1


# ---------------------------------------------------------- waktu solat
def test_waktu_solat_dengan_gps(klien, penyedia):
    penyedia(
        {
            f"{SOLAT}/detect": (200, DETECT, {}),
            f"{SOLAT}/daily/": (200, HARIAN, {}),
        }
    )
    r = klien.get("/api/ibadah/waktu-solat", params={"latitude": 3.139, "longitude": 101.6869})
    assert r.status_code == 200
    data = r.json()
    assert data["zon"] == "WLY01" and data["mod"] == "gps"
    assert data["lokasi"] == "Kuala Lumpur" and data["negeri"] == "Kuala Lumpur"
    assert data["koordinat"] == {"lat": 3.139, "lon": 101.6869}
    assert data["tarikh"] == "2026-12-01"
    assert data["tarikh_paparan"] == "Selasa, 1 Disember 2026"
    nama = [s["nama"] for s in data["solat"]]
    assert nama == ["Subuh", "Syuruk", "Zohor", "Asar", "Maghrib", "Isyak"]
    syuruk = next(s for s in data["solat"] if s["nama"] == "Syuruk")
    assert syuruk["wajib"] is False
    assert all(s["wajib"] for s in data["solat"] if s["nama"] != "Syuruk")
    assert data["tambahan"]["imsak"]["masa"] == "05:42"
    assert data["seterusnya"]["nama"] in {"Subuh", "Zohor", "Asar", "Maghrib", "Isyak"}
    assert "baki_saat" in data["seterusnya"]


def test_waktu_solat_zon_manual_huruf_kecil(klien, penyedia):
    penyedia({f"{SOLAT}/daily/WLY01": (200, HARIAN, {})})
    data = klien.get("/api/ibadah/waktu-solat", params={"zon": "wly01"}).json()
    assert data["zon"] == "WLY01"
    assert data["mod"] == "zon"
    assert data["lokasi"] == "Kuala Lumpur"
    assert data["koordinat"] is None


def test_zon_tidak_dikenal_menghantar_mesej_penyedia(klien, penyedia):
    penyedia({f"{SOLAT}/daily/XXX99": (404, {"error": "Zon 'XXX99' tidak sah"}, {})})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "XXX99"})
    assert r.status_code == 404
    assert "tidak sah" in r.json()["detail"]["mesej"]
    assert r.json()["detail"]["cuba_lagi"] is False


def test_zon_format_salah_ditolak(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "KUALA LUMPUR"})
    assert r.status_code == 422
    assert "Kod zon tidak sah" in r.json()["detail"]["mesej"]


def test_lokasi_luar_malaysia_meminta_zon_manual(klien, penyedia):
    penyedia({f"{SOLAT}/detect": (422, {"error": "Location is outside Malaysia"}, {})})
    r = klien.get("/api/ibadah/waktu-solat", params={"latitude": 51.5, "longitude": -0.12})
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert "luar Malaysia" in detail["mesej"]
    assert "manual" in detail["mesej"]


def test_koordinat_tidak_lengkap(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/waktu-solat", params={"latitude": 3.1})
    assert r.status_code == 400
    assert "tidak lengkap" in r.json()["detail"]["mesej"]


def test_koordinat_di_luar_julat(klien, penyedia):
    penyedia({})
    for lat, lon in ((91, 101), (-91, 101), (3.1, 181), (3.1, -181)):
        r = klien.get("/api/ibadah/waktu-solat", params={"latitude": lat, "longitude": lon})
        assert r.status_code == 422, (lat, lon)
        assert "julat" in r.json()["detail"]["mesej"]


def test_koordinat_bukan_nombor(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/waktu-solat", params={"latitude": "abc", "longitude": "1"})
    assert r.status_code == 422  # FastAPI menolak sebelum sampai ke penyedia


# ------------------------------------------------------------- kegagalan
def test_had_masa_penyedia_504(klien, penyedia):
    penyedia({f"{SOLAT}/daily/": httpx.ReadTimeout("masa tamat")})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "WLY01"})
    assert r.status_code == 504
    assert "had masa" in r.json()["detail"]["mesej"]


def test_penyedia_gangguan_502(klien, penyedia):
    penyedia({f"{SOLAT}/daily/": (503, {"error": "down"}, {})})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "WLY01"})
    assert r.status_code == 502
    assert r.json()["detail"]["cuba_lagi"] is True


def test_429_dipetakan_kepada_503(klien, penyedia):
    penyedia({f"{OPENDUA}/v2/collections": (429, {"error": "slow down"}, {"Retry-After": "12"})})
    r = klien.get("/api/ibadah/doa/koleksi")
    assert r.status_code == 503
    assert r.json()["detail"]["retry_after"] == 12.0


def test_sambungan_gagal_dicuba_semula(klien, penyedia):
    p = penyedia({f"{SOLAT}/daily/": httpx.ConnectError("putus")})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "WLY01"})
    assert r.status_code == 502
    assert len(p.panggilan) == 2  # satu cubaan semula


def test_respons_tanpa_prayertime_ditolak(klien, penyedia):
    penyedia({f"{SOLAT}/daily/": (200, {"status": "OK!"}, {})})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "WLY01"})
    assert r.status_code == 502
    assert "prayerTime" in r.json()["detail"]["mesej"]


def test_tarikh_tidak_dapat_dibaca(klien, penyedia):
    rosak = {**HARIAN, "prayerTime": [{**HARIAN["prayerTime"][0], "date": "01-XX-2026"}]}
    penyedia({f"{SOLAT}/daily/": (200, rosak, {})})
    r = klien.get("/api/ibadah/waktu-solat", params={"zon": "WLY01"})
    assert r.status_code == 502
    assert "Tarikh" in r.json()["detail"]["mesej"]


# --------------------------------------------------------------- bulanan
def test_jadual_bulanan(klien, penyedia):
    penyedia(
        {
            f"{SOLAT}/monthly/WLY01/12": (
                200,
                {"prayerTime": HARIAN["prayerTime"] * 2, "zone": "WLY01"},
                {},
            )
        }
    )
    data = klien.get("/api/ibadah/waktu-solat/bulanan", params={"zon": "WLY01", "bulan": 12}).json()
    assert data["bulan"] == 12 and data["nama_bulan"] == "Disember"
    assert len(data["hari"]) == 2
    assert data["hari"][0]["subuh"] == "05:52"
    assert "tahun semasa" in data["nota"]


def test_bulanan_bulan_tidak_sah(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/waktu-solat/bulanan", params={"zon": "WLY01", "bulan": 13})
    assert r.status_code == 422


# ---------------------------------------------------------------- kiblat
def test_kiblat(klien, penyedia):
    p = penyedia(
        {f"{ALADHAN}/qibla/3.139000/101.686900": (200, {"code": 200, "status": "OK", "data": {"latitude": 3.139, "longitude": 101.6869, "direction": 292.5377222881698}}, {})}
    )
    data = klien.get("/api/ibadah/kiblat", params={"latitude": 3.139, "longitude": 101.6869}).json()
    assert data["arah"] == 292.538
    assert data["mata_angin"] == "Barat Laut"
    assert "Kaabah" in data["kaedah"]
    assert len(p.panggilan) == 1


def test_kiblat_koordinat_salah(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/kiblat", params={"latitude": 999, "longitude": 999})
    assert r.status_code == 422


def test_kiblat_arah_bukan_nombor(klien, penyedia):
    penyedia({f"{ALADHAN}/qibla/": (200, {"code": 200, "data": {"direction": "utara"}}, {})})
    r = klien.get("/api/ibadah/kiblat", params={"latitude": 3.1, "longitude": 101.6})
    assert r.status_code == 502


# ------------------------------------------------------------------- doa
def test_doa_koleksi(klien, penyedia):
    penyedia(
        {
            f"{OPENDUA}/v2/collections": (
                200,
                {"items": [{"id": "hisn-al-muslim", "title": "Hisn al-Muslim", "description": "Invocations", "chapterCount": 132, "entryCount": 267}]},
                {},
            )
        }
    )
    data = klien.get("/api/ibadah/doa/koleksi").json()
    assert data["koleksi"][0]["id"] == "hisn-al-muslim"
    assert data["sumber"]["nama"] == "OpenDua"
    assert data["sumber"]["lesen"].startswith("https://opendua.org/licence")


def test_doa_kategori(klien, penyedia):
    penyedia(
        {
            f"{OPENDUA}/v2/collections/hisn-al-muslim/chapters": (
                200,
                {"items": [{"id": "chapter-000001", "number": 1, "title": "Supplications for when you wake up", "entryCount": 4}]},
                {},
            )
        }
    )
    data = klien.get("/api/ibadah/doa/kategori/hisn-al-muslim").json()
    assert data["kategori"] == [
        {"id": "chapter-000001", "nombor": 1, "tajuk": "Supplications for when you wake up", "bilangan": 4}
    ]


def test_doa_entri_kategori_memelihara_teks_arab(klien, penyedia):
    penyedia(
        {
            f"{OPENDUA}/v2/collections/hisn-al-muslim/chapters/chapter-000001/entries": (
                200,
                {"items": [{"id": "entry-000001", "slug": "when-you-wake-up-1", "title": ENTRI["title"], "type": "invocation", "sourceReference": "1"}]},
                {},
            ),
            f"{OPENDUA}/v2/entries/entry-000001": (200, ENTRI, {}),
        }
    )
    data = klien.get("/api/ibadah/doa/kategori/hisn-al-muslim/chapter-000001").json()
    assert data["jumlah"] == 1 and data["lengkap"] is True
    entri = data["entri"][0]
    assert entri["sumber_rujukan"] == "1"
    assert entri["dua"][0]["arab"] == ENTRI["variations"][0]["steps"][0]["items"][0]["dua"]["arabic"]
    assert entri["dua"][0]["terjemahan"].startswith("All praise is for Allah")
    assert entri["audio"]["url"].endswith("OD-001.mp3")


def test_doa_entri_kategori_had_dan_mula(klien, penyedia):
    senarai = [
        {"id": f"entry-00000{i}", "title": f"Doa {i}", "type": "invocation", "sourceReference": str(i)}
        for i in range(1, 4)
    ]
    peta = {
        f"{OPENDUA}/v2/collections/hisn-al-muslim/chapters/chapter-000027/entries": (200, {"items": senarai}, {}),
    }
    for i in range(1, 4):
        peta[f"{OPENDUA}/v2/entries/entry-00000{i}"] = (200, {**ENTRI, "id": f"entry-00000{i}"}, {})
    penyedia(peta)
    data = klien.get(
        "/api/ibadah/doa/kategori/hisn-al-muslim/chapter-000027",
        params={"mula": 1, "had": 1},
    ).json()
    assert data["jumlah"] == 3
    assert len(data["entri"]) == 1
    assert data["entri"][0]["id"] == "entry-000002"
    assert data["lengkap"] is False


def test_doa_carian(klien, penyedia):
    penyedia(
        {
            f"{OPENDUA}/v2/search": (
                200,
                {"items": [{"id": "entry-000001", "title": ENTRI["title"], "type": "invocation", "match": {"field": "translation", "excerpt": "…wake up…"}}]},
                {},
            ),
            f"{OPENDUA}/v2/entries/entry-000001": (200, ENTRI, {}),
        }
    )
    data = klien.get("/api/ibadah/doa/carian", params={"q": "wake"}).json()
    assert data["pertanyaan"] == "wake"
    assert data["jumlah"] == 1
    assert data["entri"][0]["dua"][0]["transliterasi"].startswith("Al-ḥamdu")
    assert data["padanan"][0]["medan"] == "translation"


def test_doa_carian_terlalu_pendek(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/doa/carian", params={"q": "a"})
    assert r.status_code == 422
    assert "2 aksara" in r.json()["detail"]["mesej"]


def test_doa_id_tidak_sah(klien, penyedia):
    penyedia({})
    r = klien.get("/api/ibadah/doa/entri/..%2F..%2Fetc")
    assert r.status_code in (404, 422)


def test_doa_had_kadar_token(klien, penyedia):
    penyedia({f"{OPENDUA}/v2/collections": (200, {"items": []}, {})})
    ibadah._baldi_opendua._token = 0
    r = klien.get("/api/ibadah/doa/koleksi")
    assert r.status_code == 503
    assert "Had kadar" in r.json()["detail"]["mesej"]


def test_doa_entri_tanpa_dua_ditolak(klien, penyedia):
    penyedia({f"{OPENDUA}/v2/entries/entry-000001": (200, {**ENTRI, "variations": []}, {})})
    r = klien.get("/api/ibadah/doa/entri/entry-000001")
    assert r.status_code == 502
    assert "tiada teks doa" in r.json()["detail"]["mesej"]


def test_doa_tag(klien, penyedia):
    penyedia(
        {
            f"{OPENDUA}/v2/tags": (
                200,
                {"items": [{"id": "sleep-and-waking", "title": "Sleep and waking", "description": "…", "entryCount": 22}]},
                {},
            )
        }
    )
    data = klien.get("/api/ibadah/doa/tag").json()
    assert data["tag"][0]["id"] == "sleep-and-waking"
    assert data["tag"][0]["bilangan"] == 22


# --------------------------------------------------------------- identiti
def test_modul_ibadah_dalam_identiti(klien):
    modul = klien.get("/api/identiti").json()["modul"]
    ids = [m["id"] for m in modul]
    assert ids[-3:] == ["waktu-solat", "kiblat", "doa-doa"]
    assert all(m["status"] == "aktif" for m in modul if m["id"] in {"waktu-solat", "kiblat", "doa-doa"})


# ------------------------------------------------------- kontrak frontend
def test_frontend_mendaftar_tiga_pandangan_ibadah():
    js = (AKAR / "frontend" / "js" / "views.js").read_text(encoding="utf-8")
    for kunci in ('"waktu-solat": waktuSolat', "kiblat: kiblat", '"doa-doa": doaDoa'):
        assert kunci in js
    for laluan in (
        "/api/ibadah/waktu-solat",
        "/api/ibadah/waktu-solat/bulanan",
        "/api/ibadah/kiblat",
        "/api/ibadah/doa/koleksi",
        "/api/ibadah/doa/carian",
    ):
        assert laluan in js


def test_frontend_mengekalkan_teks_arab_dan_amaran_kompas_jujur():
    js = (AKAR / "frontend" / "js" / "views.js").read_text(encoding="utf-8")
    assert 'dir="rtl" lang="ar"' in js  # teks Arab tidak dicerminkan atau diubah
    assert "Ini bukan bacaan sensor peranti" in js  # kompas statik tidak berpura-pura
    assert "tuah.doa.simpanan" in js  # simpanan pada peranti, bukan pelayan
    assert "getCurrentPosition" in js


def test_nav_mempunyai_kumpulan_ibadah():
    js = (AKAR / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
    assert 'nama: "Ibadah"' in js
    assert '"waktu-solat", "kiblat", "doa-doa"' in js


def test_css_mempunyai_gaya_ibadah():
    css = (AKAR / "frontend" / "css" / "tuah.css").read_text(encoding="utf-8")
    for kelas in (".solat-baris", ".kompas-bekas", ".doa-arab", ".senarai-bab"):
        assert kelas in css
    assert '"Amiri"' in css  # fon Arab ditambah tanpa mengganti fon sedia ada


def test_css_memaksa_widget_natif_gelap():
    """Regresi: popup <select> Windows dilukis putih dengan teks gading.

    `color-scheme: dark` mesti ada pada :root (bukan hanya pada satu komponen)
    supaya semua popup natif — select, pemilih tarikh/masa, audio, autofill —
    kekal boleh dibaca pada tema gelap.
    """
    css = (AKAR / "frontend" / "css" / "tuah.css").read_text(encoding="utf-8")
    akar = css[css.index(":root {"): css.index("}", css.index(":root {"))]
    assert "color-scheme: dark" in akar
    assert "select option" in css and "background-color" in css
    assert "-webkit-autofill" in css
    assert "audio::-webkit-media-controls-panel" in css
