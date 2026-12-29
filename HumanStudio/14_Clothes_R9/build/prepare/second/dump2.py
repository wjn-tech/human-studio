"""Second package: the separate parts of every original. python dump2.py FOLDER_WITH_BLEND_FILES (the imported FBX files). Every script of this folder runs in one work folder, order: dump2, weld, suit, place2, sheet2, mend (bow), lower2, conform2, bake3, boot2. Helpers without 2 are one folder up"""
import sys,bpy,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
N={'pilot':'20261229234239_d64b4609','gown':'20261229234358_5cb1670e','bow':'20261230000139_f999f7da'}
for n,f in N.items():
    bpy.ops.wm.open_mainfile(filepath=f'{sys.argv[1]}/{f}.blend');o=[x for x in bpy.data.objects if x.type=='MESH'][0];m=o.data;M=np.array(o.matrix_world)
    v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    ls=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('loop_start',ls);lt=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('loop_total',lt);lv=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',lv);uv=np.empty(len(m.loops)*2,np.float32);m.uv_layers[0].data.foreach_get('uv',uv)
    # points that lie on each other belong together (parts are often split along UV seams)
    from scipy.spatial import cKDTree
    e=np.empty(len(m.edges)*2,np.int32);m.edges.foreach_get('vertices',e);e=e.reshape(-1,2);c,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),len(v))));p=cKDTree(v).query_pairs(1e-6,output_type='ndarray');c2,l2=connected_components(coo_matrix((np.ones(len(e)+len(p)),(np.r_[e[:,0],p[:,0]],np.r_[e[:,1],p[:,1]])),shape=(len(v),len(v))));l=l2;size=np.bincount(l);rank=np.empty(c2,int);rank[np.argsort(-size,kind='stable')]=np.arange(c2);comp=rank[l]
    np.savez(n+'.npz',v=v,ls=ls,lt=lt,lv=lv,uv=uv.reshape(-1,2),comp=comp);print('Q',n,'verts',len(v),'faces',len(ls),'sides',np.bincount(lt)[3:6],'components',c,c2,'doubles',len(p))
    for k in range(min(c2,46)):
        i=comp==k;q=v[i];print('  C%d'%k,i.sum(),q.min(0).round(3).tolist(),q.max(0).round(3).tolist())
    for i in bpy.data.images:
        k=next((q for q in('metallic','normal','roughness') if q in i.name),'color');open(f'{n}_{k}.jpg','wb').write(i.packed_file.data)
