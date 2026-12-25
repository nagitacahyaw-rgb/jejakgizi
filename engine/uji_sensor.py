"""Membandingkan delapan sensor gas pada data terbuka daging sapi (Surjith dan Raj, 2025, CC BY 4.0).

Satu potong daging, 1.735 menit, jumlah bakteri (TVC) tertulis di setiap baris. Pertanyaannya sempit: sensor mana yang
paling jelas membedakan daging busuk (TVC >= 5 log) dari yang belum, dan kapan alarm sederhana berbunyi.
Data hanya satu sampel, jadi angka ini memilih kandidat sensor dan BUKAN akurasi alat JejakGizi.
Pakai: python uji_sensor.py "<Beef quality 4 classes.csv>"
"""
import json, os, sys
import numpy as np, pandas as pd
AKAR = os.path.dirname(os.path.abspath(__file__))
g = pd.read_csv(sys.argv[1]); g.columns = [c.strip() for c in g.columns]
m = g.groupby("minutes").median(numeric_only=True); tvc = m.tvc; busuk = (tvc >= 5).values; t4, t5 = int(m.index[(tvc >= 4).values][0]), int(m.index[busuk][0]); R = []
def auroc(x, y): r = pd.Series(x).rank().values; n1, n0 = y.sum(), (~y).sum(); return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
for s in ["Mq-2", "Mq-3", "Mq-4", "Mq-5", "Mq-135", "Mq-136", "Mq-137", "Mq-138"]:
    x = m[s].rolling(10, min_periods=1).median(); dasar = x.iloc[60:240]; ambang = dasar.mean() + 4 * max(dasar.std(), 5.0)   # dasar: menit ke-60 sampai 240, setelah sensor hangat dan masih di bawah 4 jam
    lewat = (x > ambang).rolling(10).sum().eq(10); mnt = int(m.index[lewat][0]) - 9 if (lewat & (m.index > 240)).any() else None
    if mnt is not None and mnt <= 240: mnt = int(m.index[lewat & (m.index > 240)][0]) - 9
    R.append(dict(sensor=s.upper(), auroc=round(float(auroc(x.values, busuk)), 3), spearman=round(float(x.corr(tvc, method="spearman")), 2), alarm_menit=mnt, sebelum_busuk_menit=None if mnt is None else t5 - mnt,
                  dasar=round(float(dasar.mean()), 1), ambang=round(float(ambang), 1), saat_busuk=round(float(x.loc[t5:t5 + 60].median()), 1)))
R.sort(key=lambda r: -r["auroc"]); H = dict(baris=len(g), menit=len(m), tvc4_menit=t4, tvc5_menit=t5, sensor=R); json.dump(H, open(f"{AKAR}/hasil/ringkasan_sensor.json", "w"), indent=1); print(json.dumps(H, indent=1))
m[["tvc", "Mq-135", "Mq-136", "Mq-137", "Mq-138"]].round(3).to_csv(f"{AKAR}/hasil/sensor_per_menit.csv")
