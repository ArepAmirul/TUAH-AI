"""Mesin keadaan Nadi TUAH.

Keadaan hanya berubah apabila ada aktiviti sebenar pada pelayan: permintaan
diproses, perkenan menunggu, ralat berlaku. Tiada keadaan "berjaya" yang
disimulasikan.
"""
from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from enum import Enum


class Keadaan(str, Enum):
    BERSEDIA = "bersedia"
    MENDENGAR = "mendengar"
    MENIMBANG = "menimbang"
    MELAKSANAKAN = "melaksanakan"
    MENYAMPAIKAN = "menyampaikan"
    MENANTI_PERKENAN = "menanti_perkenan"
    GANGGUAN = "gangguan"
    TIDAK_BERSAMBUNG = "tidak_bersambung"


LABEL = {
    Keadaan.BERSEDIA: ("Bersedia", "Standby"),
    Keadaan.MENDENGAR: ("Mendengar", "Listening"),
    Keadaan.MENIMBANG: ("Menimbang", "Thinking"),
    Keadaan.MELAKSANAKAN: ("Melaksanakan Amanah", "Executing"),
    Keadaan.MENYAMPAIKAN: ("Menyampaikan", "Speaking"),
    Keadaan.MENANTI_PERKENAN: ("Menanti Perkenan", "Awaiting Approval"),
    Keadaan.GANGGUAN: ("Gangguan Sistem", "Error"),
    Keadaan.TIDAK_BERSAMBUNG: ("Tidak Bersambung", "Offline"),
}


class MesinKeadaan:
    def __init__(self) -> None:
        self._keadaan: Keadaan = Keadaan.BERSEDIA
        self._sejak: float = time.time()
        self._butiran: str = ""
        self._pendengar: set[asyncio.Queue] = set()
        self._history: list[dict] = []
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------ pembaca
    def snapshot(self) -> dict:
        nama, inggeris = LABEL[self._keadaan]
        return {
            "keadaan": self._keadaan.value,
            "label": nama,
            "label_inggeris": inggeris,
            "sejak": self._sejak,
            "butiran": self._butiran,
        }

    # ------------------------------------------------------------ pendengar
    def langgan(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=32)
        self._pendengar.add(q)
        return q

    def berhenti_langgan(self, q: asyncio.Queue) -> None:
        self._pendengar.discard(q)

    def _sebar(self, mesej: dict) -> None:
        for q in list(self._pendengar):
            try:
                q.put_nowait(mesej)
            except asyncio.QueueFull:  # pelanggan lambat; buang mesej tertua
                try:
                    q.get_nowait()
                    q.put_nowait(mesej)
                except Exception:
                    pass

    # ------------------------------------------------------------- penulis
    async def set(self, keadaan: Keadaan, butiran: str = "") -> dict:
        async with self._lock:
            if keadaan == self._keadaan and butiran == self._butiran:
                return self.snapshot()
            self._keadaan = keadaan
            self._sejak = time.time()
            self._butiran = butiran
            snap = self.snapshot()
            self._history.append({**snap, "masa": self._sejak})
            self._history = self._history[-50:]
            self._sebar({"jenis": "keadaan", **snap})
            return snap

    @asynccontextmanager
    async def semasa(self, keadaan: Keadaan, butiran: str = ""):
        """Tetapkan keadaan sepanjang satu operasi, pulih kepada BERSEDIA."""
        sebelumnya = self.snapshot()
        await self.set(keadaan, butiran)
        try:
            yield
        finally:
            # kembali ke keadaan rehat asal (bukan keadaan sementara lain)
            if sebelumnya["keadaan"] == Keadaan.MENANTI_PERKENAN.value:
                await self.set(Keadaan.MENANTI_PERKENAN, sebelumnya["butiran"])
            else:
                await self.set(Keadaan.BERSEDIA, "")

    def sejarah(self) -> list[dict]:
        return list(self._history)


mesin = MesinKeadaan()
