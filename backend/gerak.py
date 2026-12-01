"""GERAK — klien n8n untuk TUAH AI.

Lapisan ini menghantar arahan berautentikasi ke workflow GERAK di n8n dan
memulangkan hasil *sebenar* daripada pelaksanaan itu. Ia tidak pernah
menganggap kejayaan: jika HTTP gagal, respons tidak sah, atau token tiada,
ia melaporkan kegagalan berserta sebabnya.

Kredensial dibaca daripada persekitaran (atau .env projek):
    TUAH_N8N_BASE_URL   lalai https://n8n.demoappchat.com
    TUAH_N8N_WEBHOOK_PATH lalai /webhook/tuah/gerak-01
    TUAH_N8N_TOKEN      token x-tuah-token yang sama dengan TUAH_Gerak_Konfigurasi
    TUAH_N8N_TIMEOUT    saat, lalai 20
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime

from . import personality

# Daftar arahan: cermin tempatan kepada pendaftaran dalam GERAK-01.
# "risiko" menentukan sama ada Benteng memerlukan perkenan sebelum menghantar.
ARAHAN: dict[str, dict] = {
    "gerak.ping": {
        "keterangan": "Denyutan hidup GERAK dan pengesahan token.",
        "status": "aktif",
        "risiko": "auto",
    },
    "gerak.senarai_arahan": {
        "keterangan": "Senarai arahan yang didaftarkan dalam GERAK-01.",
        "status": "aktif",
        "risiko": "auto",
    },
    "amanah.cipta": {
        "keterangan": "Cipta tugasan dan peringatan (GERAK-04).",
        "status": "belum",
        "risiko": "perlu_perkenan",
    },
    "taklimat.harian": {
        "keterangan": "Susun Taklimat Wawasan pagi (GERAK-03).",
        "status": "belum",
        "risiko": "auto",
    },
    "notifikasi.hantar": {
        "keterangan": "Hantar mesej Telegram kepada Tuan (GERAK-02).",
        "status": "aktif",
        "risiko": "perlu_perkenan",
    },
    "audit.senarai": {
        "keterangan": "Baca rekod audit GERAK (GERAK-10).",
        "status": "belum",
        "risiko": "auto",
    },
}


# Arahan baca sahaja boleh diulang tanpa kesan sampingan jika sambungan terputus.
SELAMAT_ULANG = {"gerak.ping", "gerak.senarai_arahan"}


class GerakRalat(Exception):
    """Ralat GERAK dengan kod HTTP (jika ada) dan butiran untuk audit."""

    def __init__(self, mesej: str, kod: int | None = None, butiran: str = ""):
        super().__init__(mesej)
        self.mesej = mesej
        self.kod = kod
        self.butiran = butiran


def konfigurasi() -> dict:
    return {
        "base_url": os.environ.get("TUAH_N8N_BASE_URL", "https://n8n.demoappchat.com").rstrip("/"),
        "laluan": os.environ.get("TUAH_N8N_WEBHOOK_PATH", "/webhook/tuah/gerak-01"),
        "token": os.environ.get("TUAH_N8N_TOKEN", "").strip(),
        "timeout": float(os.environ.get("TUAH_N8N_TIMEOUT", "20") or 20),
    }


def status() -> dict:
    konf = konfigurasi()
    return {
        "sedia": bool(konf["token"]),
        "base_url": konf["base_url"],
        "url": konf["base_url"] + konf["laluan"],
        "token_ditetapkan": bool(konf["token"]),
        "timeout_s": konf["timeout"],
        "arahan": [
            {"command": k, "keterangan": v["keterangan"], "status": v["status"], "risiko": v["risiko"]}
            for k, v in ARAHAN.items()
        ],
        "nota": (
            "Arahan dihantar ke webhook GERAK-01 dengan token x-tuah-token."
            if konf["token"]
            else "TUAH_N8N_TOKEN belum ditetapkan. GERAK tidak boleh menghantar arahan."
        ),
    }


def risiko(command: str) -> str:
    return ARAHAN.get(command, {}).get("risiko", "ditolak")


def telegram_konfigurasi() -> dict:
    """Token dan chat untuk notifikasi keluar. Token tidak pernah dipaparkan."""
    return {
        "token": os.environ.get("TUAH_TELEGRAM_TOKEN", "").strip(),
        "chat_id": os.environ.get("TUAH_TELEGRAM_CHAT_ID", "").strip(),
    }


def hantar_telegram(teks_mesej: str) -> dict:
    """Hantar satu mesej keluar melalui Bot API (sendMessage sahaja — tiada getUpdates)."""
    konf = telegram_konfigurasi()
    if not konf["token"] or not konf["chat_id"]:
        raise GerakRalat(
            "Notifikasi Telegram belum dikonfigurasi: TUAH_TELEGRAM_TOKEN dan "
            "TUAH_TELEGRAM_CHAT_ID tiada dalam .env.",
            kod=503,
        )
    if not teks_mesej.strip():
        raise GerakRalat("Teks notifikasi kosong.", kod=400)

    muatan = {
        "chat_id": konf["chat_id"],
        "text": teks_mesej[:3900],
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{konf['token']}/sendMessage",
        data=json.dumps(muatan, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "TUAH-GERAK/1"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 - hos tetap
            badan = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        butiran = exc.read().decode("utf-8", "replace")[:300]
        raise GerakRalat(f"Telegram menolak notifikasi (HTTP {exc.code}).", kod=exc.code, butiran=butiran) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GerakRalat("Telegram tidak dapat dihubungi.", kod=502, butiran=str(exc)[:200]) from exc

    if not badan.get("ok"):
        raise GerakRalat(
            str(badan.get("description") or "Telegram menolak notifikasi."),
            kod=400,
            butiran=json.dumps(badan)[:300],
        )
    hasil = badan.get("result") or {}
    return {
        "ok": True,
        "kod": 200,
        "status": "ok",
        "command": "notifikasi.hantar",
        "workflow": "GERAK-02",
        "mesej": "Notifikasi telah dihantar kepada Tuan.",
        "hasil": {
            "message_id": hasil.get("message_id"),
            "chat_id": (hasil.get("chat") or {}).get("id"),
            "tarikh": hasil.get("date"),
        },
        "masa_myt": personality.masa_sekarang().isoformat(timespec="seconds"),
        "log_id": "gerak02-" + uuid.uuid4().hex[:12],
        "aktor": "hermes-web",
    }


def hantar(command: str, params: dict | None = None) -> dict:
    """Hantar satu arahan ke n8n dan pulangkan sampul jawapan yang disahkan."""
    konf = konfigurasi()
    if not konf["token"]:
        raise GerakRalat(
            "GERAK belum dikonfigurasi, Tuan. TUAH_N8N_TOKEN tiada dalam persekitaran pelayan.",
            kod=503,
        )
    if command not in ARAHAN:
        raise GerakRalat(f"Arahan tidak dikenali oleh TUAH: {command}", kod=400)

    # GERAK-02: notifikasi keluar melalui Bot API terus (sendMessage — tiada pengundi getUpdates).
    if command == "notifikasi.hantar":
        return hantar_telegram(str((params or {}).get("teks") or (params or {}).get("text") or ""))

    muatan = {
        "command": command,
        "params": params or {},
        "request_id": "tuah-" + uuid.uuid4().hex[:16],
        "source": "hermes-web",
    }
    req = urllib.request.Request(
        konf["base_url"] + konf["laluan"],
        data=json.dumps(muatan, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-tuah-token": konf["token"],
            "User-Agent": "TUAH-GERAK/1",
        },
        method="POST",
    )

    cubaan = 2 if command in SELAMAT_ULANG else 1
    mentah = ""
    ralat_akhir: Exception | None = None
    for n in range(1, cubaan + 1):
        try:
            with urllib.request.urlopen(req, timeout=konf["timeout"]) as resp:  # noqa: S310
                mentah = resp.read().decode("utf-8", "replace")
            ralat_akhir = None
            break
        except urllib.error.HTTPError as exc:
            raise _buat_ralat_http(exc) from exc
        except (TimeoutError, urllib.error.URLError, OSError) as exc:
            ralat_akhir = exc
            if n < cubaan:
                time.sleep(0.6)

    if ralat_akhir is not None:
        raise _buat_ralat_sambungan(ralat_akhir, konf["timeout"])
    return _sahkan(mentah, konf)


def _buat_ralat_http(exc: urllib.error.HTTPError) -> GerakRalat:
    mentah = exc.read().decode("utf-8", "replace")[:800]
    cuba = _parse(mentah)
    mesej = (cuba or {}).get("mesej") or f"GERAK memulangkan HTTP {exc.code}."
    return GerakRalat(mesej, kod=exc.code, butiran=mentah)


def _buat_ralat_sambungan(exc: Exception, timeout: float) -> GerakRalat:
    if isinstance(exc, TimeoutError) or "timed out" in str(exc).lower():
        return GerakRalat(
            "GERAK tidak menjawab dalam masa yang ditetapkan. Pelaksanaan tidak dapat disahkan — "
            "semak rekod pelaksanaan GERAK sebelum mengulang arahan.",
            kod=504,
            butiran=f"timeout {timeout}s",
        )
    return GerakRalat(
        "GERAK tidak dapat dihubungi, Tuan. Semak sambungan rangkaian dan sama ada workflow "
        f"GERAK-01 telah diterbitkan. ({type(exc).__name__})",
        kod=502,
        butiran=str(exc)[:300],
    )


def _sahkan(mentah: str, konf: dict) -> dict:
    data = _parse(mentah)
    if data is None:
        raise GerakRalat("Jawapan GERAK bukan JSON yang sah.", kod=502, butiran=mentah[:300])
    for medan in ("ok", "kod", "status"):
        if medan not in data:
            raise GerakRalat(f"Jawapan GERAK tidak lengkap (medan '{medan}' tiada).", kod=502, butiran=mentah[:300])

    data["_diterima_pada"] = personality.masa_sekarang().isoformat(timespec="seconds")
    data["_url"] = konf["base_url"] + konf["laluan"]
    return data


def _parse(teks: str) -> dict | None:
    try:
        nilai = json.loads(teks)
    except (ValueError, TypeError):
        return None
    return nilai if isinstance(nilai, dict) else None


def ringkas_untuk_tuan(hasil: dict) -> str:
    """Ayat persona Melayu daripada sampul jawapan GERAK (tanpa menokok fakta)."""
    if hasil.get("ok"):
        return f"Amanah telah disempurnakan, Tuan. GERAK memulangkan status {hasil.get('status')}."
    return (
        f"Mohon izin, Tuan. GERAK tidak menyempurnakan arahan ini: {hasil.get('mesej', 'sebab tidak dinyatakan')} "
        f"(kod {hasil.get('kod')})."
    )


def masa_semak() -> str:
    return datetime.now(personality.zon_myt()).isoformat(timespec="seconds")
