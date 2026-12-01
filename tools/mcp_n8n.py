"""Klien MCP n8n melalui HTTP JSON-RPC (fallback apabila alat MCP tidak tersedia).

Membaca URL + token daripada ~/AppData/Local/hermes/config.yaml supaya tiada
rahsia perlu ditaip atau dipaparkan.

    .venv/Scripts/python.exe tools/mcp_n8n.py tools/list
    .venv/Scripts/python.exe tools/mcp_n8n.py call <nama_alat> '<json args>'
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(os.environ.get("LOCALAPPDATA", "")) / "hermes" / "config.yaml"


def konfigurasi() -> tuple[str, str]:
    """URL daripada config.yaml; token: MCP_MCP_N8N_API_KEY (Hermes .env) diutamakan."""
    teks = CONFIG.read_text(encoding="utf-8", errors="replace")
    blok = teks.split("MCP N8N:", 1)[1]
    url = re.search(r"url:\s*(\S+)", blok)
    if not url:
        raise SystemExit("URL MCP N8N tidak dijumpai dalam config.yaml")
    token = None
    env = CONFIG.with_suffix("").with_name(".env")
    if env.exists():
        for baris in env.read_text(encoding="utf-8", errors="replace").splitlines():
            if baris.startswith("MCP_MCP_N8N_API_KEY="):
                token = baris.split("=", 1)[1].strip().strip('"').strip("'")
    if not token:
        cari = re.search(r"Authorization:\s*Bearer\s+(\S+)", blok)
        token = cari.group(1).strip() if cari else None
    if not token:
        raise SystemExit("Token MCP N8N tiada (MCP_MCP_N8N_API_KEY / Authorization)")
    return url.group(1).strip(), token


def panggil(url: str, token: str, kaedah: str, params: dict | None = None, sid: str | None = None) -> dict:
    muatan = {"jsonrpc": "2.0", "id": 1, "method": kaedah}
    if params is not None:
        muatan["params"] = params
    req = urllib.request.Request(
        url,
        data=json.dumps(muatan).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            mentah = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        badan = exc.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"MCP HTTP {exc.code}: {badan}") from exc
    if mentah.startswith("event:"):
        for baris in mentah.splitlines():
            if baris.startswith("data:"):
                mentah = baris[5:].strip()
                break
    return json.loads(mentah)


def main() -> int:
    url, token = konfigurasi()
    arahan = sys.argv[1] if len(sys.argv) > 1 else "tools/list"

    if arahan == "tools/list":
        panggil(url, token, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                           "clientInfo": {"name": "tuah", "version": "1"}})
        hasil = panggil(url, token, "tools/list")
        for t in hasil.get("result", {}).get("tools", []):
            print(t["name"], "—", (t.get("description") or "")[:70])
        return 0

    if arahan == "call":
        nama = sys.argv[2]
        args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        panggil(url, token, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                           "clientInfo": {"name": "tuah", "version": "1"}})
        hasil = panggil(url, token, "tools/call", {"name": nama, "arguments": args})
        keluar = None
        for a in sys.argv:
            if a.startswith("--out="):
                keluar = a.split("=", 1)[1]
        if keluar:
            Path(keluar).write_text(json.dumps(hasil, ensure_ascii=False), encoding="utf-8")
            print(f"disimpan: {keluar} ({len(json.dumps(hasil))} bait)")
        else:
            print(json.dumps(hasil, ensure_ascii=False)[:4000])
        return 0

    print("penggunaan: tools/list | call <alat> <json>")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
