"""Menguji neraca massa: rumus rentang dicocokkan dengan semua pembagian yang mungkin, lalu dengan logika web.

Pakai: python uji_neraca.py (perlu Node.js). Hasil: hasil/ringkasan_neraca.json
"""
import itertools, json, os, subprocess, sys, tempfile
import numpy as np
AKAR = os.path.dirname(os.path.abspath(__file__)); os.chdir(AKAR); sys.path.insert(0, AKAR)
from jejakgizi.neraca import neraca
R = {}

# 1. Semua pembagian: 2-4 dapur, berat bulat 1-6 kg, semua berat tolak bulat, dengan dan tanpa sebagian paspor dipindai
kasus = beda = pembagian = 0
for n in (2, 3, 4):
    for w in itertools.combinations_with_replacement(range(1, 7 if n < 4 else 6), n):
        for tolak in range(sum(w) + 1):
            semua = [r for r in itertools.product(*[range(x + 1) for x in w]) if sum(r) == tolak]; pembagian += len(semua)
            for pindai in [()] + [(i,) for i in range(n)]:
                for r in ({None} if not pindai else {s[pindai[0]] for s in semua}):
                    m = [s for s in semua if not pindai or s[pindai[0]] == r]
                    h = neraca([(str(i), x) for i, x in enumerate(w)], sum(w), tolak, {str(pindai[0]): r} if pindai else {})
                    kasus += 1
                    for i, d in enumerate(h["dapur"]):
                        x = [w[i] - s[i] for s in m]
                        beda += abs(min(x) - d["bawah"]) > 1e-9 or abs(max(x) - d["atas"]) > 1e-9
R["semua_pembagian"] = dict(kasus=kasus, pembagian=pembagian, beda=beda)

# 2. Data yang bertentangan harus menghentikan klaim
A = [("a", 30.0), ("b", 28.0), ("c", 25.0)]
SALAH = [("Berat kiriman nol", ([("a", 0), ("b", 5)], 5, 0, {})), ("Berat kiriman kosong", ([("a", None)], 5, 0, {})), ("Tidak ada kiriman", ([], 5, 0, {})), ("Kiriman ganda", ([("a", 5), ("a", 5)], 10, 0, {})),
         ("Diterima jauh lebih kecil", (A, 70, 2, {})), ("Diterima jauh lebih besar", (A, 95, 2, {})), ("Ditolak melebihi diterima", (A, 83, 84, {})), ("Ditolak negatif", (A, 83, -1, {})), ("Diterima tak hingga", (A, float("inf"), 1, {})),
         ("Ditolak bukan angka", (A, 83, float("nan"), {})), ("Paspor asing", (A, 83, 2, {"x": 2})), ("Ditolak per dapur melebihi total", (A, 83, 2, {"a": 3})), ("Ditolak per dapur melebihi kiriman", (A, 83, 40, {"a": 31})),
         ("Semua dipindai tetapi jumlahnya kurang", (A, 83, 6, {"a": 1, "b": 1, "c": 1}))]
R["bertentangan"] = dict(kasus=len(SALAH), dihentikan=sum(neraca(*s)["status"] == "DITAHAN" and neraca(*s)["terbukti"] == 0 for _, s in SALAH))

# 3. Python lawan web pada angkutan acak
rng = np.random.default_rng(25); K = []
for _ in range(20000):
    n = int(rng.integers(1, 17)); w = [[str(i), round(float(rng.uniform(5, 150)), 1)] for i in range(n)]; T = sum(x for _, x in w); terima = round(T * float(rng.uniform(.96, 1.04)), 1); tolak = round(terima * float(rng.uniform(0, .25)), 1)
    p = {}
    sisa = tolak
    for i, x in w:
        if rng.random() < .4: r = round(min(sisa, x * float(rng.uniform(0, .4))), 1); p[i] = r; sisa -= r
    K.append([w, terima, tolak, p])
tmp = tempfile.mkdtemp(); json.dump(K, open(f"{tmp}/k.json", "w"))
js = "const fs=require('fs');eval(fs.readFileSync('web/jejakgizi-core.js','utf8'));const K=JSON.parse(fs.readFileSync(process.argv[1]));process.stdout.write(JSON.stringify(K.map(([w,t,r,p])=>globalThis.JejakGizi.neraca(w.map(([id,berat_kg])=>({id,berat_kg})),t,r,p))))"
J = json.loads(subprocess.run(["node", "-e", js, f"{tmp}/k.json"], capture_output=True, text=True, check=True).stdout)
beda = lewat = 0; st = {}
for k, j in zip(K, J):
    h = neraca([tuple(x) for x in k[0]], *k[1:]); st[h["status"]] = st.get(h["status"], 0) + 1
    beda += h["status"] != j["status"] or abs(h["terbukti"] - j["terbukti"]) > 1e-6 or any(abs(a["bawah"] - b["bawah"]) + abs(a["atas"] - b["atas"]) > 1e-6 for a, b in zip(h["dapur"], j["dapur"]))
    lewat += h["terbukti"] > h["proses"] + 1e-9
R["python_web"] = dict(angkutan=len(K), beda=beda, klaim_melebihi_proses=lewat, status=st)

# 4. Berapa massa per dapur yang dapat dibuktikan satu tiket gabungan? Berat rata-rata 28,55 kg per titik (Garda Pangan, 18 Mei-2 Juni 2026)
w0 = 913.8 / 32; T = {}
for n in (2, 4, 9, 11, 16):
    T[n] = {}
    for p in (0, 1, 2, 3, 5, 8, 10):
        h = neraca([(str(i), w0) for i in range(n)], n * w0, n * w0 * p / 100); T[n][p] = 100 * h["terbukti"] / h["proses"]
R["tiket_gabungan"] = dict(berat_per_titik=w0, persen_terbukti=T)
os.makedirs("hasil", exist_ok=True); json.dump(R, open("hasil/ringkasan_neraca.json", "w"), indent=1); print(json.dumps(R, indent=1))
