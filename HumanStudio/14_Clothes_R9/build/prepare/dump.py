import bpy,glob,os,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
N=['knit','qipao_armor','coat','casual','rogue','qipao_flower']
for f,n in zip(sorted(glob.glob('/home/claude/w/cloth_src/*.blend')),N):
    bpy.ops.wm.open_mainfile(filepath=f);o=[x for x in bpy.data.objects if x.type=='MESH'][0];m=o.data;M=np.array(o.matrix_world)
    v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    ls=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('loop_start',ls);lt=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('loop_total',lt);lv=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',lv);uv=np.empty(len(m.loops)*2,np.float32);m.uv_layers[0].data.foreach_get('uv',uv)
    e=np.empty(len(m.edges)*2,np.int32);m.edges.foreach_get('vertices',e);e=e.reshape(-1,2);c,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),len(v))));size=np.bincount(l);rank=np.empty(c,int);rank[np.argsort(-size,kind='stable')]=np.arange(c)
    np.savez('/home/claude/w/cl/'+n+'.npz',v=v,ls=ls,lt=lt,lv=lv,uv=uv.reshape(-1,2),comp=rank[l]);print('Q',n,c)
    for i in bpy.data.images:
        k=next((q for q in('metallic','normal','roughness') if q in i.name),'color');p=f'/home/claude/w/cl/{n}_{k}.png'
        if i.packed_file: open(p,'wb').write(i.packed_file.data)
        else: i.filepath_raw=p;i.file_format='PNG';i.save()
