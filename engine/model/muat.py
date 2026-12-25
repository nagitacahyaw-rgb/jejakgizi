"""Memuat bobot resmi timm (rilis GitHub pytorch-image-models). Berkas lama dibaca dengan pembaca yang hanya menerima tensor, jadi tidak ada kode dari berkas yang dijalankan."""
import collections, importlib, pickle, zipfile
import numpy as np, timm, torch

BACKBONE = {  # nama tampil: (arsitektur timm, berkas bobot, keluarga)
    "MobileNetV3-S 0.5": ("mobilenetv3_small_050", "mobilenetv3_small_050_lambc-4b7bbe87.pth"), "MobileNetV3-S": ("mobilenetv3_small_100", "mobilenetv3_small_100_lamb-266a294c.pth"),
    "MobileNetV3-L": ("mobilenetv3_large_100", "mobilenetv3_large_100_1k_miil_78_0-66471c13.pth"), "MobileNetV2": ("mobilenetv2_100", "mobilenetv2_100_ra-b33bc2c4.pth"),
    "EfficientNet-Lite0": ("efficientnet_lite0", "efficientnet_lite0_ra-37913777.pth"), "EfficientNet-B0": ("efficientnet_b0", "efficientnet_b0_ra-3dd342df.pth"),
    "ConvNeXt-Atto": ("convnext_atto", "convnext_atto_d2-01bb0f51.pth"), "ConvNeXt-Nano": ("convnext_nano", "convnext_nano_d1h-7eb4bdea.pth"),
    "ResNet-50": ("resnet50", "resnet50_a1_0-14fe96d1.pth"), "ViT-S/16": ("vit_relpos_small_patch16_224", "vit_relpos_small_patch16_224-sw-ec2778b4.pth")}


class Aman(pickle.Unpickler):
    IZIN = {("collections", "OrderedDict"): collections.OrderedDict, ("torch", "FloatStorage"): np.float32, ("torch", "LongStorage"): np.int64}

    def find_class(self, m, n):
        if (m, n) in self.IZIN: return self.IZIN[(m, n)]
        if (m, n) == ("torch._utils", "_rebuild_tensor_v2"): return lambda st, off, size, stride, *a: ("T", st, off, size, stride)
        raise pickle.UnpicklingError(f"{m}.{n} ditolak")

    def persistent_load(self, pid): return pid[1], pid[2], pid[4]


def baca(p):
    if zipfile.is_zipfile(p): sd = torch.load(p, map_location="cpu", weights_only=True); return sd.get("state_dict", sd)
    with open(p, "rb") as f:
        for _ in range(3): Aman(f).load()
        obj = Aman(f).load(); keys = Aman(f).load(); tipe = {}
        def jalan(o):
            if isinstance(o, tuple) and o and o[0] == "T": tipe[o[1][1]] = o[1][0]
            elif isinstance(o, dict): [jalan(v) for v in o.values()]
        jalan(obj); st = {}
        for k in keys: n = int(np.frombuffer(f.read(8), "<i8")[0]); st[k] = np.frombuffer(f.read(n * np.dtype(tipe[k]).itemsize), tipe[k])
    buat = lambda o: torch.as_strided(torch.from_numpy(st[o[1][1]].copy()), o[3], o[4], o[2]).clone() if isinstance(o, tuple) and o and o[0] == "T" else o
    return {k: buat(v) for k, v in obj.get("state_dict", obj).items()}


def model(nm, folder):
    a, wf = BACKBONE[nm]; m = timm.create_model(a, pretrained=False); sd = baca(f"{folder}/{wf}")
    try: m.load_state_dict(sd)
    except Exception:
        mod = importlib.import_module(m.__module__); m.load_state_dict(mod.checkpoint_filter_fn(sd, m))
    m.reset_classifier(0); m.eval(); mean, std = m.pretrained_cfg["mean"], m.pretrained_cfg["std"]
    if "miil" in wf: mean, std = (0., 0., 0.), (1., 1., 1.)
    return m, mean, std


def fitur(nm, X, folder, bs=32):
    m, mean, std = model(nm, folder); mu, sd = (torch.tensor(v).view(1, 3, 1, 1) for v in (mean, std)); F = []
    with torch.inference_mode():
        for i in range(0, len(X), bs): F.append(m((torch.from_numpy(X[i:i + bs]).permute(0, 3, 1, 2).float() / 255 - mu) / sd).numpy())
    return np.concatenate(F).astype(np.float32)
