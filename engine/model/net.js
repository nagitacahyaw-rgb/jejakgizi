/* Penjalan model foto di peramban: bobot int8 per kanal, dijalankan lewat WebAssembly. Foto tidak pernah meninggalkan perangkat. */
function JaringJejakgizi(wasmBytes, spek, bin) {
  const m = new WebAssembly.Instance(new WebAssembly.Module(wasmBytes), {}).exports, H = () => new Float32Array(m.memory.buffer), f = (n) => m.pesan(n * 4), kopi = (p, a) => H().set(a, p >> 2);
  let at = 0; const i8 = (n) => { const a = new Int8Array(bin.buffer, bin.byteOffset + at, n); at += n; return a }, f32 = (n) => { while (at % 4) at++; const a = new Float32Array(bin.buffer.slice(bin.byteOffset + at, bin.byteOffset + at + n * 4)); at += n * 4; return a };
  const muat = (co, n, utuh) => { if (utuh) { const b = f32(co), w = f32(co * n), pb = f(co), pw = f(co * n); kopi(pb, b); kopi(pw, w); return { w: pw, b: pb } } const s = f32(co), b = f32(co), q = i8(co * n), ps = f(co), pb = f(co), pq = m.pesan(co * n), pw = f(co * n); kopi(ps, s); kopi(pb, b); new Int8Array(m.memory.buffer).set(q, pq); m.buka(pq, ps, pw, co, n); return { w: pw, b: pb } };
  const L = spek.lapis.map((l) => l.t === 'cv' ? { ...l, ...muat(l.o, l.i * l.k * l.k, l.f) } : l.t === 'pw' ? { ...l, ...muat(l.o, l.i) } : l.t === 'dw' ? { ...l, ...muat(l.i, l.k * l.k, l.f) } : l.t === 'se' ? { ...l, a: muat(l.r, l.i), c: muat(l.i, l.r) } : l);
  const kepala = { w: f32(spek.kelas * spek.dim), b: f32(spek.kelas), mu: f32(spek.dim), sd: f32(spek.dim), pusat: f32(spek.nPusat * spek.dPusat), pca: f32(spek.dim * spek.dPusat) };
  const S = spek.sisi, besar = spek.besar, A = f(besar), B = f(besar), R = f(besar), T = f(4096), U = f(4096);
  return {
    spek, jalan(rgba) { /* rgba: S x S x 4 */
      let x = A, y = B, c = 3, h = S, simpan = 0; const X = H(), n = S * S, o = x >> 2;
      for (let k = 0; k < 3; k++) { const mu = spek.mean[k], sd = spek.std[k]; for (let i = 0; i < n; i++) X[o + k * n + i] = (rgba[i * 4 + k] / 255 - mu) / sd }
      const tukar = () => { const t = x; x = y; y = t };
      for (const l of L) {
        if (l.t === 'mulai') { simpan = c * h * h; m.memory.buffer; H().copyWithin(R >> 2, x >> 2, (x >> 2) + simpan) }
        else if (l.t === 'cv') { const z = l.z; m.cv(x, l.w, l.b, y, l.i, l.o, h, h, z, z, l.k, l.s, l.p, l.p); c = l.o; h = z; tukar(); m.akt(x, c * h * h, l.a) }
        else if (l.t === 'pw') { m.pw(x, l.w, l.b, y, l.i, l.o, h * h); c = l.o; tukar(); m.akt(x, c * h * h, l.a) }
        else if (l.t === 'dw') { const z = l.z; m.dw(x, l.w, l.b, y, c, h, h, z, z, l.k, l.s, l.p, l.p); h = z; tukar(); m.akt(x, c * h * h, l.a) }
        else if (l.t === 'se') { m.rata(x, T, c, h * h); m.pw(T, l.a.w, l.a.b, U, c, l.r, 1); m.akt(U, l.r, 1); m.pw(U, l.c.w, l.c.b, T, l.r, c, 1); m.gerbang(x, T, c, h * h) }
        else if (l.t === 'tambah') m.tambah(x, R, c * h * h);
        else if (l.t === 'rata') { m.rata(x, y, c, h * h); h = 1; tukar() }
      }
      const v = H().slice(x >> 2, (x >> 2) + spek.dim), z = new Float32Array(spek.dim); let nz = 0;
      for (let i = 0; i < spek.dim; i++) { z[i] = (v[i] - kepala.mu[i]) / kepala.sd[i]; nz += z[i] * z[i] }
      const g = new Array(spek.kelas).fill(0).map((_, k) => { let s = kepala.b[k]; for (let i = 0; i < spek.dim; i++) s += kepala.w[k * spek.dim + i] * z[i]; return s / spek.suhu }), mx = Math.max(...g), e = g.map((q) => Math.exp(q - mx)), t = e.reduce((a, b) => a + b);
      /* jarak kosinus ke foto latih terdekat, di ruang ringkas */
      const r = new Float32Array(spek.dPusat); for (let j = 0; j < spek.dPusat; j++) { let s = 0; for (let i = 0; i < spek.dim; i++) s += kepala.pca[j * spek.dim + i] * z[i]; r[j] = s }
      const nr = Math.hypot(...r) || 1; const D = []; for (let q = 0; q < spek.nPusat; q++) { let s = 0; for (let j = 0; j < spek.dPusat; j++) s += kepala.pusat[q * spek.dPusat + j] * r[j]; D.push(1 - s / nr) } D.sort((a, b) => a - b);
      return { p: e.map((q) => q / t), jarak: D.slice(0, 5).reduce((a, b) => a + b, 0) / 5, fitur: v };
    },
  };
}
if (typeof module !== 'undefined') module.exports = { JaringJejakgizi };
