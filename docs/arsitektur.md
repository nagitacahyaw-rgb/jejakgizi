# Arsitektur aplikasi

![Arsitektur aplikasi JejakGizi](gambar/Arsitektur_Aplikasi.webp)

| Bagian | Tugas | Kode |
|---|---|---|
| Model foto | Menebak kategori dari foto, atau menolak bila ragu | `engine/model/`, dijalankan lewat `net.c` yang dikompilasi ke WebAssembly |
| Mesin tiga gerbang | Memeriksa waktu dan asal, sensor dan kondisi, lalu persetujuan petugas | `engine/jejakgizi/mesin.py` dan `engine/web/jejakgizi-core.js` |
| Paspor limbah | Kartu isi wadah dengan kode QR | `client/src/app.js` |
| Kalkulator campuran | Menyusun kiriman agar lemak di bawah batas kerja | `engine/jejakgizi/campuran.py` |
| Neraca massa | Menghitung massa yang terbukti diolah untuk tiap dapur | `engine/jejakgizi/neraca.py` |
| Laporan | Format A dan B Peraturan BGN No. 1 Tahun 2026 | `engine/jejakgizi/laporan.py` |

## Keputusan rancangan

- **Dua implementasi.** Mesin keputusan ditulis dalam Python dan JavaScript, lalu dicocokkan pada 312.768 kombinasi masukan.
- **Model tidak menentukan kelayakan.** Tebakan foto hanya mengisi kategori. Kelayakan makanan ditentukan oleh tiga gerbang.
- **Data kosong dianggap tidak lolos.** Sensor putus atau jam yang tidak tercatat menutup jalur konsumsi.
- **Tanpa server.** Versi ini berjalan di perangkat. Server, login, dan pembagian peran belum dibuat.
