"""Menyiapkan foto 224 x 224 dari tiga dataset terbuka menjadi foto.npz dan foto_latih.npz.

Pakai: python siapkan_foto.py <folder cache> <folder LeFood-Set> <folder dataset Grocery Store> <FoodSeg103 validation.parquet> <FoodSeg103 train-00000-of-00003.parquet>
Kelas: 0 karbohidrat, 1 protein, 2 sayur, 3 buah, 4 bukan makanan (piring kosong, latar meja, kemasan).
G adalah kelompok validasi silang: satu foto FoodSeg103, satu hidangan LeFood-Set, atau satu jenis barang Grocery Store.
"""
import glob, io, os, sys
import cv2, numpy as np, pandas as pd, pyarrow.parquet as pq
from PIL import Image
W, LEFOOD, GROCERY, FS_VAL, FS_TRAIN = sys.argv[1:6]
KARBO = {3, 58, 59, 62, 64, 65, 66, 70}; PROTEIN = {24, 46, 47, 48, 49, 50, 51, 53, 54, 55, 56, 68, 18, 21}; SAYUR = {69} | set(range(72, 103)) - {78}; BUAH = set(range(25, 46)) - {35}
LUT = np.full(256, -1, np.int8); LUT[0] = 9
for kls, k in ((KARBO, 0), (PROTEIN, 1), (SAYUR, 2), (BUAH, 3)):
    for q in kls: LUT[q] = k
kecil = lambda im: cv2.resize(im, (224, 224), interpolation=cv2.INTER_AREA)

def persegi(im, x0, y0, x1, y1, m=.06):
    h, w = im.shape[:2]; bw, bh = x1 - x0, y1 - y0; s = min(int(max(bw, bh) * (1 + 2 * m)), min(h, w)); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    a, b = int(np.clip(cx - s // 2, 0, w - s)), int(np.clip(cy - s // 2, 0, h - s)); return im[b:b + s, a:a + s], (a, b, s)

def foodseg(berkas, awalan, benih, peluang, batch):
    """Satu potongan per kategori bila kategori itu mengisi paling sedikit 70% makanan pada potongan, ditambah potongan latar tanpa makanan."""
    rng = np.random.default_rng(benih)
    for b in pq.ParquetFile(berkas).iter_batches(batch_size=batch):
        for r in b.to_pylist():
            im = np.array(Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")); lab = np.array(Image.open(io.BytesIO(r["label"]["bytes"])))
            if lab.shape != im.shape[:2]: lab = cv2.resize(lab, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
            if awalan == "ft" and max(im.shape) > 1600:
                q = 1000 / max(im.shape); im = cv2.resize(im, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); lab = cv2.resize(lab, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
            L = LUT[lab]; g = f'{awalan}{r["id"]}'
            for k in range(4):
                m = (L == k).astype(np.uint8)
                if m.mean() < .08: continue
                _, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))); x0, y0, w, h, a = st[1 + int(np.argmax(st[1:, 4]))]
                if a / m.size < .06 or min(w, h) < 70: continue
                c, (a0, b0, s) = persegi(im, x0, y0, x0 + w, y0 + h); LL = L[b0:b0 + s, a0:a0 + s]
                if (LL == k).sum() / max((LL != 9).sum(), 1) < .7 or (LL == k).mean() < .35: continue
                yield kecil(c), k, g, str(k)
            if (L == 9).mean() > .45 and rng.random() < peluang:
                for _ in range(12):
                    s = int(min(L.shape) * .3)
                    if s < 110: break
                    a0, b0 = rng.integers(0, L.shape[1] - s + 1), rng.integers(0, L.shape[0] - s + 1)
                    if (lab[b0:b0 + s, a0:a0 + s] == 0).mean() > .99: yield kecil(im[b0:b0 + s, a0:a0 + s]), 4, g, "latar"; break

def lefood():
    """Foto sebelum dan sesudah makan. Sisa di bawah 20% porsi atau 8 gram dilewati; porsi habis menjadi contoh piring kosong."""
    f = glob.glob(LEFOOD + "/**/data_original.xlsx", recursive=True)[0]; B = os.path.dirname(f) + "/leftover dataset"; d = pd.read_excel(f); d.columns = ["id", "nama", "bef", "wb", "aft", "wa", "vis"]; d["kode"] = d.bef.str[:3]
    for r in d[d.kode.astype(int) < 34].itertuples():
        for kind, fn, wt in (("before", r.bef, r.wb), ("after", r.aft, r.wa)):
            im = np.array(Image.open(f"{B}/data_{kind}/{r.kode}/{fn}").convert("RGB")); h, w = im.shape[:2]; s = int(h * .8); c = kecil(im[(h - s) // 2:(h + s) // 2, (w - s) // 2:(w + s) // 2]); g = f"lf{r.kode}"
            if kind == "after" and wt == 0: yield c, 4, g, "piring kosong"
            elif r.kode not in {"004", "022", "024", "032"} and not (kind == "after" and (wt / r.wb < .2 or wt < 8)): yield c, 0 if r.kode in {"000", "001", "002"} else 1, g, r.nama.strip()

def grocery():
    q = pd.DataFrame([l.strip().split(", ") for s in ("train", "val", "test") for l in open(f"{GROCERY}/{s}.txt")], columns=["p", "f", "c"]); q["jenis"] = q.p.str.split("/").str[1]; q["f"] = q.f.astype(int)
    for r in q.groupby("f", group_keys=False)[["p", "f", "c", "jenis"]].apply(lambda z: z.sample(min(len(z), 16), random_state=0)).itertuples():
        im = np.array(Image.open(f"{GROCERY}/{r.p}").convert("RGB")); s = min(im.shape[:2]); a, b = (im.shape[1] - s) // 2, (im.shape[0] - s) // 2
        yield kecil(im[b:b + s, a:a + s]), 0 if "Potato" in r.p else 4 if r.jenis == "Packages" else 3 if r.jenis == "Fruit" else 2, f"gr{r.f}", r.p.split("/")[-2]

if __name__ == "__main__":
    A = [(*z, s) for s, gen in (("FoodSeg103", foodseg(FS_VAL, "fs", 1, .5, 64)), ("LeFood-Set", lefood()), ("Grocery Store", grocery())) for z in gen]
    np.savez(f"{W}/foto.npz", X=np.stack([a[0] for a in A]), Y=np.array([a[1] for a in A]), G=np.array([a[2] for a in A]), SRC=np.array([a[4] for a in A]), NM=np.array([a[3] for a in A])); print(len(A), "foto")
    A = list(foodseg(FS_TRAIN, "ft", 2, .35, 32)); np.savez(f"{W}/foto_latih.npz", X=np.stack([a[0] for a in A]), Y=np.array([a[1] for a in A]), G=np.array([a[2] for a in A]), NM=np.array([a[3] for a in A])); print(len(A), "foto")
