"""Warkah — sambungan perbualan ke model bahasa.

Aplikasi tidak menyimpan kunci API sendiri. Ia membaca pemboleh ubah
persekitaran yang dikonfigurasi pengguna:
    TUAH_LLM_BASE_URL  (lalai: https://api.deepseek.com/v1)
    TUAH_LLM_API_KEY   (lalai: DEEPSEEK_API_KEY jika ada)
    TUAH_LLM_MODEL     (lalai: deepseek-chat)
Jika kunci tiada, Warkah melaporkan status "belum_dikonfigurasi" dan tidak
menghasilkan jawapan olok-olok.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from . import personality, store
from .config import VERSI


def konfigurasi() -> dict:
    kunci = os.environ.get("TUAH_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or ""
    return {
        "base_url": os.environ.get("TUAH_LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/"),
        "model": os.environ.get("TUAH_LLM_MODEL", "deepseek-chat"),
        "ada_kunci": bool(kunci),
        "_kunci": kunci,
    }


def status() -> dict:
    konf = konfigurasi()
    return {
        "sedia": konf["ada_kunci"],
        "model": konf["model"],
        "penyedia": konf["base_url"],
        "nota": (
            "Warkah bersambung ke model bahasa melalui API serasi OpenAI."
            if konf["ada_kunci"]
            else "Kunci API belum dikonfigurasi. Tetapkan TUAH_LLM_API_KEY (atau DEEPSEEK_API_KEY) sebelum menjalankan pelayan."
        ),
    }


def _konteks_sistem() -> str:
    sekarang = personality.masa_sekarang()
    tugasan = [t for t in store.senarai_tugasan() if t["status"] != "selesai"][:8]
    ringkas = "; ".join(f"{t['tajuk']} ({t['keutamaan']})" for t in tugasan) or "tiada"
    perkenan = len(store.senarai_perkenan("menunggu"))
    return (
        f"{personality.sistem_prompt()}\n\n"
        f"Konteks semasa (data sebenar daripada pangkalan data TUAH):\n"
        f"- Waktu Malaysia: {sekarang.strftime('%Y-%m-%d %H:%M')} ({personality.tarikh_melayu(sekarang)})\n"
        f"- Tugasan terbuka: {ringkas}\n"
        f"- Permintaan perkenan menunggu: {perkenan}\n"
        "Jika pengguna meminta tindakan yang mengubah data, jelaskan bahawa tindakan mesti dibuat melalui "
        "modul Amanah/Benteng di aplikasi; jangan mendakwa telah melakukannya."
    )


def bincang(mesej: str) -> dict:
    """Hantar mesej pengguna ke model dan simpan kedua-dua belah perbualan."""
    konf = konfigurasi()
    store.simpan_mesej("pengguna", mesej)
    if not konf["ada_kunci"]:
        balasan = personality.frasa("tidak_bersambung") + " Warkah belum disambungkan kepada model bahasa."
        store.simpan_mesej("tuah", balasan)
        return {"status": "belum_dikonfigurasi", "balasan": balasan, "konfigurasi": status()}

    sejarah = store.sejarah_warkah(20)
    mesej_api = [{"role": "system", "content": _konteks_sistem()}]
    for m in sejarah:
        mesej_api.append({"role": "assistant" if m["peranan"] == "tuah" else "user", "content": m["isi"]})

    muatan = json.dumps(
        {"model": konf["model"], "messages": mesej_api, "temperature": 0.4, "max_tokens": 900},
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{konf['base_url']}/chat/completions",
        data=muatan,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {konf['_kunci']}",
            "User-Agent": f"TUAH-AI/{VERSI}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:  # noqa: S310 - URL daripada konfigurasi
            mentah = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        butiran = exc.read().decode("utf-8", "replace")[:400]
        return _gagal(personality.frasa("ralat") + " " + _sebab_http(exc.code), exc.code, butiran)
    except TimeoutError:
        return _gagal(personality.frasa("ralat") + " Penyedia model tidak menjawab dalam 90 saat.", 504)
    except urllib.error.URLError as exc:
        return _gagal(
            personality.frasa("ralat") + " Rangkaian ke penyedia model gagal.",
            502,
            str(getattr(exc, "reason", exc))[:200],
        )
    except Exception as exc:  # noqa: BLE001
        return _gagal(personality.frasa("ralat") + f" Ralat dalaman ({type(exc).__name__}).", 500, str(exc)[:200])

    try:
        data = json.loads(mentah)
    except ValueError:
        return _gagal(personality.frasa("ralat") + " Jawapan penyedia bukan JSON yang sah.", 502, mentah[:300])

    pilihan = data.get("choices") or []
    balasan = ""
    if pilihan:
        balasan = str(((pilihan[0].get("message") or {}).get("content")) or "").strip()
    if not balasan:
        return _gagal(personality.frasa("ralat") + " Model memulangkan jawapan kosong.", 502, mentah[:300])

    store.simpan_mesej("tuah", balasan)
    return {"status": "selesai", "balasan": balasan, "model": konf["model"]}


def _sebab_http(kod: int) -> str:
    """Terjemahan kod HTTP penyedia kepada arahan pembaikan (tanpa mendedahkan kunci)."""
    if kod == 401:
        return "Kunci API ditolak oleh penyedia (HTTP 401). Semak TUAH_LLM_API_KEY dalam .env."
    if kod == 402:
        return "Kredit atau kuota akaun model telah habis (HTTP 402)."
    if kod == 403:
        return "Akses ditolak oleh penyedia model (HTTP 403)."
    if kod == 404:
        return "Model tidak dijumpai pada penyedia (HTTP 404). Semak TUAH_LLM_MODEL."
    if kod == 429:
        return "Had kadar penyedia dicapai (HTTP 429). Cuba sebentar lagi."
    if kod >= 500:
        return f"Penyedia model mengalami gangguan (HTTP {kod})."
    return f"Penyedia model memulangkan ralat (HTTP {kod})."


def _gagal(balasan: str, kod: int, butiran: str = "") -> dict:
    store.simpan_mesej("tuah", balasan)
    return {"status": "ralat", "kod": kod, "balasan": balasan, "butiran": butiran}
