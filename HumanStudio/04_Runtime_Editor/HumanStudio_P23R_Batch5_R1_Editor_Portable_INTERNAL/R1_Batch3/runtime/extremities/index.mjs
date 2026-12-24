/* Source-equivalent P2.3 B3/B4/B5 applications on immutable Float64Array XYZ.
 * Exact static coefficients are directly computed by the original Python build functions.
 * No fitted/sampled endpoints. Caller validates calibrated parameter domains before invocation.
 */
export const B3_IDS=['upper_arm_length','forearm_length','thigh_length','calf_length','elbow_contour','knee_contour'];
export const B4_IDS=['palm_length','palm_width','finger_length','finger_fan','foot_length','forefoot_width','arch_height','toe_length'];
const get=(p,k)=>p[k]??0;
const clip=x=>Math.max(-1,Math.min(1,x));
const on=(p,key)=>get(p,key)||get(p,key+'_l')||get(p,key+'_r');
function readTyped(raw,Type){
 if(raw instanceof ArrayBuffer)return new Type(raw);
 if(!ArrayBuffer.isView(raw))throw Error('expected binary bytes');
 return new Type(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength));
}
export async function loadExtremityFields(readBytes,manifest=null){
 if(!manifest){let raw=await readBytes('data/manifest.json');manifest=JSON.parse(typeof raw==='string'?raw:new TextDecoder().decode(raw));}
 if(manifest.format!=='humanstudio.extremity.fields/1')throw Error('invalid extremity format');
 const read=async d=>{
   const Type=d.dtype==='<u4'?Uint32Array:d.dtype==='<f8'?Float64Array:null;
   if(!Type)throw Error('unknown dtype '+d.dtype);
   if(!/^data\/[a-zA-Z0-9_.-]+$/.test(d.path))throw Error('invalid field path: '+d.path);
   let raw=await readBytes(d.path);
    const rawBytes=raw instanceof ArrayBuffer?new Uint8Array(raw):new Uint8Array(raw.buffer,raw.byteOffset,raw.byteLength);
   if(!/^data\/[a-zA-Z0-9_.-]+$/.test(d.path)||rawBytes.byteLength!==d.bytes)throw Error('asset path/byte count mismatch: '+d.path);
   const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',rawBytes))].map(x=>x.toString(16).padStart(2,'0')).join('');if(hash!==d.sha256)throw Error('field SHA mismatch: '+d.path);
   const view=new DataView(rawBytes.buffer,rawBytes.byteOffset,rawBytes.byteLength),a=new Type(d.count);for(let i=0;i<a.length;i++)a[i]=Type===Uint32Array?view.getUint32(i*4,true):view.getFloat64(i*8,true);
   if(rawBytes.byteLength!==a.length*Type.BYTES_PER_ELEMENT||(Type===Float64Array&&!a.every(Number.isFinite)))throw Error('array length/value mismatch: '+d.path);return a;
 };
 const groups={};
 for(const [name,fields] of Object.entries(manifest.fieldGroups)){
   let result={};for(const [k,d] of Object.entries(fields)){
     const [i,a]=await Promise.all([read(d.indices),read(d.values)]);
     if(i.length!==a.length||i.some(j=>j>=d.length))throw Error('malformed sparse field '+k);
     result[k]={i,a,length:d.length};
   }groups[name]=result;
 }
 const nails={};
 for(const [name,fields] of Object.entries(manifest.nails)){
   const [tri,bary,rest]=await Promise.all([read(fields.tri),read(fields.bary),read(fields.rest)]);
   if(tri.length!==bary.length||tri.length!==rest.length||tri.length%3!==0||tri.some(j=>j>=manifest.count))throw Error('nail payload malformed '+name);
   nails[name]={tri,bary,rest};
 }
 return {groups,nails,headZ:manifest.headZ,count:manifest.count,bodyRim:await read(manifest.bodyRim),manifest};
}
function applySparse(out,field,u,coef=null){
 if(!field)throw Error('missing field');
 for(let j=0;j<field.i.length;j++){
   const k=field.i[j];const a=coef?coef(Math.floor(k/3)):u;
   if(a)out[k]+=a*field.a[j];
 }
}
function copy3(dst,src,i){const j=3*i;dst[j]=src[j];dst[j+1]=src[j+1];dst[j+2]=src[j+2];}
function minZ(v){let z=Infinity;for(let i=2;i<v.length;i+=3)z=Math.min(z,v[i]);return z}
function protectFloor(q,v,base){for(let i=2;i<base.length;i+=3)if(base[i]<=.006)q[i]=v[i];}
function validate(q,v,stage){if(q.some(x=>!Number.isFinite(x))||minZ(q)<minZ(v)-1e-8)throw Error(stage+': nonfinite or below-ground displacement');}
export function applyBatch3(v,h,p,ctx){
 const f=ctx.extremities; const base=ctx.base; const rim=ctx.bodyRim??f.bodyRim;
 if(!B3_IDS.some(k=>get(p,k)))return {v,h};
 let q=v.slice();
 for(const k of B3_IDS){let a=get(p,k);if(a){applySparse(q,f.groups.B3[k],a);h+=a*(f.headZ[k]??0);}}
 for(const i of rim){const j=i*3;q[j]=base[j];q[j+1]=base[j+1];q[j+2]=base[j+2]+h;}
 return {v:q,h};
}
export function applyBatch4(v,h,p,ctx){
 const f=ctx.extremities; if(!B4_IDS.some(k=>get(p,k)))return {v,h};
 let q=v.slice();for(const k of B4_IDS){let a=get(p,k);if(a)applySparse(q,f.groups.B4[k],a);}
 protectFloor(q,v,ctx.base);validate(q,v,'Batch 4');
 return {v:q,h};
}
const toes=['hallux','second','third','fourth','fifth'];
export function applyBatch5(v,h,p,ctx){
 const f=ctx.extremities; const base=ctx.base;const groups=f.groups;
 let active=Object.keys(groups.B5_hand).some(k=>on(p,k))||toes.some(k=>on(p,'toe_length_'+k))||Object.keys(groups.B5_joint).some(k=>on(p,k));
 if(!active)return {v,h};
 let q=v.slice();
 let b4_close=Math.max(0,-get(p,'palm_width'))+Math.max(0,-get(p,'finger_fan'));
 let b4_length=get(p,'finger_length');
 for(const [k,d] of Object.entries(groups.B5_hand)){
   let u=get(p,k),l=clip(u+get(p,k+'_l')),r=clip(u+get(p,k+'_r'));
   if(!(l||r))continue;
   let gain=1-(k.endsWith('_girth')?Math.min(.5,.25*b4_close):.32*Math.abs(b4_length));
   applySparse(q,d,0,i=>(base[3*i]>=0?l:r)*gain);
 }
 for(const [k,d] of Object.entries(groups.B5_toe)){
   // Output order is source-side then digit (left all five, right all five).
   let side=k.at(-1),name='toe_length_'+k.slice(0,-2);
   let u=clip(get(p,name)+get(p,name+'_'+side));if(!u)continue;
   for(let j=0;j<d.i.length;j++)q[3*d.i[j]+1]+=u*d.a[j];
 }
 for(const [k,d] of Object.entries(groups.B5_joint)){
   let l=get(p,k)+get(p,k+'_l'),r=get(p,k)+get(p,k+'_r');
   if(!(l||r))continue;
   applySparse(q,d,0,i=>base[3*i]>0?l:base[3*i]<0?r:0);
 }
 for(const i of ctx.bodyRim??f.bodyRim)copy3(q,v,i);
 protectFloor(q,v,base);validate(q,v,'Batch 5');
 return {v:q,h};
}
export function applyExtremities(v,h,p,ctx){
 if(v.length!==ctx.extremities.count*3||ctx.base.length!==v.length)throw Error('canonical body shape mismatch');
 let a=applyBatch3(v,h,p,ctx);a=applyBatch4(a.v,a.h,p,ctx);return applyBatch5(a.v,a.h,p,ctx);
}
export function attachNails(v,ctx){
 const base=ctx.base;if(v.length!==base.length)throw Error('body length mismatch');
 const delta=new Float64Array(v.length);for(let i=0;i<v.length;i++)delta[i]=v[i]-base[i];
 let out={};
 for(const [name,{tri,bary,rest}] of Object.entries(ctx.extremities.nails)){
   let a=rest.slice();
   for(let i=0;i<tri.length;i+=3)for(let c=0;c<3;c++){
     a[i+c]+=delta[3*tri[i]+c]*bary[i]+delta[3*tri[i+1]+c]*bary[i+1]+delta[3*tri[i+2]+c]*bary[i+2];
   }out[name]=a;
 }
 return out;
}
