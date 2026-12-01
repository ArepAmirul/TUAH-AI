"""Semak pangkalan data TUAH dan tulis WAL ke fail .db.

Guna apabila jadual kelihatan kosong dalam alat luar (DB Browser, VS Code SQLite):
    .venv/Scripts/python.exe tools/semak_db.py
    .venv/Scripts/python.exe tools/semak_db.py --checkpoint
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
DB = Path(__import__("os").environ.get("TUAH_DB", AKAR / "data" / "tuah.db"))
JADUAL = ["tugasan", "khazanah", "waktu", "perkenan", "audit", "warkah", "tetapan"]


def saiz(p: Path) -> str:
    return f"{p.stat().st_size / 1024:.1f} KB" if p.exists() else "—"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", action="store_true", help="tulis WAL ke .db (TRUNCATE)")
    args = ap.parse_args()

    if not DB.exists():
        print(f"GAGAL: {DB} tidak dijumpai")
        return 1

    con = sqlite3.connect(str(DB))
    mod = con.execute("PRAGMA journal_mode").fetchone()[0]
    print(f"Pangkalan data : {DB}")
    print(f"Mod jurnal     : {mod}")
    print(f"Saiz .db       : {saiz(DB)}   WAL: {saiz(DB.with_name(DB.name + '-wal'))}\n")

    for jadual in JADUAL:
        try:
            jumlah = con.execute(f"SELECT COUNT(*) FROM {jadual}").fetchone()[0]
        except sqlite3.Error as exc:
            jumlah = f"RALAT ({exc})"
        print(f"  {jadual:10s} {jumlah}")

    if args.checkpoint or mod == "wal":
        hasil = con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        print(f"\nwal_checkpoint : busy={hasil[0]} log={hasil[1]} ditulis={hasil[2]}")
        print(f"Saiz .db       : {saiz(DB)}   WAL: {saiz(DB.with_name(DB.name + '-wal'))}")
        print("Data kini berada dalam fail .db — alat luar akan nampak rekod yang sama.")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
