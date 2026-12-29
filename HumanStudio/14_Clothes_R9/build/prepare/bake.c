// Own transfer of pictures from the dense surface to the light one: every texel looks along its own direction, never misses.
// gcc -O3 -march=native -fopenmp -shared -fPIC
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct{float x,y,z;}V;
static inline V sub(V a,V b){V r={a.x-b.x,a.y-b.y,a.z-b.z};return r;}
static inline V add(V a,V b){V r={a.x+b.x,a.y+b.y,a.z+b.z};return r;}
static inline V mul(V a,float k){V r={a.x*k,a.y*k,a.z*k};return r;}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){V r={a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};return r;}
static inline V nrm(V a){float l=sqrtf(dot(a,a));return l>1e-20f?mul(a,1/l):a;}
static float closest(V p,V a,V b,V c,float*u,float*v){ // barycentric of the closest point (weights of b and c)
 V ab=sub(b,a),ac=sub(c,a),ap=sub(p,a);float d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0){*u=*v=0;return dot(ap,ap);}
 V bp=sub(p,b);float d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3){*u=1;*v=0;return dot(bp,bp);}
 float vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0){float t=d1/(d1-d3);*u=t;*v=0;V q=sub(ap,mul(ab,t));return dot(q,q);}
 V cp=sub(p,c);float d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6){*u=0;*v=1;return dot(cp,cp);}
 float vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){float t=d2/(d2-d6);*u=0;*v=t;V q=sub(ap,mul(ac,t));return dot(q,q);}
 float va=d3*d6-d5*d4;if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0){float t=(d4-d3)/((d4-d3)+(d5-d6));*u=1-t;*v=t;V q=sub(bp,mul(sub(c,b),t));return dot(q,q);}
 float k=1/(va+vb+vc);*u=vb*k;*v=vc*k;V q=sub(ap,add(mul(ab,*u),mul(ac,*v)));return dot(q,q);}
// low: lp corners (3 per tri) positions, ln normals, lu uv ; high: hp vertices, hn normals, ht tris
// out: tri index (-1 empty) and barycentric; fn,ft,fb: low frame at the texel
void transfer(int S,int nl,const V*lp,const V*ln,const V*lt,const float*lsg,const float*lu,int nh,const V*hp,const V*hn,const int*ht,float cell,float reach,int*oi,float*ob,V*fn,V*ft,float*fs,V*tp){
 V lo={1e9,1e9,1e9},hi={-1e9,-1e9,-1e9};for(int i=0;i<nh*3;i++){V p=hp[ht[i]];lo.x=fminf(lo.x,p.x);lo.y=fminf(lo.y,p.y);lo.z=fminf(lo.z,p.z);hi.x=fmaxf(hi.x,p.x);hi.y=fmaxf(hi.y,p.y);hi.z=fmaxf(hi.z,p.z);}
 int nx=(hi.x-lo.x)/cell+1,ny=(hi.y-lo.y)/cell+1,nz=(hi.z-lo.z)/cell+1;size_t N=(size_t)nx*ny*nz;int*st=calloc(N+1,4);
 #define CL(v,n) ((v)<0?0:(v)>=(n)?(n)-1:(v))
 for(int pass=0;pass<2;pass++){static int*it;if(pass){int s=0;for(size_t c=0;c<=N;c++){int k=st[c];st[c]=s;s+=k;}it=malloc((size_t)s*4+4);}
  for(int t=0;t<nh;t++){V a=hp[ht[3*t]],b=hp[ht[3*t+1]],c=hp[ht[3*t+2]];int x0=CL((int)((fminf(a.x,fminf(b.x,c.x))-lo.x)/cell),nx),x1=CL((int)((fmaxf(a.x,fmaxf(b.x,c.x))-lo.x)/cell),nx),y0=CL((int)((fminf(a.y,fminf(b.y,c.y))-lo.y)/cell),ny),y1=CL((int)((fmaxf(a.y,fmaxf(b.y,c.y))-lo.y)/cell),ny),z0=CL((int)((fminf(a.z,fminf(b.z,c.z))-lo.z)/cell),nz),z1=CL((int)((fmaxf(a.z,fmaxf(b.z,c.z))-lo.z)/cell),nz);
   for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){size_t q=((size_t)z*ny+y)*nx+x;if(!pass)st[q]++;else it[st[q]++]=t;}}
  if(pass){for(size_t c=N;c>0;c--)st[c]=st[c-1];st[0]=0;
   #pragma omp parallel for schedule(dynamic,64)
   for(int l=0;l<nl;l++){const float*u=lu+6*l;float ax=u[0]*S-.5f,ay=u[1]*S-.5f,bx=u[2]*S-.5f,by=u[3]*S-.5f,cx=u[4]*S-.5f,cy=u[5]*S-.5f;float D=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay);if(fabsf(D)<1e-9f)continue;
    int X0=floorf(fminf(ax,fminf(bx,cx)))-1,X1=ceilf(fmaxf(ax,fmaxf(bx,cx)))+1,Y0=floorf(fminf(ay,fminf(by,cy)))-1,Y1=ceilf(fmaxf(ay,fmaxf(by,cy)))+1;
    for(int Y=X0*0+(Y0<0?0:Y0);Y<=Y1&&Y<S;Y++)for(int X=X0<0?0:X0;X<=X1&&X<S;X++){float w1=((X-ax)*(cy-ay)-(cx-ax)*(Y-ay))/D,w2=((bx-ax)*(Y-ay)-(X-ax)*(by-ay))/D,w0=1-w1-w2;size_t px=(size_t)Y*S+X;
      float m=fminf(w0,fminf(w1,w2));if(m<0){ // border texel within one pixel
        if(oi[px]>=0)continue;float e=0.9f/sqrtf(fabsf(D));if(m<-e*1.2f)continue;w0=fmaxf(w0,0);w1=fmaxf(w1,0);w2=fmaxf(w2,0);float s=w0+w1+w2;w0/=s;w1/=s;w2/=s;}
      V p=add(add(mul(lp[3*l],w0),mul(lp[3*l+1],w1)),mul(lp[3*l+2],w2)),n=nrm(add(add(mul(ln[3*l],w0),mul(ln[3*l+1],w1)),mul(ln[3*l+2],w2)));V g=nrm(cross(sub(lp[3*l+1],lp[3*l]),sub(lp[3*l+2],lp[3*l])));if(dot(g,n)<.3f)n=nrm(add(mul(n,.5f),g));
      V T=add(add(mul(lt[3*l],w0),mul(lt[3*l+1],w1)),mul(lt[3*l+2],w2));fn[px]=nrm(add(add(mul(ln[3*l],w0),mul(ln[3*l+1],w1)),mul(ln[3*l+2],w2)));ft[px]=T;fs[px]=lsg[l];tp[px]=p;
      float best=1e9;int bi=-1;float bu=0,bv=0;
      for(int R=1;R<=(int)(reach/cell)+1;R=R*2+1){ // growing box
        int ix=(p.x-lo.x)/cell,iy=(p.y-lo.y)/cell,iz=(p.z-lo.z)/cell;
        for(int z=CL(iz-R,nz);z<=CL(iz+R,nz);z++)for(int y=CL(iy-R,ny);y<=CL(iy+R,ny);y++)for(int x=CL(ix-R,nx);x<=CL(ix+R,nx);x++){size_t q=((size_t)z*ny+y)*nx+x;for(int k=st[q];k<st[q+1];k++){int t=it[k];const int*h=ht+3*t;float a,b;float d=closest(p,hp[h[0]],hp[h[1]],hp[h[2]],&a,&b);
          V qn=add(add(mul(hn[h[0]],1-a-b),mul(hn[h[1]],a)),mul(hn[h[2]],b));float al=dot(qn,n)/(sqrtf(dot(qn,qn))+1e-9f);V c=add(add(mul(hp[h[0]],1-a-b),mul(hp[h[1]],a)),mul(hp[h[2]],b));V o=sub(c,p);float par=dot(o,n);float s=par*par*.45f+(d-par*par)*2.2f+(al<.35f?(.35f-al)*2.2e-4f:0);if(s<best){best=s;bi=t;bu=a;bv=b;}}}
        if(bi>=0&&best<(R*cell)*(R*cell)*.45f)break;}
      if(m>=0||oi[px]<0){oi[px]=bi;ob[2*px]=bu;ob[2*px+1]=bv;}
    }}
   free(it);}}
 free(st);}
