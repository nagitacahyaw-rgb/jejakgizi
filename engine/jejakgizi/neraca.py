"""Neraca massa satu angkutan: berapa kilogram dari tiap dapur yang benar-benar masuk proses pengolah?

Satu truk membawa limbah banyak dapur. Pengolah biasanya hanya punya satu tiket: total diterima dan total ditolak.
Tiket itu tidak menyebut dapur mana yang ditolak, jadi bagian tiap dapur hanya dapat dibatasi:

    paling sedikit = max(0, w - R)          seluruh yang ditolak berasal dari dapur ini
    paling banyak  = min(w, W_total - R)    tidak ada yang ditolak dari dapur ini

w = kiriman dapur setelah disamakan dengan timbangan pengolah, R = berat ditolak yang belum diketahui asalnya.
Bila paspor wadah dipindai saat penolakan, asalnya diketahui dan rentang itu menutup menjadi satu angka.
Hanya batas bawah yang boleh diklaim dapur. Data yang bertentangan menghentikan klaim, bukan ditebak.
"""
import math

TOLERANSI = 0.03   # ASUMSI tim: selisih timbang dan tetesan air sampai 3%; diukur pada Bulan 4
EPS = 1e-9


def _angka(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def neraca(kirim, terima, tolak, pindai=None, toleransi=TOLERANSI):
    """kirim: daftar (id, berat_kg) dari timbangan dapur. pindai: {id: kg ditolak} dari paspor yang dipindai."""
    pindai = dict(pindai or {})

    def henti(alasan, selisih=None):
        return dict(status="DITAHAN", alasan=alasan, proses=0.0, terbukti=0.0, selisih=selisih, dapur=[])

    if not kirim or any(not _angka(w) or w <= 0 for _, w in kirim):
        return henti("Berat kiriman belum lengkap.")
    if len({i for i, _ in kirim}) != len(kirim):
        return henti("Ada nomor kiriman yang sama dua kali.")
    if not _angka(terima) or terima <= 0 or not _angka(tolak) or tolak < 0:
        return henti("Berat diterima atau ditolak belum sah.")
    if tolak > terima + EPS:
        return henti("Berat ditolak lebih besar daripada berat diterima.")
    total = sum(w for _, w in kirim)
    selisih = terima - total
    if abs(selisih) > toleransi * total + EPS:
        return henti("Selisih timbang melewati toleransi. Klaim dihentikan sampai selisihnya dijelaskan.", selisih)
    W = {i: w * terima / total for i, w in kirim}
    if any(i not in W for i in pindai):
        return henti("Paspor yang dipindai tidak ada dalam kiriman ini.", selisih)
    if any(not _angka(r) or r < 0 or r > W[i] + EPS for i, r in pindai.items()):
        return henti("Berat ditolak per dapur tidak sah.", selisih)
    R = tolak - sum(pindai.values())
    belum = sum(w for i, w in W.items() if i not in pindai)
    if R < -0.05 or R > belum + 0.05:
        return henti("Berat ditolak per dapur tidak cocok dengan total di pengolah.", selisih)
    R = min(max(R, 0.0), belum)
    dapur = []
    for i, w in W.items():
        if i in pindai:
            bawah = atas = max(0.0, w - pindai[i])
        else:
            bawah, atas = max(0.0, w - R), min(w, belum - R)
        dapur.append(dict(id=i, bawah=bawah, atas=atas, pasti=atas - bawah < 0.05))
    proses = terima - tolak
    terbukti = min(proses, sum(d["bawah"] for d in dapur))
    return dict(status="TERBUKTI" if all(d["pasti"] for d in dapur) else "RENTANG", alasan="", proses=proses, terbukti=terbukti, selisih=selisih, dapur=dapur)
