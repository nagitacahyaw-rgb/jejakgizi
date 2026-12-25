"""Cari isi yang keluar dari kartunya, tertumpuk, atau terpotong, di semua halaman dan lebar."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
JS='''()=>{const o=[],vis=e=>{const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&getComputedStyle(e).visibility!=='hidden'};
const nm=e=>e.tagName+'.'+(e.getAttribute('class')||'')+'#'+e.id+' "'+(e.textContent||e.placeholder||'').trim().slice(0,22)+'"';
if(document.documentElement.scrollWidth>innerWidth+1)o.push('HALAMAN '+document.documentElement.scrollWidth);
const main=document.querySelector('main');
main.querySelectorAll('.k,section,aside,.hs,.alir').forEach(k=>{if(!vis(k))return;const a=k.getBoundingClientRect();k.querySelectorAll('button,input,p,h2,h3,span,b,table,.pin').forEach(e=>{if(!vis(e)||e.closest('svg'))return;let q=e.parentElement,s=0;while(q&&q!==k.parentElement){if(/auto|scroll|hidden/.test(getComputedStyle(q).overflowX)&&q!==k){s=1;break}q=q.parentElement}if(s)return;const r=e.getBoundingClientRect();if(r.right>a.right+1||r.left<a.left-1)o.push('KELUAR '+nm(e)+' '+Math.round(r.right-a.right))})});
main.querySelectorAll('button,input').forEach(e=>{if(vis(e)&&e.scrollWidth>e.clientWidth+2)o.push('POTONG '+nm(e)+' '+e.scrollWidth+'>'+e.clientWidth);if(e.tagName==='INPUT'&&vis(e)&&e.type!=='range'&&e.type!=='file'&&e.clientWidth<70)o.push('SEMPIT '+nm(e)+' '+e.clientWidth)});
main.querySelectorAll('p').forEach(e=>{if(vis(e)&&e.clientWidth<110&&e.textContent.trim().length>40)o.push('KURUS '+nm(e)+' '+e.clientWidth)});
return [...new Set(o)].slice(0,7)}'''
n=0
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_page(viewport=dict(width=1440,height=900)); g.goto((Path(__file__).resolve().parents[1]/'public'/'index.html').as_uri()); g.wait_for_function('S.W.filter(w=>w.cth!=null).every(w=>w.model)',timeout=90000)
    for w in [int(x) for x in sys.argv[1:]] or (320,360,390,430,540,640,700,760,761,800,847,900,960,1024,1100,1180,1280,1366,1440,1536,1920):
        g.set_viewport_size(dict(width=w,height=900))
        for h in ('dapur','timbang','olah','neraca','paspor','model','rusak','uji','atur'):
            g.evaluate(f"buka('{h}')"); g.wait_for_timeout(120)
            r=g.evaluate(JS)
            if r: n+=1; print(w,h,r)
    b.close()
print('masalah:',n); sys.exit(n>0)
