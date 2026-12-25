"""Uji alur aplikasi versi 5 di Chrome: aliran, model foto, menu TKPI, neraca massa, sabotase, penyimpanan, waktu, QR, unduhan, cetak, dan 30 skenario.
Perlu: pip install playwright pillow, Google Chrome, dan untuk uji QR: npm install di folder utama. Pakai: python uji_aplikasi.py"""
import json,os,re,subprocess,tempfile,datetime as D
from pathlib import Path
AKAR=Path(__file__).resolve().parent; TMP=Path(tempfile.mkdtemp()); os.chdir(AKAR)
from playwright.sync_api import sync_playwright
T0=D.datetime(2026,12,24,4,20,tzinfo=D.timezone.utc); H=[]
def cek(n,b,k=''): H.append((n,bool(b),k)); print('OK ' if b else 'GAGAL',n,k)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); c=b.new_context(viewport=dict(width=1440,height=900),timezone_id='Asia/Jakarta',locale='id-ID',accept_downloads=True); g=c.new_page(); er=[]
    g.on('pageerror',lambda e:er.append(str(e))); g.on('console',lambda m:er.append(m.text) if m.type=='error' else None); luar=[]; g.on('request',lambda r:luar.append(r.url) if r.url.startswith('http') else None)
    g.clock.install(time=T0); U=(AKAR.parent/'public'/'index.html').as_uri(); g.goto(U); g.clock.run_for(3000); g.wait_for_function("S.W.filter(w=>w.cth!=null).every(w=>w.model)",timeout=60000)
    S=lambda:json.loads(g.evaluate("localStorage.getItem('jejakgizi.v5')")); n0=len(S()['W'])
    kg=lambda j:g.inner_text(f'[data-kg={j}]')
    def foto(i): g.click(f'[data-gu="{i}"]'); g.wait_for_function("F.foto&&F.tebak",timeout=20000); g.wait_for_selector('.pv.ada')
    def isi(kg_,gu=0,asal='belum_disajikan',j=1,m=0,gas='normal',kon='baik',menu=None):
        g.evaluate('F=F0()'); g.click('.nav [data-h=timbang]'); g.fill('#berat',kg_)
        if gu is not None: foto(gu)
        if menu: g.fill('#nama',menu); g.click('#saran button >> nth=0')
        g.click(f'[data-v={asal}]')
        for _ in range(j): g.click('[data-a="j+"]')
        for _ in range(m): g.click('[data-a="m+"]')
        g.click(f'[data-f=gas][data-v={gas}]'); g.click(f'[data-f=kondisi][data-v={kon}]')
    # model foto
    w=S()['W']; m=[x for x in w if x.get('model')]; cek('Model foto berjalan pada wadah contoh',len(m)==8,'; '.join(f"{x['id']} {x['kategori']} -> {['Karbo','Protein','Sayur','Buah'][x['model']['i']]} {x['model']['p']:.2f}{' ditolak' if x['model']['tolak'] else ''}" for x in m))
    for i,k in ((0,'Sumber Karbohidrat'),(4,'Sumber Protein'),(12,'Sayur'),(1,'Buah')):
        g.evaluate('F=F0()'); g.click('.nav [data-h=timbang]'); foto(i); cek(f'Foto contoh dikenali sebagai {k}',g.get_attribute(f'[data-f=kategori][data-v="{k}"]','aria-pressed')=='true',g.inner_text('.ft p').strip()[:90])
    for i,n in ((8,'piring kosong'),(9,'kemasan')):
        g.evaluate('F=F0()'); g.click('.nav [data-h=timbang]'); foto(i); cek(f'Gerbang tolak menahan {n}','tidak menebak' in g.inner_text('.ft p.pesan') and g.locator('[data-f=kategori][aria-pressed=true]').count()==0,g.inner_text('.ft p.pesan')[:90])
    # menu TKPI
    g.evaluate('F=F0()'); g.click('.nav [data-h=timbang]'); g.fill('#nama','tahu goreng'); cek('Pencarian menu TKPI','Tahu goreng' in g.inner_text('#saran'),g.inner_text('#saran').replace('\n',' ')[:80]); g.click('#saran button >> nth=0'); cek('Menu mengisi lemak dan kategori','37,' in g.inner_text('.tkp') and g.get_attribute('[data-f=kategori][data-v="Sumber Protein"]','aria-pressed')=='true',g.inner_text('.tkp').replace('\n',' ')[:90])
    isi('8,5',j=1,menu='nasi'); cek('Lolos dua gerbang masuk antrean','Menunggu petugas' in g.inner_text('.hs .j')); g.click('[data-a=simpan]')
    cek('Antrean tampil di dasbor',g.inner_text('.nav [data-h=dapur] b')=='2'); g.reload(); g.clock.run_for(500); cek('Data bertahan setelah muat ulang',len(S()['W'])==n0+1)
    t0=kg('DIMAKAN'); g.click('.putus [data-a=setuju]'); cek('Setujui menambah pangan dimakan',kg('DIMAKAN')!=t0,f"{t0} -> {kg('DIMAKAN')} kg")
    g.click('tr[data-jejak=W-05]'); g.wait_for_timeout(100); t=g.inner_text('dialog'); cek('Jejak wadah lengkap dari timbangan sampai jalur',all(x in t for x in('Timbangan','Model foto','TKPI','Aturan waktu','Jalur akhir'))); g.click('[data-a=tutup]')
    A=lambda:g.inner_text('.kir >> nth=0 >> .tg b >> nth=0')
    g.click('.nav [data-h=olah]'); a0=A(); bk0=g.inner_text('.ukur .gs >> nth=0'); isi('5',gu=4,j=1,gas='naik',menu='ayam goreng kalasan'); cek('Gas naik langsung ke maggot','Maggot' in g.inner_text('.hs .j')); g.click('[data-a=simpan]'); cek('Paspor terbit otomatis',g.is_visible('dialog .qr'))
    g.locator('dialog .qr').screenshot(path=TMP/'qr.png')
    with g.expect_download() as d: g.click('[data-a=p-png]')
    d.value.save_as(TMP/'kartu.png'); g.click('[data-a=tutup]'); g.click('.nav [data-h=olah]'); cek('Kiriman pengolah bertambah',A()!=a0,f'{a0} -> {A()}')
    isi('2',gu=4,j=1,gas='naik'); g.click('[data-a=simpan]'); g.click('[data-a=tutup]'); g.click('.nav [data-h=olah]'); cek('Tanpa nama menu, batas kerja turun ke 10%','10% kerja' in g.inner_text('.ukur'),f'{bk0} -> {g.inner_text(".ukur .gs >> nth=0")}')
    isi('4',gu=None); g.click('[data-f=kategori][data-v=Sayur]'); g.click('[data-f=kondisi][data-v=berjamur]'); cek('Berjamur ke kompos','Kompos' in g.inner_text('.hs .j'))
    isi('4',gu=None,j=3,m=6); g.click('[data-f=kategori][data-v=Buah]'); cek('Umur 3 jam 30 menit masih menunggu petugas','Menunggu' in g.inner_text('.hs .j')); g.click('[data-a="m+"]'); cek('Umur 3 jam 35 menit tertahan','Maggot' in g.inner_text('.hs .j'))
    g.click('.nav [data-h=olah]'); g.click('[data-tg="0"]'); g.click('[data-tg="1"]'); l=g.inner_text('.lm'); cek('Di atas 16% memicu peringatan merah',g.is_visible('.pesan.no') and g.is_disabled('[data-a=terima]'),l); g.click('[data-tg="1"]'); g.click('[data-a=optimal]'); l=float(g.inner_text('.lm').replace('%','').replace(',','.')); cek('Optimalkan menurunkan lemak ke batas kerja',l<=13.0,f'{l}%'); cek('Rekomendasi kompos tampil','Dialihkan ke kompos' in g.inner_text('main')); g.click('[data-a=terima]')
    # neraca massa
    g.click('.nav [data-h=neraca]'); hs=lambda:g.evaluate("dataN().h"); g.click('[data-nm=tiket]'); h=hs(); cek('Tiket gabungan hanya memberi rentang per dapur',h['status']=='RENTANG' and all(d['atas']>d['bawah'] for d in h['dapur']) and h['terbukti']<h['proses'],g.inner_text('.kepala h1'))
    g.click('[data-nm=paspor]'); h=hs(); cek('Paspor dipindai menutup rentang',h['status']=='TERBUKTI' and abs(h['terbukti']-h['proses'])<.2,g.inner_text('.kepala h1'))
    with g.expect_download() as d: g.click('[data-a=n-csv]')
    d.value.save_as(TMP/'neraca.csv'); L=open(TMP/'neraca.csv',encoding='utf-8-sig').read().splitlines(); cek('Neraca CSV memuat tiap dapur dan total',len(L)==len(h['dapur'])+2 and L[-1].startswith('"Total"'))
    g.fill('[data-np=KR-02]','40'); g.press('[data-np=KR-02]','Tab'); h=hs(); cek('Angka ditolak yang tidak cocok menghentikan klaim',h['status']=='DITAHAN' and h['terbukti']==0 and g.is_disabled('[data-a=n-csv]'),g.inner_text('.pesan.no'))
    g.click('[data-nm=hilang]'); h=hs(); cek('Berat hilang di jalan menghentikan klaim',h['status']=='DITAHAN' and '0 kg' in g.inner_text('.ner footer'),h['alasan'])
    g.click('[data-sek="B:olah"]'); cek('Sisa yang diolah sekolah dicatat terpisah','Diolah di sekolah' in g.inner_text('.nsk') and S()['N']['sekolah']['B']=='olah'); g.click('[data-nm=tiket]')
    # laporan
    g.click('.nav [data-h=dapur]'); g.click('[data-a=laporan]')
    with g.expect_download() as d: g.click('[data-a=l-csv]')
    d.value.save_as(TMP/'laporan.csv'); t=open(TMP/'laporan.csv',encoding='utf-8-sig').read(); w=[x for x in S()['W'] if x['jenis']!='kemasan']; tot=sum(float(x.split('","')[6]) for x in t.splitlines()[1:3]); cek('Total laporan sama dengan data',abs(tot-sum(x['berat'] for x in w))<.06,f'{tot} kg'); g.evaluate("window.print=()=>window.dicetak=1"); g.click('[data-a=l-cetak]'); g.emulate_media(media='print'); g.pdf(path=TMP/'laporan.pdf',format='A4'); g.emulate_media(media='screen'); cek('Cetak laporan',g.evaluate('window.dicetak')==1); g.click('[data-a=tutup]')
    tA=g.evaluate("jenisLap()[0].kg.reduce((a,b)=>a+b,0)"); g.evaluate("S.W.push({...S.W[0],id:'W-99',asal:null,jalur:'MAGGOT'})"); cek('Wadah tanpa asal tidak masuk Format A',abs(g.evaluate("jenisLap()[0].kg.reduce((a,b)=>a+b,0)")-tA)<1e-9 and 'W-99' in g.evaluate("tabelLap()")); g.evaluate("S.W.pop()")
    # model dan set latih
    g.click('.nav [data-h=model]'); g.click('[data-cth="11"]'); g.wait_for_function("ujiFoto",timeout=20000); cek('Halaman model menampilkan jejak foto','Telur' in g.inner_text('main') and 'Model MobileNetV3-L' in g.inner_text('.rtg'),g.inner_text('.jf').replace('\n',' ')[:80]); g.wait_for_function("sidik.length===64"); g.evaluate('gambar()'); cek('SHA-256 bobot cocok dengan kartu',g.evaluate('sidik===MODEL.sha'),g.evaluate('sidik')[:16])
    with g.expect_download() as d: g.click('[data-a=label]')
    d.value.save_as(TMP/'label.csv'); cek('Set latih berisi label petugas',len(open(TMP/'label.csv',encoding='utf-8-sig').read().splitlines())==len(S()['label'])+1,f"{len(S()['label'])} label")
    # sabotase
    g.click('.nav [data-h=rusak]')
    for ks,nm in ((['gas'],'sensor dicabut'),(['jam'],'jam kosong'),(['ai'],'AI salah'),(['petugas'],'petugas asal setuju'),(['gas','jam','ai','petugas','net'],'lima sabotase sekaligus')):
        g.click('[data-a=sab-ulang]'); [g.click(f'[data-sab={k}]') for k in ks]; g.click('[data-a=sab-banyak]'); h=g.evaluate('rusak.H'); cek(f'100.000 wadah, {nm}: 0 lolos',h['s']==0 and h['ta']>1000,f"tidak aman {h['ta']}, lolos JejakGizi {h['s']}, lolos prototipe awal {h['p']}")
    g.click('[data-a=sab-ulang]'); g.click('[data-sab=palsu]'); g.click('[data-a=sab-banyak]'); h=g.evaluate('rusak.H'); cek('Jam yang dipalsukan memang menembus dan dilaporkan',h['s']>0 and 'batas sistem' in g.inner_text('#sk-k'),f"{h['s']} dari {h['ta']} ({100*h['s']/h['ta']:.1f}%)")
    # 30 skenario dan seluruh kombinasi
    g.click('.nav [data-h=uji]'); g.click('[data-a=uji30]'); g.clock.run_for(3000); cek('30 skenario lulus',g.inner_text('.kepala h1')=='30 dari 30 skenario lulus',' | '.join(x.replace('\n',' ') for x in g.locator('.uji4>div').all_inner_texts()))
    with g.expect_download() as d: g.click('[data-a=log]')
    d.value.save_as(TMP/'log.csv'); L=open(TMP/'log.csv',encoding='utf-8-sig').read().splitlines(); cek('Log CSV 30 baris',len(L)==31 and all('LULUS' in x for x in L[1:])); g.click('[data-a=kisi]')
    for _ in range(600):
        g.clock.run_for(50)
        if 'lolos keliru' in g.inner_text('main'): break
    m=re.search(r'([\d.]+) lolos keliru dari ([\d.]+)',g.inner_text('main').replace('\n',' ')); cek('Seluruh kombinasi di peramban',m and m[1]=='0' and m[2]=='309.876',m and m[0])
    # batas tepat empat jam: sebelum, tepat, dan sesudah menit ke-240
    H4=[]
    for dt in (-1000,0,1000): H4.append(g.evaluate("(dt)=>{const w={...S.W[0],id:'W-98',jalur:'DIMAKAN',petugas:'setuju',salur:null,otomatis:0,matang:kini()-240*60000-dt};S.W.push(w);const q=S.W.length-1;periksaWaktu();const j=S.W[q].jalur;S.W.splice(q,1);return j}",dt))
    cek('Jalur tertutup tepat pada 4 jam 0 menit 0 detik',H4==['DIMAKAN','MAGGOT','MAGGOT'],str(H4))
    # waktu berjalan
    g.click('.nav [data-h=dapur]'); g.clock.fast_forward(60*60*1000); g.clock.run_for(2000); g.clock.fast_forward(95*60*1000); g.clock.run_for(2000); W={x['id']:x for x in S()['W']}; cek('Lewat 4 jam: W-01 yang belum disalurkan dialihkan',W['W-01']['jalur']=='MAGGOT',W['W-01']['alasan']); cek('Antrean W-12 yang tidak diputuskan ditutup sendiri',W['W-12']['jalur']=='MAGGOT' and W['W-12'].get('otomatis')==1,W['W-12']['alasan']); cek('W-02 yang sudah disalurkan tetap tercatat dimakan',W['W-02']['jalur']=='DIMAKAN')
    g.click('.nav [data-h=atur]'); g.click('[data-a=reset]'); g.click('[data-a=reset-ya]'); cek('Reset data',len(S()['W'])==n0); g.wait_for_function("S.W.filter(w=>w.cth!=null).every(w=>w.model)",timeout=60000)
    lb=[]
    for w in (1440,1280,1024,768,390,360):
        g.set_viewport_size(dict(width=w,height=850))
        for h in ('dapur','timbang','olah','neraca','paspor','model','rusak','uji','atur','lain'):
            g.evaluate(f"buka('{h}')"); o=g.evaluate("document.documentElement.scrollWidth-innerWidth")
            if o>0: lb.append(f'{w} {h} +{o}px')
    cek('Tidak ada luapan pada enam lebar layar',not lb,str(lb)); cek('Tidak ada permintaan ke internet',not luar,str(luar[:2])); cek('Tidak ada galat peramban',not er,str(er[:3])); b.close()
from PIL import Image
im=Image.open(TMP/'qr.png').convert('RGBA'); open(TMP/'qr.raw','wb').write(im.tobytes()); r=subprocess.run(['node','-e',f"const q=require('jsqr');const f=q.default||q;const d=require('fs').readFileSync({json.dumps(str(TMP/'qr.raw'))});const r=f(new Uint8ClampedArray(d),{im.width},{im.height});console.log(r?r.data:'TIDAK TERBACA')"],capture_output=True,text=True,cwd=AKAR); cek('QR terbaca pemindai','Kode cek' in r.stdout,r.stdout.replace('\n','; ')[:300]+r.stderr[:200])
n=sum(x[1] for x in H); print(n,'/',len(H)); json.dump(dict(total=len(H),lulus=n),open('hasil/ringkasan_aplikasi.json','w'))
import csv; w=csv.writer(open('hasil/log_uji_aplikasi.csv','w',newline='',encoding='utf-8-sig')); w.writerow(['pemeriksaan','hasil','keterangan']); w.writerows([[a,'LULUS' if q else 'GAGAL',k] for a,q,k in H])
