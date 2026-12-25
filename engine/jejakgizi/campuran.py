"""Kalkulator campuran pakan maggot BSF.

Batas acuan lemak 16% berasal dari Lu dkk. (2023). Abstraknya tidak menyebut basis
kering atau basah, sehingga hitungan memakai basis kering. Lemak per berat basah
selalu lebih kecil daripada per berat kering, jadi campuran yang lolos di sini
juga lolos bila batas itu ternyata memakai basis basah.
"""
import math
from dataclasses import dataclass
from typing import Optional

BATAS_LEMAK = 16.0


@dataclass(frozen=True)
class Kiriman:
    nama: str
    berat_kg: Optional[float]      # berat basah
    bahan_kering: Optional[float]  # % berat basah
    lemak: Optional[float]         # % berat kering


def sah(k):
    ang = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    return (ang(k.berat_kg) and k.berat_kg > 0 and ang(k.bahan_kering) and 0 < k.bahan_kering <= 100
            and ang(k.lemak) and 0 <= k.lemak <= 100)


def lemak_campuran(ks, x):
    bk = sum(a * k.bahan_kering for k, a in zip(ks, x))
    return sum(a * k.bahan_kering * k.lemak for k, a in zip(ks, x)) / bk if bk > 0 else 0.0


def lemak_rumus_v1(ks, x):
    """Rumus prototipe awal: rata-rata persen tertimbang berat basah."""
    t = sum(x)
    return sum(a * k.lemak for k, a in zip(ks, x)) / t if t > 0 else 0.0


def susun(ks, batas=BATAS_LEMAK, langkah=0.5):
    """Berat basah terbanyak untuk maggot dengan lemak campuran <= batas.

    Satu kendala linear, jadi penyelesaian optimal didapat dengan memasukkan semua
    kiriman di bawah batas, lalu kiriman berlemak dari 'biaya' lemak terkecil per kg.
    langkah: pembulatan ke bawah (kg) untuk kiriman yang dibagi; None = tanpa pembulatan.
    """
    x = [0.0] * len(ks)
    ruang, tinggi = 0.0, []
    for i, k in enumerate(ks):
        if not sah(k):
            continue
        biaya = k.bahan_kering * (k.lemak - batas)
        if biaya <= 0:
            x[i] = float(k.berat_kg)
            ruang -= biaya * k.berat_kg
        else:
            tinggi.append((biaya, i))
    for biaya, i in sorted(tinggi):
        a = min(ks[i].berat_kg, ruang / biaya)
        if langkah and a < ks[i].berat_kg:
            a = math.floor(a / langkah + 1e-9) * langkah
        x[i] = float(a)
        ruang -= biaya * a
    ditahan = [k.nama for k in ks if not sah(k)]
    kompos = [k.berat_kg - a if sah(k) else 0.0 for k, a in zip(ks, x)]
    idx = [i for i, k in enumerate(ks) if sah(k)]
    return {"maggot": x, "kompos": kompos, "ditahan": ditahan,
            "lemak": lemak_campuran([ks[i] for i in idx], [x[i] for i in idx])}
