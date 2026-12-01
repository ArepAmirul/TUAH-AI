"""Ujian Warkah — laluan model bahasa, ralat penyedia dan kontrak antara muka.

Tiada panggilan rangkaian sebenar: urlopen diganti dengan stub.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from backend import chat

AKAR = Path(__file__).resolve().parent.parent


class _Respon(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _palsu(monkeypatch, badan, kod: int = 200):
    teks = badan if isinstance(badan, str) else json.dumps(badan)

    def urlopen(req, timeout=None):
        if kod >= 400:
            import urllib.error

            raise urllib.error.HTTPError(req.full_url, kod, "ralat", {}, io.BytesIO(teks.encode()))
        return _Respon(teks.encode("utf-8"))

    monkeypatch.setattr(chat.urllib.request, "urlopen", urlopen)


def _jawapan(isi: str) -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": isi}}]}


def test_jawapan_sah_dipulangkan(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian-RAHSIA-123")
    _palsu(monkeypatch, _jawapan("Baik, Tuan. TUAH bersedia."))
    r = klien.post("/api/warkah", json={"mesej": "Salam TUAH, perkenalkan dirimu."}).json()
    assert r["status"] == "selesai"
    assert r["balasan"] == "Baik, Tuan. TUAH bersedia."
    sejarah = klien.get("/api/warkah").json()["mesej"]
    assert [m["peranan"] for m in sejarah] == ["pengguna", "tuah"]
    assert "RAHSIA" not in json.dumps(r)


def test_jawapan_kosong_tidak_dipaparkan_sebagai_berjaya(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    _palsu(monkeypatch, _jawapan("   "))
    r = klien.post("/api/warkah", json={"mesej": "Uji kosong"}).json()
    assert r["status"] == "ralat"
    assert "kosong" in r["balasan"]
    assert r["balasan"].strip() != ""


def test_kunci_ditolak_mesej_jelas(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian-salah")
    _palsu(monkeypatch, {"error": {"message": "Authentication Fails"}}, kod=401)
    r = klien.post("/api/warkah", json={"mesej": "Uji 401"}).json()
    assert r["status"] == "ralat"
    assert "Kunci API ditolak" in r["balasan"]
    assert "TUAH_LLM_API_KEY" in r["balasan"]
    assert "sk-ujian-salah" not in json.dumps(r)


def test_kredit_habis_mesej_jelas(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    _palsu(monkeypatch, {"error": {"message": "Insufficient Balance"}}, kod=402)
    r = klien.post("/api/warkah", json={"mesej": "Uji 402"}).json()
    assert r["status"] == "ralat"
    assert "Kredit atau kuota" in r["balasan"]


def test_model_tidak_dijumpai(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    monkeypatch.setenv("TUAH_LLM_MODEL", "model-tidak-wujud")
    _palsu(monkeypatch, {"error": {"message": "Model Not Exist"}}, kod=404)
    r = klien.post("/api/warkah", json={"mesej": "Uji 404"}).json()
    assert r["status"] == "ralat"
    assert "TUAH_LLM_MODEL" in r["balasan"]


def test_jawapan_bukan_json(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    _palsu(monkeypatch, "<html>502 Bad Gateway</html>")
    r = klien.post("/api/warkah", json={"mesej": "Uji bukan json"}).json()
    assert r["status"] == "ralat"
    assert "bukan JSON" in r["balasan"]


def test_tanpa_pilihan_choices(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    _palsu(monkeypatch, {"id": "x", "usage": {}})
    r = klien.post("/api/warkah", json={"mesej": "Uji tanpa choices"}).json()
    assert r["status"] == "ralat"
    assert "kosong" in r["balasan"]


def test_audit_merekod_warkah(klien, monkeypatch):
    monkeypatch.setenv("TUAH_LLM_API_KEY", "sk-ujian")
    _palsu(monkeypatch, _jawapan("Siap."))
    klien.post("/api/warkah", json={"mesej": "Uji audit"})
    assert klien.get("/api/audit").json()[0]["tindakan"] == "warkah.hantar"


# ------------------------------------------------------- kontrak frontend
def test_app_menghantar_konteks_penuh_kepada_selepas():
    """Regresi: selepas() menerima ctx tanpa identiti → Warkah gagal senyap."""
    js = (AKAR / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
    assert "pandangan.selepas(bekas, ctx)" in js
    assert "const ctx = {" in js
    assert "identiti, statistik" in js


def test_warkah_mengawal_identiti_yang_tiada():
    js = (AKAR / "frontend" / "js" / "views.js").read_text(encoding="utf-8")
    assert 'ctx.identiti && ctx.identiti.panggilan' in js
    assert '"Pelayan memulangkan jawapan kosong"' in js
    assert "window.addEventListener(\"unhandledrejection\"" in (AKAR / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
