#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <vector>
struct Pixel {int32_t face=-1;float w1=0,w2=0;};
int main(int argc,char**argv){
 if(argc!=4)return 1;
 int n=std::atoi(argv[1]);std::ifstream in(argv[2],std::ios::binary);
 std::ofstream out(argv[3],std::ios::binary);
 std::vector<Pixel> p(n*n);std::vector<uint8_t> overlap(n*n,0);
 int id=0,deg=0,off=0,visit=0,clashed=0;float a[6];
 while(in.read((char*)a,sizeof(a))){
  float x0=a[0]*n,y0=a[1]*n,ax=a[2]*n-x0,ay=a[3]*n-y0,bx=a[4]*n-x0,by=a[5]*n-y0;
  float den=ax*by-ay*bx;if(std::abs(den)<1e-9){++deg;++id;continue;}
  float minx=std::min({x0,x0+ax,x0+bx}),maxx=std::max({x0,x0+ax,x0+bx});
  float miny=std::min({y0,y0+ay,y0+by}),maxy=std::max({y0,y0+ay,y0+by});
  if(minx<-.00001||maxx>n+.00001||miny<-.00001||maxy>n+.00001)++off;
  int xstart=std::max(0,int(std::ceil(minx-.5))),xend=std::min(n-1,int(std::floor(maxx-.5)));
  int ystart=std::max(0,int(std::ceil(miny-.5))),yend=std::min(n-1,int(std::floor(maxy-.5)));
  for(int y=ystart;y<=yend;++y)for(int x=xstart;x<=xend;++x){
   float xx=x+.5-x0, yy=y+.5-y0;
   float w1=(xx*by-yy*bx)/den,w2=(ax*yy-ay*xx)/den;
   if(w1<1e-6||w2<1e-6||w1+w2>1-1e-6)continue;
   auto k=y*n+x;
   if(p[k].face>=0){if(!overlap[k]){++clashed;overlap[k]=1;} continue;}
   p[k]={id,w1,w2};++visit;
  }
  ++id;
 }
 out.write((char*)p.data(),p.size()*sizeof(Pixel));
 out.write((char*)overlap.data(),overlap.size());
 std::cout<<"{\"atlas_filled\":"<<visit<<",\"overlap_texels\":"<<clashed<<",\"degenerate_uv_tri\":"<<deg<<",\"out_of_01_tri\":"<<off<<",\"tris\":"<<id<<"}"<<std::endl;
}
