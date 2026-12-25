"""Seberapa jauh taksiran mata meleset dari timbangan? Memakai 678 porsi LeFood-Set (Sari dkk., 2025, CC BY 4.0).

Pengamat memberi nilai 1 (utuh) sampai 7 (habis). Setiap nilai diterjemahkan menjadi persen sisa dengan nilai tengah
porsi lain (validasi silang 10 lipat), jadi pengamat mendapat terjemahan yang paling menguntungkan.
Pakai: python uji_taksir.py <data_original.xlsx>
"""
import json, os, sys
import numpy as np, pandas as pd
from sklearn.model_selection import KFold
AKAR = os.path.dirname(os.path.abspath(__file__))
d = pd.read_excel(sys.argv[1]); d.columns = ["id", "nama", "bef", "wb", "aft", "wa", "vis"]; d["pct"] = 100 * (d.wa / d.wb).clip(0, 1); p = np.zeros(len(d))
for tr, te in KFold(10, shuffle=True, random_state=0).split(d): p[te] = d.iloc[te].vis.map(d.iloc[tr].groupby("vis").pct.median())
e = np.abs(p - d.pct.values); s = d.pct.between(5, 95).values
R = dict(n=len(d), mae_semua=float(e.mean()), n_sebagian=int(s.sum()), mae_sebagian=float(e[s].mean()), lebih_10_poin=float((e[s] > 10).mean()))
json.dump(R, open(f"{AKAR}/hasil/ringkasan_taksir.json", "w"), indent=1); print(R)
