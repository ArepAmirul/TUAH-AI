"""UTUSAN — pelari bot Telegram untuk TUAH AI.

Satu proses, satu token bot. Skrip ini enggan bermula jika:
  * TELEGRAM_BOT_TOKEN tiada;
  * token itu sama dengan token yang sudah diundi oleh Hermes gateway
    (melainkan TUAH_UTUSAN_ALLOW_SHARED_TOKEN=1);
  * satu lagi instance UTUSAN masih hidup (fail kunci).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import signal
import sys
import time
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

from utusan.penghala import Kadar, Penghala  # noqa: E402
from utusan.telegram import KlienTelegram, TelegramRalat  # noqa: E402
from utusan.tuah_api import ApiRalat, KlienTuah  # noqa: E402

LOG_PATH = AKAR / "data" / "utusan.log"
OFFSET_PATH = AKAR / "data" / "utusan_offset.json"
LOCK_PATH = AKAR / "data" / "utusan.lock"

ARAHAN_BOT = [
    ("start", "Mulakan dan tunjuk menu"),
    ("menu", "Menu utama"),
    ("status", "Status sambungan"),
    ("warkah", "Perbualan dengan TUAH"),
    ("amanah", "Tugasan"),
    ("waktu", "Kalendar"),
    ("taklimat", "Taklimat harian"),
    ("khazanah", "Nota memori"),
    ("gerak", "Automasi n8n"),
    ("benteng", "Audit keselamatan"),
    ("siaga", "Status komputer"),
    ("wawasan", "Pembantu kerjaya"),
    ("perkenan", "Permintaan menunggu"),
    ("help", "Panduan"),
]


def muat_env(laluan: Path) -> None:
    if not laluan.exists():
        return
    for baris in laluan.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#") or "=" not in baris:
            continue
        kunci, nilai = baris.split("=", 1)
        kunci, nilai = kunci.strip(), nilai.strip().strip('"').strip("'")
        if kunci and kunci not in os.environ:
            os.environ[kunci] = nilai


def token_bot() -> str:
    """Token bot: terima TELEGRAM_BOT_TOKEN atau TUAH_BOT_TOKEN."""
    for nama in ("TELEGRAM_BOT_TOKEN", "TUAH_BOT_TOKEN"):
        nilai = os.environ.get(nama, "").strip()
        if nilai:
            return nilai
    return ""


def senarai_dibenarkan() -> set[int]:
    """Senarai ID: TERIMA TELEGRAM_ALLOWED_USERS atau TUAH_ALLOWED_USERS."""
    mentah = os.environ.get("TELEGRAM_ALLOWED_USERS") or os.environ.get("TUAH_ALLOWED_USERS") or ""
    return {int(x) for x in mentah.replace(" ", "").split(",") if x.strip().isdigit()}


def sidik(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_hermes() -> str | None:
    """Token bot yang diundi oleh Hermes gateway (jika ada) — untuk kesan konflik."""
    calon = [
        Path(os.environ.get("HERMES_HOME", "")) / ".env" if os.environ.get("HERMES_HOME") else None,
        Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / ".env",
        Path.home() / ".hermes" / ".env",
    ]
    for c in calon:
        if not c or not c.exists():
            continue
        for baris in c.read_text(encoding="utf-8", errors="replace").splitlines():
            if baris.strip().startswith("TELEGRAM_BOT_TOKEN="):
                nilai = baris.split("=", 1)[1].strip().strip('"').strip("'")
                if nilai:
                    return nilai
    return None


def kunci_masih_hidup() -> int | None:
    if not LOCK_PATH.exists():
        return None
    try:
        pid = int(json.loads(LOCK_PATH.read_text(encoding="utf-8")).get("pid", 0))
    except (ValueError, json.JSONDecodeError):
        return None
    if pid <= 0:
        return None
    try:
        os.kill(pid, 0)  # pada Windows: semak kewujudan proses
        return pid
    except OSError:
        return None


def ambil_kunci() -> None:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOCK_PATH.write_text(json.dumps({"pid": os.getpid(), "masa": time.time()}), encoding="utf-8")


def lepas_kunci() -> None:
    try:
        LOCK_PATH.unlink()
    except OSError:
        pass


def baca_offset() -> int | None:
    try:
        return int(json.loads(OFFSET_PATH.read_text(encoding="utf-8"))["offset"])
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return None


def simpan_offset(offset: int) -> None:
    try:
        OFFSET_PATH.write_text(json.dumps({"offset": offset}), encoding="utf-8")
    except OSError:
        pass


def sediakan_log() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
    )


def main() -> int:
    # UTUSAN DIPENCENKAN 2026-12-02 (Pilihan A).
    # Bot JEBAT dikongsi dengan gateway profil jebat — dua pengundi menyebabkan
    # ralat 409 dan jawapan TUAH muncul dalam chat JEBAT. Kod dikekalkan sebagai
    # rujukan; ia enggan bermula tanpa kebenaran eksplisit TUAH_UTUSAN_LEGACY=1.
    if os.environ.get("TUAH_UTUSAN_LEGACY", "0") != "1":
        print(
            "\nUTUSAN telah dipencenkan.\n"
            "  Antara muka Telegram kini disediakan oleh Hermes gateway (profil default=TUAH,\n"
            "  jebat=JEBAT, lekir=LEKIR). Tiada pengundi tambahan dibenarkan.\n"
            "  Untuk menjalankan semula kod lama (uji tempatan sahaja):\n"
            "      set TUAH_UTUSAN_LEGACY=1\n"
            "  Pastikan token yang digunakan TIDAK sama dengan mana-mana bot Hermes — jika tidak,\n"
            "  Telegram akan memulangkan ralat 409 Conflict.\n"
        )
        return 3

    muat_env(AKAR / ".env")
    sediakan_log()
    log = logging.getLogger("utusan")

    token = token_bot()
    if not token:
        log.error("TELEGRAM_BOT_TOKEN tiada dalam .env — UTUSAN tidak boleh bermula.")
        print("\nBLOCKER: TELEGRAM_BOT_TOKEN belum ditetapkan dalam C:/Users/arifa/tuah-ai/.env")
        print("Cipta bot baharu dengan @BotFather (jangan guna bot yang sudah diundi Hermes), kemudian salin token ke .env.\n")
        return 2

    benarkan_dikongsi = os.environ.get("TUAH_UTUSAN_ALLOW_SHARED_TOKEN", "0") == "1"
    token_h = token_hermes()
    # Dalam mod --semak kita hanya melaporkan konflik, tidak menghalang semakan.
    if token_h and sidik(token_h) == sidik(token) and not benarkan_dikongsi and "--semak" not in sys.argv:
        log.error("Token sama dengan bot Hermes gateway — enggan bermula (dua pengundi).")
        print(
            "\nBLOCKER: token ini sedang diundi oleh Hermes gateway.\n"
            "Dua pengundi bagi token yang sama akan menyebabkan bot berebut kemas kini.\n\n"
            "Pilihan:\n"
            "  1) Cipta bot BAHARU dengan @BotFather untuk UTUSAN (disyorkan).\n"
            "  2) Hentikan gateway Hermes untuk platform Telegram, kemudian tetapkan\n"
            "     TUAH_UTUSAN_ALLOW_SHARED_TOKEN=1 dalam .env.\n"
        )
        return 3

    dibenarkan = senarai_dibenarkan()
    if not dibenarkan:
        log.error("TELEGRAM_ALLOWED_USERS kosong — UTUSAN enggan berjalan tanpa senarai kebenaran.")
        print("\nBLOCKER: TELEGRAM_ALLOWED_USERS kosong. Isi dengan ID Telegram berangka Tuan (contoh: 529973951).\n")
        return 4

    if "--semak" in sys.argv:
        try:
            saya = KlienTelegram(token).get_me()
        except TelegramRalat as exc:
            print(f"SEMAK GAGAL: Telegram menolak token ({exc.mesej})")
            return 6
        print(f"SEMAK OK: bot @{saya.get('username')} (id {saya.get('id')}), {len(dibenarkan)} pengguna dibenarkan")
        try:
            k = KlienTuah(os.environ.get("TUAH_API_BASE_URL", "http://127.0.0.1:8765")).kesihatan()
            print(f"SEMAK OK: TUAH {k.get('status')} · Warkah {'sedia' if k['warkah']['sedia'] else 'belum dikonfigurasi'}")
        except Exception as exc:  # noqa: BLE001
            print(f"SEMAK AMARAN: aplikasi TUAH tidak dapat dihubungi ({exc})")
        if token_h and sidik(token_h) == sidik(token):
            print("SEMAK PERHATIAN: token ini milik bot yang sedang diundi Hermes gateway — UTUSAN tidak boleh mula bersama-sama.")
        return 0

    pid = kunci_masih_hidup()
    if pid:
        log.error("Instance UTUSAN lain masih hidup (PID %s).", pid)
        print(f"\nBLOCKER: UTUSAN sudah berjalan (PID {pid}). Hentikan dahulu: stop_utusan.bat\n")
        return 5
    ambil_kunci()

    tg = KlienTelegram(token)
    api = KlienTuah(os.environ.get("TUAH_API_BASE_URL", "http://127.0.0.1:8765"))
    penghala = Penghala(
        tg,
        api,
        dibenarkan,
        kadar=Kadar(int(os.environ.get("TUAH_UTUSAN_RATE", "25")), 60.0),
        benarkan_kumpulan=os.environ.get("TUAH_UTUSAN_ALLOW_GROUPS", "0") == "1",
    )

    try:
        saya = tg.get_me()
        log.info("Bot disahkan: @%s (id %s)", saya.get("username"), saya.get("id"))
        tg.hapus_webhook()
        tg.set_arahan(ARAHAN_BOT)
        log.info("UTUSAN sedia. %d pengguna dibenarkan. API: %s", len(dibenarkan), api.asas)
    except TelegramRalat as exc:
        log.error("Pengesahan Telegram gagal: %s", exc.mesej)
        print(f"\nBLOCKER: Telegram menolak token ({exc.mesej}). Semak TELEGRAM_BOT_TOKEN.\n")
        lepas_kunci()
        return 6

    berhenti = {"ya": False}

    def _tamat(*_a):
        berhenti["ya"] = True

    signal.signal(signal.SIGINT, _tamat)
    signal.signal(signal.SIGTERM, _tamat)

    offset = baca_offset()
    gagal = 0
    while not berhenti["ya"]:
        try:
            kemas_kini = tg.get_updates(offset, timeout_saat=25)
            gagal = 0
            for k in kemas_kini:
                offset = int(k["update_id"]) + 1
                simpan_offset(offset)
                penghala.kendali(k)
        except TelegramRalat as exc:
            gagal += 1
            log.warning("getUpdates gagal (%s): %s", gagal, exc.mesej)
            if exc.kod == 401:
                log.error("Token ditolak (401). Berhenti.")
                break
            time.sleep(min(30, 2 * gagal))
        except ApiRalat as exc:
            log.warning("API TUAH: %s", exc.mesej)
            time.sleep(2)
        except Exception as exc:  # noqa: BLE001
            gagal += 1
            log.exception("gelung utama: %s", exc)
            time.sleep(min(30, 2 * gagal))

    log.info("UTUSAN berhenti.")
    lepas_kunci()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
