"""Ekspor backbone keluarga MobileNet (timm) dan kepala linear ke berkas biner int8 per kanal untuk net.js."""
import json, struct
import numpy as np, torch


def ekspor(m, mean, std, kepala, jalur, sisi=224, suhu=1.0):
    B = bytearray(); L = []; besar = [3 * sisi * sisi]; h = [sisi]

    def f32(a):
        while len(B) % 4: B.append(0)
        B.extend(np.asarray(a, "<f4").tobytes())

    def bobot(w, b, utuh=False):
        w = w.reshape(w.shape[0], -1)
        if utuh: f32(b); f32(w); return                       # lapis kecil disimpan utuh, lapis 1x1 yang besar dipadatkan ke int8
        s = np.maximum(np.abs(w).max(1), 1e-12) / 127
        f32(s); f32(b); B.extend(np.clip(np.round(w / s[:, None]), -127, 127).astype(np.int8).tobytes())

    def akt(a):
        n = type(a).__name__.lower()
        return 0 if a is None or "identity" in n else 3 if "hardswish" in n or "hard_swish" in n else 2 if "relu6" in n else 1 if "relu" in n else (_ for _ in ()).throw(ValueError(n))

    def konv(c, bn=None, act=None):
        w = c.weight.detach().numpy().astype(np.float64); b = c.bias.detach().numpy().astype(np.float64) if c.bias is not None else np.zeros(w.shape[0]); a = akt(act)
        if bn is not None and hasattr(bn, "running_var"):
            g = bn.weight.detach().numpy() / np.sqrt(bn.running_var.numpy() + bn.eps); b = (b - bn.running_mean.numpy()) * g + bn.bias.detach().numpy(); w = w * g[:, None, None, None]
            if act is None: a = akt(getattr(bn, "act", None))
        k, s, p = c.kernel_size[0], c.stride[0], c.padding[0] if not isinstance(c.padding, str) else 0
        assert c.dilation[0] == 1 and (p == (k - 1) // 2), (k, s, p)
        z = (h[0] + 2 * p - k) // s + 1; i, o = c.in_channels, c.out_channels
        if c.groups == i and k > 1: L.append(dict(t="dw", i=i, k=k, s=s, p=p, z=z, a=a))
        elif k == 1: assert c.groups == 1 and s == 1; L.append(dict(t="pw", i=i, o=o, a=a))
        else: assert c.groups == 1; L.append(dict(t="cv", i=i, o=o, k=k, s=s, p=p, z=z, a=a))
        utuh = k > 1; L[-1]["f"] = int(utuh); bobot(w, b, utuh); h[0] = z if k > 1 else h[0]; besar.append(o * h[0] * h[0])

    def se(q):
        L.append(dict(t="se", i=q.conv_reduce.in_channels, r=q.conv_reduce.out_channels))
        for c in (q.conv_reduce, q.conv_expand): bobot(c.weight.detach().numpy(), c.bias.detach().numpy())

    konv(m.conv_stem, m.bn1)
    for tahap in m.blocks:
        for q in tahap:
            sisa = getattr(q, "has_skip", False); n = len(L)
            if sisa: L.append(dict(t="mulai"))
            if type(q).__name__ == "ConvBnAct": konv(q.conv, q.bn1)
            elif hasattr(q, "conv_pwl"):
                konv(q.conv_pw, q.bn1); konv(q.conv_dw, q.bn2)
                if hasattr(q.se, "conv_reduce"): se(q.se)
                konv(q.conv_pwl, q.bn3)
            else:
                konv(q.conv_dw, q.bn1)
                if hasattr(q.se, "conv_reduce"): se(q.se)
                konv(q.conv_pw, q.bn2)
            if sisa: L.append(dict(t="tambah"))
    if hasattr(m, "bn2"): konv(m.conv_head, m.bn2); L.append(dict(t="rata"))
    else: L.append(dict(t="rata")); h[0] = 1; konv(m.conv_head, m.norm_head if hasattr(m.norm_head, "running_var") else None, m.act2)
    W, b, mu, sd, pusat, pca = kepala
    for a in (W, b, mu, sd, pusat, pca): f32(np.asarray(a).ravel())
    spek = dict(sisi=sisi, mean=[float(x) for x in mean], std=[float(x) for x in std], lapis=L, kelas=int(W.shape[0]), dim=int(W.shape[1]), nPusat=int(pusat.shape[0]), dPusat=int(pusat.shape[1]), suhu=float(suhu), besar=int(max(besar)))
    open(jalur + ".bin", "wb").write(bytes(B)); json.dump(spek, open(jalur + ".json", "w")); return len(B), spek
