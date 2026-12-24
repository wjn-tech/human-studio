/** Independent modular assembly facade. R1 B4 only. It never welds or modifies canonical geometry.
 * Authoritative deformation stays in R1 B3. V2 attachment and face materials are not approved.
 */
import {createNeckInterface} from './neck.mjs';
const requireThat=(ok,msg)=>{if(!ok)throw Error(msg);};
const equal=(a,b)=>!!a&&!!b&&a.length===b.length&&a.every((x,i)=>x===b[i]);
const finite=a=>a.every(Number.isFinite);
const snapshotCopy=x=>structuredClone(x);
const meshWithMeta=(m,d)=>({...m,topology:d.topology,meta:{topology:d.topology}});
function geometryComponent(mesh,positionOverride,normalOverride,cornerNormalOverride,includeSourceNormals=true){
 return {
 positions:positionOverride?.slice()??mesh.positions.slice(),
 vertexCount:mesh.vertexCount,faceCount:mesh.faceCount,cornerCount:mesh.cornerCount,signature:mesh.signature,
 faceCounts:mesh.faceCounts.slice(),cornerIndices:mesh.cornerIndices.slice(),triangles:mesh.triangles.slice(),triangleCorners:mesh.triangleCorners?.slice(),uv:mesh.uv?.slice(),
 normals:normalOverride?.slice()??(includeSourceNormals?mesh.normals?.slice():undefined),cornerNormals:cornerNormalOverride?.slice()??(includeSourceNormals?mesh.cornerNormals?.slice():undefined),
 };
}
export async function createCharacterAssembly({catalog,bodyRuntime,slots={},mode='preview'}){
 requireThat(catalog&&bodyRuntime,'Verified asset catalog and authoritative B3 runtime required');
 requireThat(mode==='preview'||mode==='internal','Commercial/production and integrated mode not cleared');
 let registration=catalog.resolveSlots(slots,{mode});
 const bId=registration.slots.body.id,hId=registration.slots.head.id;
 const bm=catalog.mesh(bId),hm=catalog.mesh(hId),bd=catalog.describe(bId),hd=catalog.describe(hId),canonical=bodyRuntime.canonical();
 requireThat(bm.signature===canonical.topology.signature&&equal(bm.positions,canonical.v)&&equal(bm.faceCounts,canonical.faceCounts)&&equal(bm.cornerIndices,canonical.cornerIndices)&&equal(bm.triangles,canonical.triangles)&&equal(bm.triangleCorners,canonical.triangleCorners)&&equal(bm.uv,canonical.uv),'Body runtime/verified asset mismatch');
 const nailsSource=catalog.meshes('body.nails.v14');
 const neckDescriptor=catalog.json('neck.interface.v2','metadata');
 const neck=await createNeckInterface({body:meshWithMeta(bm,bd),head:meshWithMeta(hm,hd),descriptor:neckDescriptor});
 const neutral=bodyRuntime.evaluate({},{nails:true,normals:true});requireThat(Object.keys(neutral.nails).length===nailsSource.size,'Nail component count mismatch');
 for(const [id,m] of nailsSource){requireThat(equal(m.positions,neutral.nails[id]),'Neutral nail source and carrier mismatch: '+id);}
 function snapshot(){return snapshotCopy(registration);}
 function replaceSlot(slot,id){const next=catalog.replaceSlot(registration,slot,id);requireThat(next.slots.body.id===bId&&next.slots.head.id===hId,'A canonical replacement requires a new validated runtime, not live mutation');registration=next;return snapshot();}
 function evaluate(sliders={},options={}){
   const includeNormals=options.normals===true;
   const pose=bodyRuntime.evaluate(sliders,{nails:!!registration.slots.nails.id,normals:includeNormals,measurements:options.measurements===true});
   requireThat(pose.topologySignature===bm.signature&&finite(pose.v),'Invalid authoritative pose');
   const diagnostic=neck.sync(pose);
   requireThat(diagnostic.headWorldPositions&&diagnostic.headWorldPositions.length===hm.positions.length&&finite(diagnostic.headWorldPositions),'Invalid preview transform');
   const components={
     body:{id:bId,role:'frozen-body-authoritative',canonical:true,geometry:geometryComponent(bm,pose.v,pose.normals,pose.cornerNormals,false),normalUpdate:includeNormals?'B3 high-accuracy recreated custom corner normals':'not requested; no stale posed normals returned'},
     head:{id:hId,role:'V2 provisional independent preview',canonicalTopologyCandidate:true,localGeometry:geometryComponent(hm),worldPositions:diagnostic.headWorldPositions.slice(),worldTransform:snapshotCopy(diagnostic.transform),attached:false},
     nails:{id:registration.slots.nails.id,role:'B3 barycentric attached to existing body only',components:[]},
     eyeL:null,eyeR:null,oral:null,hair:null,clothing:null,
   };
   if(registration.slots.nails.id){for(const [id,m] of nailsSource){requireThat(finite(pose.nails[id])&&pose.nails[id].length===m.positions.length,'Nail carrier invalid: '+id);components.nails.components.push({id,geometry:geometryComponent(m,pose.nails[id],null,null,equal(m.positions,pose.nails[id])),normalUpdate:equal(m.positions,pose.nails[id])?'neutral source normals':'not updated; deformed nail normals require renderer adapter/validation'});}}
   // These are references only. Source P23M shader graphs/UDIM data not automatically converted.
   const materials={bodyMaterial:registration.slots.bodyMaterial.id,bodyTextures:registration.slots.bodyTextures.id,headMaterial:null,continuity:{status:'deferred',requires:['V2 UV material acceptance','new identity normal/displacement bake','source rights clearance'],noOldFaceMapAssigned:true}};
   return {registration:snapshot(),components,headOffsetLegacyM:pose.h,neck:diagnostic,materials,measurements:pose.measurements??null,joined:false,productionReady:false,scope:'independent preview; eye/oral/neck V2 art adapter unapproved; no weld, no proprietary runtime'};
 }
 return Object.freeze({snapshot,replaceSlot,evaluate,bodyRuntime,neck,catalog});
}
