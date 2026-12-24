"""Original procedural iris textures. No scanned identities or third-party assets."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from pathlib import Path
R=Path(__file__).resolve().parent;D=R/'Textures';D.mkdir(exist_ok=True)
N=1024;u=(np.arange(N)+.5)/N*2-1;x,z=np.meshgrid(u,u);r=np.sqrt(x*x+z*z);theta=np.arctan2(z,x);rng=np.random.default_rng(4839)
def angular_noise(freq):
 a=rng.normal(0,1,freq);t=(theta+np.pi)/(2*np.pi)*freq;k=np.floor(t).astype(int);f=t-k;f=f*f*(3-2*f)
 return a[k%freq]*(1-f)+a[(k+1)%freq]*f
# Polar fibers with multi-scale irregularity and a small spiral/wave in radius.
t=theta+.023*np.sin(22*r+theta*5)+.009*np.sin(83*r+theta*13)
wave=np.zeros_like(r)
for freq,amp in [(31,.12),(63,.17),(127,.22),(251,.19),(503,.10)]:
 ph=rng.uniform(0,2*np.pi);wave+=amp*np.sin(freq*t+ph+.35*np.sin(r*19+ph))
wave+=.14*angular_noise(184)+.11*angular_noise(407)
noise=gaussian_filter(rng.normal(0,1,(N,N)),2.2);noise/=noise.std()
large=gaussian_filter(rng.normal(0,1,(N,N)),14);large/=large.std()
cl=np.exp(-((r-.53-.018*np.sin(theta*18)-.010*np.sin(theta*43))/.048)**2)
inner=np.exp(-((r-.43)/.16)**2)
ring=np.clip((r-.84)/.15,0,1);ring=ring*ring*(3-2*ring)
band=0.52+.28*wave+.085*large+.045*noise+.045*cl+.05*np.sin(55*r+5*wave)*wave
# Slightly textured collagen fibers; variable saturation/collarette warmer.
palettes={'blue_gray':([.16,.27,.33],[.49,.65,.69],[.41,.34,.24]),'hazel_brown':([.19,.09,.045],[.48,.31,.15],[.5,.35,.16])}
for name,(lo,hi,warm) in palettes.items():
 a=np.clip(band,0,1)[...,None];col=np.array(lo)*(1-a)+np.array(hi)*a
 col=col*(1-.17*inner[...,None])+np.array(warm)*(.17*inner[...,None])
 limbal=np.array([.065,.086,.10]) if name=='blue_gray' else np.array([.065,.035,.022])
 col=col*(1-ring[...,None]*.83)+limbal*ring[...,None]*.83
 # Pixel values are sRGB-authored. Outside disc is same limbal color to avoid seams.
 col=np.clip(col,0,1)
 Image.fromarray(np.uint8(np.round(col*255)),mode='RGB').save(D/f'Iris_V2_{name}.png')
print('Authored iris maps:',D)
