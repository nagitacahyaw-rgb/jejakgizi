"""Simulasi acak untuk menilai aturan, BUKAN data lapangan. Semua sebaran adalah asumsi skenario yang tertulis di bawah."""
import json, os, sys
import numpy as np
AKAR = os.path.dirname(os.path.abspath(__file__)); os.chdir(AKAR); sys.path.insert(0, AKAR)
from jejakgizi.campuran import Kiriman, lemak_campuran, lemak_rumus_v1, susun
R = {}
# A. Kebijakan campuran, 5.000 hari sintetis
# Asumsi: 4-8 kiriman per hari, 30-100 kg; 50% nasi-sayur (lemak 7-9% BK), 20% campuran (10-16%), 30% gorengan-santan (19-25%)
# Bahan kering: 15-30%, 22-35%, 28-42%
rng = np.random.default_rng(2026); N = 5000
KL = [(.5, (7, 9), (15, 30)), (.2, (10, 16), (22, 35)), (.3, (19, 25), (28, 42))]
tot = dict(masuk=0., tinggi=0.); hari = {k: dict(maggot=0., tinggi=0., lewat=0) for k in ("tanpa", "tolak", "v1", "jejakgizi")}; perhari = []
for _ in range(N):
    ks, t = [], []
    for i in range(rng.integers(4, 9)):
        j = rng.choice(3, p=[k[0] for k in KL]); ks.append(Kiriman(str(i), float(rng.uniform(30, 100)), float(rng.uniform(*KL[j][2])), float(rng.uniform(*KL[j][1])))); t.append(j == 2)
    w = np.array([k.berat_kg for k in ks]); t = np.array(t); tot["masuk"] += w.sum(); tot["tinggi"] += w[t].sum()
    x_v1 = w.copy()                      # rumus basah: keluarkan kiriman paling berlemak sampai rata-rata basah <= 16
    for i in sorted(range(len(ks)), key=lambda i: -ks[i].lemak):
        if lemak_rumus_v1(ks, x_v1) <= 16: break
        x_v1[i] = 0
    pil = dict(tanpa=w, tolak=np.where([k.lemak <= 16 for k in ks], w, 0), v1=x_v1, jejakgizi=np.array(susun(ks)["maggot"]))
    for k, x in pil.items():
        lm = lemak_campuran(ks, x); hari[k]["maggot"] += x.sum(); hari[k]["tinggi"] += x[t].sum(); hari[k]["lewat"] += lm > 16 + 1e-9
    perhari.append([w.sum(), *[pil[k].sum() for k in pil], *[lemak_campuran(ks, pil[k]) for k in pil]])
R["kebijakan"] = {k: dict(hari_lewat_batas_persen=100 * v["lewat"] / N, massa_ke_maggot_persen=100 * v["maggot"] / tot["masuk"], kiriman_berlemak_terpakai_persen=100 * v["tinggi"] / tot["tinggi"]) for k, v in hari.items()}
R["kebijakan_rerata_masuk_kg_hari"] = tot["masuk"] / N
np.savetxt("hasil/simulasi_campuran_harian.csv", perhari, delimiter=",", fmt="%.2f", comments="", header="masuk_kg," + ",".join(f"maggot_{k}_kg" for k in pil) + "," + ",".join(f"lemak_{k}_persenBK" for k in pil))
# B. Taksiran lemak meleset: galat relatif lemak SB 20%, bahan kering SB 10% (asumsi). Batas kerja mana yang aman?
rng = np.random.default_rng(7); H = []
for _ in range(3000):
    ks = []
    for i in range(rng.integers(4, 9)):
        j = rng.choice(3, p=[k[0] for k in KL]); ks.append(Kiriman(str(i), float(rng.uniform(30, 100)), float(rng.uniform(*KL[j][2])), float(rng.uniform(*KL[j][1]))))
    H.append((ks, [Kiriman(k.nama, k.berat_kg, float(np.clip(k.bahan_kering * rng.lognormal(0, .1), 5, 90)), float(k.lemak * rng.lognormal(0, .2))) for k in ks]))
R["pembanding_galat"] = {}
for nama, aturan in (("campur semua", lambda ks: [k.berat_kg for k in ks]), ("tolak per kiriman di atas 16%", lambda ks: [k.berat_kg if k.lemak <= 16 else 0 for k in ks])):
    lw = ms = mk = 0
    for ks, asli in H:
        x = aturan(ks); lw += lemak_campuran(asli, x) > 16; ms += sum(k.berat_kg for k in ks); mk += sum(x)
    R["pembanding_galat"][nama] = dict(hari_lewat_16_persen=100 * lw / len(H), massa_ke_maggot_persen=100 * mk / ms)
R["batas_kerja"] = []
for b in (16, 15, 14, 13, 12):
    lw = ms = mk = 0
    for ks, asli in H:
        x = susun(ks, batas=b)["maggot"]; lw += lemak_campuran(asli, x) > 16; ms += sum(k.berat_kg for k in ks); mk += sum(x)
    R["batas_kerja"].append(dict(batas=b, hari_lewat_16_persen=100 * lw / len(H), massa_ke_maggot_persen=100 * mk / ms))
# C. Jam matang salah catat. Umur asli 0-6 jam, galat catat SB 20 menit, waktu antar sampai dimakan 10-30 menit (asumsi)
rng = np.random.default_rng(11); n = 1_000_000
u = rng.uniform(0, 360, n); a = rng.uniform(10, 30, n); g = rng.normal(0, 1, n); aman = u + a <= 240
R["cadangan"] = []
for sb in (0, 10, 20, 30):
    for cad in (0, 15, 30, 45, 60):
        cat = u + sb * g; lolos = (cat >= 0) & (cat + cad <= 240)
        R["cadangan"].append(dict(sb_menit=sb, cadangan=cad, lolos_keliru_persen=100 * (lolos & ~aman).mean(), keliru_dari_yang_lolos_persen=100 * (lolos & ~aman).sum() / lolos.sum(), makanan_aman_terbuang_persen=100 * (~lolos & aman).sum() / aman.sum()))
json.dump(R, open("hasil/ringkasan_simulasi.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in R.items() if k != "cadangan"}, indent=1, default=float))
for r in R["cadangan"]: print({k: round(v, 2) for k, v in r.items()})
