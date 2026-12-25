"""Ekspor laporan harian sesuai Format A dan B Lampiran Peraturan BGN No. 1 Tahun 2026.

Format A: sisa pangan di SPPG (belum disajikan). Format B: sisa dari wadah yang kembali.
Kolom: No, Tanggal Pendataan, Berat per Kategori (kg), Total (kg), Keterangan Bahan Sisa.
Kemasan tidak ikut dihitung sebagai sisa pangan; beratnya masuk catatan sampah.
"""
import csv
from xml.sax.saxutils import escape
from collections import OrderedDict
from .mesin import KATEGORI

JUDUL = {"A": "Format A. Sisa Pangan di SPPG", "B": "Format B. Sisa Pangan dari Wadah yang Kembali"}
KOLOM = ["No", "Tanggal Pendataan", *[f"{k} (kg)" for k in KATEGORI], "Total (kg)", "Keterangan Bahan Sisa"]
ASAL = {"belum_disajikan": "A", "sisa_piring": "B"}


def rekap(catatan):
    """catatan: daftar dict tanggal, asal, kategori, berat_kg, bahan, jenis. Mengembalikan baris per format."""
    out = {"A": OrderedDict(), "B": OrderedDict()}
    for c in catatan:
        if c.get("jenis", "pangan") == "kemasan":
            continue
        if c["asal"] not in ASAL or c["kategori"] not in KATEGORI or not c["berat_kg"] > 0:
            raise ValueError(f"Catatan belum lengkap: {c}")
        r = out[ASAL[c["asal"]]].setdefault(c["tanggal"], {"kg": dict.fromkeys(KATEGORI, 0.0), "bahan": []})
        r["kg"][c["kategori"]] += c["berat_kg"]
        if c["bahan"] not in r["bahan"]:
            r["bahan"].append(c["bahan"])
    hasil = {}
    for f, hari in out.items():
        hasil[f] = [[n, t, *[round(r["kg"][k], 2) for k in KATEGORI], round(sum(r["kg"].values()), 2), "; ".join(r["bahan"])]
                    for n, (t, r) in enumerate(sorted(hari.items()), 1)]
    return hasil


def aman_csv(v):
    """Teks yang diawali tanda rumus diberi petik agar tidak dijalankan Excel."""
    return "'" + v if isinstance(v, str) and v.lstrip()[:1] in ("=", "+", "-", "@") and v.strip() else v


def tulis_csv(catatan, path):
    h = rekap(catatan)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        for f in "AB":
            w.writerow([JUDUL[f]]); w.writerow(KOLOM); w.writerows([[aman_csv(v) for v in r] for r in h[f]]); w.writerow([])
    return h


def tulis_pdf(catatan, path, dapur="[Nama SPPG]"):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    h, st = rekap(catatan), getSampleStyleSheet()
    kecil = st["BodyText"].clone("k", fontSize=9, leading=11)
    isi = [Paragraph("Laporan Harian Sisa Pangan", st["Title"]),
           Paragraph(f"{escape(dapur)}. Disusun otomatis oleh JejakGizi mengikuti Lampiran Peraturan BGN No. 1 Tahun 2026.", st["BodyText"])]
    for f in "AB":
        baris = [[Paragraph(f"<b>{k}</b>", kecil) for k in KOLOM]]
        baris += [[*(str(v).replace(".", ",") if isinstance(v, float) else v for v in r[:-1]), Paragraph(escape(r[-1]), kecil)] for r in h[f]]
        t = Table(baris, colWidths=[28, 80, 85, 75, 60, 60, 60, 300], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#8a968d")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf5ee")), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
        isi += [Spacer(1, 14), Paragraph(JUDUL[f], st["Heading3"]), t]
    isi += [Spacer(1, 26), Paragraph("Petugas pencatat: ____________________ &nbsp;&nbsp;&nbsp; Kepala SPPG: ____________________", st["BodyText"])]
    SimpleDocTemplate(path, pagesize=landscape(A4), leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36).build(isi)
