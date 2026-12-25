"""Menghitung Tabel 4 (skenario dampak) dan Tabel 8 (titik impas) proposal. Semua masukan adalah asumsi atau angka dari sumber yang ditulis di bawah.

Pakai: python proyeksi.py. Hasil: hasil/proyeksi_dampak.json
"""
import json, math, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
HARI = 220                                   # ASUMSI: hari operasi per tahun
BAGI = dict(makan=.10, maggot=.80, kompos=.10)   # ASUMSI tim, diukur pada Bulan 2
MAGGOT, KASGOT = .20, .32                    # Mertenat dkk. (2019), dari berat basah
TPA = 0.15 * 0.5 * 0.8 * 0.5 * 16 / 12 * 28  # ton CO2e per ton basah: DOC x DOCf x MCF x F x 16/12 x GWP metana 28
BSF, KOMPOS = .035, .111                     # Mertenat dkk. (2019), ton CO2e per ton
KG = {"28,6 (Garda Pangan, 913,8 kg / 32 mitra)": 913.8 / 32, "52 (batas bawah Ghani, 2026)": 52.0, "100 (nilai tengah Ghani, 2026)": (52.01 + 147.95) / 2}
D = {}
for nama, kg in KG.items():
    t = kg * HARI / 1000; mg = t * BAGI["maggot"] * MAGGOT
    D[nama] = dict(ton=t, dimakan=t * BAGI["makan"], maggot=mg, kasgot=t * BAGI["maggot"] * KASGOT, nilai_juta=[mg * 6, mg * 10],
                   emisi_bila_tadinya_tpa=t * TPA - t * BAGI["maggot"] * BSF - t * BAGI["kompos"] * KOMPOS, emisi_bila_tadinya_pakan=0.0)
TETAP = 9000                                 # ASUMSI: ribu rupiah per bulan
F = {}
for nama, harga, layanan, alat in (("Aplikasi", 250, 50, 0), ("Stasiun 500", 500, 300, 4000), ("Stasiun 750", 750, 300, 4000), ("Stasiun 1000", 1000, 300, 4000)):
    m = harga - layanan
    F[nama] = dict(margin_ribu=m, dapur_tutup_biaya_tetap=math.ceil(TETAP / m), dapur_modal_kembali_24_bulan=next(n for n in range(1, 5000) if 24 * (m * n - TETAP) >= alat * n) if alat else None)
json.dump(dict(faktor_tpa=TPA, dampak=D, seratus_dapur={k: dict(ton=100 * v["ton"], co2e=100 * v["emisi_bila_tadinya_tpa"]) for k, v in D.items()}, titik_impas=F), open("hasil/proyeksi_dampak.json", "w"), indent=1)
print(open("hasil/proyeksi_dampak.json").read())
