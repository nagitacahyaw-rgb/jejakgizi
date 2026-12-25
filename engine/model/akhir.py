"""Tahap akhir: gerbang tolak, uji pembanding, kurva belajar, foto rusak, lalu ekspor model dan berkas evaluasi untuk aplikasi.
Pakai: python akhir.py <folder cache> <folder bobot>
"""
import hashlib, json, os, subprocess, sys, glob
import cv2, numpy as np, torch
from sklearn.cluster import KMeans
sys.argv = [sys.argv[0], "akhir", *sys.argv[1:3]]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "latih.py"), encoding="utf8").read().split('if TAHAP == "fitur":')[0])
F, Z = np.load(f"{W}/Fq.npy"), np.load(f"{W}/Zq.npy"); T = json.load(open(f"{W}/kirim.json"))["suhu"]; piring = MK & np.isin(S, (FS, LF)); R = {}

def wasm(X, nama):
    p = f"{W}/{nama}"; np.concatenate([X, np.full(X.shape[:3] + (1,), 255, np.uint8)], -1).tofile(p + ".rgba"); r = json.loads(subprocess.run(["node", f"{DI}/fitur_wasm.js", f"{DI}/tubuh", p + ".rgba", p + ".f32"], capture_output=True, text=True, check=True).stdout); os.remove(p + ".rgba"); return np.fromfile(p + ".f32", "<f4").reshape(len(X), -1), r

# ---- ruang ringkas untuk jarak ke foto latih
def ruang(Fz, dim=48, k=160):
    U, s, V = np.linalg.svd(Fz - 0, full_matrices=False); V = V[:dim]; r = Fz @ V.T; r /= np.linalg.norm(r, axis=1, keepdims=True); km = KMeans(k, n_init=2, random_state=0).fit(r); c = km.cluster_centers_; return V, c / np.linalg.norm(c, axis=1, keepdims=True)
def jarak(Fz, V, c): r = Fz @ V.T; r /= np.linalg.norm(r, axis=1, keepdims=True); return np.sort(1 - r @ c.T, axis=1)[:, :5].mean(1)
lip = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(F, Y * 3 + np.searchsorted(np.unique(S), S), G)); J = np.zeros(len(Y)); model_lipat = []
for tr, te in lip:
    sc, m = latih(F[tr], Y[tr], S[tr], C); V, c = ruang(sc.transform(F[tr])); J[te] = jarak(sc.transform(F[te]), V, c); model_lipat.append((sc, m, V, c))
P = soft(Z, T); gb = dict(bukan=.5, jarak=round(float(np.quantile(J[MK], .995)), 3), yakin=.6)
def putusan(P, J): return np.where(P[:, 4] >= gb["bukan"], 1, np.where(J > gb["jarak"], 2, np.where(P[:, :4].max(1) < gb["yakin"], 3, 0)))   # 0 = menebak
q = putusan(P, J); p4 = P[:, :4].argmax(1); tb = (q == 0) & piring
R["gerbang"] = gb; R["piring"] = dict(n=int(piring.sum()), menebak=float((q[piring] == 0).mean()), akurasi_saat_menebak=float((p4[tb] == Y[tb]).mean()), akurasi_tanpa_gerbang=float((P[piring].argmax(1) == Y[piring]).mean()), salah_yakin=float(((p4 != Y) & (P[:, :4].max(1) >= .9) & (q == 0))[piring].mean()))
R["lefood"] = dict(n=int(L.sum()), akurasi=float((P[L].argmax(1) == Y[L]).mean()), menebak=float((q[L] == 0).mean()), akurasi_saat_menebak=float((p4[L & (q == 0)] == Y[L & (q == 0)]).mean()))
R["bukan"] = dict(n=int((~MK).sum()), lolos=float((q[~MK] == 0).mean())); R["ringkas"] = ringkas(P, Y, S)
# ---- benda umum yang tidak mirip data latih mana pun
import skimage, matplotlib, sklearn
ob = [f for f in sorted(glob.glob(os.path.dirname(skimage.__file__) + "/data/*.*g") + glob.glob(os.path.dirname(matplotlib.__file__) + "/mpl-data/sample_data/*.jpg") + glob.glob(os.path.dirname(sklearn.__file__) + "/datasets/images/*.jpg"))]; XO = []
for f in ob:
    i = cv2.imread(f, cv2.IMREAD_COLOR)
    if i is None or min(i.shape[:2]) < 120: continue
    s = min(i.shape[:2]); y0, x0 = (i.shape[0] - s) // 2, (i.shape[1] - s) // 2; XO.append(cv2.resize(i[y0:y0 + s, x0:x0 + s], (224, 224), interpolation=cv2.INTER_AREA)[:, :, ::-1])
XO = np.stack(XO); FO, _ = wasm(XO, "umum"); lol = []
for sc, m, V, c in model_lipat: lol.append(putusan(soft(logit(sc, m, FO), T), jarak(sc.transform(FO), V, c)) == 0)
R["umum"] = dict(n=len(XO), lolos=float(np.mean(lol)))
# ---- foto rusak: dapur gelap, buram, beruap (lensa berkabut), kompresi berat
rng = np.random.default_rng(0); pil = rng.choice(np.where(piring)[0], 400, replace=False)
RUSAK = dict(gelap=lambda x: (x * .35).astype(np.uint8), buram=lambda x: cv2.GaussianBlur(x, (0, 0), 3), beruap=lambda x: cv2.GaussianBlur((x * .5 + 235 * .5).astype(np.uint8), (0, 0), 1.5), miring=lambda x: cv2.warpAffine(x, cv2.getRotationMatrix2D((112, 112), 35, 1.35), (224, 224), borderMode=cv2.BORDER_REFLECT), kompresi=lambda x: cv2.imdecode(cv2.imencode('.webp', x[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 80])[1], 1)[:, :, ::-1])
R["rusak"] = dict(asli=dict(akurasi=float((p4[pil] == Y[pil])[q[pil] == 0].mean()), menebak=float((q[pil] == 0).mean())))
lp = np.zeros(len(Y), int)
for i, (_, te) in enumerate(lip): lp[te] = i
for nm, fn in RUSAK.items():
    FR, _ = wasm(np.stack([fn(X[i]) for i in pil]), "rusak"); PR = np.zeros((400, 5)); JR = np.zeros(400)
    for k, (sc, m, V, c) in enumerate(model_lipat):
        a_ = lp[pil] == k
        if a_.any(): PR[a_] = soft(logit(sc, m, FR[a_]), T); JR[a_] = jarak(sc.transform(FR[a_]), V, c)
    qr = putusan(PR, JR); R["rusak"][nm] = dict(akurasi=float((PR[:, :4].argmax(1) == Y[pil])[qr == 0].mean()), menebak=float((qr == 0).mean()))
# ---- kurva belajar: berapa foto piring lokal yang dibutuhkan (hidangan uji tidak pernah dilihat)
dish = np.unique(G[S == LF]); K = []
for n in (0, 10, 25, 50, 100, 200, 400):
    ak = []
    for sd in range(1 if n == 0 else 4):
        r = np.random.default_rng(sd); benar = tot = 0
        for tr, te in StratifiedGroupKFold(4, shuffle=True, random_state=sd).split(F[S == LF], Y[S == LF], G[S == LF]):
            il = np.where(S == LF)[0]; lok = r.permutation(il[tr])[:n]; tl = np.concatenate([np.where(S != LF)[0], lok]); sc, m = latih(F[tl], Y[tl], S[tl], C); t = il[te]; t = t[Y[t] < 4]; benar += (logit(sc, m, F[t]).argmax(1) == Y[t]).sum(); tot += len(t)
        ak.append(100 * benar / tot)
    K.append([n, float(np.mean(ak)), float(np.min(ak)), float(np.max(ak))]); print("belajar", K[-1], flush=True)
R["belajar"] = K
# ---- pembanding: aturan warna dan tekstur versi 1 (port dari app.js), foto yang sama
def tebak_lama(im):
    n = 96; d = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA).astype(np.float64) / 255; r, g, b = d[..., 0], d[..., 1], d[..., 2]; M, mm = d.max(-1), d.min(-1); D = M - mm; s = np.where(M > 0, D / np.maximum(M, 1e-9), 0); Dz = np.maximum(D, 1e-9)
    h = np.where(D > 0, 60 * np.where(M == r, ((g - b) / Dz + 6) % 6, np.where(M == g, (b - r) / Dz + 2, (r - g) / Dz + 4)), 0); yy, xx = np.mgrid[0:n, 0:n]; w = np.exp(-1.6 * (((xx - n / 2) / (n / 2)) ** 2 + ((yy - n / 2) / (n / 2)) ** 2))
    pu = (s < .24) & (M > .62); hi = ~pu & (h >= 62) & (h <= 172) & (s > .22); co = ~pu & ~hi & (h >= 6) & (h <= 44) & (s > .3) & (M < .68); ce = ~pu & ~hi & ~co & (s > .55) & (M > .66) & ((h < 62) | (h > 332)); pc = ~pu & ~hi & ~co & ~ce & (h >= 26) & (h < 62) & (M > .6)
    te = (w[:, :-1] * np.abs((d[:, :-1] - d[:, 1:]).sum(-1) / 3)).sum() / w.sum(); a = [(w * v).sum() / w.sum() for v in (pu, hi, co, ce, pc)]; z = np.array([4.2 * a[0] + 2.2 * a[4], 4.4 * a[2] + .6 * a[4] + 2 * te, 4.6 * a[1] + .5 * a[3], 3.6 * a[3] + 1.1 * a[4] - 1.5 * te]); e = np.exp(z * .72); return e / e.sum()
PL = np.stack([tebak_lama(x) for x in X]); il = PL.argmax(1); ya = PL.max(1) >= .6
R["lama"] = dict(akurasi_piring=float((il[piring] == Y[piring]).mean()), akurasi_lefood=float((il[L] == Y[L]).mean()), menebak=float(ya[piring].mean()), akurasi_saat_menebak=float((il == Y)[piring & ya].mean()), salah_dari_yang_menebak=float((il != Y)[piring & ya].mean()), bukan_lolos=float(ya[~MK].mean()), umum_lolos=float(np.mean([tebak_lama(x).max() >= .6 for x in XO])))
KF = np.zeros((5, 5), int)
for y, p in zip(Y[piring | (~MK)], P[piring | (~MK)].argmax(1)): KF[y, p] += 1
R["konfusi"] = KF.tolist()
# ---- model kirim: semua data kecuali foto contoh (dan pasangan atau foto asal yang sama)
simp = np.zeros(len(Y), bool)
for _, i, _ in CONTOH:
    if S[i] == LF: simp[[j for j in (i - 1, i, i + 1) if G[j] == G[i]]] = True
    else: simp |= (G == G[i]) & (S == FS) if S[i] == FS else np.arange(len(Y)) == i
tr = ~simp; sc, m = latih(F[tr], Y[tr], S[tr], C); V, c = ruang(sc.transform(F[tr])); torch.set_num_threads(2); tm, mean, std = model(PAKAI, BO)
ukuran, spek = ekspor(tm, mean, std, (m.coef_, m.intercept_, sc.mean_, sc.scale_, c, V), f"{DI}/jejakgizi", suhu=T); sha = hashlib.sha256(open(f"{DI}/jejakgizi.bin", "rb").read()).hexdigest()
R["kirim"] = dict(latih=int(tr.sum()), disisihkan=int(simp.sum()), byte=ukuran, sha256=sha, per_sumber={s: int((tr & (S == s)).sum()) for s in np.unique(S)}, suhu=T)
os.makedirs(f"{DI}/contoh", exist_ok=True); dc = []
for k, (n, i, t) in enumerate(CONTOH):
    f = f"contoh/{k:02d}.webp"; cv2.imwrite(f"{DI}/{f}", cv2.resize(X[i], (224, 224))[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101]); pp = soft(logit(sc, m, F[[i]]), T)[0]; jj = jarak(sc.transform(F[[i]]), V, c)[0]; dc.append(dict(n=n, f=f, t=t, sumber=S[i], benar=int(Y[i]), tebak=int(pp.argmax()), yakin=round(float(pp.max()), 3), jarak=round(float(jj), 3))); print(dc[-1], flush=True)
json.dump(dc, open(f"{DI}/contoh.json", "w"), ensure_ascii=False, indent=1)
# contoh yang masih salah untuk ditunjukkan apa adanya
salah = [i for i in np.where(piring & (q == 0) & (p4 != Y))[0]]; R["salah"] = dict(n=len(salah)); S_ = [cv2.resize(X[i], (150, 150)) for i in salah[:: max(1, len(salah) // 12)][:12]]; cv2.imwrite(f"{W}/salah.jpg", np.hstack(S_)[:, :, ::-1]); R["salah"]["contoh"] = [[int(Y[i]), int(p4[i]), round(float(P[i].max()), 2), S[i]] for i in salah[:: max(1, len(salah) // 12)][:12]]
simpan("akhir", R); print(json.dumps({k: v for k, v in R.items() if k != "belajar"}, indent=1, ensure_ascii=False))
