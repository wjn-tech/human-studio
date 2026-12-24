"""Export exact stored ICT default or fitted native geometry as a standalone OBJ, no network."""
import numpy as np
import sys,pathlib
r=pathlib.Path(__file__).resolve().parents[1]
a=np.load(r/'out/ICT_native_topology.npz')
fit=np.load(r/'out/ICT_fit.npz')
state=sys.argv[1] if len(sys.argv)>1 else 'fit'
assert state in ('default','fit')
dest=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else f'ICT_{state}_snapshot.obj')
v=fit[state]*.001
with dest.open('w') as f:
 f.write('# ICT FaceKit Light, MIT. Frozen native topology. Metres, Z up, front -Y.\n')
 for p in v:f.write('v %.9f %.9f %.9f\n'%tuple(p))
 for t in a['uv']:f.write('vt %.9f %.9f\n'%tuple(t))
 k=0
 for n in a['counts']:
  n=int(n);parts=[]
  for i,j in zip(a['flat'][k:k+n],a['uvix'][k:k+n]):
   parts.append(f'{int(i)+1}/{int(j)+1}' if j>=0 else str(int(i)+1))
  f.write('f '+' '.join(parts)+'\n');k+=n
print(dest.resolve())
