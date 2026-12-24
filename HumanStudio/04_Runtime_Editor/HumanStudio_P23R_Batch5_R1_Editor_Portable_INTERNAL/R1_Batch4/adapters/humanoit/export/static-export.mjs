/** Independent Human Studio geometry-only adapter.
 * Actual upstream two exported function bodies are byte-identical with pinned MIT source.
 * Polygon corner expansion prevents welding across custom split normals or UV seams.
 * Canonical IDs are float32 exact integers (counts are <2^24) for glTF custom attributes.
 */
import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {exportGeometry} from './upstream/export-geometry.mjs';
function requireTrue(x,m){if(!x)throw Error(m)}
export function makeStaticGeometry({positions,faceCounts,cornerIndices,triangleCorners,uv,cornerNormals}){
 const C=cornerIndices.length,N=positions.length/3;
 requireTrue(Number.isInteger(N)&&Number.isInteger(C)&&N<2**24&&C<2**24,'canonical identifiers not exactly representable');
 requireTrue(faceCounts.reduce((a,b)=>a+b,0)===C&&uv.length===2*C&&cornerNormals.length===3*C&&triangleCorners.length%3===0,'invalid geometry domains');
 requireTrue(cornerIndices.every(x=>x<N)&&triangleCorners.every(x=>x<C),'invalid index');
 requireTrue([...positions,...uv,...cornerNormals].every(Number.isFinite),'non-finite geometry');
 const position=new Float32Array(3*C),normal=new Float32Array(3*C),map=Uint32Array.from({length:C},(_,i)=>i),vertexId=new Float32Array(cornerIndices),cornerId=new Float32Array(map);
 for(let i=0;i<C;i++){
   const ix=3*cornerIndices[i],j=3*i;
   // glTF Y-up, -Z back: right-handed rotation, winding unchanged.
   position[j]=positions[ix];position[j+1]=positions[ix+2];position[j+2]=-positions[ix+1];
   normal[j]=cornerNormals[j];normal[j+1]=cornerNormals[j+2];normal[j+2]=-cornerNormals[j+1];
 }
 const src=new T.BufferGeometry();src.setAttribute('position',new T.BufferAttribute(position,3));src.setAttribute('normal',new T.BufferAttribute(normal,3));
 const figure={body:{baseIndex:map,indices:triangleCorners,uv,nativeOnly:true},geometry:src,exportNormals:()=>src.getAttribute('normal')};
 const out=exportGeometry(figure);
 requireTrue(out.getAttribute('uv').array.every((x,i)=>x===uv[i]),'upstream UV changed');
 const sourceUV=out.getAttribute('uv').array,rawUV=new Float32Array(sourceUV);
 // Blender uses v-up; glTF uses v-down. Preserve exact unmodified UV in custom attribute
 // as well as standard v-inverted texture coordinates for interoperability.
 for(let i=1;i<sourceUV.length;i+=2)sourceUV[i]=1-sourceUV[i];
 out.setAttribute('HS_VERTEX_ID',new T.BufferAttribute(vertexId,1));
 out.setAttribute('HS_CORNER_ID',new T.BufferAttribute(cornerId,1));
 // Blender 4.3.2 importer has a custom VEC2/VEC3 concatenate bug; scalar fields are lossless and portable.
 for(const [k,a,size,component] of [['HS_U',rawUV,2,0],['HS_V',rawUV,2,1],['HS_NX',normal,3,0],['HS_NY',normal,3,1],['HS_NZ',normal,3,2]])out.setAttribute(k,new T.BufferAttribute(Float32Array.from({length:C},(_,i)=>a[i*size+component]),1));
 return out;
}
export async function staticGLB(geometry,metadata){
 requireTrue(T.REVISION==='181','requires pinned Three r181');
 const scene=new T.Scene();scene.name='Human Studio R1 B4 INTERNAL static geometry';
 const mesh=new T.Mesh(geometry,new T.MeshStandardMaterial({name:'Preview clay; no P23M equivalence',color:0xadb2ba,roughness:0.85,metalness:0}));
 mesh.name=metadata.previewLabel;mesh.userData={...metadata,distributionPolicy:'internal-only',exportScope:'static geometry; canonical source unchanged; no skinning, animation, morphs or material equivalence'};
 scene.add(mesh);
 // Node execution shim, only binary Blob→ArrayBuffer operation used in actual GLTFExporter.
 if(!globalThis.FileReader)globalThis.FileReader=class{
  readAsArrayBuffer(blob){blob.arrayBuffer().then(x=>{this.result=x;this.onloadend?.();},e=>this.onerror?.(e));}
 };
 const result=await new GLTFExporter().parseAsync(scene,{binary:true,trs:false,onlyVisible:true});
 if(!(result instanceof ArrayBuffer))throw Error('GLB exporter did not return binary buffer');
 return result;
}
