// Native quick static body geometry gate, corresponding to original Body Lab
// validation/quality.py strict=False limits. No BVH or animation test.
const q=(a,u)=>{const x=(a.length-1)*u,i=Math.floor(x);return a[i]+(a[Math.min(i+1,a.length-1)]-a[i])*(x-i);};
const xyz=(v,i)=>[v[i*3],v[i*3+1],v[i*3+2]];
const cross=(v,a,b,c)=>{
 const i=3*a,j=3*b,k=3*c,dx=v[j]-v[i],dy=v[j+1]-v[i+1],dz=v[j+2]-v[i+2],ex=v[k]-v[i],ey=v[k+1]-v[i+1],ez=v[k+2]-v[i+2];
 return [dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex];
};
const dist=(v,a,b)=>Math.hypot(v[3*a]-v[3*b],v[3*a+1]-v[3*b+1],v[3*a+2]-v[3*b+2]);
export function buildQuickQuality(canonical){
 const base=canonical.v.slice(),tri=canonical.triangles.slice(),rim=canonical.bodyRim.slice();
 const V=base.length/3,rimSet=new Set(rim),n=tri.length/3,refNormals=new Float64Array(n*3),refAreas=new Float64Array(n),faceRegions=new Int8Array(n),edges=new Map(),rimFaces=[];
 let floor=Infinity,top=-Infinity;for(let i=2;i<base.length;i+=3){floor=Math.min(floor,base[i]);top=Math.max(top,base[i]);}
 const regions=[['distal_feet',0,.11],['calf',.11,.27],['thigh',.27,.54],['lower_torso',.54,.72],['upper_torso',.72,.93],['neck_socket',.93,1.01]];
 const restArea=new Float64Array(regions.length);
 faceRegions.fill(-1);
 for(let t=0;t<n;t++){
  const a=tri[3*t],b=tri[3*t+1],c=tri[3*t+2],r=cross(base,a,b,c);refNormals.set(r,3*t);refAreas[t]=Math.hypot(...r);
  const z=(base[3*a+2]+base[3*b+2]+base[3*c+2])/3,u=(z-floor)/(top-floor);
  for(let j=0;j<regions.length;j++)if(u>=regions[j][1]&&u<regions[j][2]){faceRegions[t]=j;restArea[j]+=refAreas[t];break;}
  if(rimSet.has(a)||rimSet.has(b)||rimSet.has(c))rimFaces.push(t);
  for(const [p,r] of [[a,b],[b,c],[c,a]]){const lo=Math.min(p,r),hi=Math.max(p,r),key=lo*V+hi;if(!edges.has(key)){const d=dist(base,lo,hi);if(d>=.0001)edges.set(key,d);}}
 }
 const e=Array.from(edges,([key,l])=>[Math.floor(key/V),key%V,l]);
 const nearFace=new Uint8Array(n);for(const t of rimFaces)nearFace[t]=1;
 return function quality(pose){
  const v=pose.v,h=pose.h,failures=[];
  if(!v||v.length!==base.length||!v.every(Number.isFinite)||!Number.isFinite(h)||pose.topologySignature!==canonical.topology.signature)return {pass:false,failures:['invalid_canonical_pose']};
  let degenerate=0,flips=0,floorNow=Infinity,maxRimError=0;
  const area=new Float64Array(regions.length),nearAngles=[];
  for(let i=2;i<v.length;i+=3)floorNow=Math.min(floorNow,v[i]);
  for(let k=0;k<rim.length;k++){const i=3*rim[k];maxRimError=Math.max(maxRimError,Math.hypot(v[i]-base[i],v[i+1]-base[i+1],v[i+2]-base[i+2]-h));}
  for(let t=0;t<n;t++){
   const a=tri[3*t],b=tri[3*t+1],c=tri[3*t+2],r=cross(v,a,b,c),A=Math.hypot(...r),A0=refAreas[t];
   const cosine=(r[0]*refNormals[3*t]+r[1]*refNormals[3*t+1]+r[2]*refNormals[3*t+2])/Math.max(A0*A,1e-30);
   if(A<=1e-13&&A0>1e-13)degenerate++;
   if(cosine<0&&A0>1e-13&&A>1e-13)flips++;
   const j=faceRegions[t];if(j>=0)area[j]+=A;
   if(nearFace[t])nearAngles.push(Math.acos(Math.max(-1,Math.min(1,cosine)))*180/Math.PI);
  }
  const ratios=e.map(([a,b,r])=>dist(v,a,b)/r).sort((a,b)=>a-b);nearAngles.sort((a,b)=>a-b);
  const P01=q(ratios,.01),P99=q(ratios,.99),rimP95=q(nearAngles,.95);
  const areaRatios=Object.fromEntries(regions.map(([s],j)=>[s,area[j]/Math.max(restArea[j],1e-14)]));
  if(maxRimError>2e-8)failures.push('neck_rigid_delta_mismatch');
  if(rimP95>25)failures.push('neck_rim_normal_jump_p95');
  if(Math.abs(floorNow-floor)>.00035)failures.push('rest_sole_floor_shift');
  if(degenerate)failures.push('new_degenerate_triangles');
  if(flips)failures.push('possible_reversed_triangles_requires_review');
  if(P01<.62||P99>1.45)failures.push('edge_strain_p01_p99');
  if(Object.values(areaRatios).some(x=>x<.72))failures.push('regional_support_area_loss');
  return {pass:!failures.length,failures,scope:'quick static body geometry only; no self-intersection BVH, no full V2 neck or art approval',newDegenerateTriangles:degenerate,possibleReversedTriangles:flips,floorShiftMm:(floorNow-floor)*1000,maxRigidRimErrorM:maxRimError,rimNormalDeltaP95Deg:rimP95,edgeLengthRatioP01:P01,edgeLengthRatioP99:P99,regionalAreaRatios:areaRatios};
 };
}
