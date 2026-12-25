<p align="center"><img src="docs/gambar/Logo_JejakGizi_Mendatar.png" alt="JejakGizi" width="420"></p>

[![Uji](https://github.com/nagitacahyaw-rgb/jejakgizi/actions/workflows/uji.yml/badge.svg)](https://github.com/nagitacahyaw-rgb/jejakgizi/actions/workflows/uji.yml)

**Coba langsung:** https://jejakgizi-public.vercel.app

JejakGizi melacak setiap wadah sisa pangan dari dapur Makan Bergizi Gratis (MBG) sampai pengolah maggot *Black Soldier Fly* (BSF). Aplikasi mencatat berat dan kategori, menentukan jalur wadah lewat tiga gerbang, menerbitkan paspor limbah, lalu mencocokkan berat kirim dan terima melalui neraca massa.

Dibuat untuk Sustainable Industry Hack 2026, Track 3 *Digital Circular Economy*.

![Dasbor dapur](docs/gambar/Layar_Dasbor_Dapur.webp)

## Status

- Subsistem perangkat lunak: **TKT 4** menurut penilaian mandiri tim (validasi di lingkungan laboratorium).
- Stasiun timbang ST-01: rancangan teknik, dirakit pada Bulan 3 program. Lihat [gambar teknik](docs/Gambar_Teknik_JejakGizi.pdf).
- Nama unit, berat, dan jam di aplikasi adalah **data uji**. Belum ada dapur atau pengolah yang memakainya.

## Fitur

| Halaman | Fungsi |
|---|---|
| Dapur | Sisa waktu pangan layak, keputusan berikutnya, aliran tiga gerbang, dan putar ulang hari |
| Timbang | Berat, foto, menu, asal, umur, gas, dan kondisi; jalur dihitung langsung |
| Pengolah | Isi kiriman sebelum tiba dan campuran di bawah batas lemak |
| Neraca | Massa yang terbukti diolah untuk tiap dapur |
| Paspor | Kartu limbah dengan kode QR yang terbaca tanpa internet |
| Model | Perbandingan sepuluh model foto dan jejak satu foto |
| Rusak | Mematikan sensor atau mengacak masukan, lalu melihat apakah makanan tidak aman lolos |
| Uji | 30 skenario dan 312.768 kombinasi masukan, dijalankan di peramban |

![Tampilan ponsel](docs/gambar/Layar_Ponsel.webp)

## Arsitektur

```mermaid
flowchart LR
    A[Berat, foto, gas, jam matang] --> B[Model foto MobileNetV3-L<br>WebAssembly di perangkat]
    A --> C[Mesin tiga gerbang]
    B -->|kategori| D[Paspor limbah]
    C --> E{Jalur}
    E --> F[Dimakan]
    E --> D
    D --> G[Kalkulator campuran]
    G --> H[Maggot BSF]
    E --> I[Kompos]
    E --> J[Residu]
    H --> K[Neraca massa]
    K --> L[Laporan Format A dan B]
```

Semua perhitungan berjalan di peramban dan data disimpan di perangkat. Versi ini belum memiliki server. Penjelasan tiap bagian ada di [docs/arsitektur.md](docs/arsitektur.md).

## Struktur

```text
client/    sumber aplikasi web: JavaScript, CSS, model 3D (Three.js), dan perakit
engine/    mesin keputusan, campuran, neraca, dan laporan dalam Python beserta pengujiannya
  model/   pelatihan dan ekspor model foto, mesin hitung C ke WebAssembly
  data/    ringkasan TKPI dan LeFood-Set
  hasil/   log setiap uji
public/    aplikasi siap pakai (satu berkas HTML)
docs/      gambar teknik dan tangkapan layar
```

## Menjalankan

Aplikasi siap pakai: buka `public/index.html`, atau

```bash
python3 -m http.server 8000 -d public
```

Merakit ulang dari sumber (Node.js 18+ dan Python 3.10+):

```bash
npm install
npm run build
```

Pengujian:

```bash
pip install -r requirements.txt
npm test
python3 engine/uji_aplikasi.py      # alur aplikasi, perlu Google Chrome
python3 engine/uji_tata_letak.py    # sembilan halaman di 21 lebar layar
python3 engine/uji_keamanan.py      # masukan berbahaya
```

## Keamanan

- Tidak ada kunci API, server, atau basis data. Data uji disimpan di peramban masing-masing pengguna.
- Teks dari pengguna selalu di-escape sebelum ditampilkan, dan rumus pada ekspor CSV dinetralkan.
- `public/vercel.json` memasang *Content Security Policy* yang memblokir permintaan ke situs lain.
- Aplikasi belum memiliki login dan pembagian peran. Keduanya wajib ada sebelum dipakai dapur sungguhan.

## Hasil uji

| Uji | Hasil |
|---|---|
| Skenario tertulis | 60 dari 60 lulus |
| Kombinasi masukan | 309.876 melanggar aturan, 0 lolos keliru |
| Python dibanding web | 312.768 kombinasi, 0 perbedaan |
| Alur aplikasi di Chrome | 54 dari 54 lulus |
| Tata letak | 9 halaman di 21 lebar layar, 0 masalah |
| Masukan berbahaya | 8 dari 8 lulus |
| Model foto | 86,5% benar pada 1.960 foto piring dari dataset terbuka |

Angka ini membuktikan logika sesuai aturan yang kami tulis. Rincian dan batasnya ada di [engine/README.md](engine/README.md), termasuk sumber data dan lisensinya.
