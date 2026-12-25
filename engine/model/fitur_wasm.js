// Fitur dari mesin WebAssembly yang sama dengan aplikasi. Pakai: node fitur_wasm.js <model> <foto.rgba> <keluar.f32>
const fs=require('fs'),{JaringJejakgizi}=require('./net.js');const [,,m,xi,xo]=process.argv,s=JSON.parse(fs.readFileSync(m+'.json')),J=JaringJejakgizi(fs.readFileSync(__dirname+'/net.wasm'),s,new Uint8Array(fs.readFileSync(m+'.bin')));
const n=s.sisi*s.sisi*4,N=fs.statSync(xi).size/n,fd=fs.openSync(xi,'r'),fo=fs.openSync(xo,'w'),b=Buffer.alloc(n);const t=[];
for(let k=0;k<N;k++){fs.readSync(fd,b,0,n,k*n);const a=performance.now(),r=J.jalan(b);t.push(performance.now()-a);fs.writeSync(fo,Buffer.from(r.fitur.buffer))}
t.sort((a,b)=>a-b);console.log(JSON.stringify({N,p50:t[N>>1],p95:t[Math.floor(N*.95)]}))
