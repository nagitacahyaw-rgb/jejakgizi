"""Meringkas dua sumber terbuka menjadi tabel kecil di folder data/.

1. TKPI (Tabel Komposisi Pangan Indonesia), tkpi_clean.csv dari repositori intanypurbasari/food-nutrition.
2. LeFood-Set (Sari dkk., 2025, CC BY 4.0), data_original.xlsx: berat 678 porsi sebelum dan sesudah dimakan.

Pakai: python siapkan_data.py <tkpi_clean.csv> <data_original.xlsx>
"""
import json, os, re, sys
import numpy as np, pandas as pd

AKAR = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(AKAR, "data"); os.makedirs(D, exist_ok=True)
KAT = {"Serealia": "Sumber Karbohidrat", "Umbi Berpati": "Sumber Karbohidrat", "Daging": "Sumber Protein", "Ikan/Kerang/Udang dll": "Sumber Protein",
       "Telur": "Sumber Protein", "Kacang-Kacangan": "Sumber Protein", "Sayuran": "Sayur", "Buah": "Buah"}
KERING = r"tepung|kering|mentah|instan|biskuit|kerupuk|keripik|kripik|dendeng|abon|asin|bubuk|susu|segar"

KOREKSI = {"Abon haruwan": "Sumber Protein"}   # haruwan = ikan gabus; TKPI versi rapi salah menaruhnya di kelompok buah

def rapikan(s):
    s = re.sub(r"\s*\([A-Za-z][^)]*(\)|$)", "", str(s)); s = re.sub(r",?\s*masakan\b|,\s*segar\b", "", s, flags=re.I)
    s = re.sub(r"\s*,\s*", ", ", re.sub(r"\s+", " ", s)).strip(" ,"); return s[:1].upper() + s[1:]

def cara(n, k):
    if "gemuk, segar" in n or "gemuk,segar" in n: return "mentah"
    if re.search(r"goreng|santan|gulai|opor|rendang|gurih|nasi gemuk|minyak", n): return "goreng"
    if re.search(r"tumis|panggang|bakar", n): return "tumis"
    if re.search(r"rebus|kukus|\btim\b|pindang|bubur|sop|soto|sayur|pepes", n) or n in ("nasi", "nasi beras merah"): return "rebus"
    return "segar" if k == "Buah" and "segar" in n else "lain"

t = pd.read_csv(sys.argv[1]); n0 = len(t)
t = t[t.water_g.between(1, 99) & t.fat_g.notna()].copy()
t["bk"] = 100 - t.water_g; t["lemak_bk"] = (100 * t.fat_g / t.bk).clip(0, 100); t["k"] = t.category_original.map(KAT); t = t[t.k.notna()]
low = t.food_name_original.str.lower(); t["cara"] = [cara(a, b) for a, b in zip(low, t.k)]; t["nama"] = t.food_name_original.map(rapikan).str.replace(r",? fresh\)$", "", regex=True).replace({"Purut)": "Jeruk purut"}); t["k"] = t.nama.map(KOREKSI).fillna(t.k)
t["masak"] = (~low.str.contains(KERING)) & (t.bk < 65)
cari = t.sort_values("nama")[["nama", "k", "cara", "bk", "lemak_bk", "masak"]].drop_duplicates("nama")
cari.round(1).to_csv(f"{D}/tkpi_ringkas.csv", index=False)
P = {}
for k in ["Sumber Karbohidrat", "Sumber Protein", "Sayur", "Buah"]:
    P[k] = {}
    for c in ["rebus", "tumis", "goreng"]:
        q = t[(t.k == k) & t.masak & (t.cara == c)] if k != "Buah" else t[(t.k == k) & (t.cara == "segar") & (t.bk < 65)]
        P[k][c] = dict(n=len(q), bk=round(float(q.bk.median()), 1) if len(q) else None, lemak=round(float(q.lemak_bk.median()), 1) if len(q) else None,
                       q1=round(float(q.lemak_bk.quantile(.25)), 1) if len(q) else None, q3=round(float(q.lemak_bk.quantile(.75)), 1) if len(q) else None)
json.dump(dict(baris_tkpi=n0, dipakai=len(t), unik=len(cari), profil=P), open(f"{D}/profil_tkpi.json", "w"), indent=1)

d = pd.read_excel(sys.argv[2]); d.columns = ["id", "nama", "bef", "wb", "aft", "wa", "vis"]
kd = d.bef.str[:3].astype(int); d["nama"] = d.nama.str.strip()
d["kelompok"] = np.select([kd <= 2, kd.isin([22, 24, 32]), kd <= 21, kd <= 33], ["karbohidrat", "perkedel dan dadar", "protein hewani", "protein nabati"], "sayur")
s = d.groupby(["kelompok", "nama"]).agg(n=("wa", "size"), porsi_g=("wb", "mean"), sisa_g=("wa", "mean")).round(2).reset_index()
s.to_csv(f"{D}/sisa_lefood.csv", index=False)
print(json.dumps(P, indent=0)); print(n0, len(t), len(cari)); print(d.groupby("kelompok")[["wb", "wa"]].agg(["size", "mean"]).round(1))
