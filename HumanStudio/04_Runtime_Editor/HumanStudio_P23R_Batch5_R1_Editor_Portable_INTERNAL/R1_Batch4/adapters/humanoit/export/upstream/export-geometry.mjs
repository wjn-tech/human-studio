// Unchanged function slice from pinned Humanoit src/studio/bake.js; MIT, see upstream/LICENSE.
import * as T from 'three'
export function expandAttribute(src,ids){
  const count=src.itemSize
  const out=new src.array.constructor(ids.length*count)
  for(let i=0,d=0;i<ids.length;i++){
    const s=ids[i]*count
    for(let j=0;j<count;j++)out[d++]=src.array[s+j]
  }
  return new T.BufferAttribute(out,count,src.normalized)
}
export function exportGeometry(figure){
  const {body:b,geometry:g}=figure
  const out=new T.BufferGeometry(),map=b.baseIndex
  out.setIndex(new T.BufferAttribute(b.indices.slice(),1))
  out.setAttribute('position',expandAttribute(g.attributes.position,map))
  out.setAttribute('normal',expandAttribute(figure.exportNormals(),map))
  const uv=Float32Array.from(b.nativeOnly?b.uv:b.tileUV??b.uv)
  if(b.tileUV)out.setAttribute('uv1',new T.BufferAttribute(b.uv.slice(),2))
  if(!b.tileUV&&b.engine==='epic')for(let i=0;i<uv.length;i+=2)uv[i]*=.5
  out.setAttribute('uv',new T.BufferAttribute(uv,2))
  return out
}
