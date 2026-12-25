// Menjalankan logika web v2 (jejakgizi-core.js) dan ekspresi asli prototipe v1 pada masukan yang sama dengan Python.
import fs from 'node:fs'; import vm from 'node:vm';
const [,, inp, out, dash] = process.argv;
vm.runInThisContext(fs.readFileSync(new URL('./jejakgizi-core.js', import.meta.url), 'utf8'));
const S = globalThis.JejakGizi, d = JSON.parse(fs.readFileSync(inp, 'utf8'), (k, v) => (v === 'TAK_HINGGA' ? Infinity : v));
// Ekspresi v1 diambil langsung dari berkas prototipe tim, bukan ditulis ulang.
const m = fs.readFileSync(dash, 'utf8').match(/const makan = (s\.asal === 'Belum disajikan' && s\.jam <= 4 && s\.gas === 'Normal');/);
if (!m) throw new Error('Ekspresi v1 tidak ditemukan');
const v1 = new Function('s', 'return ' + m[1]);
const layarV1 = (w) => ({ asal: w.asal === 'sisa_piring' ? 'Sisa piring' : 'Belum disajikan', // nilai bawaan layar bila tidak dipilih
  jam: w.umur_menit == null ? 2 : Math.min(12, Math.max(0, Math.floor(w.umur_menit / 60))),  // bawaan 2 jam, hanya jam penuh
  gas: w.gas === 'naik' ? 'Naik' : 'Normal' });
const A = [null, 'belum_disajikan', 'sisa_piring'], G = [null, 'normal', 'naik'], K = [null, 'baik', 'berjamur', 'banyak_tulang'], P = [null, 'setuju', 'tolak'];
const kode = { DIMAKAN: 0, MAGGOT: 1, KOMPOS: 2, RESIDU: 3, 'MENUNGGU PETUGAS': 4, DITAHAN: 5 };
const kisi = Buffer.alloc(d.umur.length * 3 * 3 * 4 * 3 * 4), kisi1 = Buffer.alloc(kisi.length); let n = 0;
for (const a of A) for (const u of d.umur) for (const g of G) for (const k of K) for (const p of P) for (const c of S.KATEGORI) {
  const w = { berat_kg: 5, kategori: c, asal: a, umur_menit: u, gas: g, kondisi: k, petugas: p, jenis: 'pangan' };
  kisi[n] = kode[S.putuskan(w)[0]]; kisi1[n] = v1(layarV1(w)) && p === 'setuju' ? 1 : 0; n++;
}
fs.writeFileSync(out + '.kisi', kisi); fs.writeFileSync(out + '.kisi1', kisi1);
fs.writeFileSync(out, JSON.stringify({
  mesin: d.mesin.map((w) => S.putuskan(w)[0]), v1: d.mesin.map((w) => (v1(layarV1(w)) ? 'Dimakan' : 'Maggot')),
  campur: d.campur.map((ks) => S.susun(ks)), acak: d.acak.map((ks) => S.susun(ks).maggot) }));
