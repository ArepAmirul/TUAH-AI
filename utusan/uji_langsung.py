"""Ujian integrasi langsung UTUSAN → aplikasi TUAH (tanpa pelayan Telegram).

Jalankan selepas `start_tuah.bat`:
    .venv/Scripts/python.exe -m utusan.uji_langsung

Ia menghantar kemas kini Telegram *palsu* (bentuk sebenar) melalui penghala
sebenar, dengan KlienTuah sebenar. Semua tulisan berlaku pada pangkalan data
sebenar dan dibersihkan pada akhirnya.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

from utusan.penghala import Penghala  # noqa: E402
from utusan.tuah_api import ApiRalat, KlienTuah  # noqa: E402

UID = 529973951


class TgRekod:
    """Transport Telegram palsu yang merekod apa yang *akan* dihantar."""

    def __init__(self):
        self.dihantar: list[str] = []

    def hantar(self, chat_id, isi, papan=None):
        self.dihantar.append(isi)
        print(f"  ← {isi.splitlines()[0][:90]}")
        return {"message_id": len(self.dihantar)}

    def sunting(self, chat_id, message_id, isi, papan=None):
        self.dihantar.append(isi)
        print(f"  ← (sunting) {isi.splitlines()[0][:90]}")
        return {}

    def jawab_callback(self, callback_id, isi="", papar=False):
        return True

    def sedang_menaip(self, chat_id, aksi="typing"):
        return None

    def fail(self, file_id):
        return b""


def mesej(teks: str) -> dict:
    return {"update_id": 0, "message": {"chat": {"id": UID, "type": "private"},
                                        "from": {"id": UID, "first_name": "Arif"}, "text": teks}}


def callback(data: str) -> dict:
    return {"update_id": 0, "callback_query": {"id": "cb", "from": {"id": UID}, "data": data,
                                               "message": {"message_id": 1, "chat": {"id": UID, "type": "private"}}}}


def main() -> int:
    api = KlienTuah()
    tg = TgRekod()
    penghala = Penghala(tg, api, {UID})
    lulus = gagal = 0

    def semak(nama: str, syarat: bool, butiran: str = "") -> None:
        nonlocal lulus, gagal
        if syarat:
            lulus += 1
            print(f"PASS  {nama}")
        else:
            gagal += 1
            print(f"FAIL  {nama} {butiran}")

    print("== 1. Status")
    penghala.kendali(mesej("/status"))
    semak("status memaparkan 'Status TUAH'", "Status TUAH" in tg.dihantar[-1])

    print("== 2. Cipta tugasan melalui Telegram")
    tajuk = f"Ujian UTUSAN {int(time.time())}"
    penghala.kendali(mesej(f"/amanah baru {tajuk}"))
    semak("pengakuan cipta", "Amanah diterima" in tg.dihantar[-1], tg.dihantar[-1][:80])
    dicipta = [t for t in api.tugasan() if t["tajuk"] == tajuk]
    semak("tugasan wujud dalam API (laluan web)", len(dicipta) == 1)
    tid = dicipta[0]["id"] if dicipta else 0

    print("== 3. Senarai tugasan melalui Telegram")
    penghala.kendali(mesej("/amanah"))
    semak("tajuk muncul dalam senarai", tajuk[:20] in tg.dihantar[-1])

    print("== 4. Hapus melalui callback → perlu perkenan")
    penghala.kendali(callback(f"t:hapus:{tid}"))
    semak("pengguna diminta perkenan", "perkenan" in tg.dihantar[-1].lower(), tg.dihantar[-1][:80])
    menunggu = [p for p in api.perkenan("menunggu") if p["muatan"].get("id") == tid]
    semak("permintaan perkenan dicipta", len(menunggu) == 1)

    print("== 5. Luluskan melalui callback Telegram")
    if menunggu:
        penghala.kendali(callback(f"p:lulus:{menunggu[0]['id']}"))
        semak("perkenan dilaksanakan", "dilaksanakan" in tg.dihantar[-1].lower())
        semak("tugasan dipadam dari API", all(t["id"] != tid for t in api.tugasan()))

    print("== 6. Taklimat / Siaga / Benteng")
    penghala.kendali(mesej("/taklimat"))
    semak("taklimat sebenar", "Taklimat Wawasan" in tg.dihantar[-1])
    penghala.kendali(mesej("/siaga"))
    semak("siaga sebenar", "Siaga" in tg.dihantar[-1])
    penghala.kendali(mesej("/benteng"))
    semak("audit sebenar", "Benteng" in tg.dihantar[-1])

    print("== 7. Perbualan Warkah (panggilan model sebenar)")
    penghala.kendali(mesej("Sebutharga satu ayat: siapa TUAH?"))
    semak("jawapan model bukan ralat", "Mohon maaf" not in tg.dihantar[-1] and len(tg.dihantar[-1]) > 40)

    print("== 8. Pengguna asing ditolak")
    asing = {"update_id": 0, "message": {"chat": {"id": 999, "type": "private"},
                                         "from": {"id": 999, "first_name": "X"}, "text": "/start"}}
    penghala.kendali(asing)
    semak("penolakan pengguna asing", "tidak tersenarai" in tg.dihantar[-1])

    print(f"\n{lulus} lulus, {gagal} gagal")
    return 0 if gagal == 0 else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ApiRalat as exc:
        print(f"BLOCKER: aplikasi TUAH tidak dapat dihubungi: {exc.mesej}")
        raise SystemExit(2) from exc
