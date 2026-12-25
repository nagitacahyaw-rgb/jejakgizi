"""Latih kepala linear di atas fitur beku lalu nilai dengan validasi silang per kelompok.

Kelompok: foto dari piring yang sama (FoodSeg103), hidangan yang sama (LeFood-Set), dan varian produk yang sama (Grocery Store)
tidak pernah dipakai sekaligus untuk melatih dan menguji.
Kelas: 0 karbohidrat, 1 protein, 2 sayur, 3 buah, 4 bukan makanan atau wadah kosong.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold

LF, FS, GR = "LeFood-Set", "FoodSeg103", "Grocery Store"


def bobot(y, s):
    """Setiap pasangan sumber dan kelas berbobot sama, agar toko bahan mentah tidak mendominasi."""
    w = np.zeros(len(y))
    for a in np.unique(s):
        for k in np.unique(y[s == a]):
            q = (s == a) & (y == k); w[q] = 1 / np.sqrt(q.sum())
    return w * len(y) / w.sum()


def latih(F, y, s, C=.003):
    sc = StandardScaler().fit(F); m = LogisticRegression(C=C, max_iter=400).fit(sc.transform(F), y, sample_weight=bobot(y, s)); return sc, m


def logit(sc, m, F, kelas=5):
    z = m.decision_function(sc.transform(F)); o = np.full((len(F), kelas), -30.); o[:, m.classes_] = z; return o


def silang(F, Y, G, S, latih_mask=None, C=.003, lipat=5, seed=0):
    """Logit di luar lipatan untuk semua foto. latih_mask: foto yang boleh dipakai melatih."""
    Z = np.zeros((len(Y), 5)); boleh = np.ones(len(Y), bool) if latih_mask is None else latih_mask
    for tr, te in StratifiedGroupKFold(lipat, shuffle=True, random_state=seed).split(F, Y * 3 + np.searchsorted(np.unique(S), S), G):
        tr = tr[boleh[tr]]; sc, m = latih(F[tr], Y[tr], S[tr], C); Z[te] = logit(sc, m, F[te])
    return Z


def soft(Z, T=1.): e = np.exp((Z - Z.max(1, keepdims=True)) / T); return e / e.sum(1, keepdims=True)


def suhu(Z, y):
    T = np.geomspace(.3, 6, 60); return float(T[np.argmin([-np.log(soft(Z, t)[np.arange(len(y)), y] + 1e-12).mean() for t in T])])


def ringkas(P, Y, S):
    p = P.argmax(1); mk = Y < 4; o = {}
    for a in (FS, LF, GR): q = mk & (S == a); o[a] = float((p[q] == Y[q]).mean())
    q = mk & np.isin(S, (FS, LF)); o["piring"] = float((p[q] == Y[q]).mean()); o["semua"] = float((p[mk] == Y[mk]).mean())
    o["salah_yakin"] = float(((p != Y) & (P.max(1) >= .9))[q].mean()); o["bukan_makanan_lolos"] = float((p[~mk] != 4).mean()); o["makanan_ditolak"] = float((p[q] == 4).mean()); return o
