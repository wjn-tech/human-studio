"""Read-only P2.2 bridge. Runtime outputs art metadata and geometry carriers, never deformation."""
from pathlib import Path
from dataclasses import dataclass
from types import MappingProxyType
import hashlib, json
import numpy as np

def digest(a, dtype='<f4'):
 return hashlib.sha256(np.ascontiguousarray(a,dtype=dtype).tobytes()).hexdigest()

def ro(a):
 a.setflags(write=False)
 return a

def faceareas(a,t):
 q=a[t]
 return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5

@dataclass(frozen=True)
class TissueSnapshot:
 positions_m: object
 fields: object
 area_ratio_by_region: object
 topology: object
 proxy_enabled: bool = False

class TissueLayout:
 def __init__(self, bundle, canonical_npz):
  p=Path(bundle)
  self.spec=json.loads((p/'Soft_Tissue_Spec.json').read_text())
  self.registry=json.loads((p/'Tissue_Parameter_Registry.json').read_text())
  if self.spec['schema_version'].split('.')[0]!='1':raise ValueError('unsupported tissue schema')
  f=p/'Tissue_Region_Maps.npz'
  if hashlib.sha256(f.read_bytes()).hexdigest()!=self.spec['maps']['archive_sha256']:raise ValueError('bad tissue map bundle')
  if hashlib.sha256((p/'Tissue_Topology_Indices.npz').read_bytes()).hexdigest()!=self.spec['maps']['index_archive_sha256']:raise ValueError('bad tissue index bundle')
  self.topology=MappingProxyType({n:m['topology_sha256'] for n,m in self.spec['meshes'].items()})
  self.rest={};self.fields={};self.tri={};self.rest_area={};self.tri_regions={};self.rim={}
  with np.load(canonical_npz,allow_pickle=False) as d, np.load(f,allow_pickle=False) as maps, np.load(p/'Tissue_Topology_Indices.npz',allow_pickle=False) as ind:
   for n,s in self.spec['meshes'].items():
    v=d['v' if n=='body' else 'head_v']
    if v.shape!=(s['vertex_count'],3) or digest(v)!=s['canonical_points_sha256']:raise ValueError(f'{n}: wrong neutral vertex layout')
    self.rest[n]=ro(v.astype(np.float64))
    self.tri[n]=ro(ind[n].astype(np.int32)); self.rim[n]=ro(ind[n+'_rim'].astype(np.int32))
    if n=='body':
     h=hashlib.sha256(np.asarray(d['counts'],dtype='<i4').tobytes()+np.asarray(d['flat'],dtype='<i4').tobytes()).hexdigest()
     if h!=self.topology[n] or not np.array_equal(self.tri[n],d['tri']):raise ValueError('body topology differs')
    t=self.tri[n]
    if t.shape!=(s['triangle_count'],3) or np.any(t<0) or np.any(t>=len(v)) or digest(t,'<i4')!=s['triangles_sha256']:raise ValueError(f'{n}: unknown triangle layout')
    self.fields[n]={k.split('__',1)[1]:ro(maps[k]) for k in maps.files if k.startswith(n+'__')}
    if not all(a.shape==(len(v),) and a.dtype==np.float32 and np.isfinite(a).all() and a.min()>=0 and a.max()<=1 for a in self.fields[n].values()):raise ValueError('invalid map arrays')
    self.rest_area[n]=faceareas(self.rest[n],t)
    self.tri_regions[n]={z:self.fields[n][z][t].mean(1)*self.rest_area[n] for z in self.spec['maps']['region_fields']}

 def evaluate_p22(self, model, sliders=None, response_gain=None):
  """Use your live Body Lab Model; measure metadata without writing back to it."""
  if digest(model.base)!=self.spec['meshes']['body']['canonical_points_sha256']:
   raise ValueError('Body Lab neutral model differs')
  v,dz=model.deform(sliders)
  frame={'body':v,'head':self.rest['head']+[0.,0.,dz]}
  return self.evaluate(frame,self.topology,response_gain)

 def evaluate(self, points_m, topology_ids, response_gain=None):
  """Verified ordered arrays, metres in a common canonical/character-local frame (same both parts)."""
  if dict(topology_ids)!=dict(self.topology):raise ValueError('topology identity mismatch')
  mapping={};diagnostic={};out={}
  gain=dict(self.registry['response']['gains'])
  if response_gain is not None:
   if set(response_gain)-set(gain):raise ValueError('unknown gain key')
   for k,g in response_gain.items():
    if not np.isfinite(g) or abs(g)>1:raise ValueError('gain outside [-1,1]')
    gain[k]=float(g)
  lo,hi=self.registry['response']['raw_stretch_allowed']
  for n,ref in self.rest.items():
   v=np.array(points_m[n],dtype=np.float64,copy=True)
   if v.shape!=ref.shape or not np.isfinite(v).all():raise ValueError(f'{n}: invalid points')
   out[n]=ro(v)
   b=self.fields[n];r={};acc=np.zeros(len(v));norm=np.zeros(len(v));lim=1.-b['interface_pin']
   ar=faceareas(v,self.tri[n])/np.maximum(self.rest_area[n],1.e-13)
   for name,a in self.tri_regions[n].items():
    den=a.sum()
    ratio=float(np.dot(np.clip(ar,lo,hi),a)/den) if den>1.e-9 else 1.
    if abs(ratio-1.)<5.e-7:ratio=1.
    r[name]=ratio
    acc+=(ratio-1.)*b[name]
    norm+=b[name]
   # Smooth material weights normalized with a lower bound of one: preserve falloff.
   response=acc/(.5+norm)*lim
   fields=dict(b)
   for name,g in gain.items():
    if not response.any():continue
    # Keep support smooth and derivative continuous without clamp at extrema.
    old=b[name]
    fields[name]=ro((old+g*response*old*(1.-old)).astype('<f4'))
   mapping[n]=MappingProxyType(fields);diagnostic[n]=MappingProxyType(r)
  if np.max(np.linalg.norm(out['body'][self.rim['body']]-out['head'][self.rim['head']],axis=1))>2.5e-5:
   raise ValueError('head/body geometry changed phase or no longer shares the expected seam')
  return TissueSnapshot(MappingProxyType(out),MappingProxyType(mapping),MappingProxyType(diagnostic),self.topology)

 def write_snapshot_maps(self, snapshot, dest):
  """Explicit export for the debug UI. No canonical file or geometry is changed."""
  p=Path(dest)
  if p.name=='Tissue_Region_Maps.npz':
   raise ValueError('use a distinct filename for a morph-state snapshot')
  np.savez_compressed(p,**{f'{n}__{z}':a for n,b in snapshot.fields.items() for z,a in b.items()})
