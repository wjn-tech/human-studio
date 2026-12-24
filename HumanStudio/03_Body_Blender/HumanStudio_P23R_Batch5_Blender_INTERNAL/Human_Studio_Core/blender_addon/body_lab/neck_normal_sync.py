"""V2 seam-normal synchronization for independent boundary components.
Geometry is untouched; native face normal consistency was verified separately.
Only connector loop normals are written. Source body/head normals stay unchanged.
"""
import numpy as np
from functools import lru_cache
import json
from pathlib import Path
@lru_cache(maxsize=4)
def _read(path):
 return json.loads(Path(path).read_text())
def _coords(mesh):
 a=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',a);return a.reshape(-1,3).astype(float)
def _normalize(a):
 return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def _seam_normals(mesh,ids):
 i=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',i)
 n=np.empty(len(mesh.loops)*3,np.float32);mesh.corner_normals.foreach_get('vector',n);n=n.reshape(-1,3)
 ids=np.array(ids);pos={int(k):j for j,k in enumerate(ids)}
 selected=np.flatnonzero(np.isin(i,ids));idx=np.array([pos[int(i[j])] for j in selected])
 a=np.zeros((len(ids),3));np.add.at(a,idx,n[selected]);return _normalize(a)
def synchronize(scene,root):
 cfg=_read(str(Path(root)/'canonical/Neck_Interface_V2.json'));map=cfg['mapping']
 b=scene.objects.get('Body Canonical | P2.1 v14 Long Arc Toe Ends')
 h=scene.objects.get('Head Canonical V2 | candidate | source-first')
 c=scene.objects.get(cfg['connector'])
 if not all([b,h,c]):raise ValueError('V2 neck actor missing, normal sync skipped')
 cv=_coords(c.data);bid=np.array(map['body']['connector']);hid=np.array(map['head']['connector'])
 bn=_seam_normals(b.data,map['body']['source']);hn=_seam_normals(h.data,map['head']['source'])
 center=(cv[bid,:2].mean(0)+cv[hid,:2].mean(0))*.5
 a=np.arctan2(cv[:,1]-center[1],cv[:,0]-center[0])
 def interp(ids,nn):
  th=a[ids];order=np.argsort(th);th=th[order];nn=nn[order]
  return np.stack([np.interp(a,th,nn[:,k],period=2*np.pi) for k in range(3)],axis=1)
 z0=cv[bid,2].mean();z1=cv[hid,2].mean();t=np.clip((cv[:,2]-z0)/(z1-z0),0,1)[:,None]
 normal=_normalize(interp(bid,bn)*(1-t)+interp(hid,hn)*t)
 normal[bid]=bn;normal[hid]=hn
 c.data.normals_split_custom_set_from_vertices(normal.tolist()); c.data.update()
 # Numerical verification of assigned actual corner normals (encoding quantizes slightly).
 cb=_seam_normals(c.data,bid);ch=_seam_normals(c.data,hid)
 errors={}
 for k,x,y in [('body',bn,cb),('head',hn,ch)]:
  ang=np.degrees(np.arccos(np.clip((x*y).sum(1),-1,1)));errors[k]={'median_deg':float(np.median(ang)),'max_deg':float(ang.max())}
 return errors
