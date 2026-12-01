"""UTUSAN — penghala kemas kini Telegram.

Setiap kemas kini: sahkan identiti → had kadar → arahkan → balas.
Tiada laluan yang memintas polisi TUAH: semua tindakan melalui API aplikasi.
"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from . import teks
from .tuah_api import ApiRalat
from .telegram import TelegramRalat

log = logging.getLogger("utusan")


class Kadar:
    """Had kadar ringkas per pengguna: n mesej dalam tetingkap saat."""

    def __init__(self, maksimum: int = 25, tetingkap: float = 60.0):
        self.maksimum = maksimum
        self.tetingkap = tetingkap
        self._jendela: dict[int, deque] = defaultdict(deque)

    def benarkan(self, pengguna: int) -> bool:
        kini = time.monotonic()
        j = self._jendela[pengguna]
        while j and kini - j[0] > self.tetingkap:
            j.popleft()
        if len(j) >= self.maksimum:
            return False
        j.append(kini)
        return True


class Penghala:
    def __init__(
        self,
        tg,
        api,
        dibenarkan: set[int],
        kadar: Kadar | None = None,
        benarkan_kumpulan: bool = False,
    ):
        self.tg = tg
        self.api = api
        self.dibenarkan = dibenarkan
        self.kadar = kadar or Kadar()
        self.benarkan_kumpulan = benarkan_kumpulan

    # ------------------------------------------------------------ masuk
    def kendali(self, kemas_kini: dict) -> None:
        try:
            if "callback_query" in kemas_kini:
                self._callback(kemas_kini["callback_query"])
            elif "message" in kemas_kini:
                self._mesej(kemas_kini["message"])
        except (ApiRalat, TelegramRalat) as exc:
            log.warning("ralat dikendalikan: %s", exc)
            self._balas_ralat(kemas_kini, str(exc))
        except Exception as exc:  # noqa: BLE001 - gelung bot tidak boleh mati
            log.exception("kemas kini gagal: %s", exc)
            self._balas_ralat(kemas_kini, "ralat dalaman")

    # ---------------------------------------------------------- keselamatan
    def _sahkan(self, pengguna_id: int, jenis_chat: str) -> tuple[bool, str]:
        if pengguna_id not in self.dibenarkan:
            log.warning("pengguna tidak dibenarkan: %s", pengguna_id)
            return False, "Maaf, Tuan. Nombor Telegram ini tidak tersenarai dalam kebenaran UTUSAN."
        if jenis_chat != "private" and not self.benarkan_kumpulan:
            return False, "Maaf, Tuan. UTUSAN hanya berfungsi dalam sembang peribadi."
        return True, ""

    # ------------------------------------------------------------- mesej
    def _mesej(self, m: dict) -> None:
        chat = m.get("chat", {})
        pengguna = m.get("from", {})
        chat_id = chat.get("id")
        uid = pengguna.get("id", 0)
        nama = pengguna.get("first_name") or "Tuan"

        lulus, sebab = self._sahkan(uid, chat.get("type", "private"))
        if not lulus:
            self.tg.hantar(chat_id, teks.esc(sebab))
            return
        if not self.kadar.benarkan(uid):
            self.tg.hantar(chat_id, "Mohon sabar, Tuan. Terlalu banyak permintaan dalam satu minit.")
            return

        if "document" in m:
            return self._dokumen(chat_id, uid, m["document"])
        if "voice" in m or "audio" in m:
            return self._suara(chat_id)
        if "photo" in m:
            return self._gambar(chat_id)

        isi = (m.get("text") or "").strip()
        if not isi:
            self.tg.hantar(chat_id, "TUAH belum menerima teks atau dokumen yang boleh diproses, Tuan.")
            return

        if isi.startswith("/"):
            return self._arahan(chat_id, uid, nama, isi)

        # Perbualan bebas → Warkah
        self.tg.sedang_menaip(chat_id)
        try:
            hasil = self.api.bincang(isi)
        except ApiRalat as exc:
            self.tg.hantar(chat_id, self._teks_api_ralat(exc))
            return
        balasan = (hasil.get("balasan") or "").strip()
        if not balasan:
            self.tg.hantar(chat_id, "Mohon maaf, Tuan. Warkah memulangkan jawapan kosong.")
            return
        self.tg.hantar(chat_id, teks.potong(teks.esc(balasan)))

    # ----------------------------------------------------------- arahan
    def _arahan(self, chat_id: int, uid: int, nama: str, isi: str) -> None:
        bahagian = isi.split(maxsplit=1)
        arahan = bahagian[0].split("@")[0].lower()
        hujah = bahagian[1].strip() if len(bahagian) > 1 else ""

        peta = {
            "/start": lambda: self.tg.hantar(chat_id, teks.teks_salam(nama), teks.papan_menu()),
            "/menu": lambda: self.tg.hantar(chat_id, "<b>Menu TUAH</b>\nPilih bahagian yang Tuan perlukan.", teks.papan_menu()),
            "/help": lambda: self.tg.hantar(chat_id, teks.teks_bantuan()),
            "/status": lambda: self._status(chat_id),
            "/warkah": lambda: self._warkah(chat_id, hujah),
            "/amanah": lambda: self._amanah(chat_id, hujah),
            "/waktu": lambda: self.tg.hantar(chat_id, teks.teks_waktu(self.api.waktu())),
            "/taklimat": lambda: self.tg.hantar(chat_id, teks.potong(teks.teks_taklimat(self.api.taklimat()))),
            "/khazanah": lambda: self.tg.hantar(chat_id, teks.potong(teks.teks_khazanah(self.api.khazanah()))),
            "/gerak": lambda: self.tg.hantar(chat_id, teks.teks_gerak(self.api.gerak_status())),
            "/benteng": lambda: self.tg.hantar(chat_id, teks.teks_benteng(self.api.audit(8))),
            "/siaga": lambda: self.tg.hantar(chat_id, teks.teks_siaga(self.api.siaga())),
            "/wawasan": lambda: self.tg.hantar(chat_id, teks.teks_wawasan()),
            "/perkenan": lambda: self._perkenan(chat_id),
        }
        tindak = peta.get(arahan)
        if not tindak:
            self.tg.hantar(chat_id, "Arahan tidak dikenali, Tuan. Cuba /help.")
            return
        tindak()

    def _warkah(self, chat_id: int, hujah: str) -> None:
        if not hujah:
            self.tg.hantar(chat_id, "Taip mesej selepas arahan, contoh: <code>/warkah salam TUAH</code>")
            return
        self.tg.sedang_menaip(chat_id)
        hasil = self.api.bincang(hujah)
        balasan = (hasil.get("balasan") or "").strip() or "Mohon maaf, Tuan. Jawapan kosong."
        self.tg.hantar(chat_id, teks.potong(teks.esc(balasan)))

    def _amanah(self, chat_id: int, hujah: str) -> None:
        if hujah.lower().startswith("baru "):
            tajuk = hujah[5:].strip()
            if not tajuk:
                self.tg.hantar(chat_id, "Tajuk tugasan tidak boleh kosong, Tuan.")
                return
            hasil = self.api.tindakan("tugasan.cipta", {"tajuk": tajuk, "keutamaan": "sederhana"})
            if hasil.get("status") == "selesai":
                rekod = hasil.get("hasil") or {}
                self.tg.hantar(chat_id, f"Baik, Tuan. Amanah diterima:\n<b>{teks.esc(rekod.get('tajuk', tajuk))}</b> · #{rekod.get('id')}")
            else:
                self.tg.hantar(chat_id, f"Mohon izin, Tuan. {teks.esc(str(hasil.get('pesanan', 'Tindakan tidak selesai.')))}")
            return

        senarai = self.api.tugasan()
        self.tg.hantar(chat_id, teks.teks_tugasan(senarai), teks.papan_tugasan(senarai))

    def _perkenan(self, chat_id: int) -> None:
        senarai = self.api.perkenan("menunggu")
        if not senarai:
            self.tg.hantar(chat_id, "<b>Perkenan</b>\n\nTiada permintaan menunggu, Tuan.")
            return
        baris = [f"<b>Perkenan menunggu</b> ({len(senarai)})\n"]
        for p in senarai[:5]:
            baris.append(f"• #{p['id']} <code>{teks.esc(p['tindakan'])}</code>\n   <i>{teks.esc(p.get('sebab', ''))}</i>")
        self.tg.hantar(chat_id, "\n".join(baris), teks.papan_perkenan(senarai))

    def _status(self, chat_id: int) -> None:
        k = self.api.kesihatan()
        try:
            g = self.api.gerak_status(semak=False)
        except ApiRalat:
            g = None
        self.tg.hantar(chat_id, teks.teks_status(k, g))

    # --------------------------------------------------------- media
    def _dokumen(self, chat_id: int, uid: int, dok: dict) -> None:
        nama = dok.get("file_name") or "dokumen"
        mime = dok.get("mime_type") or ""
        if "pdf" not in mime.lower() and not nama.lower().endswith(".pdf"):
            self.tg.hantar(chat_id, f"Maaf, Tuan. UTUSAN hanya menyokong PDF buat masa ini (diterima: <i>{teks.esc(nama)}</i>).")
            return
        if (dok.get("file_size") or 0) > 20 * 1024 * 1024:
            self.tg.hantar(chat_id, "Maaf, Tuan. Saiz fail melebihi 20 MB.")
            return
        self.tg.sedang_menaip(chat_id, "upload_document")
        try:
            mentah = self.tg.fail(dok["file_id"])
            teks_pdf = _baca_pdf(mentah)
        except Exception as exc:  # noqa: BLE001
            log.warning("pdf gagal: %s", exc)
            self.tg.hantar(chat_id, "Maaf, Tuan. Teks PDF tidak dapat dibaca (mungkin imej imbasan).")
            return
        if not teks_pdf.strip():
            self.tg.hantar(chat_id, "Maaf, Tuan. PDF ini tiada lapisan teks — OCR belum disambungkan.")
            return
        permintaan = (
            "Berikut ialah teks yang diekstrak daripada dokumen PDF bernama "
            f"'{nama}'. Ringkaskan dalam Bahasa Melayu Malaysia: tujuan dokumen, perkara penting, "
            f"tarikh atau tindakan yang perlu diambil.\n\n---\n{teks_pdf[:12000]}"
        )
        hasil = self.api.bincang(permintaan)
        self.tg.hantar(chat_id, teks.potong(teks.esc((hasil.get("balasan") or "Tiada jawapan.").strip())))

    def _suara(self, chat_id: int) -> None:
        self.tg.hantar(
            chat_id,
            "<b>Nota suara belum diproses</b>\n\nUCAPAN: pengecaman pertuturan memerlukan penyedia STT "
            "(contoh Whisper) yang belum dikonfigurasi untuk UTUSAN. TUAH tidak akan meneka kandungan "
            "rakaman Tuan.\n\nSila taip mesej, atau tetapkan <code>TUAH_STT_PENYEDIA</code> kemudian "
            "mulakan semula UTUSAN.",
        )

    def _gambar(self, chat_id: int) -> None:
        self.tg.hantar(
            chat_id,
            "<b>Analisis imej belum diproses</b>\n\nModel semasa (<code>deepseek-chat</code>) hanya "
            "menerima teks. Untuk analisis imej, tetapkan model penglihatan melalui "
            "<code>TUAH_LLM_MODEL</code> dan pastikan penyedia menyokong input imej.",
        )

    # -------------------------------------------------------- callback
    def _callback(self, cb: dict) -> None:
        mesej = cb.get("message") or {}
        chat_id = (mesej.get("chat") or {}).get("id")
        uid = (cb.get("from") or {}).get("id", 0)
        data_cb = cb.get("data") or ""
        self.tg.jawab_callback(cb.get("id"), "")

        lulus, sebab = self._sahkan(uid, (mesej.get("chat") or {}).get("type", "private"))
        if not lulus:
            self.tg.hantar(chat_id, teks.esc(sebab))
            return
        if not self.kadar.benarkan(uid):
            return

        bahagian = data_cb.split(":")
        jenis = bahagian[0]

        if jenis == "m":
            return self._menu(chat_id, mesej.get("message_id"), bahagian[1] if len(bahagian) > 1 else "menu")

        if jenis == "t" and len(bahagian) == 3:
            aksi, tid = bahagian[1], int(bahagian[2])
            if aksi == "siap":
                hasil = self.api.tindakan("tugasan.selesai", {"id": tid})
                self.tg.hantar(chat_id, "Amanah telah disempurnakan, Tuan." if hasil.get("status") == "selesai" else "Tindakan tidak selesai.")
            else:
                hasil = self.api.tindakan("tugasan.hapus", {"id": tid})
                if hasil.get("status") == "menunggu_perkenan":
                    self.tg.hantar(chat_id, "Mohon perkenan Tuan. Penghapusan menunggu kelulusan dalam Benteng.")
                else:
                    self.tg.hantar(chat_id, "Tugasan dipadam, Tuan.")
            return

        if jenis == "p" and len(bahagian) == 3:
            aksi, pid = bahagian[1], int(bahagian[2])
            hasil = self.api.putus_perkenan(pid, "lulus" if aksi == "lulus" else "tolak")
            status = hasil.get("status")
            self.tg.hantar(
                chat_id,
                "Perkenan diberikan. Tindakan dilaksanakan." if status == "diluluskan" else ("Permintaan ditolak." if status == "ditolak" else "Tiada perubahan."),
            )
            return

        if jenis == "g" and len(bahagian) > 1 and bahagian[1] == "ping":
            hasil = self.api.gerak_arahan("gerak.ping", {})
            semakan = (hasil.get("hasil") or {}).get("hasil") or {}
            self.tg.hantar(
                chat_id,
                f"GERAK menjawab, Tuan. Teras: <b>{teks.esc(semakan.get('teras', '?'))}</b> · autentikasi "
                f"<b>{teks.esc(semakan.get('autentikasi', '?'))}</b>.",
            )
            return

    def _menu(self, chat_id: int, message_id: int | None, pilihan: str) -> None:
        if pilihan in ("menu", "warkah"):
            teks_menu = (
                "<b>Menu TUAH</b>\n\n"
                + ("Hantar mesej biasa untuk berbual dengan Warkah.\n\n" if pilihan == "warkah" else "")
                + "Pilih bahagian lain di bawah."
            )
            return self._papar(chat_id, message_id, teks_menu, teks.papan_menu())
        if pilihan == "amanah":
            senarai = self.api.tugasan()
            return self._papar(chat_id, message_id, teks.teks_tugasan(senarai), teks.papan_tugasan(senarai))
        if pilihan == "waktu":
            return self._papar(chat_id, message_id, teks.teks_waktu(self.api.waktu()), teks.papan_menu())
        if pilihan == "taklimat":
            return self._papar(chat_id, message_id, teks.potong(teks.teks_taklimat(self.api.taklimat())), teks.papan_menu())
        if pilihan == "khazanah":
            return self._papar(chat_id, message_id, teks.potong(teks.teks_khazanah(self.api.khazanah())), teks.papan_menu())
        if pilihan == "gerak":
            g = self.api.gerak_status(semak=True)
            papan = [[{"text": "▶️ Denyutan", "callback_data": "g:ping"}], [{"text": "« Menu", "callback_data": "m:menu"}]]
            return self._papar(chat_id, message_id, teks.teks_gerak(g), papan)
        if pilihan == "benteng":
            return self._papar(chat_id, message_id, teks.teks_benteng(self.api.audit(8)), teks.papan_menu())
        if pilihan == "siaga":
            return self._papar(chat_id, message_id, teks.teks_siaga(self.api.siaga()), teks.papan_menu())
        if pilihan == "wawasan":
            return self._papar(chat_id, message_id, teks.teks_wawasan(), teks.papan_menu())
        if pilihan == "perkenan":
            senarai = self.api.perkenan("menunggu")
            isi = (
                f"<b>Perkenan menunggu</b> ({len(senarai)})"
                if senarai
                else "<b>Perkenan</b>\n\nTiada permintaan menunggu, Tuan."
            )
            return self._papar(chat_id, message_id, isi, teks.papan_perkenan(senarai))
        if pilihan == "status":
            k = self.api.kesihatan()
            g = self.api.gerak_status(semak=False)
            return self._papar(chat_id, message_id, teks.teks_status(k, g), teks.papan_menu())
        if pilihan == "help":
            return self._papar(chat_id, message_id, teks.teks_bantuan(), teks.papan_menu())
        return self._papar(chat_id, message_id, "Pilihan tidak dikenali, Tuan.", teks.papan_menu())

    def _papar(self, chat_id: int, message_id: int | None, isi: str, papan: list | None) -> None:
        if message_id:
            try:
                self.tg.sunting(chat_id, message_id, isi, papan)
                return
            except TelegramRalat:
                pass  # mesej terlalu lama atau tidak boleh disunting
        self.tg.hantar(chat_id, isi, papan)

    # ------------------------------------------------------------ ralat
    def _teks_api_ralat(self, exc: ApiRalat) -> str:
        if exc.kod == 502:
            return "Mohon maaf, Tuan. Aplikasi TUAH tidak dapat dihubungi. Pastikan pelayan pada port 8765 berjalan."
        return f"Mohon maaf, Tuan. Kekangan pada sistem: {teks.esc(exc.mesej)}"

    def _balas_ralat(self, kemas_kini: dict, sebab: str) -> None:
        mesej = kemas_kini.get("message") or (kemas_kini.get("callback_query") or {}).get("message") or {}
        chat_id = (mesej.get("chat") or {}).get("id")
        if chat_id:
            try:
                self.tg.hantar(chat_id, f"Mohon maaf, Tuan. Terdapat kekangan pada sistem ({teks.esc(sebab)}).")
            except TelegramRalat:
                pass


def _baca_pdf(mentah: bytes) -> str:
    """Ekstrak teks daripada PDF. pypdf diimport lambat kerana ia pakej pilihan."""
    import io

    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("pypdf tidak dipasang") from None

    pembaca = PdfReader(io.BytesIO(mentah))
    keluar = []
    for halaman in pembaca.pages[:40]:
        keluar.append(halaman.extract_text() or "")
    return "\n".join(keluar)
