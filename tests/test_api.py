"""Ujian API TUAH — polisi, perkenan, taklimat, bahasa.

Jalankan: .venv/Scripts/python.exe -m pytest -q
"""
from __future__ import annotations

from backend import personality, policy, store


def test_kesihatan_dan_identiti(klien):
    k = klien.get("/api/kesihatan").json()
    assert k["status"] == "sihat"
    assert "2026" in k["masa_myt"] or "2027" in k["masa_myt"]  # zon Asia/Kuala_Lumpur

    i = klien.get("/api/identiti").json()
    assert i["nama_sistem"] == "TUAH Intelligence System"
    assert i["moto"].startswith("Berakal dalam tindakan")
    assert [m["id"] for m in i["modul"]][:2] == ["balai-utama", "warkah"]
    assert len(i["modul"]) == 19  # 16 modul asal + 3 modul Ibadah


def test_tindakan_auto_dilaksanakan(klien):
    r = klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"tajuk": "Semak bab 3"}})
    assert r.status_code == 200
    assert r.json()["status"] == "selesai"
    data = klien.get("/api/tugasan").json()
    assert len(data) == 1 and data[0]["tajuk"] == "Semak bab 3"


def test_tindakan_berisiko_menunggu_perkenan(klien):
    tid = klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"tajuk": "A"}}).json()["hasil"]["id"]
    r = klien.post("/api/tindakan", json={"tindakan": "tugasan.hapus", "muatan": {"id": tid}}).json()
    assert r["status"] == "menunggu_perkenan"
    assert "perkenan" in r["pesanan"].lower()
    # tugasan masih wujud sehingga diluluskan
    assert any(t["id"] == tid for t in klien.get("/api/tugasan").json())
    assert klien.get("/api/keadaan").json()["keadaan"] == "menanti_perkenan"

    pid = r["perkenan"]["id"]
    lulus = klien.post(f"/api/perkenan/{pid}/putus", json={"keputusan": "lulus"}).json()
    assert lulus["status"] == "diluluskan"
    assert not any(t["id"] == tid for t in klien.get("/api/tugasan").json())
    assert klien.get("/api/keadaan").json()["keadaan"] == "bersedia"


def test_perkenan_ditolak_tidak_melaksanakan(klien):
    tid = klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"tajuk": "B"}}).json()["hasil"]["id"]
    pid = klien.post("/api/tindakan", json={"tindakan": "tugasan.hapus", "muatan": {"id": tid}}).json()["perkenan"]["id"]
    tolak = klien.post(f"/api/perkenan/{pid}/putus", json={"keputusan": "tolak"}).json()
    assert tolak["status"] == "ditolak"
    assert any(t["id"] == tid for t in klien.get("/api/tugasan").json())
    # keputusan kedua pada permintaan yang sama ditolak dengan 409
    assert klien.post(f"/api/perkenan/{pid}/putus", json={"keputusan": "lulus"}).status_code == 409


def test_tindakan_tidak_dikenali_ditolak(klien):
    r = klien.post("/api/tindakan", json={"tindakan": "sistem.mati", "muatan": {}})
    assert r.status_code == 403
    assert "tidak dibenarkan" in r.json()["detail"]


def test_medan_wajib_missing(klien):
    r = klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"nota": "tanpa tajuk"}})
    assert r.status_code == 400
    assert "tajuk" in r.json()["detail"]


def test_tetapan_memerlukan_perkenan_lalu_digunakan(klien):
    r = klien.post("/api/tindakan", json={"tindakan": "tetapan.kemas", "muatan": {"tetapan": {"panggilan": "Encik"}}}).json()
    assert r["status"] == "menunggu_perkenan"
    assert klien.get("/api/tetapan").json()["panggilan"] == "Tuan"

    pid = r["perkenan"]["id"]
    klien.post(f"/api/perkenan/{pid}/putus", json={"keputusan": "lulus"})
    assert klien.get("/api/tetapan").json()["panggilan"] == "Encik"
    # sapaan persona ikut tetapan
    assert personality.sapaan() == "Encik"
    assert "Encik" in personality.frasa("amanah_diterima")


def test_taklimat_struktur_dan_kejujuran_sumber(klien):
    t = klien.get("/api/taklimat?cuaca=false").json()
    assert t["cuaca"]["status"] in {"tidak_aktif", "tiada", "ok"}
    assert t["automasi"]["status"] == "belum_disambung"
    assert t["wang"]["status"] == "belum_dikonfigurasi"
    assert t["had"], "taklimat mesti menyatakan had sambungan"
    assert t["masa"]["zon_waktu"] == "Asia/Kuala_Lumpur"
    assert 0 <= t["masa"]["iso"].count("-")  # ISO


def test_tugasan_tertunggak_ditanda_lewat(klien):
    klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"tajuk": "Lewat", "tarikh_akhir": "2020-01-01T09:00"}})
    t = klien.get("/api/taklimat?cuaca=false").json()
    assert t["tugasan_tertunggak"][0]["terlewat"] is True


def test_tugasan_selesai_keluar_daripada_senarai_terbuka(klien):
    tid = klien.post("/api/tindakan", json={"tindakan": "tugasan.cipta", "muatan": {"tajuk": "Siap"}}).json()["hasil"]["id"]
    klien.post("/api/tindakan", json={"tindakan": "tugasan.selesai", "muatan": {"id": tid}})
    t = klien.get("/api/taklimat?cuaca=false").json()
    assert t["tugasan_tertunggak"] == []
    assert store.kira_statistik()["tugasan_selesai"] == 1


def test_audit_merekod_tindakan(klien):
    klien.post("/api/tindakan", json={"tindakan": "nota.cipta", "muatan": {"tajuk": "Nota", "isi": "x"}})
    audit = klien.get("/api/audit").json()
    assert audit and audit[0]["tindakan"] == "nota.cipta"


def test_warkah_belum_dikonfigurasi_tidak_mengada_jawapan(klien):
    st = klien.get("/api/warkah").json()
    assert st["status"]["sedia"] is False
    r = klien.post("/api/warkah", json={"mesej": "Salam"}).json()
    assert r["status"] == "belum_dikonfigurasi"
    assert "belum disambungkan" in r["balasan"]
    # kedua-dua belah perbualan disimpan
    sejarah = klien.get("/api/warkah").json()["mesej"]
    assert [m["peranan"] for m in sejarah] == ["pengguna", "tuah"]


def test_polisi_menutup_semua_tindakan(klien):
    p = klien.get("/api/polisi").json()["tindakan"]
    assert set(p) == set(policy.POLISI)
    assert all(v in {"auto", "perlu_perkenan"} for v in p.values())


def test_suara_keadaan_mengubah_nadi(klien):
    klien.post("/api/suara/keadaan", json={"keadaan": "mendengar"})
    assert klien.get("/api/keadaan").json()["keadaan"] == "mendengar"
    klien.post("/api/suara/keadaan", json={"keadaan": "bersedia"})
    assert klien.get("/api/keadaan").json()["keadaan"] == "bersedia"


def test_siaga_melaporkan_hos(klien):
    s = klien.get("/api/siaga").json()
    assert s["masa_pelayan_s"] >= 0
    assert s["sistem"]
    if s["psutil"]:
        assert s["cpu_peratus"] is not None


def test_statik_melayu_dan_peribahasa():
    assert len(personality.PERIBAHASA) >= 10
    p = personality.peribahasa_hari_ini()
    assert p and p["peribahasa"] and p["maksud"]
    dt = personality.masa_sekarang()
    assert personality.tarikh_melayu(dt).split(",")[0] in personality.HARI_MELAYU
