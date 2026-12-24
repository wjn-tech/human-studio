"""First-party game-export option: periodic micro maps computed from analytic fields, never scan data.
Not used to generate the visual-review render or edit canonical geometry.
"""
from pathlib import Path
import json, numpy as np
from PIL import Image
P=Path(__file__).resolve().parents[1]
D=P/'staging'/'micro_tiles';D.mkdir(exist_ok=True,parents=True)
N=2048;MM=56.;pitch=MM/N
xx,yy=np.meshgrid(np.arange(N)/N,np.arange(N)/N,sparse=True)
manifest=[]
for j,(name,spacing,height,radius,ridge) in enumerate([
 ('Face',.44,.017,.061,False),('Body',.53,.021,.074,False),('PalmSole',.70,.016,.066,True)
]):
 rng=np.random.default_rng(58129+j)
 # Periodic unequal cell sizes/centers without a visible Voronoi image.
 h=np.zeros((N,N),np.float32)
 n=int(MM/spacing)
 for Y in range(n):
  for X in range(n):
   cx=(X+rng.uniform(-.54,1.54))/n*N; cy=(Y+rng.uniform(-.54,1.54))/n*N
   R=radius/pitch*rng.uniform(.60,1.56)
   rx=int(np.ceil(3.5*R))
   xs=np.arange(int(cx)-rx,int(cx)+rx+1);ys=np.arange(int(cy)-rx,int(cy)+rx+1)
   X0=(xs[None,:]-cx)/R;Y0=(ys[:,None]-cy)/R
   h[np.ix_(ys%N,xs%N)]-=np.float32(height*rng.uniform(.23,1.55))*np.exp(-.5*(X0*X0+Y0*Y0*rng.uniform(.7,1.75)))
 h+=.0015*np.sin(2*np.pi*(67*xx+19*yy+.25*np.sin(2*np.pi*9*yy))) 
 if ridge:
  h+=.0063*np.sin(2*np.pi*(25*xx+95*yy+.47*np.sin(2*np.pi*(4*xx+2*yy)))) 
 dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))/(2*pitch)
 dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))/(2*pitch)
 # PNG rows run downwards; tangent +Y points upward in UV.
 n=np.stack([-dx,dy,np.ones_like(h)],axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
 normal=np.round(np.clip(.5+.5*n,0,1)*255).astype('uint8')
 hm=np.round(np.clip(.5+h/.28,0,1)*65535).astype('uint16')
 Image.fromarray(normal).save(D/f'{name}_MicroNormal_OpenGL.png',compress_level=6)
 Image.fromarray(hm).save(D/f'{name}_MicroHeight16.png',compress_level=6)
 manifest.append(dict(tile=name,px=N,period_mm=MM,angular_y='OpenGL +Y',height_decode_mm='(code/65535 - 0.5)*0.28',
  seed=58129+j,channel_sizes_mm=[spacing,radius,height],licence='first-party procedural asset',geometry_method='periodic sample: wrapped footprint at borders and centered gradients'))
(D/'Micro_Tile_Registry.json').write_text(json.dumps({'application':'Optional game export reauthoring; use 56 mm repeat in physical/object space, not a UV-layout replacement; master uses matching category concepts, not these exact bitmaps.',
 'not_a_scan':True,'maps':manifest},indent=2)+'\n')
