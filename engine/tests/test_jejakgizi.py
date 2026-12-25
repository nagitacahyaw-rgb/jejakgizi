import csv, itertools, os, sys
import numpy as np
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skenario import CAMPUR, MESIN
from jejakgizi.campuran import Kiriman, lemak_campuran, susun
from jejakgizi.laporan import rekap, tulis_csv
from jejakgizi.mesin import KATEGORI, Wadah, jalur_masih_terbuka, putuskan
from jejakgizi.neraca import neraca

@pytest.mark.parametrize("s", MESIN, ids=[s[0] for s in MESIN])
def test_mesin(s):
    assert putuskan(Wadah(*s[3]))[0] == s[4]

@pytest.mark.parametrize("s", CAMPUR, ids=[s[0] for s in CAMPUR])
def test_campur(s):
    h = susun([Kiriman(*k) for k in s[2]])
    assert h["maggot"] == s[3] and h["ditahan"] == s[4] and h["lemak"] <= 16 + 1e-9

def test_sensor_hanya_menurunkan():
    """Mengganti gas normal menjadi naik/kosong tidak pernah menghasilkan DIMAKAN."""
    for asal, u, kon, pet in itertools.product(["belum_disajikan", "sisa_piring", None], [None, 0, 100, 210, 211, 300], ["baik", "berjamur", "banyak_tulang", None], ["setuju", "tolak", None]):
        for gas in ("naik", None):
            assert putuskan(Wadah(5, KATEGORI[0], asal, u, gas, kon, pet))[0] != "DIMAKAN"

def test_umur_monoton():
    """Sekali tidak lolos karena waktu, makanan yang lebih tua juga tidak lolos."""
    st = [putuskan(Wadah(5, KATEGORI[0], "belum_disajikan", u, "normal", "baik", "setuju"))[0] == "DIMAKAN" for u in range(0, 1441)]
    assert st == sorted(st, reverse=True) and sum(st) == 211

def test_optimal_lawan_lp():
    from scipy.optimize import linprog
    rng = np.random.default_rng(1)
    for _ in range(500):
        n = rng.integers(1, 9)
        ks = [Kiriman(str(i), float(rng.uniform(5, 100)), float(rng.uniform(10, 45)), float(rng.uniform(3, 30))) for i in range(n)]
        h = susun(ks, langkah=None)
        r = linprog([-1] * n, A_ub=[[k.bahan_kering * (k.lemak - 16) for k in ks]], b_ub=[0], bounds=[(0, k.berat_kg) for k in ks])
        assert abs(sum(h["maggot"]) + r.fun) < 1e-6 * max(1, -r.fun)

def test_basis_kering_aman_untuk_basis_basah():
    rng = np.random.default_rng(2)
    for _ in range(500):
        ks = [Kiriman(str(i), float(rng.uniform(5, 100)), float(rng.uniform(5, 100)), float(rng.uniform(0, 40))) for i in range(5)]
        x = susun(ks)["maggot"]
        if sum(x) > 0:
            assert 100 * sum(a * k.bahan_kering / 100 * k.lemak / 100 for k, a in zip(ks, x)) / sum(x) <= 16 + 1e-9

HARI = [dict(tanggal="2026-12-24", asal="belum_disajikan", kategori=KATEGORI[0], berat_kg=8.0, bahan="Nasi putih"),
        dict(tanggal="2026-12-24", asal="belum_disajikan", kategori=KATEGORI[3], berat_kg=6.0, bahan="Pisang"),
        dict(tanggal="2026-12-24", asal="sisa_piring", kategori=KATEGORI[2], berat_kg=14.5, bahan="Tumis sayur"),
        dict(tanggal="2026-12-24", asal="sisa_piring", kategori=None, berat_kg=2.0, bahan="Plastik", jenis="kemasan")]

def test_laporan_format_a_dan_b():
    h = rekap(HARI)
    assert h["A"] == [[1, "2026-12-24", 8.0, 0.0, 0.0, 6.0, 14.0, "Nasi putih; Pisang"]]
    assert h["B"] == [[1, "2026-12-24", 0.0, 0.0, 14.5, 0.0, 14.5, "Tumis sayur"]]

def test_laporan_menolak_catatan_tanpa_kategori():
    with pytest.raises(ValueError):
        rekap([dict(HARI[0], kategori=None)])

def test_laporan_csv_terbaca_ulang(tmp_path):
    p = tmp_path / "l.csv"; tulis_csv(HARI, p)
    b = list(csv.reader(open(p, encoding="utf-8-sig")))
    assert b[1][2:6] == [f"{k} (kg)" for k in KATEGORI] and float(b[2][6]) == 14.0

@pytest.mark.parametrize("cad", [-1, -30, None, float("nan"), float("inf"), "30"])
def test_cadangan_tidak_sah_ditahan(cad):
    assert putuskan(Wadah(5, KATEGORI[0], "belum_disajikan", 60, "normal", "baik", "setuju"), cad)[0] == "DITAHAN"

def test_jalur_tertutup_tepat_empat_jam():
    """Temuan audit: menit yang dibulatkan ke bawah membuat jalur terbuka sampai 4 jam 0 menit 59 detik."""
    assert jalur_masih_terbuka(239 + 59 / 60) and not jalur_masih_terbuka(240) and not jalur_masih_terbuka(240 + 1 / 60)
    assert not any(jalur_masih_terbuka(x) for x in (None, float("nan"), float("inf"), -1))

def test_laporan_menolak_asal_kosong():
    with pytest.raises(ValueError):
        rekap([dict(HARI[0], asal=None)])

def test_neraca_tiket_gabungan_dan_paspor():
    A = [("a", 30.0), ("b", 28.0), ("c", 25.0)]
    h = neraca(A, 83.0, 8.0)
    assert h["status"] == "RENTANG" and [round(d["bawah"], 6) for d in h["dapur"]] == [22, 20, 17] and [round(d["atas"], 6) for d in h["dapur"]] == [30, 28, 25]
    p = neraca(A, 83.0, 8.0, {"a": 0, "b": 8.0, "c": 0})
    assert p["status"] == "TERBUKTI" and [d["bawah"] for d in p["dapur"]] == [30, 20, 25] and p["terbukti"] == p["proses"] == 75

def test_neraca_berhenti_saat_data_bertentangan():
    A = [("a", 30.0), ("b", 28.0)]
    for x in ((A, 40, 2), (A, 58, 60), (A, 58, 5, {"a": 9}), (A, 58, 5, {"z": 5}), ([], 5, 0), ([("a", 5), ("a", 5)], 10, 0)):
        h = neraca(*x); assert h["status"] == "DITAHAN" and h["terbukti"] == 0


def test_laporan_csv_menetralkan_rumus(tmp_path):
    c = dict(tanggal="2026-12-25", asal="sisa_piring", kategori="Sayur", berat_kg=2.0, bahan='=HYPERLINK("http://x")')
    tulis_csv([c], tmp_path / "a.csv")
    baris = list(csv.reader(open(tmp_path / "a.csv", encoding="utf-8-sig")))
    assert not any(sel[:1] in ("=", "+", "-", "@") for b in baris for sel in b)
