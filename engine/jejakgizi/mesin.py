"""Mesin keputusan tiga gerbang JejakGizi (versi 2).

Prinsip fail-safe: makanan hanya berstatus DIMAKAN bila SEMUA syarat terbukti.
Data kosong, janggal, atau sensor yang tidak terbaca selalu dianggap tidak lolos.
Sensor gas hanya boleh menurunkan kelas, tidak pernah meloloskan makanan.
"""
import math
from dataclasses import dataclass
from typing import Optional

BATAS_MENIT = 240        # BGN (Agustus 2026): dimakan paling lambat 4 jam setelah matang
CADANGAN_SALUR = 30      # asumsi tim: menit untuk mengantar sampai dimakan; dapat diatur dapur
JENIS = ("pangan", "kemasan")
KATEGORI = ("Sumber Karbohidrat", "Sumber Protein", "Sayur", "Buah")  # Lampiran Peraturan BGN 1/2026

DIMAKAN, MAGGOT, KOMPOS, RESIDU = "DIMAKAN", "MAGGOT", "KOMPOS", "RESIDU"
MENUNGGU, DITAHAN = "MENUNGGU PETUGAS", "DITAHAN"


@dataclass(frozen=True)
class Wadah:
    berat_kg: Optional[float]
    kategori: Optional[str]
    asal: Optional[str]              # "belum_disajikan" | "sisa_piring" | None
    umur_menit: Optional[int]        # dihitung dari jam matang; None bila belum diisi
    gas: Optional[str]               # "normal" | "naik" | None bila sensor gagal
    kondisi: Optional[str]           # "baik" | "berjamur" | "banyak_tulang" | None
    petugas: Optional[str] = None    # "setuju" | "tolak" | None
    jenis: str = "pangan"            # "pangan" | "kemasan"


def _angka(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def gerbang_waktu(w, cadangan=CADANGAN_SALUR):
    """Gerbang 1: belum disajikan dan masih cukup waktu untuk dimakan sebelum 4 jam."""
    if w.asal != "belum_disajikan":
        return False, "Sisa piring atau asal tidak jelas."
    if not _angka(w.umur_menit) or w.umur_menit < 0:
        return False, "Jam matang belum diisi atau janggal."
    if w.umur_menit + cadangan > BATAS_MENIT:
        return False, "Tidak cukup waktu sebelum batas 4 jam."
    return True, "Belum disajikan dan masih dalam batas waktu."


def gerbang_sensor(w):
    """Gerbang 2: sensor gas dan pemeriksaan fisik hanya boleh menurunkan kelas."""
    if w.gas != "normal":
        return False, "Sensor gas naik atau tidak terbaca."
    if w.kondisi != "baik":
        return False, "Kondisi fisik tidak baik atau belum diperiksa."
    return True, "Sensor normal dan kondisi fisik baik."


def jalur_masih_terbuka(umur_menit, cadangan=0):
    """Dipakai aplikasi setiap detik untuk wadah yang sudah disetujui tetapi belum disalurkan.

    Umur harus menit pecahan, bukan menit yang dibulatkan ke bawah. Tepat pada menit ke-240 jalur sudah tertutup.
    """
    return _angka(umur_menit) and 0 <= umur_menit and _angka(cadangan) and cadangan >= 0 and umur_menit + cadangan < BATAS_MENIT


def putuskan(w, cadangan=CADANGAN_SALUR):
    """Mengembalikan (jalur, alasan)."""
    if w.jenis == "kemasan":
        return RESIDU, "Kemasan dan bahan bukan pangan."
    if w.jenis not in JENIS:
        return DITAHAN, "Jenis isi wadah tidak dikenal. Pilih pangan atau kemasan."
    if not _angka(cadangan) or cadangan < 0:
        return DITAHAN, "Cadangan waktu antar tidak sah."
    if not _angka(w.berat_kg) or w.berat_kg <= 0 or w.kategori not in KATEGORI:
        return DITAHAN, "Berat atau kategori belum sah. Timbang atau pilih ulang."
    lolos1, alasan1 = gerbang_waktu(w, cadangan)
    lolos2, alasan2 = gerbang_sensor(w)
    if lolos1 and lolos2:                      # Gerbang 3: keputusan petugas
        if w.petugas == "setuju":
            return DIMAKAN, "Lolos dua gerbang dan disetujui petugas."
        if w.petugas is None:
            return MENUNGGU, "Lolos dua gerbang. Petugas belum memutuskan."
        return MAGGOT, "Petugas menolak penyaluran."
    if w.kondisi in ("berjamur", "banyak_tulang"):
        return KOMPOS, "Berjamur atau banyak tulang, jadi tidak untuk manusia maupun maggot."
    return MAGGOT, alasan1 if not lolos1 else alasan2
