# Kode uji JejakGizi

Folder ini berisi bukti TKT 4 untuk subsistem perangkat lunak (validasi di lingkungan laboratorium). Angka pada Bab 3.1 dan Lampiran 1 proposal berasal dari sini.

## Menjalankan ulang

Perlu Python 3.10 atau lebih baru dan Node.js 18 atau lebih baru.

```
pip install numpy scipy pandas openpyxl pytest reportlab scikit-learn
python -m pytest tests
python jalankan_uji.py
python uji_neraca.py
python proyeksi.py
python simulasi.py
python simulasi_data.py
```

| Berkas | Isi |
|---|---|
| `jejakgizi/mesin.py` | Mesin keputusan tiga gerbang |
| `jejakgizi/campuran.py` | Kalkulator campuran pakan maggot |
| `jejakgizi/laporan.py` | Ekspor Format A dan B Lampiran Peraturan BGN No. 1 Tahun 2026 |
| `web/jejakgizi-core.js` | Logika yang sama untuk aplikasi web |
| `jejakgizi/neraca.py`, `uji_neraca.py` | Neraca massa per dapur; rumusnya dicocokkan dengan semua pembagian yang mungkin dan dengan logika web |
| `proyeksi.py` | Hitungan Tabel 4 (skenario dampak) dan Tabel 8 (titik impas) |
| `tests/skenario.py` | 45 skenario keputusan dan 15 skenario campuran beserta hasil harapan |
| `siapkan_data.py`, `simulasi_data.py` | Lemak menu dari TKPI, sisa per porsi dari LeFood-Set, lalu simulasi 5.000 hari beserta uji bias lemak 0–4 poin |
| `uji_sensor.py` | Perbandingan delapan sensor gas pada data terbuka daging sapi |
| `uji_taksir.py` | Taksiran mata dibandingkan dengan timbangan pada LeFood-Set |
| `model/` | Penyiapan foto, pelatihan, perbandingan sepuluh model, dan ekspor model foto |
| `uji_aplikasi.py` | 54 pemeriksaan alur aplikasi web di Chrome |
| `hasil/` | Log dan ringkasan setiap uji |

## Model foto

Dataset aslinya tidak ikut di repo ini. Unduh dari sumbernya, lalu jalankan berurutan:

```
pip install torch timm opencv-python-headless pyarrow scikit-image matplotlib
python model/siapkan_foto.py <cache> <LeFood-Set> <Grocery Store/dataset> <FoodSeg103 validation.parquet> <FoodSeg103 train-00000-of-00003.parquet>
python model/latih.py fitur <cache> <bobot timm>
python model/latih.py banding <cache> <bobot timm>
python model/latih.py waktu <cache> <bobot timm>
python model/latih.py kirim <cache> <bobot timm>
python model/akhir.py <cache> <bobot timm>
python model/rangkum.py
```

- Tulang punggungnya memakai bobot ImageNet dari pustaka timm dan tidak dilatih ulang. Yang dilatih hanya kepala regresi logistik lima kelas.
- Hidangan, foto, atau jenis barang yang sama tidak pernah berada di data latih dan data uji sekaligus.
- `model/net.c` adalah mesin hitungnya, dikompilasi ke WebAssembly. Pada 200 foto LeFood-Set, tebakan aplikasi di Chrome sama dengan tebakan jalur Python pada 195 dari 200 foto.
- Aplikasi menebak dari foto kamera langsung, sebelum foto dikompresi. Pada 400 foto uji, kompresi WebP mutu 80 menurunkan akurasi saat menebak dari 93,2% menjadi 90,4% (`rusak.kompresi` di `model/hasil_akhir.json`).

## Uji aplikasi web

`pip install playwright pillow`, Google Chrome, dan `npm install` di folder utama repo, lalu `python uji_aplikasi.py`.

## Batas bukti

- Uji aturan membuktikan logika bekerja sesuai rancangan, bukan keamanan pangan di lapangan.
- Foto LeFood-Set diambil di satu tempat dengan piring dan kamera yang sama. Belum ada foto wadah dapur. Targetnya 400 foto pada Bulan 2.
- Kata tidak aman pada uji berarti melanggar aturan yang ditulis di kode, bukan hasil uji mikrobiologi.
- Batas kerja lemak 13% hanya berlaku bila taksiran meleset paling banyak 1 poin. Uji lapangan dimulai pada 11%.
- Toleransi selisih timbang 3% pada neraca massa adalah asumsi tim.
- Data sensor berasal dari satu potong daging. Hasilnya hanya memilih kandidat sensor, bukan akurasi alat JejakGizi.
- `simulasi.py` dan `simulasi_data.py` memakai hari buatan. Bagian yang masih asumsi diberi tanda ASUMSI di dalam kode.
- `public/index.html` berisi data uji dan menyimpannya hanya di peramban.

## Sumber data dan lisensi

| Data | Sumber | Lisensi |
|---|---|---|
| LeFood-Set | Sari, Wani, dan Nakazawa (2025), doi 10.17632/cchsk79jkt.1 | CC BY 4.0 |
| FoodSeg103 | Wu dkk. (2021), doi 10.1145/3474085.3475201 | Apache 2.0 |
| Grocery Store Dataset | Klasson dkk. (2019), doi 10.1109/WACV.2019.00058 | MIT |
| TKPI, versi rapi | Purbasari dkk. (2026), github.com/intanypurbasari/food-nutrition | MIT |
| E-nose daging sapi | Surjith dan Raj (2025), doi 10.17632/n8mc3nspfn.1 | CC BY 4.0 |
