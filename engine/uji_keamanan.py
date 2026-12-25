"""Coba masukan berbahaya pada aplikasi, dengan header keamanan yang sama seperti di Vercel."""
import csv, http.server, json, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

PUBLIK = Path(__file__).resolve().parents[1] / "public"
HEADER = json.loads((PUBLIK / "vercel.json").read_text())["headers"][0]["headers"]
JAHAT = ['<img src=x onerror="window.JEBOL=1">', '"><svg onload="window.JEBOL=1">', "'><script>window.JEBOL=1</script>",
         '=HYPERLINK("http://x","klik")', "+1+1", "@SUM(1)"]


class Server(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(PUBLIK), **k)

    def end_headers(self):
        for h in HEADER:
            self.send_header(h["key"], h["value"])
        super().end_headers()

    def log_message(self, *a):
        pass


hasil = []
cek = lambda nama, ok: (hasil.append(bool(ok)), print("LULUS" if ok else "GAGAL", nama))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    g = b.new_page(viewport=dict(width=1440, height=900))
    galat, keluar = [], []
    g.on("pageerror", lambda e: galat.append(str(e)))
    g.on("request", lambda r: keluar.append(r.url) if not r.url.startswith((URL, "data:", "blob:")) else None)
    isi = lambda: g.evaluate("document.querySelector('main').textContent.trim().length")
    siap = lambda: g.evaluate("S.W.length>5&&S.W.filter(w=>w.cth!=null).every(w=>w.model)")
    g.goto(URL)
    for _ in range(180):
        if siap():
            break
        g.wait_for_timeout(500)
    cek("Model foto berjalan di bawah CSP", siap())
    for x in JAHAT:
        g.evaluate("buka('timbang')"); g.fill("#berat", "5"); g.fill("#nama", x)
        g.click("[data-v=belum_disajikan]"); g.click('[data-a="j+"]'); g.click("[data-f=gas][data-v=naik]"); g.click("[data-f=kondisi][data-v=baik]")
        g.evaluate("F.kategori='Sayur';gambar()"); g.click("[data-a=simpan]"); g.wait_for_timeout(200)
        g.evaluate("document.querySelector('dialog').open&&document.querySelector('dialog').close()")
    cek("Semua masukan uji tersimpan", g.evaluate("n=>n.every(x=>S.W.some(w=>w.nama===x))", JAHAT))
    for h in ("dapur", "timbang", "olah", "neraca", "paspor", "model", "rusak", "uji", "atur"):
        g.evaluate(f"buka('{h}')"); g.wait_for_timeout(300)
    g.evaluate("buka('paspor')")
    for k in g.evaluate("[...document.querySelectorAll('[data-paspor]')].map(e=>e.dataset.paspor)"):
        g.evaluate("k=>document.querySelector(`[data-paspor=\"${k}\"]`).click()", k); g.wait_for_timeout(80)
        g.evaluate("document.querySelector('dialog').close()")
    cek("Skrip dari nama menu tidak berjalan", not g.evaluate("window.JEBOL"))
    for h in ("constructor", "__proto__", "<img src=x onerror=window.JEBOL=1>"):
        g.evaluate("h=>{location.hash=h}", h); g.wait_for_timeout(150)
    cek("Tautan dengan akhiran aneh tetap membuka halaman", isi() > 100 and not g.evaluate("window.JEBOL"))
    g.evaluate("buka('dapur')"); g.get_by_text("Laporan harian").first.click(); g.wait_for_timeout(200)
    with g.expect_download() as d:
        g.locator("dialog button", has_text="CSV").first.click()
    f = Path(tempfile.mkdtemp()) / "a.csv"; d.value.save_as(f)
    sel = [c for r in csv.reader(open(f, encoding="utf-8-sig")) for c in r]
    cek("Rumus pada CSV dinetralkan", "'@SUM(1)" in sel and not any(c[:1] in ("=", "@") for c in sel))
    g.evaluate("localStorage.setItem(Object.keys(localStorage)[0],'{\"v\":5}')"); g.reload(); g.wait_for_timeout(1500)
    cek("Data peramban yang rusak dipulihkan", isi() > 100)
    cek("Tidak ada permintaan ke situs lain", not keluar)
    cek("Tidak ada galat JavaScript", not galat)
    b.close()
print(sum(hasil), "/", len(hasil))
sys.exit(not all(hasil))
