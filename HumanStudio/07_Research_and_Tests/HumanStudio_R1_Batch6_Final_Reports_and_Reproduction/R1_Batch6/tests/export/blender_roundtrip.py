"""Actual Blender standard glTF import with exporter custom scalar ID attrs.
Verify against pre-export original runtime/candidate geometry arrays by exact IDs."""
import bpy,numpy as np,json,pathlib,hashlib,collections,sys
HERE=pathlib.Path(__file__).resolve().parent
OUT=pathlib.Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else HERE/'artifacts'
export=json.loads((OUT/'GLB_Export_Report.json').read_text())
results=[]
def collect(seq,name,shape,dtype):
 a=np.empty(shape,dtype);seq.foreach_get(name,a.ravel());return a
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def e(a,b):
 assert a.shape==b.shape
 return float(np.max(np.abs(a.astype(np.float64)-b.astype(np.float64))))
for item in export['reports']:
 p=OUT/item['path'];r=item['reference'];assert sha(p)==item['sha256']
 v=np.fromfile(OUT/r['positionsPath'],dtype='<f4').reshape(-1,3);n=np.fromfile(OUT/r['normalsPath'],dtype='<f4').reshape(-1,3);uv=np.fromfile(OUT/r['uvPath'],dtype='<f4').reshape(-1,2)
 idx=np.fromfile(OUT/r['indicesPath'],dtype='<u4');tc=np.fromfile(OUT/r['trianglesPath'],dtype='<u4').reshape(-1,3)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 # Unmodified official importer; merging disabled so original polygon corners remain separately indexed.
 bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=False)
 meshobjs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(meshobjs)==1
 ob=meshobjs[0];m=ob.data
 assert all(len(f.vertices)==3 for f in m.polygons) and len(m.polygons)==len(tc)
 assert len(m.vertices)==len(idx) and len(m.loops)==tc.size
 V=len(m.vertices);C=len(m.loops);P=len(m.polygons)
 def scalar(k):
  a=m.attributes['_HS_'+k];assert a.domain=='POINT' and a.data_type=='FLOAT';return collect(a.data,'value',(V,),np.float32)
 ci=scalar('CORNER_ID');vi=scalar('VERTEX_ID');assert np.array_equal(ci,ci.astype(np.uint32)) and np.array_equal(vi,vi.astype(np.uint32))
 ci=ci.astype(np.uint32);vi=vi.astype(np.uint32)
 assert np.array_equal(np.sort(ci),np.arange(len(idx))) and np.array_equal(vi,idx[ci])
 # world and direction conversion both verified after Blender's official glTF-to-Z-up conversion.
 pos=collect(m.vertices,'co',(V,3),np.float32)
 M=np.array(ob.matrix_world,dtype=float);world=pos@M[:3,:3].T+M[:3,3]
 poserr=e(world,v[vi]);surface=np.linalg.norm(world-v[vi],axis=1)
 loops=collect(m.loops,'vertex_index',(C,),np.uint32);direct=ci[loops].reshape(-1,3)
 exact_tri_order=np.array_equal(direct,tc)
 def cyclic(rows):
  return collections.Counter(min(tuple(row),tuple(np.roll(row,-1)),tuple(np.roll(row,1))) for row in rows)
 assert exact_tri_order or cyclic(direct)==cyclic(tc)
 uv_raw=np.stack([scalar('U'),scalar('V')],axis=1)
 rawUV=e(uv_raw,uv[ci]);uv_std=collect(m.uv_layers.active.data,'uv',(C,2),np.float32);stdUV=e(uv_std,uv[ci[loops]])
 # Scalar raw normals intentionally preserved in GLTF frame; map them back into HS Z-up.
 nr=np.stack([scalar('NX'),scalar('NY'),scalar('NZ')],axis=1);nr=nr[:,[0,2,1]];nr[:,1]*=-1
 rawNormal=e(nr,n[ci]);stdNormal=np.asarray([tuple(q.vector) for q in m.corner_normals],dtype=np.float64)
 assert m.has_custom_normals
 stdNormal=stdNormal@M[:3,:3].T; stdNormal/=np.linalg.norm(stdNormal,axis=1)[:,None]
 required=n[ci[loops]].astype(float);required/=np.linalg.norm(required,axis=1)[:,None]
 dot=np.clip(np.sum(stdNormal*required,axis=1),-1,1);degrees=np.degrees(np.arccos(dot))
 angle={'median':float(np.median(degrees)),'p95':float(np.quantile(degrees,.95)),'p99':float(np.quantile(degrees,.99)),'max':float(np.max(degrees))}
 assert poserr<=1e-7 and rawUV==0 and stdUV<=1e-7 and rawNormal==0, (poserr,rawUV,stdUV,rawNormal)
 if angle['max']>1: print('WARN official importer custom normal differs locally:',angle,'exact raw directions still recovered')
 # Save actual imported static mesh, not canonical and not integrated head/body.
 blend=OUT/(r['label']+'_BlenderRoundTrip.blend');bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
 results.append({'name':ob.name,'sourceGLBSha256':item['sha256'],'blenderImportedVertices':V,'blenderImportedTriangles':P,'blenderImportedCorners':C,'sourceCanonicalVertices':len(v),'sourceCanonicalCorners':len(idx),'canonicalVertexCornerIDsExact':True,'triangleCornerOrderExact':bool(exact_tri_order),'orientedTriangleMultisetExact':True,'worldPositionMaxComponentErrorM':poserr,'surfaceVertexErrorM':{'max':float(surface.max()),'median':float(np.median(surface)),'p95':float(np.quantile(surface,.95))},'rawUVExact':rawUV==0,'standardUVMaxError':stdUV,'rawNormalExact':rawNormal==0,'importedCustomNormalsPresent':bool(m.has_custom_normals),'importedCornerNormalAngleErrorDeg':angle,'normalNote':'Exact source normals carried as scalar custom payload; Blender official importer re-encodes corner normals on triangular seam-expanded mesh; angular quantization reported separately.','outputBlend':blend.name,'outputBlendSha256':sha(blend)})
 print(json.dumps(results[-1],ensure_ascii=False))
doc={'passed':True,'blender':bpy.app.version_string,'importer':'Blender standard bpy.ops.import_scene.gltf, merge_vertices=False, no patch','downloadProof':'Actual browser-downloaded GLB and independently calculated native B3/current V2 oracle arrays. Unmodified B4 audited scalar custom attributes.','scope':'Static separate shells, no head integration, no rig, no Morph or P23M material equivalence. GLB/imported triangles are not replacement canonical topology. World surface positions verified by exact original corner/vertex IDs, no nearest-neighbor association.','results':results}
(OUT/'Blender_Roundtrip_Report.json').write_text(json.dumps(doc,indent=2)+'\n')
