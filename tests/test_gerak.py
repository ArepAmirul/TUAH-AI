"""Ujian GERAK — klien n8n, polisi perkenan dan pemetaan ralat.

Tiada panggilan rangkaian sebenar: urlopen diganti dengan stub.
"""
from __future__ import annotations

import io
import json

import pytest

from backend import gerak, store


class _ResponPalsu(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _pasang_urlopen(monkeypatch, muatan: dict | str, kod: int = 200):
    badan = muatan if isinstance(muatan, str) else json.dumps(muatan)

    def palsu(req, timeout=None):
        if kod >= 400:
            import urllib.error

            raise urllib.error.HTTPError(req.full_url, kod, "ralat", {}, io.BytesIO(badan.encode()))
        return _ResponPalsu(badan.encode("utf-8"))

    monkeypatch.setattr(gerak.urllib.request, "urlopen", palsu)


def test_token_dikonfigurasi(klien):
    klien.get("/api/identiti")  # memastikan aplikasi dimuatkan
    s = klien.get("/api/gerak/status").json()
    assert s["token_ditetapkan"] is True
    assert s["url"].endswith("/webhook/tuah/gerak-01")
    assert any(a["command"] == "gerak.ping" for a in s["arahan"])
    assert "TUAH_N8N_TOKEN" not in json.dumps(s)  # rahsia tidak dipaparkan


def test_arahan_tidak_dikenali_ditolak(klien):
    r = klien.post("/api/gerak/arahan", json={"command": "sistem.padam", "params": {}})
    assert r.status_code == 403
    # tiada permintaan perkenan dicipta untuk arahan yang tidak dikenali
    assert klien.get("/api/perkenan").json() == []


def test_arahan_berisiko_memerlukan_perkenan(klien):
    r = klien.post("/api/gerak/arahan", json={"command": "notifikasi.hantar", "params": {"teks": "ujian"}}).json()
    assert r["status"] == "menunggu_perkenan"
    assert r["perkenan"]["tindakan"] == "gerak.arahan"
    assert r["perkenan"]["muatan"]["command"] == "notifikasi.hantar"
    assert klien.get("/api/keadaan").json()["keadaan"] == "menanti_perkenan"


def test_gerak_ping_berjaya(klien, monkeypatch):
    _pasang_urlopen(
        monkeypatch,
        {
            "ok": True,
            "kod": 200,
            "status": "ok",
            "command": "gerak.ping",
            "workflow": "GERAK-01",
            "masa_myt": "1 Dis 2026, 2:00:00 PG MYT",
            "hasil": {"teras": "n8n", "autentikasi": "sah"},
        },
    )
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.ping", "params": {}}).json()
    assert r["status"] == "selesai"
    assert r["hasil"]["hasil"]["teras"] == "n8n"
    assert "Amanah telah disempurnakan" in r["pesanan"]
    audit = klien.get("/api/audit").json()
    assert audit[0]["tindakan"] == "gerak.arahan:gerak.ping"
    assert audit[0]["hasil"] == "ok"


def test_gerak_ralat_http_dipetakan(klien, monkeypatch):
    _pasang_urlopen(
        monkeypatch,
        {"ok": False, "kod": 401, "status": "tidak_sah", "mesej": "Token tidak sepadan."},
        kod=401,
    )
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.ping", "params": {}})
    assert r.status_code == 401
    assert r.json()["detail"]["kod"] == 401
    assert "Token tidak sepadan" in r.json()["detail"]["mesej"]
    audit = klien.get("/api/audit").json()
    assert audit[0]["hasil"] == "gagal"


def test_jawapan_bukan_json_ditolak(klien, monkeypatch):
    _pasang_urlopen(monkeypatch, "<html>404 not found</html>")
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.senarai_arahan", "params": {}})
    assert r.status_code == 502
    assert "bukan JSON" in r.json()["detail"]["mesej"]


def test_jawapan_tidak_lengkap_ditolak(klien, monkeypatch):
    _pasang_urlopen(monkeypatch, {"ok": True})
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.ping", "params": {}})
    assert r.status_code == 502
    assert "tidak lengkap" in r.json()["detail"]["mesej"]


def test_tanpa_token_status_503(klien, monkeypatch):
    monkeypatch.setenv("TUAH_N8N_TOKEN", "")
    s = klien.get("/api/gerak/status").json()
    assert s["sedia"] is False
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.ping", "params": {}})
    assert r.status_code == 503
    assert "TUAH_N8N_TOKEN" in r.json()["detail"]["mesej"]


def test_timeout_dilaporkan_sebagai_tidak_disahkan(klien, monkeypatch):
    panggilan = {"n": 0}

    def lewat(req, timeout=None):
        panggilan["n"] += 1
        raise TimeoutError("timed out")

    monkeypatch.setattr(gerak.urllib.request, "urlopen", lewat)
    r = klien.post("/api/gerak/arahan", json={"command": "gerak.ping", "params": {}})
    assert r.status_code == 504
    assert "tidak dapat disahkan" in r.json()["detail"]["mesej"]
    # arahan baca sahaja diulang sekali
    assert panggilan["n"] == 2
    audit = klien.get("/api/audit").json()
    assert audit[0]["hasil"] == "tidak_disahkan"


def test_perkenan_gerak_dilaksanakan_melalui_polisi(klien, monkeypatch):
    _pasang_urlopen(
        monkeypatch,
        {"ok": True, "kod": 200, "status": "ok", "command": "amanah.cipta", "hasil": {"id": 7}},
    )
    p = klien.post("/api/gerak/arahan", json={"command": "amanah.cipta", "params": {"tajuk": "X"}}).json()["perkenan"]
    lulus = klien.post(f"/api/perkenan/{p['id']}/putus", json={"keputusan": "lulus"}).json()
    assert lulus["status"] == "diluluskan"
    assert lulus["hasil"]["ok"] is True
    assert klien.get("/api/keadaan").json()["keadaan"] == "bersedia"
