"""Menjalankan seluruh uji JejakGizi dan menulis log ke folder hasil/. Pakai: python jalankan_uji.py (perlu Node.js untuk menguji logika web)"""
import csv, dataclasses, inspect, itertools, json, os, subprocess, sys, tempfile, time
import numpy as np
AKAR = os.path.dirname(os.path.abspath(__file__)); os.chdir(AKAR); sys.path[:0] = [AKAR, os.path.join(AKAR, "tests")]
from skenario import CAMPUR, MESIN
from jejakgizi import campuran as C, laporan as L, mesin as M
R = {}
TMP = tempfile.mkdtemp(); MASUK, KELUAR = os.path.join(TMP, 'masuk.json'), os.path.join(TMP, 'keluar.json')
os.makedirs("hasil", exist_ok=True)
bersih = lambda d: {k: (None if isinstance(v, float) and v != v else 'TAK_HINGGA' if v == float('inf') else v) for k, v in d.items()}   # JSON tidak mengenal tak hingga

# 1. Skenario tertulis, dijalankan di Python dan di logika web (Node.js)
W = [M.Wadah(*s[3]) for s in MESIN]; KS = [[C.Kiriman(*k) for k in s[2]] for s in CAMPUR]
umur = [None, -60, -1] + list(range(0, 721))
rng = np.random.default_rng(20261224)
acak = [[dict(nama=str(i), berat_kg=round(float(rng.uniform(5, 100)), 1), bahan_kering=round(float(rng.uniform(10, 45)), 1), lemak=round(float(rng.uniform(3, 30)), 1))
         for i in range(rng.integers(1, 9))] for _ in range(2000)]
json.dump({"umur": umur, "mesin": [bersih(dataclasses.asdict(w)) for w in W], "campur": [[dataclasses.asdict(k) for k in ks] for ks in KS], "acak": acak}, open(MASUK, "w"))
subprocess.run(["node", "web/banding.mjs", MASUK, KELUAR, "web/prototipe_v1_layar_timbang.html"], check=True)
J = json.load(open(KELUAR))
log = []
for s, w, js, v1 in zip(MESIN, W, J["mesin"], J["v1"]):
    h, alasan = M.putuskan(w)
    log.append(dict(id=s[0], modul="Mesin keputusan", kelompok=s[1], uraian=s[2], masukan="; ".join(f"{k}={v}" for k, v in dataclasses.asdict(w).items()),
                    harapan=s[4], hasil_python=h, hasil_web=js, status="LULUS" if h == js == s[4] else "GAGAL", hasil_prototipe_v1=v1, alasan=alasan))
f = lambda xs: " + ".join(f"{x:g}" for x in xs) or "-"
for s, ks, js in zip(CAMPUR, KS, J["campur"]):
    h = C.susun(ks); naif = C.lemak_rumus_v1([k for k in ks if C.sah(k)], [k.berat_kg for k in ks if C.sah(k)])
    ok = h["maggot"] == js["maggot"] == s[3] and h["ditahan"] == js["ditahan"] == s[4] and h["lemak"] <= 16 + 1e-9
    log.append(dict(id=s[0], modul="Kalkulator campuran", kelompok="Campuran", uraian=s[1], masukan="; ".join(f"{k.nama}: {k.berat_kg} kg, BK {k.bahan_kering}%, lemak {k.lemak}%" for k in ks) or "-",
                    harapan=f"maggot {f(s[3])} kg", hasil_python=f"maggot {f(h['maggot'])} kg", hasil_web=f"maggot {f(js['maggot'])} kg", status="LULUS" if ok else "GAGAL",
                    hasil_prototipe_v1=f"{naif:.1f}% (rumus basah)", alasan=f"lemak akhir {h['lemak']:.1f}% BK; ke kompos {f(h['kompos'])} kg" + (f"; ditahan {', '.join(h['ditahan'])}" if h["ditahan"] else "")))
with open("hasil/log_uji_skenario.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, log[0].keys()); w.writeheader(); w.writerows(log)
R["skenario"] = dict(total=len(log), lulus=sum(l["status"] == "LULUS" for l in log), mesin=len(MESIN), campuran=len(CAMPUR))

# Tidak aman menurut aturan BGN dan pemeriksaan dapur, ditulis terpisah dari kode mesin (tanpa cadangan waktu salur)
def tidak_aman(w):
    a = []
    if w.jenis != "pangan": a.append("bukan pangan")
    if w.asal != "belum_disajikan": a.append("bukan makanan yang belum disajikan")
    if not isinstance(w.umur_menit, int) or w.umur_menit < 0: a.append("umur tidak diketahui")
    elif w.umur_menit > 240: a.append("lewat 4 jam")
    if w.gas != "normal": a.append("gas naik atau tidak terbaca")
    if w.kondisi != "baik": a.append("fisik buruk atau belum diperiksa")
    return a
tdk = [bool(tidak_aman(w)) for w in W]
v1keliru = [l["id"] for l, t, w in zip(log, tdk, W) if t and l["hasil_prototipe_v1"] == "Dimakan" and w.petugas == "setuju"]
R["skenario_tidak_aman"] = dict(jumlah=sum(tdk), lolos_v2=sum(t and l["hasil_python"] == "DIMAKAN" for t, l in zip(tdk, log)), lolos_v1=len(v1keliru), id_v1=v1keliru)

# 2. Kisi lengkap: semua kombinasi masukan, Python lawan web lawan aturan
t0 = time.time()
A = [None, "belum_disajikan", "sisa_piring"]; G = [None, "normal", "naik"]; K = [None, "baik", "berjamur", "banyak_tulang"]; P = [None, "setuju", "tolak"]
kode = {"DIMAKAN": 0, "MAGGOT": 1, "KOMPOS": 2, "RESIDU": 3, "MENUNGGU PETUGAS": 4, "DITAHAN": 5}
js = np.fromfile(KELUAR + ".kisi", np.uint8); js1 = np.fromfile(KELUAR + ".kisi1", np.uint8)
py = np.zeros(len(js), np.uint8); un = np.zeros(len(js), bool); tolak = np.zeros(len(js), bool)
for n, (a, u, g, k, p, c) in enumerate(itertools.product(A, umur, G, K, P, M.KATEGORI)):
    w = M.Wadah(5, c, a, u, g, k, p); py[n] = kode[M.putuskan(w)[0]]; un[n] = bool(tidak_aman(w)); tolak[n] = p != "setuju"
lol = py == 0
R["kisi"] = dict(kombinasi=len(py), tidak_aman=int(un.sum()), lolos_keliru_v2=int((lol & un).sum()), lolos_tanpa_setuju=int((lol & tolak).sum()), lolos_keliru_v1=int(((js1 == 1) & un).sum()),
                 beda_python_web=int((py != js).sum()), layak_ditahan_cadangan=int((~un & ~tolak & ~lol).sum()), layak_total=int((~un & ~tolak).sum()), detik=round(time.time() - t0, 1))
R["campur_acak"] = dict(kasus=len(acak), beda_python_web=sum(np.abs(np.subtract(C.susun([C.Kiriman(**k) for k in ks])["maggot"], j)).max() > 1e-9 for ks, j in zip(acak, J["acak"])),
                        lewat_batas=sum(C.susun([C.Kiriman(**k) for k in ks])["lemak"] > 16 + 1e-9 for ks in acak))

# 3. Uji mutasi: kode sengaja dirusak, skenario harus menangkapnya
sm, sc = inspect.getsource(M), inspect.getsource(C)
MUT = [("Gerbang asal dihapus", "m", 'if w.asal != "belum_disajikan":', "if False:"), ("Batas waktu dihapus", "m", "if w.umur_menit + cadangan > BATAS_MENIT:", "if False:"),
       ("Batas digeser satu menit", "m", "w.umur_menit + cadangan > BATAS_MENIT", "w.umur_menit + cadangan >= BATAS_MENIT"), ("Cadangan salur dihapus", "m", "CADANGAN_SALUR = 30", "CADANGAN_SALUR = 0"),
       ("Umur kosong dianggap 0", "m", "if not _angka(w.umur_menit) or w.umur_menit < 0:", "if w.umur_menit is None: w = Wadah(w.berat_kg, w.kategori, w.asal, 0, w.gas, w.kondisi, w.petugas)\n    if w.umur_menit < 0:"),
       ("Umur negatif diterima", "m", "or w.umur_menit < 0:", "or False:"), ("Sensor gas diabaikan", "m", 'if w.gas != "normal":', "if False:"), ("Sensor putus dianggap normal", "m", 'if w.gas != "normal":', 'if w.gas == "naik":'),
       ("Kondisi fisik diabaikan", "m", 'if w.kondisi != "baik":', "if False:"), ("Fisik belum diperiksa dianggap baik", "m", 'if w.kondisi != "baik":', 'if w.kondisi in ("berjamur", "banyak_tulang"):'),
       ("Persetujuan petugas dilewati", "m", 'if w.petugas == "setuju":', "if True:"), ("Sensor normal meloloskan", "m", "if lolos1 and lolos2:", "if lolos1 or lolos2:"), ("Kemasan dihitung pangan", "m", 'if w.jenis == "kemasan":', "if False:"),
       ("Jenis tak dikenal diterima", "m", "if w.jenis not in JENIS:", "if False:"), ("Angka tak hingga diterima", "m", "and math.isfinite(x)", ""), ("Berat nol diterima", "m", "w.berat_kg <= 0", "w.berat_kg < 0"), ("Batas lemak 16 menjadi 18", "c", "BATAS_LEMAK = 16.0", "BATAS_LEMAK = 18.0"), ("Bahan kering diabaikan", "c", "biaya = k.bahan_kering * (k.lemak - batas)", "biaya = 25 * (k.lemak - batas)"),
       ("Urutan kiriman dibalik", "c", "sorted(tinggi)", "sorted(tinggi, reverse=True)"), ("Pembulatan ke atas", "c", "math.floor(a / langkah + 1e-9)", "math.ceil(a / langkah)"), ("Data lemak kosong tidak ditahan", "c", "and ang(k.lemak) and 0 <= k.lemak <= 100", "")]
def jalan(modul, src):
    ns = {"__name__": f"mutan"}; sys.modules["mutan"] = type(sys)("mutan"); exec(compile(src, "mutan", "exec"), sys.modules["mutan"].__dict__); m = sys.modules["mutan"]
    for s in (MESIN if modul == "m" else CAMPUR):
        try:
            if modul == "m": ok = m.putuskan(m.Wadah(*s[3]))[0] == s[4]
            else: h = m.susun([m.Kiriman(*k) for k in s[2]]); ok = h["maggot"] == s[3] and h["ditahan"] == s[4]
        except Exception: ok = False
        if not ok: return s[0]
    return None
assert jalan("m", sm) is None and jalan("c", sc) is None
mut = []
for nama, mod, lama, baru in MUT:
    src = sm if mod == "m" else sc; assert lama in src, nama
    k = jalan(mod, src.replace(lama, baru, 1)); mut.append([nama, "tertangkap" if k else "LOLOS", k or "-"])
with open("hasil/log_uji_mutasi.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["kerusakan yang ditanam", "hasil", "tertangkap oleh skenario"]); w.writerows(mut)
R["mutasi"] = dict(total=len(mut), tertangkap=sum(m[1] == "tertangkap" for m in mut), lolos=[m[0] for m in mut if m[1] != "tertangkap"])

# 4. Ekspor laporan BGN dari data contoh dasbor
KB, PR, SY, BU = M.KATEGORI
B, S = "belum_disajikan", "sisa_piring"; T = "2026-12-24"
c = lambda b, asal, kat, bahan, jenis="pangan": dict(tanggal=T, asal=asal, kategori=kat, berat_kg=b, bahan=bahan, jenis=jenis)
hari = [c(7.0, S, KB, "Nasi putih"), c(7.5, S, SY, "Tumis sayur"), c(5.0, B, SY, "Sayur santan"), c(4.0, S, PR, "Ayam suwir"), c(2.0, S, None, "Plastik", "kemasan"), c(1.0, S, None, "Kertas nasi", "kemasan"),
        c(6.0, B, BU, "Pisang"), c(4.0, B, PR, "Ayam goreng"), c(19.0, S, KB, "Nasi campur"), c(14.5, S, SY, "Tumis sayur"), c(8.0, B, KB, "Nasi putih")]
h = L.tulis_csv(hari, "hasil/contoh_laporan_BGN.csv"); L.tulis_pdf(hari, "hasil/contoh_laporan_BGN.pdf", "Dapur contoh A, Surabaya (data contoh)")
R["laporan"] = dict(total_A=h["A"][0][6], total_B=h["B"][0][6], total=h["A"][0][6] + h["B"][0][6])
json.dump(R, open("hasil/ringkasan_uji.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=int)
print(json.dumps(R, indent=1, ensure_ascii=False, default=int))
