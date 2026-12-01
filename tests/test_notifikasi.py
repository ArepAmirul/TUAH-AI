"""Ujian GERAK-02 — notifikasi Telegram keluar (sendMessage sahaja)."""
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from backend import gerak


class SambutanPalsu:
    def __init__(self, badan: dict):
        self._badan = json.dumps(badan).encode()

    def read(self) -> bytes:
        return self._badan

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture(autouse=True)
def _bersihkan_env(monkeypatch):
    monkeypatch.delenv("TUAH_TELEGRAM_TOKEN", raising=False)
    monkeypatch.delenv("TUAH_TELEGRAM_CHAT_ID", raising=False)


def test_tanpa_konfigurasi_melapor_503():
    with pytest.raises(gerak.GerakRalat) as ralat:
        gerak.hantar_telegram("Ujian")
    assert ralat.value.kod == 503
    assert "belum dikonfigurasi" in ralat.value.mesej


def test_hantar_berjaya_memulangkan_message_id(monkeypatch):
    monkeypatch.setenv("TUAH_TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_TELEGRAM_CHAT_ID", "529973951")
    dipanggil = {}

    def urlopen_palsu(req, timeout=None):
        dipanggil["url"] = req.full_url
        dipanggil["muatan"] = json.loads(req.data.decode())
        return SambutanPalsu({"ok": True, "result": {"message_id": 77, "date": 1764600000,
                                                     "chat": {"id": 529973951}}})

    monkeypatch.setattr(gerak.urllib.request, "urlopen", urlopen_palsu)
    hasil = gerak.hantar_telegram("Amanah telah disempurnakan.")

    assert dipanggil["url"].endswith("/sendMessage")
    assert dipanggil["muatan"]["chat_id"] == "529973951"
    assert dipanggil["muatan"]["text"] == "Amanah telah disempurnakan."
    assert hasil["ok"] is True
    assert hasil["workflow"] == "GERAK-02"
    assert hasil["hasil"]["message_id"] == 77
    assert hasil["log_id"].startswith("gerak02-")
    # Token tidak pernah masuk ke dalam hasil yang dipulangkan kepada pemanggil.
    assert "123:ABC" not in json.dumps(hasil)


def test_teks_kosong_ditolak(monkeypatch):
    monkeypatch.setenv("TUAH_TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_TELEGRAM_CHAT_ID", "529973951")
    with pytest.raises(gerak.GerakRalat) as ralat:
        gerak.hantar_telegram("   ")
    assert ralat.value.kod == 400


def test_telegram_menolak_dilaporkan(monkeypatch):
    monkeypatch.setenv("TUAH_TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_TELEGRAM_CHAT_ID", "529973951")

    def urlopen_palsu(req, timeout=None):
        return SambutanPalsu({"ok": False, "description": "Bad Request: chat not found"})

    monkeypatch.setattr(gerak.urllib.request, "urlopen", urlopen_palsu)
    with pytest.raises(gerak.GerakRalat) as ralat:
        gerak.hantar_telegram("Ujian")
    assert ralat.value.kod == 400
    assert "chat not found" in ralat.value.mesej


def test_http_403_dipetakan(monkeypatch):
    monkeypatch.setenv("TUAH_TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_TELEGRAM_CHAT_ID", "529973951")

    def urlopen_palsu(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b'{"ok":false}'))

    monkeypatch.setattr(gerak.urllib.request, "urlopen", urlopen_palsu)
    with pytest.raises(gerak.GerakRalat) as ralat:
        gerak.hantar_telegram("Ujian")
    assert ralat.value.kod == 403


def test_arahan_notifikasi_tidak_ke_n8n(monkeypatch):
    """Arahan notifikasi mesti dihantar terus, bukan melalui webhook n8n."""
    monkeypatch.setenv("TUAH_TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_TELEGRAM_CHAT_ID", "529973951")
    dipanggil = {}

    def urlopen_palsu(req, timeout=None):
        dipanggil["url"] = req.full_url
        return SambutanPalsu({"ok": True, "result": {"message_id": 5, "date": 1, "chat": {"id": 1}}})

    monkeypatch.setattr(gerak.urllib.request, "urlopen", urlopen_palsu)
    hasil = gerak.hantar("notifikasi.hantar", {"teks": "Ujian laluan"})
    assert "api.telegram.org" in dipanggil["url"]
    assert hasil["hasil"]["message_id"] == 5


def test_status_daftar_arahan_aktif():
    assert gerak.ARAHAN["notifikasi.hantar"]["status"] == "aktif"
    assert gerak.risiko("notifikasi.hantar") == "perlu_perkenan"
