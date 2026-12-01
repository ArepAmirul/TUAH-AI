"""Pelayan TUAH untuk autostart Windows (tanpa tetingkap konsol).

Dijalankan oleh Task Scheduler melalui pythonw.exe. Menulis log ke
data/pelayan.log supaya kegagalan permulaan boleh didiagnosis tanpa konsol.

Ujian manual:
    .venv/Scripts/pythonw.exe tools/pelayan.py     (tiada output; semak log)
    curl -s http://127.0.0.1:8765/api/identiti
"""
from __future__ import annotations

import logging
import os
import pathlib
import sys

AKAR = pathlib.Path(__file__).resolve().parent.parent
os.chdir(AKAR)
sys.path.insert(0, str(AKAR))
(AKAR / "data").mkdir(exist_ok=True)

LOG = AKAR / "data" / "pelayan.log"
logging.basicConfig(
    filename=str(LOG),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    encoding="utf-8",
)

HOS = "127.0.0.1"
PORT = int(os.environ.get("TUAH_PORT", "8765"))


def main() -> int:
    import uvicorn

    from backend.main import app

    logging.getLogger("tuah.pelayan").info(
        "Memulakan pelayan di http://%s:%s (pid %s)", HOS, PORT, os.getpid()
    )
    try:
        uvicorn.run(app, host=HOS, port=PORT, log_config=None, access_log=False)
    except Exception:
        logging.getLogger("tuah.pelayan").exception("Pelayan berhenti dengan ralat")
        return 1
    logging.getLogger("tuah.pelayan").info("Pelayan berhenti dengan normal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
