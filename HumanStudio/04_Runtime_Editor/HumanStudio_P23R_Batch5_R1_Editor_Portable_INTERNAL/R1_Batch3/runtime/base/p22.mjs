// Exact ordered source port of deformation/engine_p22.py, bust_sculpt.py,
// correctives/engine.py. The invariant authored fields are source exports,
// not endpoint estimates; the nonlinear evaluator executes natively in JS.
export const P22_IDS=Object.freeze(['height','shoulder_width','rib_width','rib_depth','bust_volume','waist','pelvis_width','glute_volume','leg_length','arm_length','thigh_circ','calf_circ']);
const DATA_PREFIX='runtime/base/data/';
function bytes(value) {
    if(value instanceof ArrayBuffer)return new Uint8Array(value);
    if(ArrayBuffer.isView(value))return new Uint8Array(value.buffer,value.byteOffset,value.byteLength);
    throw Error('P22 invariant reader must return bytes');
}
async function hash(b) {
    if(!globalThis.crypto?.subtle) throw Error('P22 field verification requires Web Crypto');
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
}
export async function loadBase(readBinary,readJSON,prefix=DATA_PREFIX) {
    if(!readJSON)readJSON=async(path)=>JSON.parse(new TextDecoder().decode(bytes(await readBinary(path))));
    const m=await readJSON(prefix+'fields.json');
    if(m.format!=='humanstudio.p22.invariant-fields'||m.version!=='1.0.0'||m.unit!=='m'||m.ids.join('|')!==P22_IDS.join('|'))throw Error('Unexpected P22 invariant manifest');
    const b=bytes(await readBinary(prefix+'fields.bin'));
    if(b.byteLength!==m.binary.bytes||await hash(b)!==m.binary.sha256)throw Error('P22 invariant field checksum mismatch');
    const result={meta:m};
    for(const [name,r] of Object.entries(m.arrays)){
        if(!Number.isSafeInteger(r.offset)||!Number.isSafeInteger(r.bytes)||r.offset<0||r.bytes<0||r.offset+r.bytes>b.byteLength)throw Error('Invalid field bounds: '+name);
        const data=b.subarray(r.offset,r.offset+r.bytes);
        if(await hash(data)!==r.sha256)throw Error('Invalid field hash '+name);
        const width=r.dtype==='u32le'?4:r.dtype==='f64le'?8:0;
        if(!width||data.length!==r.count*width)throw Error('Invalid field dtype/count '+name);
        const a=r.dtype==='u32le'?new Uint32Array(r.count):new Float64Array(r.count);
        const v=new DataView(data.buffer,data.byteOffset,data.byteLength);
        for(let i=0;i<a.length;i++)a[i]=r.dtype==='u32le'?v.getUint32(i*4,true):v.getFloat64(i*8,true);
        if(r.dtype==='f64le'&&!a.every(Number.isFinite))throw Error('Non-finite field '+name);
        result[name]=a;
    }
    const n=m.vertexCount,k=n*3;
    const sized={base:k,fields:k*P22_IDS.length,bustMinus:k,bustPlus:k,bustWeight:n,waistWeight:n,pelvisWeight:n,thighWeight:n,shoulderWeight:n,tanh055:n,tanh075:n};
    for(const [name,count] of Object.entries(sized))if(result[name]?.length!==count)throw Error('Unexpected P22 array size '+name);
    if(!result.bodyRim||result.bodyRim.some(x=>x>=n))throw Error('Invalid P22 rim array');
    result.ids=P22_IDS;result.amplitude=m.heightAmplitude;result.params=m.params;result.headTop=m.headTop;
    return result;
}
export const loadBaseFields=loadBase;
export function evaluateBase(values={},ctx) {
    const source=ctx?.baseFields??ctx;
    if(!source?.base||!source.fields)throw Error('P22 source fields required');
    const base=source.base, n=base.length, v=new Float64Array(n), d=new Float64Array(n);
    const u=P22_IDS.map(k=>{const a=values[k]??0;if(typeof a!=='number'||!Number.isFinite(a)||a < -1-1e-10||a > 1+1e-10)throw Error('P22 parameter outside [-1,1] '+k);return Math.min(1,Math.max(-1,a));});
    if(!u.some(x=>x!==0))return {v:new Float64Array(base),h:0};
    // np.einsum('n,nij->ij',a,_fields) in source registry order.
    for(let k=0;k<u.length;k++){
        const off=k*n,a=u[k];
        // Include zero products to preserve the explicit summation contract.
        for(let i=0;i<n;i++)d[i]+=a*source.fields[off+i];
    }
    // Independent signed endpoints and C1 shared tangent; this is not
    // +/- slider linear interpolation. Reproduce expression evaluation order.
    const bust=u[4], abs=Math.abs(bust), squared=abs*abs, t=bust*(1-abs);
    const endpoint=bust<0?source.bustMinus:source.bustPlus;
    for(let i=0;i<n;i++){
        const tangent=(source.bustPlus[i]-source.bustMinus[i])*.5;
        d[i]+=squared*endpoint[i]+t*tangent;
    }
    // Same-direction and opposing overlap correctives.
    const a=Math.max(0,u[2])*Math.max(0,u[4]);
    const b=Math.max(0,u[6])*Math.max(0,-u[5]);
    const c=Math.max(0,u[8])*Math.max(0,u[10]);
    const e=Math.max(0,u[1])*Math.max(0,u[9]);
    if(a)for(let i=0;i<n/3;i++)d[3*i]-=.0027*a*source.bustWeight[i]*source.tanh055[i];
    if(b)for(let i=0;i<n/3;i++)d[3*i]+=.0025*b*source.tanh075[i]*source.waistWeight[i]*source.pelvisWeight[i];
    if(c)for(let i=0;i<n/3;i++)d[3*i]-=.0030*c*source.thighWeight[i]*source.tanh055[i];
    if(e)for(let i=0;i<n/3;i++)d[3*i]-=.0021*e*source.shoulderWeight[i]*source.tanh075[i];
    const h=u[0]*source.amplitude;
    for(const i of source.bodyRim){d[3*i]=0;d[3*i+1]=0;d[3*i+2]=h;}
    for(let i=0;i<n;i++)v[i]=base[i]+d[i];
    return {v,h};
}
