#include <math.h>
#include <string.h>
#include <stdlib.h>
/* orthographic z-buffer with interpolated normals and per-triangle material; n tris, screen coords already in pixels */
void ras(const float*p,const float*nr,const int*t,const unsigned char*mt,int n,int W,int H,float*z,float*N,unsigned char*M){
 for(int i=0;i<W*H;i++){z[i]=-1e9f;M[i]=255;}
 for(int k=0;k<n;k++){const float*a=p+3*t[3*k],*b=p+3*t[3*k+1],*c=p+3*t[3*k+2];
  float A=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(fabsf(A)<1e-9f)continue;
  int x0=(int)floorf(fminf(a[0],fminf(b[0],c[0]))),x1=(int)ceilf(fmaxf(a[0],fmaxf(b[0],c[0]))),y0=(int)floorf(fminf(a[1],fminf(b[1],c[1]))),y1=(int)ceilf(fmaxf(a[1],fmaxf(b[1],c[1])));
  if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W-1)x1=W-1;if(y1>H-1)y1=H-1;
  const float*na=nr+3*t[3*k],*nb=nr+3*t[3*k+1],*nc=nr+3*t[3*k+2];
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;
   float u=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/A,v=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/A,w=1-u-v;
   if(u<-1e-5f||v<-1e-5f||w<-1e-5f)continue;float d=u*a[2]+v*b[2]+w*c[2];int i=y*W+x;
   if(d>z[i]){z[i]=d;M[i]=mt[k];for(int j=0;j<3;j++)N[3*i+j]=u*na[j]+v*nb[j]+w*nc[j];}}}
}
