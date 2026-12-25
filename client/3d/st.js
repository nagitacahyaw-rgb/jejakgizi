import * as T from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
const M=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:.62,metalness:.05,...o});
const baja=M('#c9d2cf',{metalness:.35,roughness:.42}), rangka=M('#6f7f7a',{metalness:.3,roughness:.5}), pelat=M('#dfe5e2',{metalness:.45,roughness:.35}), hijau=M('#1b5a3c'), kuning=M('#e0a514'), hitam=M('#1d2522'), karet=M('#2b312e',{roughness:.95}), layar=M('#f4f2ea',{roughness:.3}), sel=M('#b9c3c7',{metalness:.5,roughness:.35});
function kotak(g,x,y,z,w,d,h,m,r=0,tepi=true){ // x kanan, y belakang, z atas (mm)
  const geo=r?new RoundedBoxGeometry(w,h,d,4,r):new T.BoxGeometry(w,h,d); const o=new T.Mesh(geo,m); o.position.set(x+w/2,z+h/2,-(y+d/2)); o.castShadow=o.receiveShadow=true; g.add(o);
  if(tepi&&!r){const e=new T.LineSegments(new T.EdgesGeometry(geo),new T.LineBasicMaterial({color:'#22302a',transparent:true,opacity:.55}));e.position.copy(o.position);g.add(e);} return o;}
function silinder(g,x,y,z,r,h,m,ax='z'){const o=new T.Mesh(new T.CylinderGeometry(r,r,h,40),m);o.position.set(x,z+h/2,-y);if(ax==='y')o.rotation.x=Math.PI/2;o.castShadow=o.receiveShadow=true;g.add(o);return o;}
export function stasiun(e=0,opsi={}){ // e: jarak urai
  const G=new T.Group(), P={};
  const rk=new T.Group(); for(const [x,y] of [[25,25],[575,25],[25,475],[575,475]]){silinder(rk,x,y,0,20,35,karet);silinder(rk,x,y,35,8,25,baja);}
  kotak(rk,0,0,60,600,30,30,rangka);kotak(rk,0,470,60,600,30,30,rangka);kotak(rk,0,30,60,30,440,30,rangka);kotak(rk,570,30,60,30,440,30,rangka);kotak(rk,280,30,60,40,440,30,rangka);G.add(rk);
  const lc=new T.Group();for(const [x,y] of [[40,40],[526,40],[40,426],[526,426]]){kotak(lc,x,y,90,34,34,8,sel);kotak(lc,x+9,y+9,98,16,16,14,sel);kotak(lc,x,y,112,34,34,8,sel);}lc.position.y=e*.55;G.add(lc);
  const pl=new T.Group();kotak(pl,0,0,120,600,25,27,rangka);kotak(pl,0,475,120,600,25,27,rangka);kotak(pl,0,25,120,25,450,27,rangka);kotak(pl,575,25,120,25,450,27,rangka);kotak(pl,0,0,147,600,500,3,pelat);pl.position.y=e*1.25;G.add(pl);
  if(opsi.wadah!==false){const w=new T.Group();const x=35,y=87,z=150,t=6; const mm=M('#aeb9b5',{metalness:.55,roughness:.3});
    kotak(w,x,y,z,530,326,t,mm,0,false);kotak(w,x,y,z,530,t,200,mm);kotak(w,x,y+320,z,530,t,200,mm);kotak(w,x,y,z,t,326,200,mm);kotak(w,x+524,y,z,t,326,200,mm);
    kotak(w,x-12,y-12,z+196,554,16,5,mm,0,false);kotak(w,x-12,y+322,z+196,554,16,5,mm,0,false);kotak(w,x-12,y,z+196,16,326,5,mm,0,false);kotak(w,x+526,y,z+196,16,326,5,mm,0,false);
    const isi=kotak(w,x+8,y+8,z+10,514,310,140,M('#f3ead2',{roughness:1}),0,false); 
    let s=7;const R=()=>(s=(s*16807)%2147483647)/2147483647; const bt=new T.InstancedMesh(new T.CapsuleGeometry(3.4,9,3,8),M('#fbf6e6',{roughness:.9}),2600);const q=new T.Object3D();
    for(let i=0;i<2600;i++){const a=R(),b=R();q.position.set(x+14+a*502,z+150+Math.sin(a*6)*8*Math.cos(b*5)+R()*8,-(y+14+b*298));q.rotation.set(R()*3,R()*3,R()*3);q.updateMatrix();bt.setMatrixAt(i,q.matrix);}bt.castShadow=bt.receiveShadow=true;w.add(bt);
    w.position.y=e*2.0;G.add(w);}
  const by=e*.55;
  const kl=new T.Group();kotak(kl,280,500,60,40,40,1190,rangka);kotak(kl,255,470,60,90,70,6,baja);kotak(kl,277,497,1250,46,46,6,hitam);kl.position.z=-by;G.add(kl);
  const km=new T.Group();kotak(km,290,236,948,20,264,20,rangka);kotak(km,268,216,915,64,64,36,hitam,6);silinder(km,300,248,905,13,12,M('#0d1412',{metalness:.6,roughness:.2}));silinder(km,300,248,903,17,4,kuning);km.position.set(0,e*.35,by*.55);G.add(km);
  const gs=new T.Group();kotak(gs,255,430,430,90,70,55,hijau,6);for(let i=0;i<5;i++)kotak(gs,266+i*15,427,442,7,4,31,hitam,0,false);gs.position.set(0,0,by*1.1);G.add(gs);
  const bx=new T.Group();kotak(bx,322,482,590,130,78,200,hijau,8);kotak(bx,334,478,606,106,6,168,M('#246b49'),3);for(const x of [346,378,410])silinder(bx,x+8,520,574,8,16,hitam);kotak(bx,350,475,742,30,4,10,kuning,0,false);bx.position.set(e*1.0,0,by*.6);G.add(bx);
  const tb=new T.Group();const t=new T.Group();kotak(t,-108,0,-66,216,10,132,hitam,5);kotak(t,-98,-2,-56,196,4,112,layar,1);
    const hj=M('#0e3a26'),kn=M('#d99b00');kotak(t,-98,-4,36,196,3,20,hj,0,false);kotak(t,-88,-4,-4,86,3,28,hj,0,false);kotak(t,6,-4,-4,40,3,28,kn,0,false);kotak(t,50,-4,-4,38,3,28,M('#b9c2bb'),0,false);kotak(t,-88,-4,-46,176,3,26,kn,0,false);t.rotation.x=-.42;t.position.set(300,1150,-462);tb.add(t);kotak(tb,285,470,1120,30,34,50,baja);tb.position.set(0,e*.35,by*.6);G.add(tb);
  if(e===0){const kb=(p,w=3.2,m=karet)=>{const c=new T.CatmullRomCurve3(p.map(([x,y,z])=>new T.Vector3(x,z,-y)));const o=new T.Mesh(new T.TubeGeometry(c,60,w,10),m);o.castShadow=true;G.add(o);};
    kb([[362,520,576],[360,522,520],[335,500,470]]);kb([[394,520,576],[396,530,400],[380,520,160],[330,480,100]]);kb([[330,560,790],[318,552,860],[312,505,940]],3);kb([[426,520,576],[440,545,420],[470,560,150],[560,620,8],[700,640,6]],3.6);}
  return G;}
const ruang=(W,H)=>{const r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.setPixelRatio(1);r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.18;document.body.innerHTML='';document.body.append(r.domElement);return r;};
function cahaya(s,k=1){s.add(new T.HemisphereLight('#ffffff','#c9cfc6',2.1*k));const d=new T.DirectionalLight('#fff6e4',2.6*k);d.position.set(-900,2300,1700);d.target.position.set(300,300,-250);d.castShadow=true;d.shadow.mapSize.set(4096,4096);const c=d.shadow.camera;c.left=-1800;c.right=1800;c.top=1800;c.bottom=-1800;c.near=100;c.far=6000;d.shadow.radius=6;d.shadow.bias=-.0006;s.add(d,d.target);const f=new T.DirectionalLight('#dfeaff',.7*k);f.position.set(1800,900,900);s.add(f);}
function kam(W,H,az,el,pusat,tinggi){const a=W/H,c=new T.OrthographicCamera(-tinggi*a/2,tinggi*a/2,tinggi/2,-tinggi/2,1,12000);const p=new T.Vector3(...pusat);c.position.set(p.x+4000*Math.cos(el)*Math.sin(az),p.y+4000*Math.sin(el),p.z+4000*Math.cos(el)*Math.cos(az));c.lookAt(p);c.updateMatrixWorld();return c;}
const proy=(c,W,H,L)=>Object.fromEntries(Object.entries(L).map(([k,[x,y,z]])=>{const v=new T.Vector3(x,z,-y).project(c);return[k,[+((v.x+1)/2*W).toFixed(1),+((1-v.y)/2*H).toFixed(1)]]}));
window.buat=(jenis,W,H)=>{const r=ruang(W,H),s=new T.Scene();cahaya(s);let c,L={};
  if(jenis==='biasa'||jenis==='kosong'){s.add(stasiun(0,{wadah:jenis==='biasa'}));const l=new T.Mesh(new T.PlaneGeometry(6000,6000),new T.ShadowMaterial({opacity:.2}));l.rotation.x=-Math.PI/2;l.receiveShadow=true;s.add(l);c=kam(W,H,.62,.42,[310,600,-280],1500);
    L={berat:[60,-2,135],foto:[300,216,930],gas:[262,430,455],jam:[230,455,1150],kotak:[450,482,700],wadah:[300,240,330]};}
  if(jenis==='urai'){const e=230;s.add(stasiun(e,{wadah:false}));c=kam(W,H,.62,.36,[340,640,-300],1700);const by=e*.55;
    L={kaki:[25,25,30],rangka:[0,250,75],sel:[57,40,105+e*.55],pelat:[0,200,135+e*1.25],wadah:[23,200,320+e*2],kolom:[320,500+by,900],kamera:[268,248-by*.55,930+e*.35],gas:[345,440-by*1.1,455],kotak:[452+e,490-by*.6,700],tablet:[405,450-by*.6,1170+e*.35]};}
  if(jenis==='dapur'){const lt=new T.Mesh(new T.PlaneGeometry(9000,9000),new T.ShadowMaterial({opacity:.18}));lt.rotation.x=-Math.PI/2;lt.receiveShadow=true;s.add(lt);s.add(stasiun(0));
    const meja=new T.Group();kotak(meja,-1500,150,840,1200,650,40,pelat);for(const[x,y]of[[-1490,160],[-340,160],[-1490,760],[-340,760]])kotak(meja,x,y,0,35,35,840,baja);kotak(meja,-1470,180,250,1140,590,20,pelat);s.add(meja);
    for(const[x,m]of[[-1430,'#f3ead2'],[-1050,'#8aa35a'],[-680,'#b9713a']]){kotak(meja,x,250,880,330,300,110,M('#aeb9b5',{metalness:.5,roughness:.3}));kotak(meja,x+12,262,985,306,276,8,M(m,{roughness:1}),0,false);}
    const w=[['#1f7a4d',900],['#d99b00',1330],['#7a5230',1760],['#8b928c',2190]];for(const[m,x]of w){kotak(s,x,150,40,340,420,560,M(m),14);kotak(s,x-12,140,600,364,440,46,M(m),10);silinder(s,x+60,540,0,42,50,karet,'y');silinder(s,x+280,540,0,42,50,karet,'y');}
    c=kam(W,H,.42,.44,[510,400,-300],2290);L={meja:[-900,150,880],stasiun:[300,455,1210],a:[1070,140,646],b:[1500,140,646],c:[1930,140,646],d:[2360,140,646]};}
  r.render(s,c);return proy(c,W,H,L);};
