"""UTUSAN — pemformatan mesej Telegram dalam Bahasa Melayu."""
from __future__ import annotations

from datetime import datetime

MOTO = "Berakal dalam tindakan, beradab dalam bicara, beramanah dalam khidmat."


def esc(teks: object) -> str:
    return (
        str(teks if teks is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def potong(teks: str, had: int = 3900) -> str:
    if len(teks) <= had:
        return teks
    return teks[: had - 40].rstrip() + "\n\n<i>…dipenggal kerana panjang.</i>"


def garisan(n: int = 18) -> str:
    return "─" * n


def tarikh_pendek(iso: str | None) -> str:
    if not iso:
        return "tiada tarikh"
    for format in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(iso[:19], format).strftime("%d/%m %H:%M")
        except ValueError:
            continue
    return iso


def salam_masa() -> str:
    jam = datetime.now().hour
    if jam < 12:
        return "Selamat pagi"
    if jam < 15:
        return "Selamat tengah hari"
    if jam < 19:
        return "Selamat petang"
    return "Selamat malam"


# ------------------------------------------------------------------ papan
def papan_menu() -> list[list[dict]]:
    return [
        [{"text": "🕌 Warkah", "callback_data": "m:warkah"}, {"text": "📜 Taklimat", "callback_data": "m:taklimat"}],
        [{"text": "✅ Amanah", "callback_data": "m:amanah"}, {"text": "🗓 Waktu", "callback_data": "m:waktu"}],
        [{"text": "📚 Khazanah", "callback_data": "m:khazanah"}, {"text": "⚙️ Gerak", "callback_data": "m:gerak"}],
        [{"text": "🛡 Benteng", "callback_data": "m:benteng"}, {"text": "📡 Siaga", "callback_data": "m:siaga"}],
        [{"text": "🎯 Wawasan", "callback_data": "m:wawasan"}, {"text": "🔑 Perkenan", "callback_data": "m:perkenan"}],
        [{"text": "ℹ️ Status", "callback_data": "m:status"}, {"text": "❓ Bantuan", "callback_data": "m:help"}],
    ]


def papan_tugasan(tugasan: list[dict]) -> list[list[dict]]:
    baris: list[list[dict]] = []
    for t in tugasan[:5]:
        if t.get("status") == "selesai":
            continue
        baris.append(
            [
                {"text": f"✔ {t['tajuk'][:24]}", "callback_data": f"t:siap:{t['id']}"},
                {"text": "🗑", "callback_data": f"t:hapus:{t['id']}"},
            ]
        )
    baris.append([{"text": "➕ Cipta (taip: /amanah baru Tajuk)", "callback_data": "m:amanah"}])
    baris.append([{"text": "« Menu", "callback_data": "m:menu"}])
    return baris


def papan_perkenan(senarai: list[dict]) -> list[list[dict]]:
    baris: list[list[dict]] = []
    for p in senarai[:5]:
        baris.append(
            [
                {"text": f"✔ {p['tindakan'][:18]} #{p['id']}", "callback_data": f"p:lulus:{p['id']}"},
                {"text": "✖", "callback_data": f"p:tolak:{p['id']}"},
            ]
        )
    if not baris:
        baris.append([{"text": "Tiada permintaan", "callback_data": "m:menu"}])
    baris.append([{"text": "« Menu", "callback_data": "m:menu"}])
    return baris


# ------------------------------------------------------------- isi mesej
def teks_salam(nama: str) -> str:
    return (
        f"<b>Salam sejahtera, {esc(nama)}.</b>\n"
        "TUAH kini bersedia untuk berkhidmat. Apakah amanah yang dapat TUAH laksanakan?\n\n"
        f"<i>{esc(MOTO)}</i>\n\n"
        "Hantar mesej biasa untuk berbual dengan Warkah, atau pilih menu di bawah."
    )


def teks_bantuan() -> str:
    return (
        "<b>Panduan ringkas UTUSAN</b>\n\n"
        "/menu — menu utama\n"
        "/warkah &lt;mesej&gt; — perbualan dengan TUAH\n"
        "/amanah — senarai tugasan (taip <code>/amanah baru Tajuk</code> untuk cipta)\n"
        "/waktu — acara kalendar\n"
        "/taklimat — taklimat harian\n"
        "/khazanah — nota memori\n"
        "/gerak — status automasi n8n\n"
        "/benteng — audit keselamatan terkini\n"
        "/siaga — status komputer\n"
        "/perkenan — permintaan menunggu kelulusan\n"
        "/status — status sambungan sebenar\n"
        "/help — panduan ini\n\n"
        "Tugasan yang dicipta di sini muncul di laman TUAH, dan sebaliknya."
    )


def teks_tugasan(senarai: list[dict]) -> str:
    terbuka = [t for t in senarai if t.get("status") != "selesai"]
    if not terbuka:
        return "<b>Amanah</b>\n\nTiada tugasan terbuka, Tuan. Semua telah disempurnakan."
    baris = [f"<b>Amanah terbuka</b> ({len(terbuka)})\n"]
    for t in terbuka[:12]:
        tanda = "⚠️ " if t.get("terlewat") else ""
        keutamaan = {"tinggi": "🔴", "sederhana": "🟡", "rendah": "⚪"}.get(t.get("keutamaan", ""), "")
        baris.append(
            f"{keutamaan} {tanda}<b>{esc(t['tajuk'])}</b>\n"
            f"   <i>#{t['id']} · {esc(tarikh_pendek(t.get('tarikh_akhir')))}</i>"
        )
    if len(terbuka) > 12:
        baris.append(f"\n<i>…dan {len(terbuka) - 12} lagi. Lihat laman TUAH.</i>")
    return "\n".join(baris)


def teks_waktu(acara: list[dict]) -> str:
    if not acara:
        return "<b>Waktu</b>\n\nTiada acara dalam kalendar."
    baris = ["<b>Jadual</b>\n"]
    for a in acara[:12]:
        baris.append(
            f"• <b>{esc(a['tajuk'])}</b>\n"
            f"   {esc(tarikh_pendek(a.get('mula')))}"
            + (f" · {esc(a.get('lokasi'))}" if a.get("lokasi") else "")
        )
    return "\n".join(baris)


def teks_khazanah(nota: list[dict]) -> str:
    if not nota:
        return "<b>Khazanah</b>\n\nBelum ada nota disimpan."
    baris = [f"<b>Khazanah</b> ({len(nota)} nota)\n"]
    for n in nota[:8]:
        tag = f"[{esc(n['tag'])}] " if n.get("tag") else ""
        isi = (n.get("isi") or "").strip().replace("\n", " ")
        baris.append(f"• {tag}<b>{esc(n['tajuk'])}</b>\n   <i>{esc(isi[:120])}</i>")
    return "\n".join(baris)


def teks_taklimat(t: dict) -> str:
    masa = t.get("masa", {})
    cuaca = t.get("cuaca", {})
    baris = [
        f"<b>Taklimat Wawasan</b>\n<i>{esc(masa.get('tarikh_melayu', ''))} · {esc(masa.get('jam', ''))} MYT</i>\n",
        esc(t.get("salam", "")),
        "",
    ]
    if cuaca.get("status") == "ok":
        baris.append(
            f"🌤 <b>{esc(cuaca.get('keadaan'))}</b> {esc(cuaca.get('suhu_c'))}°C "
            f"(terasa {esc(cuaca.get('terasa_c'))}°C), kelembapan {esc(cuaca.get('kelembapan'))}%"
        )
    else:
        baris.append(f"🌤 Cuaca tidak tersedia: {esc(cuaca.get('sebab', 'tiada sumber'))}")

    jadual = t.get("jadual_hari_ini") or []
    baris.append("\n<b>Jadual hari ini</b>")
    baris.append(
        "\n".join(f"• {esc(a['mula'][11:16])} {esc(a['tajuk'])}" for a in jadual)
        if jadual
        else "<i>tiada acara</i>"
    )

    tugasan = t.get("tugasan_tertunggak") or []
    baris.append(f"\n<b>Amanah terbuka</b> ({len(tugasan)})")
    baris.append(
        "\n".join(f"• {esc(x['tajuk'])}" for x in tugasan[:6]) if tugasan else "<i>tiada</i>"
    )

    per = t.get("peribahasa")
    if per:
        baris.append(f"\n<i>“{esc(per['peribahasa'])}”</i>\n{esc(per['maksud'])}")
    if t.get("perkenan_menunggu"):
        baris.append(f"\n🔑 <b>{t['perkenan_menunggu']}</b> permintaan menunggu perkenan.")
    return "\n".join(baris)


def teks_status(k: dict, gerak: dict | None) -> str:
    warkah = k.get("warkah", {})
    baris = [
        "<b>Status TUAH</b>\n",
        f"• API: <b>{esc(k.get('status'))}</b> · v{esc(k.get('versi'))}",
        f"• Masa MYT: {esc(str(k.get('masa_myt', ''))[:19].replace('T', ' '))}",
        f"• Warkah: <b>{'sedia' if warkah.get('sedia') else 'belum dikonfigurasi'}</b> "
        f"({esc(warkah.get('model', '—'))})",
        f"• Nadi: {esc((k.get('keadaan') or {}).get('label', '—'))}",
    ]
    if gerak is not None:
        semakan = gerak.get("semakan")
        if semakan is None:
            baris.append(f"• GERAK: token {'ditetapkan' if gerak.get('token_ditetapkan') else 'tiada'}")
        else:
            baris.append(f"• GERAK: <b>{'berjaya' if semakan.get('ok') else 'gagal'}</b>")
    return "\n".join(baris)


def teks_siaga(s: dict) -> str:
    baris = [f"<b>Siaga</b>\n\n• Hos: {esc(s.get('hos'))}\n• Sistem: {esc(s.get('sistem'))}"]
    if s.get("psutil"):
        baris.append(
            f"• CPU: <b>{esc(s.get('cpu_peratus'))}%</b>\n"
            f"• RAM: <b>{esc(s.get('ram_peratus'))}%</b> ({esc(s.get('ram_tersedia_gb'))} GB bebas)\n"
            f"• Cakera: <b>{esc(s.get('cakera_peratus'))}%</b> ({esc(s.get('cakera_bebas_gb'))} GB bebas)"
        )
    else:
        baris.append("<i>Metrik hos tidak tersedia (psutil tiada).</i>")
    baris.append(f"• Masa pelayan: {esc(s.get('masa_pelayan_s'))} s")
    return "\n".join(baris)


def teks_benteng(audit: list[dict]) -> str:
    if not audit:
        return "<b>Benteng</b>\n\nTiada rekod audit."
    baris = ["<b>Benteng — audit terkini</b>\n"]
    for a in audit[:8]:
        masa = datetime.fromtimestamp(a["masa"]).strftime("%d/%m %H:%M")
        hasil = {"ok": "✅", "ditolak": "⛔", "perkenan": "🔑", "gagal": "⚠️", "tidak_disahkan": "❔"}.get(
            a.get("hasil", ""), "•"
        )
        baris.append(f"{hasil} <code>{masa}</code> {esc(a['tindakan'])}")
    return "\n".join(baris)


def teks_gerak(g: dict) -> str:
    baris = ["<b>Gerak — automasi n8n</b>\n"]
    baris.append(f"• Token: {'ditetapkan' if g.get('token_ditetapkan') else 'tiada'}")
    semakan = g.get("semakan")
    if semakan:
        baris.append(f"• Denyutan: <b>{'berjaya' if semakan.get('ok') else 'gagal'}</b> · {esc(semakan.get('masa', ''))}")
    aktif = [a for a in g.get("arahan", []) if a.get("status") == "aktif"]
    baris.append(f"• Arahan aktif: {len(aktif)}")
    for a in aktif:
        baris.append(f"   – <code>{esc(a['command'])}</code>")
    baris.append("\n<i>GERAK-02 hingga GERAK-10 belum dilaksanakan.</i>")
    return "\n".join(baris)


def teks_wawasan() -> str:
    return (
        "<b>Wawasan — pembantu kerjaya</b>\n\n"
        "Modul ini belum dilaksanakan. TUAH tidak akan memaparkan peluang kerja rekaan.\n"
        "Keperluan: sumber peluang yang sah (API/suapan rasmi), penyimpanan resume yang disulitkan, "
        "dan semakan manusia sebelum sebarang permohonan dihantar."
    )
