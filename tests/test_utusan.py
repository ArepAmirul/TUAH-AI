"""Ujian UTUSAN — penghala Telegram tanpa rangkaian sebenar.

Telegram dan aplikasi TUAH diganti dengan pembalut palsu yang merekod panggilan.
"""
from __future__ import annotations

import pytest

from utusan import teks
from utusan.penghala import Kadar, Penghala
from utusan.telegram import TelegramRalat
from utusan.tuah_api import ApiRalat

PENGGUNA = 529973951


class TgPalsu:
    def __init__(self):
        self.dihantar: list[dict] = []
        self.disunting: list[dict] = []
        self.callback: list[dict] = []
        self.menaip = 0

    def hantar(self, chat_id, isi, papan=None):
        self.dihantar.append({"chat_id": chat_id, "isi": isi, "papan": papan})
        return {"message_id": len(self.dihantar)}

    def sunting(self, chat_id, message_id, isi, papan=None):
        self.disunting.append({"chat_id": chat_id, "message_id": message_id, "isi": isi, "papan": papan})
        return {}

    def jawab_callback(self, callback_id, isi="", papar=False):
        self.callback.append({"id": callback_id, "isi": isi})
        return True

    def sedang_menaip(self, chat_id, aksi="typing"):
        self.menaip += 1

    def fail(self, file_id):
        return b""


class ApiPalsu:
    def __init__(self):
        self.dipanggil: list[tuple[str, object]] = []
        self.ralat: Exception | None = None

    def _catat(self, nama, nilai):
        self.dipanggil.append((nama, nilai))
        if self.ralat:
            raise self.ralat
        return nilai

    def bincang(self, mesej):
        self.dipanggil.append(("bincang", mesej))
        if self.ralat:
            raise self.ralat
        return {"status": "selesai", "balasan": "Baik, Tuan. TUAH bersedia."}

    def tugasan(self):
        self.dipanggil.append(("tugasan", None))
        return [
            {"id": 1, "tajuk": "Semak bab 3", "status": "terbuka", "keutamaan": "tinggi", "tarikh_akhir": "2026-12-02T09:00"},
            {"id": 2, "tajuk": "Selesai", "status": "selesai", "keutamaan": "rendah"},
        ]

    def tindakan(self, tindakan, muatan):
        self.dipanggil.append((tindakan, muatan))
        if tindakan == "tugasan.cipta":
            return {"status": "selesai", "hasil": {"id": 9, "tajuk": muatan["tajuk"]}}
        if tindakan == "tugasan.hapus":
            return {"status": "menunggu_perkenan", "pesanan": "Mohon perkenan Tuan."}
        return {"status": "selesai"}

    def putus_perkenan(self, pid, keputusan):
        self.dipanggil.append(("putus_perkenan", {"pid": pid, "keputusan": keputusan}))
        return {"status": "diluluskan" if keputusan == "lulus" else "ditolak"}

    def perkenan(self, status=None):
        self.dipanggil.append(("perkenan", status))
        return [{"id": 3, "tindakan": "tugasan.hapus", "sebab": "Tidak boleh dibatalkan.", "status": "menunggu"}]

    def audit(self, had=8):
        return [{"masa": 1796060000.0, "tindakan": "tugasan.cipta", "hasil": "ok"}]

    def waktu(self):
        return [{"tajuk": "Sesi FYP", "mula": "2026-12-01T10:00", "lokasi": "Meet"}]

    def taklimat(self, cuaca=True):
        return {
            "masa": {"tarikh_melayu": "Selasa, 1 Disember 2026", "jam": "10:00"},
            "salam": "Selamat pagi, Tuan.",
            "cuaca": {"status": "ok", "keadaan": "Berawan", "suhu_c": 26, "terasa_c": 27, "kelembapan": 88},
            "jadual_hari_ini": [{"mula": "2026-12-01T10:00", "tajuk": "Sesi FYP"}],
            "tugasan_tertunggak": [{"tajuk": "Semak bab 3"}],
            "peribahasa": {"peribahasa": "Ilmu pelita hidup", "maksud": "Ilmu menerangi jalan kehidupan."},
            "perkenan_menunggu": 1,
        }

    def khazanah(self):
        return [{"id": 1, "tajuk": "Keputusan baseline", "tag": "fyp", "isi": "SVM dahulu"}]

    def siaga(self):
        return {"hos": "LAPTOP", "sistem": "Windows 11", "psutil": True, "cpu_peratus": 12, "ram_peratus": 55,
                "ram_tersedia_gb": 3.2, "cakera_peratus": 70, "cakera_bebas_gb": 80.1, "masa_pelayan_s": 100}

    def gerak_status(self, semak=False):
        return {"token_ditetapkan": True, "semakan": {"ok": True, "masa": "2026-12-01T10:00:00"},
                "arahan": [{"command": "gerak.ping", "status": "aktif"}]}

    def gerak_arahan(self, command, params=None):
        self.dipanggil.append(("gerak.arahan", {"command": command}))
        return {"status": "selesai", "hasil": {"hasil": {"teras": "n8n", "autentikasi": "sah"}}}

    def kesihatan(self):
        return {"status": "sihat", "versi": "1.0.0", "masa_myt": "2026-12-01T10:00:00+08:00",
                "warkah": {"sedia": True, "model": "deepseek-chat"}, "keadaan": {"label": "Bersedia"}}


def _mesej(teks_mesej: str, uid: int = PENGGUNA, jenis: str = "private", chat_id: int = PENGGUNA, **tambahan) -> dict:
    m = {"chat": {"id": chat_id, "type": jenis}, "from": {"id": uid, "first_name": "Arif"}, "text": teks_mesej}
    m.update(tambahan)
    return {"update_id": 1, "message": m}


def _route(**kwt):
    tg, api = TgPalsu(), ApiPalsu()
    penghala = Penghala(tg, api, {PENGGUNA}, kadar=Kadar(maksimum=kwt.pop("maksimum", 25)), **kwt)
    return penghala, tg, api


# --------------------------------------------------------------- keselamatan
def test_pengguna_tidak_dibenarkan_ditolak():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/start", uid=999))
    assert api.dipanggil == []
    assert "tidak tersenarai" in tg.dihantar[0]["isi"]


def test_kumpulan_ditolak_secara_lalai():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("salam", jenis="group", chat_id=-100))
    assert api.dipanggil == []
    assert "sembang peribadi" in tg.dihantar[0]["isi"]


def test_had_kadar():
    penghala, tg, api = _route(maksimum=3)
    for _ in range(4):
        penghala.kendali(_mesej("salam"))
    assert any("Terlalu banyak permintaan" in d["isi"] for d in tg.dihantar)


# ------------------------------------------------------------------ arahan
def test_start_memulangkan_salam_dan_menu():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/start"))
    assert "Salam sejahtera" in tg.dihantar[0]["isi"]
    papan = tg.dihantar[0]["papan"]
    assert papan and any(b["callback_data"] == "m:amanah" for baris in papan for b in baris)


def test_bantuan_senaraikan_arahan():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/help"))
    assert "/taklimat" in tg.dihantar[0]["isi"]


def test_amanah_baru_mencipta_tugasan():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/amanah baru Susun bab 4"))
    assert ("tugasan.cipta", {"tajuk": "Susun bab 4", "keutamaan": "sederhana"}) in api.dipanggil
    assert "Amanah diterima" in tg.dihantar[0]["isi"]


def test_amanah_memaparkan_senarai_dan_papan():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/amanah"))
    assert "Semak bab 3" in tg.dihantar[0]["isi"]
    papan = tg.dihantar[0]["papan"]
    assert any(b["callback_data"].startswith("t:siap:") for baris in papan for b in baris)


def test_perkenan_memaparkan_papan_kelulusan():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/perkenan"))
    papan = tg.dihantar[0]["papan"]
    assert any(b["callback_data"] == "p:lulus:3" for baris in papan for b in baris)


def test_taklimat_dan_status():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("/taklimat"))
    assert "Taklimat Wawasan" in tg.dihantar[0]["isi"]
    penghala.kendali(_mesej("/status"))
    assert "Status TUAH" in tg.dihantar[1]["isi"]


# ------------------------------------------------------------- perbualan
def test_mesej_bebas_ke_warkah_dan_diescape():
    penghala, tg, api = _route()
    api.bincang = lambda m: {"status": "selesai", "balasan": "<b>TUAH</b> sedia."}
    penghala.kendali(_mesej("Salam TUAH"))
    assert "&lt;b&gt;TUAH&lt;/b&gt;" in tg.dihantar[0]["isi"]
    assert tg.menaip == 1


def test_ralat_api_mesej_melayu():
    penghala, tg, api = _route()
    api.ralat = ApiRalat("Aplikasi TUAH tidak dapat dihubungi (URLError).", kod=502)
    penghala.kendali(_mesej("Salam"))
    assert "port 8765" in tg.dihantar[0]["isi"]


def test_ralat_telegram_tidak_mematikan_penghala():
    penghala, tg, api = _route()

    def gagal(*a, **k):
        raise TelegramRalat("Bad Request: message is too long", kod=400)

    api.bincang = lambda m: {"status": "selesai", "balasan": "x"}
    tg.hantar = gagal
    penghala.kendali(_mesej("Salam"))  # tidak melempar


# -------------------------------------------------------------- callback
def test_callback_siap_tugasan():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 2, "callback_query": {
        "id": "cb1", "from": {"id": PENGGUNA}, "data": "t:siap:5",
        "message": {"message_id": 11, "chat": {"id": PENGGUNA, "type": "private"}}}})
    assert ("tugasan.selesai", {"id": 5}) in api.dipanggil
    assert tg.callback and tg.callback[0]["id"] == "cb1"


def test_callback_hapus_menunggu_perkenan():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 3, "callback_query": {
        "id": "cb2", "from": {"id": PENGGUNA}, "data": "t:hapus:7",
        "message": {"message_id": 12, "chat": {"id": PENGGUNA, "type": "private"}}}})
    assert any("perkenan" in d["isi"].lower() for d in tg.dihantar)


def test_callback_perkenan_diluluskan():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 4, "callback_query": {
        "id": "cb3", "from": {"id": PENGGUNA}, "data": "p:lulus:3",
        "message": {"message_id": 13, "chat": {"id": PENGGUNA, "type": "private"}}}})
    assert ("putus_perkenan", {"pid": 3, "keputusan": "lulus"}) in api.dipanggil


def test_callback_pengguna_asing_ditolak():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 5, "callback_query": {
        "id": "cb4", "from": {"id": 999}, "data": "p:lulus:3",
        "message": {"message_id": 14, "chat": {"id": 999, "type": "private"}}}})
    assert api.dipanggil == []
    assert "tidak tersenarai" in tg.dihantar[0]["isi"]


def test_callback_menu_menyunting_mesej():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 6, "callback_query": {
        "id": "cb5", "from": {"id": PENGGUNA}, "data": "m:amanah",
        "message": {"message_id": 15, "chat": {"id": PENGGUNA, "type": "private"}}}})
    assert tg.disunting and "Semak bab 3" in tg.disunting[0]["isi"]


def test_callback_gerak_ping():
    penghala, tg, api = _route()
    penghala.kendali({"update_id": 7, "callback_query": {
        "id": "cb6", "from": {"id": PENGGUNA}, "data": "g:ping",
        "message": {"message_id": 16, "chat": {"id": PENGGUNA, "type": "private"}}}})
    assert api.dipanggil[0][0] == "gerak.arahan"
    assert "GERAK menjawab" in tg.dihantar[0]["isi"]


# ------------------------------------------------------------------ media
def test_nota_suara_dilaporkan_belum_disokong():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("", voice={"file_id": "v1", "duration": 3}))
    assert "belum diproses" in tg.dihantar[0]["isi"]
    assert api.dipanggil == []


def test_gambar_dilaporkan_belum_disokong():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("", photo=[{"file_id": "p1"}]))
    assert "belum diproses" in tg.dihantar[0]["isi"]


def test_dokumen_bukan_pdf_ditolak():
    penghala, tg, api = _route()
    penghala.kendali(_mesej("", document={"file_id": "d1", "file_name": "a.docx", "mime_type": "application/msword"}))
    assert "hanya menyokong PDF" in tg.dihantar[0]["isi"]


# ------------------------------------------------------------------- teks
def test_alias_pemboleh_ubah_tuah(monkeypatch):
    """Tuan menulis TUAH_BOT_TOKEN / TUAH_ALLOWED_USERS — UTUSAN mesti menerimanya."""
    from utusan import utama

    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USERS", raising=False)
    monkeypatch.setenv("TUAH_BOT_TOKEN", "123:ABC")
    monkeypatch.setenv("TUAH_ALLOWED_USERS", "529973951, 111222")
    assert utama.token_bot() == "123:ABC"
    assert utama.senarai_dibenarkan() == {529973951, 111222}

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "999:XYZ")
    monkeypatch.setenv("TELEGRAM_ALLOWED_USERS", "1")
    assert utama.token_bot() == "999:XYZ"          # nama piawai menang
    assert utama.senarai_dibenarkan() == {1}


def test_sidik_token_tidak_mendedahkan_token():
    from utusan import utama

    s = utama.sidik("123:ABC")
    assert len(s) == 64 and "123:ABC" not in s


def test_potong_menghadkan_panjang():
    panjang = "a" * 5000
    hasil = teks.potong(panjang, 4000)
    assert len(hasil) < 5000 and "dipenggal" in hasil
