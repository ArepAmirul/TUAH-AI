"""Tambah simpanan data MASUK dan KELUAR pada audit GERAK-01.

Mengemas kini dua nod dalam workflow n8n melalui MCP:
  * Benteng - Sahkan & Fahami  → sertakan input_json / output_json
  * Catat Audit               → tulis lajur `input` dan `output` (baru ditambah)

    .venv/Scripts/python.exe tools/gerak_tambah_io.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR / "tools"))

from mcp_n8n import konfigurasi, panggil  # noqa: E402

WF = "pcZV8FawnStfa4IJ"
TEMP = AKAR / "presentation" / "tmp_wf.json"

TAIL_LAMA = """const logId = 'gerak01-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);

return [{
  json: {
    ok: kod === 200,
    kod: kod,
    status: status,
    command: arahan,
    request_id: reqId,
    workflow: 'GERAK-01',
    masa_myt: masaMyt,
    mesej: mesej,
    hasil: hasil,
    log_id: logId,
    aktor: sumber
  }
}];"""

TAIL_BARU = """const logId = 'gerak01-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);

const sampul = {
  ok: kod === 200,
  kod: kod,
  status: status,
  command: arahan,
  request_id: reqId,
  workflow: 'GERAK-01',
  masa_myt: masaMyt,
  mesej: mesej,
  hasil: hasil,
  log_id: logId,
  aktor: sumber
};

// Data masuk dan data keluar disimpan bersama audit supaya setiap panggilan
// boleh disemak semula tanpa perlu membuka log pelaksanaan.
const potong = (nilai, had) => {
  const teks = typeof nilai === 'string' ? nilai : JSON.stringify(nilai);
  return teks.length > had ? teks.slice(0, had - 12) + '…[dipotong]' : teks;
};

return [{
  json: {
    ...sampul,
    input_json: potong(badan, 900),
    output_json: potong(sampul, 900)
  }
}];"""


def rpc(kaedah: str) -> dict:
    url, token = konfigurasi()
    panggil(url, token, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                       "clientInfo": {"name": "tuah", "version": "1"}})
    return panggil(url, token, "tools/call", {"name": "get_workflow_details",
                                              "arguments": {"workflowId": WF, "detailLevel": "full"}})


def skema_lajur(nama: str) -> dict:
    return {"id": nama, "displayName": nama, "required": False, "defaultMatch": False,
            "display": True, "type": "string", "readOnly": False, "removed": False}


def main() -> int:
    hasil = rpc("get_workflow_details")
    wf = hasil["result"]["structuredContent"]["workflow"]
    nod = {n["name"]: n for n in wf["nodes"]}

    kod = nod["Benteng - Sahkan & Fahami"]["parameters"]["jsCode"]
    if "input_json" in kod:
        print("Workflow sudah mengandungi input_json — tiada perubahan.")
        return 0
    if TAIL_LAMA not in kod:
        print("GAGAL: corak penghujung jsCode tidak sepadan. Semak manual.")
        return 2
    kod_baru = kod.replace(TAIL_LAMA, TAIL_BARU)

    audit = json.loads(json.dumps(nod["Catat Audit"]["parameters"]))
    audit["columns"]["value"]["input"] = "={{ $json.input_json }}"
    audit["columns"]["value"]["output"] = "={{ $json.output_json }}"
    skema = audit["columns"].get("schema") or []
    ada = {s["id"] for s in skema}
    for nama in ("input", "output"):
        if nama not in ada:
            skema.append(skema_lajur(nama))
    audit["columns"]["schema"] = skema

    muatan = {
        "workflowId": WF,
        "operations": [
            {"type": "updateNodeParameters", "nodeName": "Benteng - Sahkan & Fahami",
             "parameters": {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": kod_baru},
             "replace": True},
            {"type": "updateNodeParameters", "nodeName": "Catat Audit",
             "parameters": audit, "replace": True},
        ],
    }
    (AKAR / "presentation" / "tmp_update.json").write_text(json.dumps(muatan, ensure_ascii=False), encoding="utf-8")

    url, token = konfigurasi()
    panggil(url, token, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                       "clientInfo": {"name": "tuah", "version": "1"}})
    jawab = panggil(url, token, "tools/call", {"name": "update_workflow", "arguments": muatan})
    teks = json.dumps(jawab, ensure_ascii=False)
    print(teks[:1200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
