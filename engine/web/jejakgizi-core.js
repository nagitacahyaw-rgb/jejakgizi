/* Logika JejakGizi v2 untuk prototipe web. Aturannya sama dengan jejakgizi/mesin.py dan campuran.py. */
(function (g) {
  const BATAS_MENIT = 240, CADANGAN_SALUR = 30, BATAS_LEMAK = 16;
  const KATEGORI = ['Sumber Karbohidrat', 'Sumber Protein', 'Sayur', 'Buah'];
  const JENIS = ['pangan', 'kemasan'];
  const angka = (x) => typeof x === 'number' && Number.isFinite(x);
  function putuskan(w, cadangan = CADANGAN_SALUR) {
    if (w.jenis === 'kemasan') return ['RESIDU', 'Kemasan dan bahan bukan pangan.'];
    if (!JENIS.includes(w.jenis)) return ['DITAHAN', 'Jenis isi wadah tidak dikenal. Pilih pangan atau kemasan.'];
    if (!angka(cadangan) || cadangan < 0) return ['DITAHAN', 'Cadangan waktu antar tidak sah.'];
    if (!angka(w.berat_kg) || w.berat_kg <= 0 || !KATEGORI.includes(w.kategori)) return ['DITAHAN', 'Berat atau kategori belum sah. Timbang atau pilih ulang.'];
    let a1 = null, a2 = null;
    if (w.asal !== 'belum_disajikan') a1 = 'Sisa piring atau asal tidak jelas.';
    else if (!angka(w.umur_menit) || w.umur_menit < 0) a1 = 'Jam matang belum diisi atau janggal.';
    else if (w.umur_menit + cadangan > BATAS_MENIT) a1 = 'Tidak cukup waktu sebelum batas 4 jam.';
    if (w.gas !== 'normal') a2 = 'Sensor gas naik atau tidak terbaca.';
    else if (w.kondisi !== 'baik') a2 = 'Kondisi fisik tidak baik atau belum diperiksa.';
    if (a1 === null && a2 === null) {
      if (w.petugas === 'setuju') return ['DIMAKAN', 'Lolos dua gerbang dan disetujui petugas.'];
      if (w.petugas == null) return ['MENUNGGU PETUGAS', 'Lolos dua gerbang. Petugas belum memutuskan.'];
      return ['MAGGOT', 'Petugas menolak penyaluran.'];
    }
    if (w.kondisi === 'berjamur' || w.kondisi === 'banyak_tulang') return ['KOMPOS', 'Berjamur atau banyak tulang, jadi tidak untuk manusia maupun maggot.'];
    return ['MAGGOT', a1 !== null ? a1 : a2];
  }
  /* Pemeriksaan tiap detik untuk wadah yang disetujui tetapi belum disalurkan. Umur memakai menit pecahan; tepat pada menit ke-240 jalur tertutup. */
  const jalurMasihTerbuka = (umur, cadangan = 0) => angka(umur) && umur >= 0 && angka(cadangan) && cadangan >= 0 && umur + cadangan < BATAS_MENIT;
  const sah = (k) => angka(k.berat_kg) && k.berat_kg > 0 && angka(k.bahan_kering) && k.bahan_kering > 0 && k.bahan_kering <= 100 && angka(k.lemak) && k.lemak >= 0 && k.lemak <= 100;
  function lemakCampuran(ks, x) {
    let bk = 0, l = 0;
    ks.forEach((k, i) => { if (sah(k)) { bk += x[i] * k.bahan_kering; l += x[i] * k.bahan_kering * k.lemak; } });
    return bk > 0 ? l / bk : 0;
  }
  function susun(ks, batas = BATAS_LEMAK, langkah = 0.5) {
    const x = ks.map(() => 0), tinggi = []; let ruang = 0;
    ks.forEach((k, i) => {
      if (!sah(k)) return;
      const b = k.bahan_kering * (k.lemak - batas);
      if (b <= 0) { x[i] = k.berat_kg; ruang -= b * k.berat_kg; } else tinggi.push([b, i]);
    });
    tinggi.sort((p, q) => p[0] - q[0] || p[1] - q[1]).forEach(([b, i]) => {
      let a = Math.min(ks[i].berat_kg, ruang / b);
      if (langkah && a < ks[i].berat_kg) a = Math.floor(a / langkah + 1e-9) * langkah;
      x[i] = a; ruang -= b * a;
    });
    return { maggot: x, kompos: ks.map((k, i) => (sah(k) ? k.berat_kg - x[i] : 0)), ditahan: ks.filter((k) => !sah(k)).map((k) => k.nama), lemak: lemakCampuran(ks, x) };
  }
  /* Neraca massa satu angkutan. Aturannya sama dengan jejakgizi/neraca.py. */
  const TOLERANSI = 0.03, EPS = 1e-9;
  function neraca(kirim, terima, tolak, pindai = {}, toleransi = TOLERANSI) {
    const henti = (alasan) => ({ status: 'DITAHAN', alasan, proses: 0, terbukti: 0, selisih: null, dapur: [] });
    if (!Array.isArray(kirim) || !kirim.length || kirim.some((k) => !angka(k.berat_kg) || k.berat_kg <= 0)) return henti('Berat kiriman belum lengkap.');
    if (new Set(kirim.map((k) => k.id)).size !== kirim.length) return henti('Ada nomor kiriman yang sama dua kali.');
    if (!angka(terima) || terima <= 0 || !angka(tolak) || tolak < 0) return henti('Berat diterima atau ditolak belum sah.');
    if (tolak > terima + EPS) return henti('Berat ditolak lebih besar daripada berat diterima.');
    const S = kirim.reduce((a, k) => a + k.berat_kg, 0), selisih = terima - S;
    if (Math.abs(selisih) > toleransi * S + EPS) return { ...henti('Selisih timbang melewati toleransi. Klaim dihentikan sampai selisihnya dijelaskan.'), selisih };
    const f = terima / S, W = kirim.map((k) => k.berat_kg * f), ada = (k) => Object.prototype.hasOwnProperty.call(pindai, k.id);
    if (Object.keys(pindai).some((id) => !kirim.some((k) => k.id === id))) return { ...henti('Paspor yang dipindai tidak ada dalam kiriman ini.'), selisih };
    let R = tolak, belum = 0;
    for (let i = 0; i < kirim.length; i++) if (ada(kirim[i])) { const r = pindai[kirim[i].id]; if (!angka(r) || r < 0 || r > W[i] + EPS) return { ...henti('Berat ditolak per dapur tidak sah.'), selisih }; R -= r; } else belum += W[i];
    if (R < -0.05 || R > belum + 0.05) return { ...henti('Berat ditolak per dapur tidak cocok dengan total di pengolah.'), selisih };
    R = Math.min(Math.max(R, 0), belum);
    const dapur = kirim.map((k, i) => { if (ada(k)) { const x = Math.max(0, W[i] - pindai[k.id]); return { id: k.id, bawah: x, atas: x, pasti: true }; }
      const bawah = Math.max(0, W[i] - R), atas = Math.min(W[i], belum - R); return { id: k.id, bawah, atas, pasti: atas - bawah < 0.05 }; });
    const proses = terima - tolak, terbukti = Math.min(proses, dapur.reduce((a, d) => a + d.bawah, 0));
    return { status: dapur.every((d) => d.pasti) ? 'TERBUKTI' : 'RENTANG', alasan: '', proses, terbukti, selisih, dapur };
  }
  g.JejakGizi = { neraca, TOLERANSI, jalurMasihTerbuka, BATAS_MENIT, CADANGAN_SALUR, BATAS_LEMAK, KATEGORI, putuskan, susun, lemakCampuran, sah };
})(typeof globalThis !== 'undefined' ? globalThis : window);
