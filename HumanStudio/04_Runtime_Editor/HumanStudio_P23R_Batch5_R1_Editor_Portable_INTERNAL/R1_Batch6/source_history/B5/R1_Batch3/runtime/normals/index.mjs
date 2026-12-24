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
export function computeNormals(v,t){
 if(v.length!==t.rest.length)throw Error('Normal coordinate count mismatch');
 if(!v.every(Number.isFinite))throw Error('Normal coordinate not finite');
 const neutral=v.every((x,i)=>x===t.rest[i]);
 if(neutral)return {vertex:new Float32Array(t.mesh.normals),corner:new Float32Array(t.mesh.cornerNormals),neutral:true};
 const g=geometric(v,t),corner=new Float32Array(t.C*3);
 for(let k=0;k<t.fanOffsets.length-1;k++){
  const f=fanSpace(t,g,k);
  for(let i=t.fanOffsets[k];i<t.fanOffsets[k+1];i++){
   const c=t.fanCorners[i];
   if(!f.valid||t.fallback[c]){corner.set(f.n,3*c);continue;}
   const af=t.alphaFactors[c],bf=t.betaFactors[c];
   const a=af>=0?af*f.alphaRef:af*(TAU-f.alphaRef),b=bf>=0?bf*f.betaRef:bf*(TAU-f.betaRef);
   const cos=Math.cos(a),s=Math.sin(a),x=s*Math.cos(b),y=s*Math.sin(b);
   const n=norm(f.n[0]*cos+x*f.r[0]+y*f.u[0],f.n[1]*cos+x*f.r[1]+y*f.u[1],f.n[2]*cos+x*f.r[2]+y*f.u[2]);
   corner.set(n,3*c);
  }
 }
 return {vertex:new Float32Array(g.vertex),corner,neutral:false};
}
