/* Mesin inferensi kecil untuk model foto JejakGizi. Tata letak CHW, float32, SIMD dari kompilator. */
typedef unsigned int u32; typedef float f32;
__attribute__((used,no_builtin)) void*memset(void*d,int v,unsigned long n){ unsigned char*p=d; for(unsigned long i=0;i<n;i++) p[i]=(unsigned char)v; return d; }
extern unsigned char __heap_base; static u32 top=0;
u32 pesan(u32 n){ if(!top) top=((u32)&__heap_base+63)&~63u; u32 p=top; top+=(n+63)&~63u; u32 need=(top+65535)>>16,have=__builtin_wasm_memory_size(0); if(need>have) __builtin_wasm_memory_grow(0,need-have); return p; }
/* buka int8 per kanal menjadi float */
void buka(const signed char*restrict q,const f32*restrict s,f32*restrict w,int co,int n){ for(int c=0;c<co;c++){ f32 k=s[c]; for(int i=0;i<n;i++) w[c*n+i]=q[c*n+i]*k; } }
void pw(const f32*restrict x,const f32*restrict w,const f32*restrict b,f32*restrict y,int ci,int co,int hw){
  for(int c=0;c<co;c++){ f32*restrict o=y+c*hw; const f32*wc=w+c*ci; f32 bb=b[c]; for(int p=0;p<hw;p++) o[p]=bb; int k=0;
    for(;k+8<=ci;k+=8){ const f32*restrict a=x+k*hw; f32 w0=wc[k],w1=wc[k+1],w2=wc[k+2],w3=wc[k+3],w4=wc[k+4],w5=wc[k+5],w6=wc[k+6],w7=wc[k+7];
      for(int p=0;p<hw;p++) o[p]+=w0*a[p]+w1*a[p+hw]+w2*a[p+2*hw]+w3*a[p+3*hw]+w4*a[p+4*hw]+w5*a[p+5*hw]+w6*a[p+6*hw]+w7*a[p+7*hw]; }
    for(;k<ci;k++){ const f32*restrict a=x+k*hw; f32 w0=wc[k]; for(int p=0;p<hw;p++) o[p]+=w0*a[p]; } } }
static void sal(const f32*restrict x,const f32*restrict w,f32*restrict y,int h,int wd,int oh,int ow,int k,int s,int pt,int pl){
  for(int r=0;r<oh;r++) for(int i=0;i<k;i++){ int sy=r*s-pt+i; if(sy<0||sy>=h) continue; const f32*sx=x+sy*wd; f32*restrict o=y+r*ow;
    for(int j=0;j<k;j++){ f32 v=w[i*k+j]; int d=j-pl; int a=0; while(a*s+d<0) a++; int e=ow; while(e>0&&(e-1)*s+d>=wd) e--; const f32*restrict q=sx+d;
      if(s==1) for(int c=a;c<e;c++) o[c]+=v*q[c]; else for(int c=a;c<e;c++) o[c]+=v*q[c*s]; } } }
void dw(const f32*x,const f32*w,const f32*b,f32*y,int c,int h,int wd,int oh,int ow,int k,int s,int pt,int pl){
  for(int i=0;i<c;i++){ f32*o=y+i*oh*ow; for(int p=0;p<oh*ow;p++) o[p]=b[i]; sal(x+i*h*wd,w+i*k*k,o,h,wd,oh,ow,k,s,pt,pl);} }
void cv(const f32*x,const f32*w,const f32*b,f32*y,int ci,int co,int h,int wd,int oh,int ow,int k,int s,int pt,int pl){
  for(int c=0;c<co;c++){ f32*o=y+c*oh*ow; for(int p=0;p<oh*ow;p++) o[p]=b[c]; for(int i=0;i<ci;i++) sal(x+i*h*wd,w+(c*ci+i)*k*k,o,h,wd,oh,ow,k,s,pt,pl);} }
static inline f32 klem(f32 v,f32 a,f32 b){ v=v<a?a:v; return v>b?b:v; }
void akt(f32*restrict x,int n,int j){ if(j==1) for(int i=0;i<n;i++) x[i]=x[i]<0?0:x[i]; else if(j==2) for(int i=0;i<n;i++) x[i]=klem(x[i],0,6); else if(j==3) for(int i=0;i<n;i++) x[i]=x[i]*klem(x[i]+3,0,6)*(1.f/6); }
void rata(const f32*restrict x,f32*restrict y,int c,int hw){ for(int i=0;i<c;i++){ f32 s=0; const f32*a=x+i*hw; for(int p=0;p<hw;p++) s+=a[p]; y[i]=s/hw; } }
void gerbang(f32*restrict x,const f32*restrict g,int c,int hw){ for(int i=0;i<c;i++){ f32 s=klem(g[i]+3,0,6)*(1.f/6); f32*a=x+i*hw; for(int p=0;p<hw;p++) a[p]*=s; } }
void tambah(f32*restrict y,const f32*restrict x,int n){ for(int i=0;i<n;i++) y[i]+=x[i]; }
