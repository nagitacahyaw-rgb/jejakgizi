"""Simulasi campuran versi data: lemak dan kadar air dari TKPI, susunan sisa dari LeFood-Set.

Menggantikan sebaran lemak karangan tim pada simulasi.py bagian A dan B. Yang masih asumsi tertulis sebagai ASUMSI.
Jalankan setelah siapkan_data.py. Hasil: hasil/ringkasan_simulasi_data.json
"""
import json, os, sys
import numpy as np, pandas as pd
AKAR = os.path.dirname(os.path.abspath(__file__)); os.chdir(AKAR); sys.path.insert(0, AKAR)
from jejakgizi.campuran import Kiriman, lemak_campuran, susun

T = pd.read_csv("data/tkpi_ringkas.csv").set_index("nama"); PR = json.load(open("data/profil_tkpi.json"))["profil"]; L = pd.read_csv("data/sisa_lefood.csv")
M = T[T.masak & (T.cara != "lain")]
KARBO = (["Nasi", "Nasi tim", "Nasi beras merah"], ["Nasi gurih", "Nasi gemuk", "Nasi minyak"])       # ASUMSI: 85% hari nasi biasa, 15% nasi berlemak
NABATI = ["Tahu goreng", "Tempe kedelai murni, goreng", "Tempe pasar goreng", "Kembang tahu rebus", "Oncom kacang tanah pepes"]
HEWANI = [n for n in M[M.k == "Sumber Protein"].index if not any(s in n.lower() for s in ("kacang", "tahu", "tempe", "oncom", "ulat", "lebui", "soto", "jeroan"))]
SAYUR = (list(M[(M.k == "Sayur") & (M.cara == "rebus")].index), list(M[(M.k == "Sayur") & (M.cara == "goreng")].index))  # ASUMSI: 80% bening/rebus, 20% bersantan/goreng
porsi = {k: L[(L.kelompok == k) & (L.n >= 5)] for k in ("karbohidrat", "protein hewani", "protein nabati", "sayur")}
CARA = {"rebus": "rebus", "tumis": "tumis", "goreng": "goreng"}

def profil(kat, cara):
    p = PR[kat][cara]
    if p["bk"] is None or p["n"] < 3: p = PR[kat]["rebus"]
    return p["bk"], p["lemak"]

def dapur(rng):
    """Satu kiriman = campuran sisa satu dapur pada satu hari."""
    pil = [("Sumber Karbohidrat", rng.choice(KARBO[int(rng.random() < .15)]), "karbohidrat"), ("Sumber Protein", rng.choice(HEWANI), "protein hewani"),
           ("Sumber Protein", rng.choice(NABATI), "protein nabati"), ("Sayur", rng.choice(SAYUR[int(rng.random() < .2)]), "sayur")]
    g, asli, men, pro = [], [], [], []
    for kat, nama, kl in pil:
        q = porsi[kl]; g.append(float(q.sisa_g.iloc[rng.choice(len(q), p=q.n / q.n.sum())])); r = T.loc[nama]
        bk = float(np.clip(r.bk * rng.lognormal(0, .10), 3, 95)); lm = float(np.clip(r.lemak_bk * rng.lognormal(0, .15), 0, 100))   # ASUMSI: masakan dapur berbeda 10%/15% dari TKPI
        asli.append((bk, lm)); men.append((r.bk, r.lemak_bk)); pro.append(profil(kat, r.cara))
    g = np.array(g); kg = float(rng.uniform(30, 100))                                                                                  # ASUMSI: 30-100 kg per dapur
    def gab(v): b = sum(a * x for a, (x, _) in zip(g, v)); return kg, b / g.sum(), sum(a * x * y for a, (x, y) in zip(g, v)) / b
    return gab(asli), gab(men), gab(pro)

rng = np.random.default_rng(2026); N = 5000; H = []
for _ in range(N): H.append([dapur(rng) for _ in range(rng.integers(4, 9))])
K = lambda h, j: [Kiriman(str(i), *d[j]) for i, d in enumerate(h)]
semua = np.array([d[0][2] for h in H for d in h]); R = dict(hari=N, kiriman=len(semua), kg_per_hari=float(np.mean([sum(d[0][0] for d in h) for h in H])),
    lemak_kiriman=dict(median=float(np.median(semua)), q1=float(np.quantile(semua, .25)), q3=float(np.quantile(semua, .75)), di_atas_16_persen=float(100 * (semua > 16).mean())), galat={}, kebijakan={}, batas_kerja={"profil": [], "menu": []})
for nm, j in (("menu", 1), ("profil", 2)):
    e = np.array([d[j][2] - d[0][2] for h in H for d in h]); R["galat"][nm] = dict(rerata_mutlak=float(np.abs(e).mean()), bias=float(e.mean()), p90=float(np.quantile(np.abs(e), .9)))
def nilai(aturan, j):
    lw = ms = mk = 0
    for h in H:
        a, t = K(h, 0), K(h, j); x = aturan(t); lw += lemak_campuran(a, x) > 16; ms += sum(k.berat_kg for k in a); mk += sum(x)
    return dict(hari_lewat_16_persen=100 * lw / N, massa_ke_maggot_persen=100 * mk / ms)
R["kebijakan"]["campur semua"] = nilai(lambda t: [k.berat_kg for k in t], 1)
for nm, j in (("menu", 1), ("profil", 2)):
    R["kebijakan"][f"tolak per kiriman, taksiran {nm}"] = nilai(lambda t: [k.berat_kg if k.lemak <= 16 else 0 for k in t], j)
    for b in (16, 15, 14, 13, 12, 11, 10): R["batas_kerja"][nm].append(dict(batas=b, **nilai(lambda t: susun(t, batas=b)["maggot"], j)))
# Seberapa rapuh batas kerja 13%? Lemak sebenarnya semua kiriman dinaikkan beberapa poin persen, sedangkan taksirannya tetap.
def geser(d, batas=13):
    lw = 0
    for h in H:
        x = susun(K(h, 1), batas=batas)["maggot"] if batas else [k.berat_kg if k.lemak <= 16 else 0 for k in K(h, 1)]; lw += lemak_campuran([Kiriman(k.nama, k.berat_kg, k.bahan_kering, min(100, k.lemak + d)) for k in K(h, 0)], x) > 16
    return 100 * lw / N
R["kepekaan_bias"] = {str(b): {str(d): geser(d, b) for d in (0, 1, 2, 3, 4)} for b in (13, 12, 11, 10)}
R["kepekaan_bias"]["tolak per kiriman"] = {str(d): geser(d, None) for d in (0, 1, 2, 3, 4)}
json.dump(R, open("hasil/ringkasan_simulasi_data.json", "w"), indent=1); print(json.dumps(R, indent=1))
