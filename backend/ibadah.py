"""Integrasi perkhidmatan Ibadah TUAH: Waktu Solat, Kiblat dan Doa-Doa.

Semua panggilan API luar diasingkan di sini supaya `backend/main.py` hanya
mendedahkan laluan HTTP. Tiga penyedia digunakan:

* **solat.my** (data JAKIM e-Solat) — waktu solat mengikut zon Malaysia.
* **api.aladhan.com** — bearing kiblat daripada koordinat.
* **api.opendua.org** — perpustakaan doa Hisn al-Muslim.

Prinsip yang dipegang: jika penyedia gagal, kita pulangkan ralat yang jujur.
Tiada data contoh, tiada koordinat rekaan dan tiada "berjaya" palsu.
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from typing import Any, Awaitable, Callable
from zoneinfo import ZoneInfo

import httpx

try:  # Windows tanpa pangkalan data IANA: +08 tetap betul untuk Malaysia
    ZON_MALAYSIA = ZoneInfo("Asia/Kuala_Lumpur")
except Exception:  # pragma: no cover - bergantung pada hos
    ZON_MALAYSIA = timezone(timedelta(hours=8))

SOLAT_BASE = "https://solat.my/api"
ALADHAN_BASE = "https://api.aladhan.com/v1"
OPENDUA_BASE = "https://api.opendua.org"

PENGGUNA_AGEN = "TUAH-AI/1.0 (modul Ibadah)"
# (connect, read, write, pool) — had masa sederhana: lebih lama daripada ini
# bermakna pengguna lebih baik melihat mesej ralat dan butang cuba semula.
MASA_TAMAT = httpx.Timeout(6.0, connect=6.0, read=10.0, write=6.0, pool=6.0)

SUMBER_SOLAT = {
    "nama": "solat.my",
    "data": "JAKIM e-Solat",
    "url": "https://solat.my",
    "nota": "Waktu solat rasmi Malaysia mengikut zon JAKIM.",
}
SUMBER_KIBLAT = {
    "nama": "AlAdhan",
    "data": "AlAdhan Qibla API",
    "url": "https://aladhan.com",
    "nota": "Bearing great-circle daripada koordinat ke Kaabah (21.4225°N, 39.8262°E).",
}
SUMBER_DOA = {
    "nama": "OpenDua",
    "data": "Hisn al-Muslim",
    "url": "https://opendua.org",
    "nota": "Teks Arab, transliterasi dan terjemahan dikekalkan seperti asal; lesen OpenDua Data Licence.",
    "lesen": "https://opendua.org/licence/data",
}

# Tempoh cache (saat). Data solat bertukar harian; teks doa hampir statik.
TTL_LOKASI = 24 * 3600
TTL_HARIAN = 3 * 3600
TTL_BULANAN = 12 * 3600
TTL_KIBLAT = 30 * 24 * 3600
TTL_KOLEKSI = 24 * 3600
TTL_KATEGORI = 6 * 3600
TTL_ENTRI = 7 * 24 * 3600
TTL_CARIAN = 30 * 60

HAD_CACHE = 512

# 60 permintaan/minit per IP ialah had OpenDua. Kita kekalkan baldi token yang
# lebih konservatif (40/minit) supaya penyemak imbas lain di hos yang sama
# tidak menolak kita ke 429.
KAPASITI_TOKEN = 40
TOKEN_SEMULA_SAAT = 40 / 60

NAMA_SOLAT_WAJIB = [
    ("fajr", "Subuh"),
    ("dhuhr", "Zohor"),
    ("asr", "Asar"),
    ("maghrib", "Maghrib"),
    ("isha", "Isyak"),
]

BULAN_MELAYU = {
    1: "Jan", 2: "Feb", 3: "Mac", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Ogos", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Dis",
}
BULAN_KE_NOMBOR = {nama.lower(): no for no, nama in BULAN_MELAYU.items()}
HARI_MELAYU = {
    "Monday": "Isnin", "Tuesday": "Selasa", "Wednesday": "Rabu",
    "Thursday": "Khamis", "Friday": "Jumaat", "Saturday": "Sabtu", "Sunday": "Ahad",
}
MATA_ANGIN = ["Utara", "Timur Laut", "Timur", "Tenggara", "Selatan", "Barat Daya", "Barat", "Barat Laut"]


# ------------------------------------------------------------------ ralat
class RalatIbadah(Exception):
    """Ralat yang telah dipetakan kepada status HTTP yang bermakna."""

    def __init__(
        self,
        mesej: str,
        kod: int = 502,
        *,
        sumber: str | None = None,
        butiran: str | None = None,
        cuba_lagi: bool = True,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(mesej)
        self.mesej = mesej
        self.kod = kod
        self.sumber = sumber
        self.butiran = butiran
        self.cuba_lagi = cuba_lagi
        self.retry_after = retry_after

    def ke_dict(self) -> dict:
        return {
            "mesej": self.mesej,
            "sumber": self.sumber,
            "butiran": self.butiran,
            "cuba_lagi": self.cuba_lagi,
            "retry_after": self.retry_after,
        }


# ------------------------------------------------------------------ cache
_cache: dict[str, tuple[float, Any]] = {}
_kunci_proses: dict[str, asyncio.Lock] = {}
_kunci_cache = asyncio.Lock()


def kosongkan_cache() -> None:
    """Kosongkan cache dalaman (digunakan oleh ujian dan butang muat semula)."""
    _cache.clear()


async def _cache_ambil(kunci: str) -> Any | None:
    async with _kunci_cache:
        rekod = _cache.get(kunci)
        if not rekod:
            return None
        luput, nilai = rekod
        if luput <= time.monotonic():
            _cache.pop(kunci, None)
            return None
        return nilai


async def _cache_simpan(kunci: str, nilai: Any, ttl: float) -> None:
    async with _kunci_cache:
        if len(_cache) >= HAD_CACHE:
            kini = time.monotonic()
            for k in [k for k, (luput, _) in _cache.items() if luput <= kini]:
                _cache.pop(k, None)
            while len(_cache) >= HAD_CACHE:  # buang yang paling hampir luput
                _cache.pop(min(_cache, key=lambda k: _cache[k][0]))
        _cache[kunci] = (time.monotonic() + ttl, nilai)


async def _bercache(kunci: str, ttl: float, penghasil: Callable[[], Awaitable[Any]]) -> tuple[Any, bool]:
    """Pulangkan (nilai, dari_cache) dengan single-flight supaya permintaan
    serentak untuk kunci yang sama tidak menghantar panggilan berganda."""
    nilai = await _cache_ambil(kunci)
    if nilai is not None:
        return nilai, True
    kunci_proses = _kunci_proses.get(kunci)
    if kunci_proses is None:
        kunci_proses = asyncio.Lock()
        _kunci_proses[kunci] = kunci_proses
    try:
        async with kunci_proses:
            nilai = await _cache_ambil(kunci)
            if nilai is not None:
                return nilai, True
            nilai = await penghasil()
            await _cache_simpan(kunci, nilai, ttl)
            return nilai, False
    finally:
        if not kunci_proses.locked():
            _kunci_proses.pop(kunci, None)


# ------------------------------------------------------------ baldi token
class BaldiToken:
    """Baldi token ringkas untuk menghormati had kadar penyedia."""

    def __init__(self, kapasiti: float, isi_semula_saat: float) -> None:
        self.kapasiti = kapasiti
        self.isi_semula = isi_semula_saat
        self._token = kapasiti
        self._kali = time.monotonic()
        self._kunci = asyncio.Lock()

    async def ambil(self) -> bool:
        async with self._kunci:
            kini = time.monotonic()
            self._token = min(self.kapasiti, self._token + (kini - self._kali) * self.isi_semula)
            self._kali = kini
            if self._token < 1:
                return False
            self._token -= 1
            return True


_baldi_opendua = BaldiToken(KAPASITI_TOKEN, TOKEN_SEMULA_SAAT)


# ------------------------------------------------------------------- HTTP
def _buat_klien() -> httpx.AsyncClient:
    """Klien HTTP lalai. Ujian menggantikan fungsi ini dengan MockTransport."""
    return httpx.AsyncClient(
        timeout=MASA_TAMAT,
        headers={"User-Agent": PENGGUNA_AGEN, "Accept": "application/json"},
        follow_redirects=True,
    )


async def _dapat_json(url: str, sumber: str) -> Any:
    """GET JSON dengan pemetaan ralat yang konsisten. Satu cubaan semula hanya
    untuk kegagalan sambungan (bukan had masa — itu lebih baik dilaporkan)."""
    cubaan = 0
    while True:
        cubaan += 1
        try:
            klien = _buat_klien()
            async with klien:
                jawab = await klien.get(url)
        except httpx.TimeoutException as exc:
            raise RalatIbadah(
                f"{sumber} tidak menjawab dalam had masa.",
                kod=504,
                sumber=sumber,
                butiran="Pelayan penyedia lambat atau rangkaian tersekat.",
            ) from exc
        except (httpx.ConnectError, httpx.ReadError) as exc:
            if cubaan < 2:
                await asyncio.sleep(0.4)
                continue
            raise RalatIbadah(
                f"Sambungan ke {sumber} gagal.",
                kod=502,
                sumber=sumber,
                butiran=str(exc) or type(exc).__name__,
            ) from exc
        except httpx.HTTPError as exc:
            raise RalatIbadah(
                f"Permintaan ke {sumber} gagal.",
                kod=502,
                sumber=sumber,
                butiran=type(exc).__name__,
            ) from exc
        break

    if jawab.status_code == 429:
        retry = jawab.headers.get("Retry-After")
        raise RalatIbadah(
            f"{sumber} sedang mengehadkan permintaan (429).",
            kod=503,
            sumber=sumber,
            butiran="Tunggu sebentar sebelum mencuba lagi.",
            retry_after=float(retry) if retry and retry.replace(".", "", 1).isdigit() else None,
        )
    if jawab.status_code in (400, 422):
        raise RalatIbadah(
            _mesej_penyedia(jawab) or f"{sumber} menolak permintaan ini.",
            kod=422,
            sumber=sumber,
            cuba_lagi=False,
        )
    if jawab.status_code == 404:
        raise RalatIbadah(
            _mesej_penyedia(jawab) or f"Sumber tidak dijumpai pada {sumber}.",
            kod=404,
            sumber=sumber,
            cuba_lagi=False,
        )
    if jawab.status_code >= 500:
        raise RalatIbadah(
            f"{sumber} mengalami gangguan sementara ({jawab.status_code}).",
            kod=502,
            sumber=sumber,
        )
    if jawab.status_code != 200:
        raise RalatIbadah(
            f"{sumber} memulangkan status {jawab.status_code}.",
            kod=502,
            sumber=sumber,
        )
    try:
        return jawab.json()
    except ValueError as exc:
        raise RalatIbadah(
            f"Respons {sumber} bukan JSON yang sah.",
            kod=502,
            sumber=sumber,
            butiran=type(exc).__name__,
        ) from exc


def _mesej_penyedia(jawab: httpx.Response) -> str | None:
    try:
        data = jawab.json()
    except ValueError:
        return None
    if isinstance(data, dict):
        ralat = data.get("error") or data.get("message")
        if isinstance(ralat, dict):
            return str(ralat.get("message") or ralat.get("code") or "") or None
        if ralat:
            return str(ralat)
    return None


def _sahkan(keadaan: bool, mesej: str, sumber: str) -> None:
    if not keadaan:
        raise RalatIbadah(mesej, kod=502, sumber=sumber, butiran="Struktur respons tidak seperti yang dijangka.")


# -------------------------------------------------------------- utiliti
def sahkan_koordinat(latitude: float | None, longitude: float | None) -> tuple[float, float]:
    """Koordinat mesti lengkap, terhingga dan dalam julat Bumi."""
    if latitude is None or longitude is None:
        raise RalatIbadah(
            "Koordinat tidak lengkap. Sertakan latitude dan longitude, atau pilih zon secara manual.",
            kod=400,
            cuba_lagi=False,
        )
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError) as exc:
        raise RalatIbadah("Koordinat mesti nombor.", kod=422, cuba_lagi=False) from exc
    if lat != lat or lon != lon or lat in (float("inf"), float("-inf")) or lon in (float("inf"), float("-inf")):
        raise RalatIbadah("Koordinat mesti nombor terhingga.", kod=422, cuba_lagi=False)
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise RalatIbadah(
            "Koordinat di luar julat yang sah (latitud -90..90, longitud -180..180).",
            kod=422,
            cuba_lagi=False,
        )
    return lat, lon


async def _ambil_solat(url: str) -> Any:
    return await _dapat_json(url, "solat.my")


async def _ambil_aladhan(url: str) -> Any:
    return await _dapat_json(url, "AlAdhan")


async def _ambil_opendua(url: str) -> Any:
    if not await _baldi_opendua.ambil():
        raise RalatIbadah(
            "Had kadar OpenDua dicapai untuk seminit ini.",
            kod=503,
            sumber="OpenDua",
            butiran="Kurangkan permintaan berturut-turut; data yang telah dimuatkan masih boleh dibaca.",
            retry_after=5,
        )
    return await _dapat_json(url, "OpenDua")


def _iso_daripada_melayu(teks: str) -> str | None:
    """'01-Dis-2026' -> '2026-12-01' (format solat.my)."""
    bahagian = (teks or "").split("-")
    if len(bahagian) != 3:
        return None
    hari, bulan, tahun = bahagian
    no_bulan = BULAN_KE_NOMBOR.get(bulan.lower())
    if not no_bulan or not hari.isdigit() or not tahun.isdigit():
        return None
    return f"{int(tahun):04d}-{no_bulan:02d}-{int(hari):02d}"


def _masa_hhmm(teks: str | None) -> str | None:
    """'05:52:00' -> '05:52'. Nilai tidak sah dikembalikan None."""
    if not teks or not isinstance(teks, str):
        return None
    bahagian = teks.split(":")
    if len(bahagian) < 2 or not bahagian[0].isdigit() or not bahagian[1].isdigit():
        return None
    jam, minit = int(bahagian[0]), int(bahagian[1])
    if not (0 <= jam <= 23 and 0 <= minit <= 59):
        return None
    return f"{jam:02d}:{minit:02d}"


def _masa_iso(tarikh_iso: str, hhmm: str) -> str:
    return f"{tarikh_iso}T{hhmm}:00+08:00"


def _ke_masa(tarikh_iso: str, hhmm: str) -> datetime:
    jam, minit = (int(x) for x in hhmm.split(":"))
    tahun, bulan, hari = (int(x) for x in tarikh_iso.split("-"))
    return datetime(tahun, bulan, hari, jam, minit, tzinfo=ZON_MALAYSIA)


def _hari_melayu(nama: str | None, tarikh_iso: str) -> str:
    if nama and nama in HARI_MELAYU:
        hari = HARI_MELAYU[nama]
    else:
        hari = HARI_MELAYU[datetime.fromisoformat(tarikh_iso).strftime("%A")]
    return f"{hari}, {int(tarikh_iso[8:10])} {_nama_bulan(int(tarikh_iso[5:7]))} {tarikh_iso[:4]}"


def _nama_bulan(no: int) -> str:
    return {
        1: "Januari", 2: "Februari", 3: "Mac", 4: "April", 5: "Mei", 6: "Jun",
        7: "Julai", 8: "Ogos", 9: "September", 10: "Oktober", 11: "November", 12: "Disember",
    }[no]


def _baris_harian(baris: dict, sumber: str) -> dict:
    _sahkan(isinstance(baris, dict), "Baris waktu solat bukan objek.", sumber)
    tarikh_iso = _iso_daripada_melayu(str(baris.get("date", "")))
    _sahkan(bool(tarikh_iso), "Tarikh waktu solat tidak dapat dibaca.", sumber)
    keluar = {"tarikh": tarikh_iso, "hijri": baris.get("hijri"), "hari": baris.get("day")}
    for kunci in ("imsak", "fajr", "syuruk", "dhuha", "dhuhr", "asr", "maghrib", "isha"):
        keluar[kunci] = _masa_hhmm(baris.get(kunci))
    _sahkan(keluar["fajr"] is not None, "Waktu Subuh tiada dalam respons.", sumber)
    return keluar


# ----------------------------------------------------------------- lokasi
async def lokasi() -> dict:
    """Senarai zon waktu solat Malaysia, dikumpul mengikut negeri."""

    async def muat() -> list[dict]:
        data = await _ambil_solat(f"{SOLAT_BASE}/locations")
        _sahkan(isinstance(data, list) and data, "Senarai lokasi kosong atau bukan senarai.", "solat.my")
        zon: dict[str, dict] = {}
        for item in data:
            if not isinstance(item, dict):
                continue
            kod = str(item.get("code") or "").strip().upper()
            nama = str(item.get("location") or "").strip()
            negeri = str(item.get("state") or "").strip()
            if not kod or not nama:
                continue
            rekod = zon.setdefault(
                kod,
                {"kod": kod, "negeri": negeri, "lokasi": [], "lat": None, "lon": None},
            )
            if nama not in rekod["lokasi"]:
                rekod["lokasi"].append(nama)
            if rekod["lat"] is None:
                try:
                    rekod["lat"] = round(float(item.get("latitude")), 6)
                    rekod["lon"] = round(float(item.get("longitude")), 6)
                except (TypeError, ValueError):
                    pass
        senarai = sorted(zon.values(), key=lambda z: (z["negeri"], z["kod"]))
        _sahkan(len(senarai) > 0, "Tiada zon sah dalam senarai lokasi.", "solat.my")
        return senarai

    senarai, dari_cache = await _bercache("solat:lokasi", TTL_LOKASI, muat)
    negeri: dict[str, list[str]] = {}
    for z in senarai:
        negeri.setdefault(z["negeri"], []).append(z["kod"])
    return {
        "sumber": SUMBER_SOLAT,
        "jumlah_zon": len(senarai),
        "negeri": [{"nama": n, "zon": k} for n, k in negeri.items()],
        "zon": senarai,
        "dari_cache": dari_cache,
    }


# ------------------------------------------------------------ waktu solat
async def _detect_zon(lat: float, lon: float) -> dict:
    kunci = f"solat:detect:{lat:.3f},{lon:.3f}"

    async def muat() -> dict:
        data = await _ambil_solat(f"{SOLAT_BASE}/detect?latitude={lat:.6f}&longitude={lon:.6f}")
        _sahkan(isinstance(data, dict) and data.get("zone"), "Zon tidak pulang oleh detect.", "solat.my")
        return data

    data, _ = await _bercache(kunci, TTL_LOKASI, muat)
    return data


async def _harian(zon: str) -> tuple[dict, dict]:
    async def muat() -> dict:
        data = await _ambil_solat(f"{SOLAT_BASE}/daily/{zon}")
        _sahkan(isinstance(data, dict), "Respons harian bukan objek.", "solat.my")
        waktu = data.get("prayerTime")
        _sahkan(isinstance(waktu, list) and len(waktu) > 0, "Respons harian tiada prayerTime.", "solat.my")
        baris = _baris_harian(waktu[0], "solat.my")
        return {
            "baris": baris,
            "zone": data.get("zone") or zon,
            "bearing": data.get("bearing"),
            "locations": data.get("locations") or [],
        }

    data, dari_cache = await _bercache(f"solat:harian:{zon}", TTL_HARIAN, muat)
    return data, dari_cache


async def _bulanan(zon: str, bulan: int) -> dict:
    async def muat() -> dict:
        data = await _ambil_solat(f"{SOLAT_BASE}/monthly/{zon}/{bulan}")
        _sahkan(isinstance(data, dict), "Respons bulanan bukan objek.", "solat.my")
        waktu = data.get("prayerTime")
        _sahkan(isinstance(waktu, list) and waktu, f"Tiada rekod bulanan untuk bulan {bulan}.", "solat.my")
        return {
            "bulan": bulan,
            "zone": data.get("zone") or zon,
            "baris": [_baris_harian(b, "solat.my") for b in waktu if isinstance(b, dict)],
        }

    data, _ = await _bercache(f"solat:bulanan:{zon}:{bulan}", TTL_BULANAN, muat)
    return data


def _susun_solat(baris: dict) -> list[dict]:
    senarai = [
        {"kunci": "fajr", "nama": "Subuh", "masa": baris.get("fajr"), "wajib": True},
        {"kunci": "syuruk", "nama": "Syuruk", "masa": baris.get("syuruk"), "wajib": False},
        {"kunci": "dhuhr", "nama": "Zohor", "masa": baris.get("dhuhr"), "wajib": True},
        {"kunci": "asr", "nama": "Asar", "masa": baris.get("asr"), "wajib": True},
        {"kunci": "maghrib", "nama": "Maghrib", "masa": baris.get("maghrib"), "wajib": True},
        {"kunci": "isha", "nama": "Isyak", "masa": baris.get("isha"), "wajib": True},
    ]
    for item in senarai:
        item["iso"] = _masa_iso(baris["tarikh"], item["masa"]) if item["masa"] else None
    return senarai


def _solat_kini(baris: dict, kini: datetime) -> dict | None:
    """Solat wajib terakhir yang sudah masuk — bukan tekaan antara muka."""
    lalu = None
    for kunci, nama in NAMA_SOLAT_WAJIB:
        masa = baris.get(kunci)
        if not masa:
            continue
        saat = _ke_masa(baris["tarikh"], masa)
        if saat <= kini:
            lalu = {
                "kunci": kunci,
                "nama": nama,
                "masa": masa,
                "iso": _masa_iso(baris["tarikh"], masa),
                "sejak_saat": int((kini - saat).total_seconds()),
            }
    return lalu


async def _seterusnya(zon: str, baris: dict, kini: datetime | None = None) -> dict:
    """Solat wajib seterusnya + kiraan detik, termasuk Subuh esok."""
    kini = kini or datetime.now(ZON_MALAYSIA)
    for kunci, nama in NAMA_SOLAT_WAJIB:
        masa = baris.get(kunci)
        if not masa:
            continue
        saat = _ke_masa(baris["tarikh"], masa)
        if saat > kini:
            return {
                "kunci": kunci,
                "nama": nama,
                "masa": masa,
                "iso": _masa_iso(baris["tarikh"], masa),
                "baki_saat": int((saat - kini).total_seconds()),
                "esok": False,
                "tarikh": baris["tarikh"],
            }
    # Semua solat hari ini sudah berlalu: cari Subuh esok daripada jadual bulanan.
    esok = datetime.fromisoformat(baris["tarikh"]).date() + timedelta(days=1)
    bulan = esok.month
    try:
        jadual = await _bulanan(zon, bulan)
    except RalatIbadah:
        jadual = {"baris": []}
    carian = next((b for b in jadual["baris"] if b["tarikh"] == esok.isoformat()), None)
    if not carian or not carian.get("fajr"):
        return {
            "kunci": "fajr", "nama": "Subuh", "masa": None, "iso": None,
            "baki_saat": None, "esok": True, "esok_tarikh": esok.isoformat(),
            "nota": "Jadual esok belum tersedia daripada solat.my.",
        }
    saat = _ke_masa(esok.isoformat(), carian["fajr"])
    return {
        "kunci": "fajr",
        "nama": "Subuh",
        "masa": carian["fajr"],
        "iso": _masa_iso(esok.isoformat(), carian["fajr"]),
        "baki_saat": int((saat - kini).total_seconds()),
        "esok": True,
        "esok_tarikh": esok.isoformat(),
        "tarikh": esok.isoformat(),
    }


async def waktu_solat(
    latitude: float | None = None,
    longitude: float | None = None,
    zon: str | None = None,
) -> dict:
    """Waktu solat hari ini. GPS digunakan untuk mengesan zon; jika tiada,
    zon manual (atau zon tersimpan) diperlukan."""
    zon_diminta = (zon or "").strip().upper() or None
    lat = lon = None
    jarak = None
    lokasi_nama = None
    negeri = None
    mod = "zon"

    if zon_diminta:
        if len(zon_diminta) != 5 or not zon_diminta[:3].isalpha() or not zon_diminta[3:].isdigit():
            raise RalatIbadah(
                "Kod zon tidak sah. Contoh yang betul: WLY01, SGR01, JHR02.",
                kod=422,
                cuba_lagi=False,
            )
    else:
        lat, lon = sahkan_koordinat(latitude, longitude)
        mod = "gps"
        try:
            detect = await _detect_zon(lat, lon)
        except RalatIbadah as exc:
            if exc.kod == 422:
                raise RalatIbadah(
                    "Lokasi ini di luar Malaysia, jadi tiada zon JAKIM. Sila pilih zon secara manual.",
                    kod=422,
                    sumber="solat.my",
                    butiran=exc.mesej,
                    cuba_lagi=False,
                ) from exc
            raise
        zon_diminta = str(detect["zone"]).strip().upper()
        lokasi_nama = detect.get("name")
        negeri = detect.get("state")
        try:
            jarak = round(float(detect.get("distanceKm")), 2)
        except (TypeError, ValueError):
            jarak = None

    data, dari_cache = await _harian(zon_diminta)
    baris = data["baris"]

    if mod == "zon":
        for item in data.get("locations") or []:
            if str(item.get("code", "")).upper() == zon_diminta:
                lokasi_nama = item.get("location")
                negeri = item.get("state")
                break

    kini = datetime.now(ZON_MALAYSIA)
    seterusnya = await _seterusnya(zon_diminta, baris, kini)
    solat = _susun_solat(baris)

    return {
        "sumber": SUMBER_SOLAT,
        "zon": zon_diminta,
        "mod": mod,
        "lokasi": lokasi_nama or zon_diminta,
        "negeri": negeri,
        "jarak_km": jarak,
        "koordinat": {"lat": lat, "lon": lon} if mod == "gps" else None,
        "tarikh": baris["tarikh"],
        "tarikh_paparan": _hari_melayu(baris.get("hari"), baris["tarikh"]),
        "hijri": baris.get("hijri"),
        "solat": solat,
        "tambahan": {
            "imsak": {"nama": "Imsak", "masa": baris.get("imsak")},
            "dhuha": {"nama": "Dhuha", "masa": baris.get("dhuha")},
        },
        "seterusnya": seterusnya,
        "kini": _solat_kini(baris, kini),
        "bearing_jakim": data.get("bearing"),
        "masa_pelayan": kini.isoformat(timespec="seconds"),
        "dari_cache": dari_cache,
        "nota": "Syuruk bukan solat fardu: ia menandakan berakhirnya waktu Subuh.",
    }


async def jadual_bulanan(zon: str, bulan: int | None = None) -> dict:
    zon = (zon or "").strip().upper()
    if len(zon) != 5 or not zon[:3].isalpha() or not zon[3:].isdigit():
        raise RalatIbadah("Kod zon tidak sah. Contoh: WLY01.", kod=422, cuba_lagi=False)
    bulan = bulan or datetime.now(ZON_MALAYSIA).month
    if not (1 <= bulan <= 12):
        raise RalatIbadah("Bulan mesti antara 1 dan 12.", kod=422, cuba_lagi=False)
    data = await _bulanan(zon, bulan)
    baris = data["baris"]
    return {
        "sumber": SUMBER_SOLAT,
        "zon": zon,
        "bulan": bulan,
        "nama_bulan": _nama_bulan(bulan),
        "tahun": int(baris[0]["tarikh"][:4]) if baris else datetime.now(ZON_MALAYSIA).year,
        "hari": [
            {
                "tarikh": b["tarikh"],
                "paparan": _hari_melayu(b.get("hari"), b["tarikh"]),
                "hijri": b.get("hijri"),
                "subuh": b.get("fajr"),
                "syuruk": b.get("syuruk"),
                "zohor": b.get("dhuhr"),
                "asar": b.get("asr"),
                "maghrib": b.get("maghrib"),
                "isyak": b.get("isha"),
            }
            for b in baris
        ],
        "nota": "solat.my hanya menyediakan jadual bulanan bagi tahun semasa.",
    }


# ----------------------------------------------------------------- kiblat
def _mata_angin(arah: float) -> str:
    return MATA_ANGIN[int((arah % 360) / 45 + 0.5) % 8]


async def kiblat(latitude: float | None, longitude: float | None) -> dict:
    lat, lon = sahkan_koordinat(latitude, longitude)
    kunci = f"kiblat:{lat:.5f},{lon:.5f}"

    async def muat() -> dict:
        data = await _ambil_aladhan(f"{ALADHAN_BASE}/qibla/{lat:.6f}/{lon:.6f}")
        _sahkan(isinstance(data, dict), "Respons kiblat bukan objek.", "AlAdhan")
        _sahkan(str(data.get("code")) == "200", f"AlAdhan memulangkan kod {data.get('code')}.", "AlAdhan")
        isi = data.get("data")
        _sahkan(isinstance(isi, dict), "Medan data kiblat tiada.", "AlAdhan")
        try:
            arah = float(isi.get("direction"))
        except (TypeError, ValueError) as exc:
            raise RalatIbadah("Bearing kiblat bukan nombor.", kod=502, sumber="AlAdhan") from exc
        if arah != arah or not (0 <= arah <= 360):
            raise RalatIbadah("Bearing kiblat di luar julat 0..360.", kod=502, sumber="AlAdhan")
        return {"arah": arah}

    data, dari_cache = await _bercache(kunci, TTL_KIBLAT, muat)
    arah = round(float(data["arah"]), 3)
    return {
        "sumber": SUMBER_KIBLAT,
        "koordinat": {"lat": lat, "lon": lon},
        "arah": arah,
        "mata_angin": _mata_angin(arah),
        "kaedah": "Bearing great-circle ke Kaabah (21.4225°N, 39.8262°E) daripada AlAdhan.",
        "dari_cache": dari_cache,
    }


# -------------------------------------------------------------------- doa
def _norm_entri(data: dict) -> dict:
    _sahkan(isinstance(data, dict) and data.get("id"), "Entri doa tanpa id.", "OpenDua")
    dua: list[dict] = []
    audio = None
    for variasi in data.get("variations") or []:
        for langkah in (variasi or {}).get("steps") or []:
            for item in (langkah or {}).get("items") or []:
                isi = (item or {}).get("dua") or {}
                if not (isi.get("arabic") or isi.get("translation")):
                    continue
                dua.append(
                    {
                        "id": isi.get("id"),
                        "arab": isi.get("arabic") or "",
                        "transliterasi": isi.get("transliteration") or "",
                        "terjemahan": isi.get("translation") or "",
                        "rujukan": isi.get("references") or [],
                    }
                )
            if audio is None:
                for rakaman in (langkah or {}).get("recordings") or []:
                    if rakaman and rakaman.get("url"):
                        audio = {"url": rakaman["url"], "saat": rakaman.get("durationSeconds")}
                        break

    arahan = [
        (langkah or {}).get("text")
        for variasi in data.get("variations") or []
        for langkah in (variasi or {}).get("steps") or []
        if (langkah or {}).get("type") == "instruction" and (langkah or {}).get("text")
    ]

    return {
        "id": data.get("id"),
        "slug": data.get("slug"),
        "tajuk": data.get("title") or "",
        "jenis": data.get("type"),
        "koleksi": data.get("collectionId"),
        "kategori": data.get("chapterId"),
        "sumber_rujukan": data.get("sourceReference"),
        "tag": data.get("tags") or [],
        "rujukan": data.get("references") or [],
        "arahan": arahan,
        "dua": dua,
        "audio": audio,
    }


async def _entri_penuh(entri_id: str) -> dict:
    async def muat() -> dict:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/entries/{entri_id}")
        return _norm_entri(data)

    data, _ = await _bercache(f"doa:entri:{entri_id}", TTL_ENTRI, muat)
    _sahkan(bool(data.get("dua")), f"Entri {entri_id} tiada teks doa.", "OpenDua")
    return data


async def _hidrasi(ringkas: list[dict], had: int) -> tuple[list[dict], list[str], bool]:
    """Ambil butiran penuh secara terkawal.

    Pulangkan (entri, id yang gagal, terpotong). `terpotong` benar apabila had
    kadar OpenDua dicapai di tengah jalan — kita pulangkan apa yang sudah ada
    daripada memalsukan kejayaan atau menggantung permintaan.
    """
    sasaran = ringkas[:had]
    semafor = asyncio.Semaphore(4)
    gagal: list[str] = []
    terpotong = False

    async def satu(item: dict) -> dict | None:
        nonlocal terpotong
        async with semafor:
            try:
                return await _entri_penuh(str(item.get("id")))
            except RalatIbadah as exc:
                if exc.kod == 503:
                    terpotong = True
                else:
                    gagal.append(str(item.get("id")))
                return None

    entri: list[dict] = []
    for item in await asyncio.gather(*(satu(i) for i in sasaran), return_exceptions=True):
        if isinstance(item, Exception) or item is None:
            continue
        entri.append(item)
    return entri, gagal, terpotong


async def doa_koleksi() -> dict:
    async def muat() -> list[dict]:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/collections")
        _sahkan(isinstance(data, dict) and isinstance(data.get("items"), list), "Senarai koleksi tidak sah.", "OpenDua")
        return data["items"]

    items, dari_cache = await _bercache("doa:koleksi", TTL_KOLEKSI, muat)
    return {
        "sumber": SUMBER_DOA,
        "koleksi": [
            {
                "id": k.get("id"),
                "tajuk": k.get("title"),
                "keterangan": k.get("description"),
                "bilangan_bab": k.get("chapterCount"),
                "bilangan_entri": k.get("entryCount"),
            }
            for k in items
            if isinstance(k, dict) and k.get("id")
        ],
        "dari_cache": dari_cache,
    }


async def doa_kategori(koleksi: str) -> dict:
    if not koleksi or not all(c.isalnum() or c in "-_" for c in koleksi):
        raise RalatIbadah("ID koleksi tidak sah.", kod=422, cuba_lagi=False)

    async def muat() -> list[dict]:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/collections/{koleksi}/chapters")
        _sahkan(isinstance(data, dict) and isinstance(data.get("items"), list), "Senarai bab tidak sah.", "OpenDua")
        return data["items"]

    items, dari_cache = await _bercache(f"doa:kategori:{koleksi}", TTL_KATEGORI, muat)
    return {
        "sumber": SUMBER_DOA,
        "koleksi": koleksi,
        "kategori": [
            {
                "id": k.get("id"),
                "nombor": k.get("number"),
                "tajuk": k.get("title"),
                "bilangan": k.get("entryCount"),
            }
            for k in items
            if isinstance(k, dict) and k.get("id")
        ],
        "dari_cache": dari_cache,
    }


async def doa_entri_kategori(koleksi: str, kategori: str, mula: int = 0, had: int = 12) -> dict:
    if not koleksi or not all(c.isalnum() or c in "-_" for c in koleksi):
        raise RalatIbadah("ID koleksi tidak sah.", kod=422, cuba_lagi=False)
    if not kategori or not all(c.isalnum() or c in "-_" for c in kategori):
        raise RalatIbadah("ID bab tidak sah.", kod=422, cuba_lagi=False)
    had = max(1, min(int(had), 24))
    mula = max(0, int(mula))

    async def muat_ringkas() -> list[dict]:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/collections/{koleksi}/chapters/{kategori}/entries")
        _sahkan(isinstance(data, dict) and isinstance(data.get("items"), list), "Senarai entri tidak sah.", "OpenDua")
        return data["items"]

    ringkas, _ = await _bercache(f"doa:senarai:{koleksi}:{kategori}", TTL_KATEGORI, muat_ringkas)
    jumlah = len(ringkas)
    hirisan = ringkas[mula : mula + had]
    entri, gagal, terpotong = await _hidrasi(hirisan, had)
    return {
        "sumber": SUMBER_DOA,
        "koleksi": koleksi,
        "kategori": kategori,
        "jumlah": jumlah,
        "mula": mula,
        "had": had,
        "entri": entri,
        "gagal": gagal,
        "had_kadar": terpotong,
        "lengkap": mula + len(hirisan) >= jumlah,
    }


async def doa_entri(entri: str) -> dict:
    if not entri or not all(c.isalnum() or c in "-_" for c in entri):
        raise RalatIbadah("ID entri tidak sah.", kod=422, cuba_lagi=False)
    return {"sumber": SUMBER_DOA, "entri": await _entri_penuh(entri)}


async def doa_carian(q: str, had: int = 10) -> dict:
    q = (q or "").strip()
    if len(q) < 2:
        raise RalatIbadah("Carian memerlukan sekurang-kurangnya 2 aksara.", kod=422, cuba_lagi=False)
    if len(q) > 80:
        raise RalatIbadah("Carian terlalu panjang (maksimum 80 aksara).", kod=422, cuba_lagi=False)
    had = max(1, min(int(had), 20))
    kunci = f"doa:carian:{q.lower()}:{had}"

    async def muat() -> dict:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/search?q={quote(q, safe='')}")
        _sahkan(isinstance(data, dict) and isinstance(data.get("items"), list), "Hasil carian tidak sah.", "OpenDua")
        ringkas = [i for i in data["items"] if isinstance(i, dict) and i.get("id")]
        entri, gagal, terpotong = await _hidrasi(ringkas, had)
        return {
            "jumlah": len(ringkas),
            "entri": entri,
            "gagal": gagal,
            "had_kadar": terpotong,
            "padanan": [
                {"id": i.get("id"), "medan": (i.get("match") or {}).get("field"), "petikan": (i.get("match") or {}).get("excerpt")}
                for i in ringkas[:had]
            ],
        }

    data, dari_cache = await _bercache(kunci, TTL_CARIAN, muat)
    return {"sumber": SUMBER_DOA, "pertanyaan": q, **data, "dari_cache": dari_cache}


async def doa_tag() -> dict:
    async def muat() -> list[dict]:
        data = await _ambil_opendua(f"{OPENDUA_BASE}/v2/tags")
        _sahkan(isinstance(data, dict) and isinstance(data.get("items"), list), "Senarai tag tidak sah.", "OpenDua")
        return data["items"]

    items, dari_cache = await _bercache("doa:tag", TTL_KOLEKSI, muat)
    return {
        "sumber": SUMBER_DOA,
        "tag": [
            {"id": t.get("id"), "tajuk": t.get("title"), "keterangan": t.get("description"), "bilangan": t.get("entryCount")}
            for t in items
            if isinstance(t, dict) and t.get("id")
        ],
        "dari_cache": dari_cache,
    }
