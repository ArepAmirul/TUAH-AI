"""Polisi tindakan dan pelaksana sebenar.

Setiap tindakan yang mengubah keadaan sistem mesti melalui sini. Tindakan
berisiko tidak dilaksanakan secara langsung: ia menjadi permintaan perkenan
yang perlu diluluskan oleh pengguna.
"""
from __future__ import annotations

import json

from . import gerak, store

# ------------------------------------------------ tahap risiko setiap tindakan
POLISI: dict[str, str] = {
    "tugasan.cipta": "auto",
    "tugasan.kemas": "auto",
    "tugasan.selesai": "auto",
    "tugasan.hapus": "perlu_perkenan",
    "nota.cipta": "auto",
    "nota.hapus": "perlu_perkenan",
    "acara.cipta": "auto",
    "acara.hapus": "perlu_perkenan",
    "tetapan.kemas": "perlu_perkenan",
    "audit.kosongkan": "perlu_perkenan",
    "gerak.arahan": "perlu_perkenan",
}

SEBAB = {
    "tugasan.hapus": "Penghapusan tugasan tidak boleh dibatalkan.",
    "nota.hapus": "Penghapusan nota Khazanah tidak boleh dibatalkan.",
    "acara.hapus": "Penghapusan acara Waktu tidak boleh dibatalkan.",
    "tetapan.kemas": "Perubahan tetapan mengubah tingkah laku TUAH untuk semua permukaan.",
    "gerak.arahan": "Arahan GERAK boleh mengubah rekod luar atau menghantar mesej kepada pihak ketiga.",
    "audit.kosongkan": "Rekod audit Benteng akan dipadam.",
}


def polisi_untuk(tindakan: str) -> str:
    return POLISI.get(tindakan, "ditolak")


# ------------------------------------------------------------- pelaksanaan
def _perlu(muatan: dict, *kunci: str) -> list:
    hilang = [k for k in kunci if not str(muatan.get(k, "")).strip()]
    if hilang:
        raise ValueError(f"Medan wajib tidak lengkap: {', '.join(hilang)}")
    return [muatan[k] for k in kunci]


def laksanakan(tindakan: str, muatan: dict) -> dict:
    """Jalankan tindakan yang telah diluluskan. Melempar ValueError jika input tidak sah."""
    if polisi_untuk(tindakan) == "ditolak":
        raise PermissionError(f"Tindakan tidak dikenali atau tidak dibenarkan: {tindakan}")

    match tindakan:
        case "tugasan.cipta":
            tajuk, = _perlu(muatan, "tajuk")
            return store.cipta_tugasan(
                tajuk,
                muatan.get("nota", ""),
                muatan.get("keutamaan", "sederhana"),
                muatan.get("tarikh_akhir") or None,
            )
        case "tugasan.kemas":
            tid, = _perlu(muatan, "id")
            hasil = store.kemas_kini_tugasan(
                int(tid),
                tajuk=muatan.get("tajuk"),
                nota=muatan.get("nota"),
                keutamaan=muatan.get("keutamaan"),
                tarikh_akhir=muatan.get("tarikh_akhir"),
                status=muatan.get("status"),
            )
            if not hasil:
                raise ValueError("Tugasan tidak dijumpai.")
            return hasil
        case "tugasan.selesai":
            tid, = _perlu(muatan, "id")
            hasil = store.kemas_kini_tugasan(int(tid), status="selesai")
            if not hasil:
                raise ValueError("Tugasan tidak dijumpai.")
            return hasil
        case "tugasan.hapus":
            tid, = _perlu(muatan, "id")
            if not store.hapus_tugasan(int(tid)):
                raise ValueError("Tugasan tidak dijumpai.")
            return {"dipadam": int(tid)}
        case "nota.cipta":
            tajuk, = _perlu(muatan, "tajuk")
            return store.cipta_nota(tajuk, muatan.get("isi", ""), muatan.get("tag", ""))
        case "nota.hapus":
            nid, = _perlu(muatan, "id")
            if not store.hapus_nota(int(nid)):
                raise ValueError("Nota tidak dijumpai.")
            return {"dipadam": int(nid)}
        case "acara.cipta":
            tajuk, mula = _perlu(muatan, "tajuk", "mula")
            return store.cipta_acara(
                tajuk, mula, muatan.get("tamat") or None, muatan.get("lokasi", ""), muatan.get("nota", "")
            )
        case "tetapan.kemas":
            kemas = muatan.get("tetapan") or {}
            if not isinstance(kemas, dict) or not kemas:
                raise ValueError("Tiada tetapan untuk dikemas kini.")
            return store.simpan_tetapan(kemas)
        case "gerak.arahan":
            command, = _perlu(muatan, "command")
            return gerak.hantar(command, muatan.get("params") or {})
        case "audit.kosongkan":
            with store._cursor() as cur:  # noqa: SLF001 - utiliti pentadbiran
                cur.execute("DELETE FROM audit")
            return {"audit": "dikosongkan"}
        case _:  # pragma: no cover - dilindungi oleh polisi_untuk
            raise PermissionError(tindakan)


def butiran_tindakan(tindakan: str, muatan: dict) -> str:
    return f"{tindakan} {json.dumps(muatan, ensure_ascii=False)[:300]}"
