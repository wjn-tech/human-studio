// Geometry-based normal updates on the frozen body canonical topology.
// Independent implementation: polygon Newell normals, corner-angle weighting,
// sharp-face/edge smooth fans, recovered rest custom-normal angular transport.
import {bytes,digest,typed} from '../frozen-mesh.mjs';
const PREFIX='runtime/normals/data/';
const TAU=2*Math.PI;
const clamp=(x)=>Math.min(1,Math.max(-1,x));
const norm=(x,y,z)=>{let l=Math.hypot(x,y,z);return l>1e-30?[x/l,y/l,z/l]:[0,0,0];};
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const vec=(a,i)=>[a[3*i],a[3*i+1],a[3*i+2]];
const angle=(a,b)=>Math.atan2(Math.hypot(...cross(a,b)),clamp(dot(a,b)));
function makeTables(mesh,data){
 const C=mesh.cornerIndices.length, F=mesh.faceCounts.length, V=mesh.positions.length/3;
 const next=new Uint32Array(C),prev=new Uint32Array(C),owner=new Uint32Array(C);
 let at=0;
 for(let f=0;f<F;f++){
   const n=mesh.faceCounts[f];
   for(let i=0;i<n;i++){const j=at+i;next[j]=at+((i+1)%n);prev[j]=at+((i+n-1)%n);owner[j]=f;}
   at+=n;
 }
 if(at!==C)throw Error('Normal mesh face counts mismatch');
 const seen=new Uint8Array(C);
 for(let k=0;k<data.fanOffsets.length-1;k++){
   let a=data.fanOffsets[k],b=data.fanOffsets[k+1];
   if(b<=a||b>C)throw Error('Invalid normal fan offset');
   const vi=mesh.cornerIndices[data.fanCorners[a]];
   for(let t=a;t<b;t++){const c=data.fanCorners[t];if(c>=C||seen[c]||mesh.cornerIndices[c]!==vi)throw Error('Invalid/duplicate smooth fan corner');seen[c]=1;}
 }
 if(seen.some(x=>!x))throw Error('Incomplete normal fans');
 return {...data,mesh,next,prev,owner,V,F,C,rest:new Float64Array(mesh.positions)};
}
function geometric(v,t){
 // Blender stores coordinates in float32; its polygon normals are accumulated
 // via Newell's method. Round world coordinates/face cross accumulation to
 // source precision to make tiny polygons behave consistently.
 const pos=new Float32Array(v), fn=new Float64Array(t.F*3), vn=new Float64Array(t.V*3);
 const cAngle=new Float64Array(t.C), outEdges=new Float64Array(t.C*3), inEdges=new Float64Array(t.C*3);
 const idx=t.mesh.cornerIndices;let at=0;
 for(let f=0;f<t.F;f++){
  const n=t.mesh.faceCounts[f];let x=0,y=0,z=0;
  for(let i=0;i<n;i++){
    const a=3*idx[at+(i+n-1)%n],b=3*idx[at+i];
    const [ax,ay,az,bx,by,bz]=[pos[a],pos[a+1],pos[a+2],pos[b],pos[b+1],pos[b+2]];
    x=Math.fround(x+Math.fround(Math.fround(ay-by)*Math.fround(az+bz)));
    y=Math.fround(y+Math.fround(Math.fround(az-bz)*Math.fround(ax+bx)));
    z=Math.fround(z+Math.fround(Math.fround(ax-bx)*Math.fround(ay+by)));
  }
  let nrm=norm(x,y,z);if(!Math.hypot(...nrm))nrm=[0,0,1];
  fn.set(nrm,3*f);at+=n;
 }
 for(let c=0;c<t.C;c++){
  const a=3*idx[c],b=3*idx[t.next[c]],d=3*idx[t.prev[c]];
  const cur=norm(Math.fround(pos[b]-pos[a]),Math.fround(pos[b+1]-pos[a+1]),Math.fround(pos[b+2]-pos[a+2]));
  const prv=norm(Math.fround(pos[d]-pos[a]),Math.fround(pos[d+1]-pos[a+1]),Math.fround(pos[d+2]-pos[a+2]));
  outEdges.set(cur,3*c);inEdges.set(prv,3*c);
  cAngle[c]=angle(cur,prv);
  const nf=3*t.owner[c];for(let j=0;j<3;j++)vn[a+j]+=fn[nf+j]*cAngle[c];
 }
 for(let i=0;i<t.V;i++){let n=norm(...vec(vn,i));if(!Math.hypot(...n))n=norm(...vec(pos,i));vn.set(n,3*i);}
 return {vertex:vn,face:fn,cornerAngle:cAngle,outEdges,inEdges};
}
function fanSpace(t,g,k){
 const a=t.fanOffsets[k],b=t.fanOffsets[k+1];let sx=0,sy=0,sz=0;
 const fc=t.fanCorners,first=fc[a],last=fc[b-1];
 for(let i=a;i<b;i++){
    const c=fc[i],j=3*t.owner[c],w=g.cornerAngle[c];
    sx+=w*g.face[j];sy+=w*g.face[j+1];sz+=w*g.face[j+2];
 }
 let n=norm(sx,sy,sz);if(!Math.hypot(...n))n=vec(g.vertex,t.mesh.cornerIndices[first]);
 const ref=vec(g.outEdges,first),other=vec(g.inEdges,last);
 const refDot=dot(n,ref),otherDot=dot(n,other);
 if(Math.abs(refDot)>=.9999||Math.abs(otherDot)>=.9999)return {n,valid:false};
 let total=angle(ref,n),count=1;
 // Each incoming vector is unique until the closing edge equals the first.
 for(let i=a;i<b;i++){
  const c=fc[i];
  if(t.cornerEdges[t.prev[c]]===t.cornerEdges[first])continue;
  total+=angle(vec(g.inEdges,c),n);count++;
 }
 const alphaRef=total/count;
 const r=norm(ref[0]-n[0]*refDot,ref[1]-n[1]*refDot,ref[2]-n[2]*refDot);
 const u=norm(...cross(n,r));
 const otherProj=norm(other[0]-n[0]*otherDot,other[1]-n[1]*otherDot,other[2]-n[2]*otherDot);
 const d=dot(r,otherProj);
 const beta=Math.atan2(dot(u,otherProj),clamp(d));
 const betaRef=d>=.9999?TAU:(beta<0?TAU+beta:beta);
 return {n,r,u,alphaRef,betaRef,valid:alphaRef>1e-12&&betaRef>1e-12};
}
function recover(t){
 const g=geometric(t.rest,t);
 const K=t.fanOffsets.length-1;
 const alphaFactors=new Float64Array(t.C),betaFactors=new Float64Array(t.C),fallback=new Uint8Array(t.C);
 let invalid=0;
 for(let k=0;k<K;k++){
  const f=fanSpace(t,g,k);
  for(let i=t.fanOffsets[k];i<t.fanOffsets[k+1];i++){
    const c=t.fanCorners[i],n=norm(...vec(t.mesh.cornerNormals,c));
    if(!f.valid){fallback[c]=1;invalid++;continue;}
    const alpha=angle(f.n,n);
    alphaFactors[c]=alpha>f.alphaRef?(alpha-TAU)/(TAU-f.alphaRef):alpha/f.alphaRef;
    let beta=Math.atan2(dot(n,f.u),dot(n,f.r));if(beta<0)beta+=TAU;
    // If alpha is zero its azimuth is irrelevant.
    if(alpha<1e-9)beta=0;
    betaFactors[c]=beta>f.betaRef?(beta-TAU)/(TAU-f.betaRef):beta/f.betaRef;
  }
 }
 return {alphaFactors,betaFactors,fallback,invalid};
}
export async function loadNormalFields(read,mesh,prefix=PREFIX){
 const m=JSON.parse(new TextDecoder().decode(bytes(await read(prefix+'fans.json'))));
 if(m.format!=='humanstudio.normal-fans'||m.version!=='1.0.0'||m.topologySignature!==mesh.meta.topology.signature)throw Error('Normal fields topology mismatch');
 const data={meta:m};
 for(const [id,f] of Object.entries(m.files)){
  if(!/^[a-zA-Z0-9_.-]+$/.test(f.path))throw Error('Invalid normal data relative path');
  const b=bytes(await read(prefix+f.path));
  if(b.byteLength!==f.bytes||await digest(b)!==f.sha256)throw Error('Normal field payload checksum failure: '+id);
  const a=typed(b,f.path.endsWith('.u32')?Uint32Array:Uint8Array);
  if(a.length!==f.count)throw Error('Normal field count mismatch '+id);
  data[id]=a;
 }
 const t=makeTables(mesh,data);
 return {...t,...recover(t)};
}
// B6 hot path: scalar angle and vector operations with identical arithmetic,
// typed arrays only, no per-corner vectors or per-fan objects. The original
// rest calibration above remains unchanged.
function angleXYZ(ax,ay,az,bx,by,bz){
 const cx=ay*bz-az*by,cy=az*bx-ax*bz,cz=ax*by-ay*bx;
 return Math.atan2(Math.hypot(cx,cy,cz),clamp(ax*bx+ay*by+az*bz));
}
function geometricHot(v,t){
 const pos=new Float32Array(v),fn=new Float64Array(t.F*3),vn=new Float64Array(t.V*3);
 const cAngle=new Float64Array(t.C),outEdges=new Float64Array(t.C*3),inEdges=new Float64Array(t.C*3);
 const idx=t.mesh.cornerIndices,fc=t.mesh.faceCounts,next=t.next,prev=t.prev,owner=t.owner;
 const fround=Math.fround;let at=0;
 for(let f=0;f<t.F;f++){
  const n=fc[f];let x=0,y=0,z=0,pa=3*idx[at+n-1];
  for(let i=0;i<n;i++){
   const pb=3*idx[at+i];
   const ax=pos[pa],ay=pos[pa+1],az=pos[pa+2],bx=pos[pb],by=pos[pb+1],bz=pos[pb+2];
   x=fround(x+fround(fround(ay-by)*fround(az+bz)));
   y=fround(y+fround(fround(az-bz)*fround(ax+bx)));
   z=fround(z+fround(fround(ax-bx)*fround(ay+by)));
   pa=pb;
  }
  const l=Math.hypot(x,y,z),j=3*f;
  if(l>1e-30){fn[j]=x/l;fn[j+1]=y/l;fn[j+2]=z/l;}
  else{fn[j]=0;fn[j+1]=0;fn[j+2]=1;}
  at+=n;
 }
 for(let c=0;c<t.C;c++){
  const a=3*idx[c],b=3*idx[next[c]],d=3*idx[prev[c]],j=3*c;
  const px=pos[a],py=pos[a+1],pz=pos[a+2];
  let cx=fround(pos[b]-px),cy=fround(pos[b+1]-py),cz=fround(pos[b+2]-pz);
  const cl=Math.hypot(cx,cy,cz);
  if(cl>1e-30){cx/=cl;cy/=cl;cz/=cl;}else{cx=0;cy=0;cz=0;}
  let ux=fround(pos[d]-px),uy=fround(pos[d+1]-py),uz=fround(pos[d+2]-pz);
  const ul=Math.hypot(ux,uy,uz);
  if(ul>1e-30){ux/=ul;uy/=ul;uz/=ul;}else{ux=0;uy=0;uz=0;}
  outEdges[j]=cx;outEdges[j+1]=cy;outEdges[j+2]=cz;
  inEdges[j]=ux;inEdges[j+1]=uy;inEdges[j+2]=uz;
  const w=angleXYZ(cx,cy,cz,ux,uy,uz),nf=3*owner[c];
  cAngle[c]=w;
  vn[a]+=fn[nf]*w;vn[a+1]+=fn[nf+1]*w;vn[a+2]+=fn[nf+2]*w;
 }
 for(let i=0;i<vn.length;i+=3){
  let x=vn[i],y=vn[i+1],z=vn[i+2],l=Math.hypot(x,y,z);
  if(!(l>1e-30)){x=pos[i];y=pos[i+1];z=pos[i+2];l=Math.hypot(x,y,z);}
  if(l>1e-30){vn[i]=x/l;vn[i+1]=y/l;vn[i+2]=z/l;}
  else{vn[i]=0;vn[i+1]=0;vn[i+2]=0;}
 }
 return {vertex:vn,face:fn,cornerAngle:cAngle,outEdges,inEdges};
}
export function computeNormals(v,t){
 if(v.length!==t.rest.length)throw Error('Normal coordinate count mismatch');
 if(!v.every(Number.isFinite))throw Error('Normal coordinate not finite');
 const neutral=v.every((x,i)=>x===t.rest[i]);
 if(neutral)return {vertex:new Float32Array(t.mesh.normals),corner:new Float32Array(t.mesh.cornerNormals),neutral:true};
 const g=geometricHot(v,t),corner=new Float32Array(t.C*3);
 const fc=t.fanCorners,off=t.fanOffsets,owner=t.owner,idx=t.mesh.cornerIndices,ce=t.cornerEdges,prev=t.prev;
 const ca=g.cornerAngle,face=g.face,vertex=g.vertex,oe=g.outEdges,ie=g.inEdges;
 const alphaFactors=t.alphaFactors,betaFactors=t.betaFactors,fallback=t.fallback;
 for(let k=0;k<off.length-1;k++){
  const a=off[k],b=off[k+1],first=fc[a],last=fc[b-1];let sx=0,sy=0,sz=0;
  for(let i=a;i<b;i++){const c=fc[i],j=3*owner[c],w=ca[c];sx+=w*face[j];sy+=w*face[j+1];sz+=w*face[j+2];}
  let l=Math.hypot(sx,sy,sz),nx,ny,nz;
  if(l>1e-30){nx=sx/l;ny=sy/l;nz=sz/l;}
  else{const j=3*idx[first];nx=vertex[j];ny=vertex[j+1];nz=vertex[j+2];}
  let j=3*first,q=3*last;
  const ox=oe[j],oy=oe[j+1],oz=oe[j+2],tx=ie[q],ty=ie[q+1],tz=ie[q+2];
  const refDot=nx*ox+ny*oy+nz*oz,otherDot=nx*tx+ny*ty+nz*tz;
  if(Math.abs(refDot)>=.9999||Math.abs(otherDot)>=.9999){
   for(let i=a;i<b;i++){const c=3*fc[i];corner[c]=nx;corner[c+1]=ny;corner[c+2]=nz;}
   continue;
  }
  let total=angleXYZ(ox,oy,oz,nx,ny,nz),count=1;
  for(let i=a;i<b;i++){
   const c=fc[i];if(ce[prev[c]]===ce[first])continue;
   j=3*c;total+=angleXYZ(ie[j],ie[j+1],ie[j+2],nx,ny,nz);count++;
  }
  const alphaRef=total/count;
  let rx=ox-nx*refDot,ry=oy-ny*refDot,rz=oz-nz*refDot;
  l=Math.hypot(rx,ry,rz);if(l>1e-30){rx/=l;ry/=l;rz/=l;}else{rx=0;ry=0;rz=0;}
  let ux=ny*rz-nz*ry,uy=nz*rx-nx*rz,uz=nx*ry-ny*rx;
  l=Math.hypot(ux,uy,uz);if(l>1e-30){ux/=l;uy/=l;uz/=l;}else{ux=0;uy=0;uz=0;}
  let vx=tx-nx*otherDot,vy=ty-ny*otherDot,vz=tz-nz*otherDot;
  l=Math.hypot(vx,vy,vz);if(l>1e-30){vx/=l;vy/=l;vz/=l;}else{vx=0;vy=0;vz=0;}
  const d=rx*vx+ry*vy+rz*vz,beta=Math.atan2(ux*vx+uy*vy+uz*vz,clamp(d));
  const betaRef=d>=.9999?TAU:(beta<0?TAU+beta:beta),valid=alphaRef>1e-12&&betaRef>1e-12;
  // A Blender smooth fan normally shares one authored normal. Only reuse
  // computed values when BOTH recovered coefficients are exactly identical.
  // Different corner coefficients, including rare split/custom values, still
  // run the full transformation with no approximation.
  let lastAf=NaN,lastBf=NaN,lastX=0,lastY=0,lastZ=0;
  for(let i=a;i<b;i++){
   const c=fc[i],j=3*c;
   if(!valid||fallback[c]){corner[j]=nx;corner[j+1]=ny;corner[j+2]=nz;continue;}
   const af=alphaFactors[c],bf=betaFactors[c];
   if(af!==lastAf||bf!==lastBf){
    const alpha=af>=0?af*alphaRef:af*(TAU-alphaRef),bet=bf>=0?bf*betaRef:bf*(TAU-betaRef);
    const cos=Math.cos(alpha),s=Math.sin(alpha),x=s*Math.cos(bet),y=s*Math.sin(bet);
    lastX=nx*cos+x*rx+y*ux;lastY=ny*cos+x*ry+y*uy;lastZ=nz*cos+x*rz+y*uz;
    l=Math.hypot(lastX,lastY,lastZ);
    if(l>1e-30){lastX/=l;lastY/=l;lastZ/=l;}else{lastX=0;lastY=0;lastZ=0;}
    lastAf=af;lastBf=bf;
   }
   corner[j]=lastX;corner[j+1]=lastY;corner[j+2]=lastZ;
  }
 }
 return {vertex:new Float32Array(g.vertex),corner,neutral:false};
}
