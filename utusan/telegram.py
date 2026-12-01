"""UTUSAN — klien Telegram Bot API (stdlib sahaja).

Hanya satu proses boleh mengundi (long poll) satu token bot. Modul ini
menyediakan operasi minimum yang diperlukan UTUSAN, dan tiada apa-apa lain.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


class TelegramRalat(Exception):
    def __init__(self, mesej: str, kod: int | None = None, butiran: str = ""):
        super().__init__(mesej)
        self.mesej = mesej
        self.kod = kod
        self.butiran = butiran


class KlienTelegram:
    """Pembalut nipis di atas https://api.telegram.org/bot<token>/<method>."""

    def __init__(self, token: str, asas: str = "https://api.telegram.org", timeout: float = 35.0):
        self.token = token
        self.asas = asas.rstrip("/")
        self.timeout = timeout

    # ------------------------------------------------------------- teras
    def _panggil(self, kaedah: str, muatan: dict | None = None) -> dict:
        url = f"{self.asas}/bot{self.token}/{kaedah}"
        data = json.dumps(muatan or {}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json", "User-Agent": "TUAH-UTUSAN/1"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 - hos tetap
                badan = json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            mentah = exc.read().decode("utf-8", "replace")[:400]
            cuba = _json(mentah)
            mesej = (cuba.get("description") if cuba else None) or f"Telegram HTTP {exc.code}"
            raise TelegramRalat(mesej, kod=exc.code, butiran=mentah) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise TelegramRalat(f"Rangkaian Telegram gagal: {type(exc).__name__}", kod=502) from exc

        if not badan.get("ok"):
            raise TelegramRalat(
                str(badan.get("description") or "Telegram menolak permintaan"),
                kod=badan.get("error_code"),
                butiran=json.dumps(badan)[:400],
            )
        return badan.get("result")

    # ------------------------------------------------------------ kaedah
    def get_me(self) -> dict:
        return self._panggil("getMe")

    def hapus_webhook(self) -> bool:
        """Penting: jika webhook ditetapkan, getUpdates akan gagal."""
        return bool(self._panggil("deleteWebhook", {"drop_pending_updates": False}))

    def get_updates(self, offset: int | None = None, timeout_saat: int = 25) -> list[dict]:
        muatan: dict = {
            "timeout": timeout_saat,
            "allowed_updates": ["message", "callback_query"],
        }
        if offset:
            muatan["offset"] = offset
        return self._panggil("getUpdates", muatan) or []

    def hantar(self, chat_id: int | str, teks: str, papan: list | None = None) -> dict:
        muatan: dict = {
            "chat_id": chat_id,
            "text": teks,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if papan:
            muatan["reply_markup"] = {"inline_keyboard": papan}
        return self._panggil("sendMessage", muatan)

    def sunting(self, chat_id: int | str, message_id: int, teks: str, papan: list | None = None) -> dict:
        muatan: dict = {"chat_id": chat_id, "message_id": message_id, "text": teks, "parse_mode": "HTML"}
        if papan is not None:
            muatan["reply_markup"] = {"inline_keyboard": papan}
        return self._panggil("editMessageText", muatan)

    def jawab_callback(self, callback_id: str, teks: str = "", papar: bool = False) -> bool:
        return bool(self._panggil("answerCallbackQuery", {"callback_query_id": callback_id, "text": teks[:190], "show_alert": papar}))

    def sedang_menaip(self, chat_id: int | str, aksi: str = "typing") -> None:
        try:
            self._panggil("sendChatAction", {"chat_id": chat_id, "action": aksi})
        except TelegramRalat:
            pass  # indikator tidak kritikal

    def set_arahan(self, senarai: list[tuple[str, str]]) -> bool:
        return bool(self._panggil("setMyCommands", {"commands": [{"command": k, "description": v} for k, v in senarai]}))

    def fail(self, file_id: str) -> bytes:
        info = self._panggil("getFile", {"file_id": file_id}) or {}
        laluan = info.get("file_path")
        if not laluan:
            raise TelegramRalat("Telegram tidak memulangkan laluan fail.")
        url = f"{self.asas}/file/bot{self.token}/{urllib.parse.quote(laluan)}"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:  # noqa: S310 - hos tetap
                return resp.read()
        except urllib.error.HTTPError as exc:
            raise TelegramRalat(f"Muat turun fail gagal (HTTP {exc.code})", kod=exc.code) from exc


def _json(teks: str) -> dict:
    try:
        nilai = json.loads(teks)
    except (ValueError, TypeError):
        return {}
    return nilai if isinstance(nilai, dict) else {}
