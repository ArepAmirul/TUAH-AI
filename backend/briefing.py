"""Taklimat Wawasan — taklimat harian.

Hanya melaporkan maklumat yang benar-benar diambil daripada sumber yang
dikonfigurasi. Jika satu sumber tidak dapat dihubungi, taklimat menyatakan
demikian dan tidak mengisi ruang dengan anggaran.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from . import personality, store
from .config import LOKASI, VERSI

_cache_cuaca: dict = {"masa": 0.0, "data": None}
_CACHE_SAAT = 600

# Kod cuaca WMO -> keterangan Melayu
WMO = {
    0: "Cerah",
    1: "Cerah berjerebu",
    2: "Berawan separa",
    3: "Berawan",
    45: "Kabut",
    48: "Kabut sejuk beku",
    51: "Gerimis ringan",
    53: "Gerimis sederhana",
    55: "Gerimis lebat",
    61: "Hujan ringan",
    63: "Hujan sederhana",
    65: "Hujan lebat",
    66: "Hujan sejuk beku",
    67: "Hujan sejuk beku lebat",
    71: "Salji ringan",
    73: "Salji sederhana",
    75: "Salji lebat",
    80: "Hujan tempatan ringan",
    81: "Hujan tempatan sederhana",
    82: "Hujan tempatan lebat",
    95: "Ribut petir",
    96: "Ribut petir dengan hujan batu",
    99: "Ribut petir lebat dengan hujan batu",
}


def cuaca(dayakan: bool = True) -> dict:
    """Ambil cuaca semasa Kuala Lumpur daripada Open-Meteo (percuma, tanpa kunci)."""
    if not dayakan:
        return {"status": "tidak_aktif", "sebab": "Modul cuaca dimatikan dalam tetapan."}
    if _cache_cuaca["data"] and time.time() - _cache_cuaca["masa"] < _CACHE_SAAT:
        return _cache_cuaca["data"]

    query = urllib.parse.urlencode(
        {
            "latitude": LOKASI["lat"],
            "longitude": LOKASI["lon"],
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code",
            "timezone": "Asia/Kuala_Lumpur",
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{query}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"TUAH-AI/{VERSI}"})
        with urllib.request.urlopen(req, timeout=6) as resp:  # noqa: S310 - URL tetap
            data = json.loads(resp.read().decode("utf-8"))
        semasa = data["current"]
        kod = int(semasa.get("weather_code", -1))
        hasil = {
            "status": "ok",
            "sumber": "Open-Meteo (api.open-meteo.com)",
            "lokasi": LOKASI["nama"],
            "suhu_c": semasa.get("temperature_2m"),
            "terasa_c": semasa.get("apparent_temperature"),
            "kelembapan": semasa.get("relative_humidity_2m"),
            "hujan_mm": semasa.get("precipitation"),
            "keadaan": WMO.get(kod, f"Kod WMO {kod}"),
            "masa_pemerhatian": semasa.get("time"),
        }
        _cache_cuaca.update(masa=time.time(), data=hasil)
        return hasil
    except Exception as exc:  # rangkaian tiada / hos menyekat
        gagal = {
            "status": "tiada",
            "sebab": f"Sumber cuaca tidak dapat dihubungi ({type(exc).__name__}).",
            "sumber": "Open-Meteo",
        }
        _cache_cuaca.update(masa=time.time(), data=gagal)  # cache kegagalan juga, elak cubaan berulang
        return gagal


def _acara_hari_ini(sekarang: datetime) -> list[dict]:
    awal = sekarang.replace(hour=0, minute=0, second=0, microsecond=0)
    akhir = awal + timedelta(days=1)
    acara = store.senarai_acara(awal.isoformat(timespec="minutes"), akhir.isoformat(timespec="minutes"))
    return acara


def _tugasan_tertunggak(sekarang: datetime) -> list[dict]:
    senarai = [t for t in store.senarai_tugasan() if t["status"] != "selesai"]
    hari_ini = sekarang.date().isoformat()
    for t in senarai:
        t["terlewat"] = bool(t.get("tarikh_akhir") and t["tarikh_akhir"][:10] < hari_ini)
        t["hari_ini"] = bool(t.get("tarikh_akhir") and t["tarikh_akhir"][:10] == hari_ini)
    return senarai


def taklimat(dayakan_cuaca: bool = True) -> dict:
    sekarang = personality.masa_sekarang()
    tetapan = store.semua_tetapan()
    acara = _acara_hari_ini(sekarang)
    tugasan = _tugasan_tertunggak(sekarang)
    perkenan = store.senarai_perkenan("menunggu")

    sumber = ["Pangkalan data tempatan TUAH (tugasan, acara, perkenan)"]
    had: list[str] = []
    cuaca_data = cuaca(dayakan_cuaca and tetapan.get("cuaca_aktif", "true") != "false")
    if cuaca_data["status"] == "ok":
        sumber.append(cuaca_data["sumber"] + " untuk cuaca")
    else:
        had.append(f"Cuaca: {cuaca_data.get('sebab', 'tidak tersedia')}")

    had.append("E-mel, mesej dan automasi n8n belum disambungkan pada aplikasi ini — tiada data dipaparkan bagi ruang tersebut.")

    return {
        "versi": VERSI,
        "salam": personality.sapaan_mengikut_masa(sekarang),
        "masa": {
            "iso": sekarang.isoformat(timespec="seconds"),
            "tarikh_melayu": personality.tarikh_melayu(sekarang),
            "zon_waktu": tetapan.get("zon_waktu", "Asia/Kuala_Lumpur"),
            "jam": sekarang.strftime("%H:%M"),
        },
        "jadual_hari_ini": acara,
        "tugasan_tertunggak": tugasan,
        "perkenan_menunggu": len(perkenan),
        "peribahasa": personality.peribahasa_hari_ini(),
        "cuaca": cuaca_data,
        "automasi": {
            "status": "belum_disambung",
            "nota": "Gerak (Automation Hub) memerlukan sambungan n8n. Tiada aliran kerja dilaporkan sehingga sambungan itu dikonfigurasi.",
        },
        "wang": {
            "status": "belum_dikonfigurasi",
            "nota": "Senarai pantau kewangan memerlukan penyedia harga berbayar/berkunci. Tiada harga dipaparkan bagi mengelak angka tidak sah.",
        },
        "sumber": sumber,
        "had": had,
    }
