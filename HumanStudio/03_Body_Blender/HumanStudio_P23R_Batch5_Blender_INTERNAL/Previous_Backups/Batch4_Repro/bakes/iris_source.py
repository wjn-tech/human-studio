"""Front geometric reprojection of original packed through original UV, internal only."""
import bpy,numpy as np,struct,zlib,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
o=next(o for o in bpy.data.objects if o.name.startswith('Head Art Master V2'))
m=o.data;m.calc_loop_triangles()
v=np.array([o.matrix_world@p.co for p in m.vertices]); f=[t.vertices[:] for t in m.loop_triangles]; l=np.array([t.loops[:] for t in m.loop_triangles]); uv=np.array([a.uv[:] for a in m.uv_layers.active.data])
b=BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
mat=m.materials[0];nt=next(k for k in mat.node_tree.nodes if k.type=='BSDF_PRINCIPLED');im=nt.inputs['Base Color'].links[0].from_node.image
im.scale(4096,4096);W,H=im.size
C=np.empty(W*H*4,np.float32);im.pixels.foreach_get(C);C=C.reshape(H,W,4)
N=320;arr=np.zeros((160,N,3),dtype=np.uint8)
for j,z in enumerate(np.linspace(1.625,1.579,160)):
 for k,x in enumerate(np.linspace(-.064,.064,N)):
  p,n,i,d=b.ray_cast(Vector((x,-.25,z)),Vector((0,1,0)),.3)
  if i is None: continue
  T=v[f[i],:]; B=np.linalg.lstsq((T[1:]-T[0]).T,np.asarray(p)-T[0],rcond=None)[0];u,w=np.array([1-B.sum(),*B])@uv[l[i]]
  rgb=C[round(w*(H-1)),round(u*(W-1)),:3]
  arr[j,k]=np.clip(np.where(rgb<.0031308,12.92*rgb,1.055*np.maximum(rgb,0.)**(1/2.4)-.055)*255,0,255)
def chunk(n,d):return struct.pack('>I',len(d))+n+d+struct.pack('>I',zlib.crc32(n+d))
Path('P23R_B4/bakes/Eye_Source_Internal.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,160,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in arr)))+chunk(b'IEND',b''))
