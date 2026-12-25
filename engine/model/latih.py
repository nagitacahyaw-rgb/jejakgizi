"""Latih, bandingkan, dan ekspor model foto JejakGizi.  Pakai: python latih.py <tahap> <folder cache> <folder bobot>

Tahap: fitur | banding | kirim
"""
import json, os, subprocess, sys, time
import numpy as np, torch
DI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DI)
from muat import BACKBONE, fitur, model
from nilai import *
from ekspor import ekspor

TAHAP, W, BO = sys.argv[1:4]; PAKAI = "MobileNetV3-L"; C = .01
a, b = np.load(f"{W}/foto.npz"), np.load(f"{W}/foto_latih.npz")
X = np.concatenate([a["X"], b["X"]]); Y = np.concatenate([a["Y"], b["Y"]]); G = np.concatenate([a["G"], b["G"]]); NM = np.concatenate([a["NM"], b["NM"]]); S = np.concatenate([a["SRC"], np.array([FS] * len(b["Y"]))]); N1 = len(a["Y"])
MK = Y < 4; L = MK & (S == LF)
CONTOH = [("Nasi putih", 864, 1), ("Pisang", N1 + 235, 1), ("Nasi sisa", 865, 0), ("Buncis", N1 + 162, 0), ("Ayam", 1307, 1), ("Sayur rebus", N1 + 41, 0), ("Tahu", 1602, 0), ("Nasi", 867, 0), ("Piring kosong", 906, 1), ("Kemasan susu", 2658, 1), ("Tempe goreng", 1644, 0), ("Telur ceplok", 1409, 0), ("Brokoli", N1 + 30, 1), ("Wortel", N1 + 54, 0)]
simpan = lambda n, o: json.dump(o, open(f"{DI}/hasil_{n}.json", "w"), indent=1, ensure_ascii=False)

if TAHAP == "fitur":
    torch.set_num_threads(2)
    for nm, (ar, _) in BACKBONE.items():
        p = f"{W}/F2_{ar}.npy"
        if not os.path.exists(p): t = time.time(); np.save(p, fitur(nm, b["X"], BO)); print(nm, round(time.time() - t, 1), "s", flush=True)

def ambil(ar): return np.concatenate([np.load(f"{W}/F_{ar}.npy"), np.load(f"{W}/F2_{ar}.npy")])

if TAHAP == "banding":   # sebelum: dilatih tanpa satu pun foto Indonesia; sesudah: ditambah hidangan Indonesia lain, hidangan uji tetap tidak terlihat
    H = []
    for nm, (ar, wf) in BACKBONE.items():
        F = np.load(f"{W}/Fq.npy") if nm == PAKAI else ambil(ar)           # model yang dipakai dinilai lewat mesin aplikasi (int8), bukan versi PyTorch
        sc, m = latih(F[S != LF], Y[S != LF], S[S != LF], C); r0 = float((logit(sc, m, F[L]).argmax(1) == Y[L]).mean()); r1 = ringkas(soft(silang(F, Y, G, S, C=C)), Y, S)
        H.append(dict(nama=nm, arsitektur=ar, sebelum={LF: r0}, sesudah=r1)); print(nm, round(100 * r0, 1), {k: round(100 * v, 1) for k, v in r1.items()}, flush=True); simpan("banding", H)

if TAHAP == "waktu":     # satu inti, foto 224 x 224, nilai tengah 60 ulangan setelah 10 pemanasan
    torch.set_num_threads(1); H = json.load(open(f"{DI}/hasil_banding.json"))
    for h in H:
        m, mean, std = model(h["nama"], BO); x = torch.zeros(1, 3, 224, 224); t = []
        with torch.inference_mode():
            for i in range(70): q = time.perf_counter(); m(x); t.append(1000 * (time.perf_counter() - q))
        h["ms"] = float(np.median(t[10:])); h["mb"] = sum(p.numel() for p in m.parameters()) * 4 / 1e6; print(h["nama"], round(h["ms"], 1), "ms", round(h["mb"], 1), "MB", flush=True)
    simpan("banding", H)

if TAHAP == "kirim":
    torch.set_num_threads(2); m, mean, std = model(PAKAI, BO); d = m.num_features if not hasattr(m, "head_hidden_size") else m.head_hidden_size; kosong = (np.zeros((5, d)), np.zeros(5), np.zeros(d), np.ones(d), np.ones((4, 48)), np.zeros((48, d)))
    ekspor(m, mean, std, kosong, f"{DI}/tubuh")
    def wasm(X, nama):
        p = f"{W}/{nama}"; np.concatenate([X, np.full(X.shape[:3] + (1,), 255, np.uint8)], -1).tofile(p + ".rgba"); r = json.loads(subprocess.run(["node", f"{DI}/fitur_wasm.js", f"{DI}/tubuh", p + ".rgba", p + ".f32"], capture_output=True, text=True, check=True).stdout); os.remove(p + ".rgba"); return np.fromfile(p + ".f32", "<f4").reshape(len(X), -1), r
    F, tm = wasm(X, "Fq"); np.save(f"{W}/Fq.npy", F); print("fitur mesin aplikasi", F.shape, tm, flush=True)
    Fa = ambil(BACKBONE[PAKAI][0]); print("kosinus ke PyTorch", float(np.median((F * Fa).sum(1) / np.linalg.norm(F, axis=1) / np.linalg.norm(Fa, axis=1))))
    Z = silang(F, Y, G, S, C=C); T = suhu(Z[MK & np.isin(S, (FS, LF))], Y[MK & np.isin(S, (FS, LF))]); np.save(f"{W}/Zq.npy", Z); P = soft(Z, T); print("suhu", T, {k: round(100 * v, 1) for k, v in ringkas(P, Y, S).items()}, flush=True)
    json.dump(dict(suhu=T, ms_wasm=tm), open(f"{W}/kirim.json", "w"))
