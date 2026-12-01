"""Persediaan ujian: pangkalan data berasingan supaya data sebenar tidak tersentuh."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

_tmp = Path(tempfile.mkdtemp(prefix="tuah-ujian-"))
os.environ["TUAH_DATA_DIR"] = str(_tmp)
os.environ["TUAH_DB"] = str(_tmp / "ujian.db")
os.environ.pop("TUAH_LLM_API_KEY", None)
os.environ.pop("DEEPSEEK_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import store  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _tiada_kunci_lalai(monkeypatch):
    """Ujian tidak boleh menyentuh penyedia sebenar secara tidak sengaja."""
    monkeypatch.setenv("TUAH_LLM_API_KEY", "")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)


@pytest.fixture()
def klien():
    store.reset_untuk_ujian()
    with TestClient(app) as c:
        yield c
