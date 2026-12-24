import json,numpy as np,pathlib,hashlib
root=pathlib.Path(__file__).parent;out=root/'out'
def obj(p):
 V=[];F=[];UV=[];U=[];groups=[];g=''
 for line in p.open():
  if line.startswith('v '):V.append(list(map(float,line.split()[1:4])))
  elif line.startswith('vt '):UV.append(list(map(float,line.split()[1:3])))
  elif line.startswith('g '):g=line.split()[1]
  elif line.startswith('f '):
   idx=[x.split('/') for x in line.split()[1:]];F.append([int(i[0])-1 for i in idx]);U.extend([int(i[1])-1 if len(i)>1 and i[1] else -1 for i in idx]);groups.append(g)
 return np.array(V),F,np.array(U),np.array(UV),np.array(groups)
def tris(f):
 return np.array([[p[0],p[i],p[i+1]] for p in f for i in range(1,len(p)-1)],dtype=np.int32)
def save_model(name,b,faces,uvix,uv,groups,Bneg,Bpos,names,low,high,center,fit_tri,additional={}):
 np.savez_compressed(out/f'{name}_native.npz',base=b,counts=np.array(list(map(len,faces))),flat=np.concatenate(faces),uvix=uvix,uv=uv,groups=groups,negative=Bneg,positive=Bpos,names=names,low=low,high=high,origin=center,fit_tri=fit_tri,**additional)
# Native MakeHuman base, adult female macro at average mix. Data unit decimeter. Fixed macro factors (no mixing across identity categories except native adult blend).
p=root/'vendor/MH/makehuman/data';v,f,ui,uv,gr=obj(p/'3dobjs/base.obj')
def delta(rel):
 dd=np.zeros_like(v)
 a=np.loadtxt(p/'targets'/rel)
 if a.size: a=np.atleast_2d(a); dd[a[:,0].astype(int)]=a[:,1:4]
 return dd
base=v+sum(delta('macrodetails/'+r+'-female-young.target')/3 for r in ['african','asian','caucasian'])
conv=lambda x:x[..., [0,2,1]]*np.array([100,-100,100])
base=conv(base);center=np.array([0,-132,667]);base-=center
registry=[];names=[];dn=[];dp=[];low=[];high=[]
mod=json.load(open(p/'modifiers/modeling_modifiers.json'))
for group in mod:
 g=group['group']
 if g not in ('head','forehead','eyebrows','eyes','nose','mouth','chin','cheek'):continue
 for m in group['modifiers']:
  t=m['target'];mn=m.get('min');mx=m.get('max')
  # lock head translation (global pose) and eye/cheek unilateral controls to sym.
  if t.startswith('l-') or t=='head-trans' or t in ['nose-trans','mouth-trans'] and mn=='in':continue
  sides=[t,t.replace('r-','l-',1)] if t.startswith('r-') else [t]
  nm=t.replace('r-','')+(':'+mn+'|'+mx if mn else '')
  nfiles=[f'{g}/{s}-{mn}.target' for s in sides] if mn else []
  pfiles=[f'{g}/{s}-{mx}.target' for s in sides] if mn else [f'{g}/{s}.target' for s in sides]
  if not all((p/'targets'/a).exists() for a in nfiles+pfiles):continue
  dn.append(conv(sum((delta(x) for x in nfiles),np.zeros_like(v))))
  dp.append(conv(sum(delta(x) for x in pfiles)))
  names.append(nm);low.append(-1 if mn else 0);high.append(1)
  registry.append({'name':nm,'original_min':low[-1],'original_max':1,'negative':nfiles,'positive':pfiles})
tri=tris([q for q,g in zip(f,gr) if g=='body' and base[q,2].min()>-91])
save_model('MH',base,f,ui,uv,gr,np.array(dn,dtype=np.float32),np.array(dp,dtype=np.float32),names,low,high,center,tri)
json.dump(registry,open(out/'MH_native_registry.json','w'),indent=2)
print('MH',len(v),len(f),len(names),len(tri),flush=True)
# ICT native neutral and identity shapes only. Preserve UV and all original polygons.
p=root/'vendor/ICT/FaceXModel';v,f,ui,uv,gr=obj(p/'generic_neutral_mesh.obj')
paths=sorted(p.glob('identity[0-9][0-9][0-9].obj'))
conv2=lambda x:x[..., [0,2,1]]*np.array([10,-10,10])
b=conv2(v)
lm=np.array([1225,1888,1052,367,1719,1722,2199,1447,966,3661,4390,3927,3924,2608,3272,4088,3443,268,493,1914,2044,1401,3615,4240,4114,2734,2509,978,4527,4942,4857,1140,2075,1147,4269,3360,1507,1542,1537,1528,1518,1511,3742,3751,3756,3721,3725,3732,5708,5695,2081,0,4275,6200,6213,6346,6461,5518,5957,5841,5702,5711,5533,6216,6207,6470,5517,5966])
center=b[lm[[39,42]]].mean(0)
D=[]
for pp in paths:
 z,ff,_,_,_=obj(pp);assert ff==f
 D.append(conv2(z-v).astype(np.float32))
D=np.array(D)
save_model('ICT',b-center,f,ui,uv,gr,-D,D,[z.stem for z in paths],[-3]*len(paths),[3]*len(paths),center,tris(f[:9230]),{'lm':lm})
print('ICT',len(b),len(f),len(paths),flush=True)
