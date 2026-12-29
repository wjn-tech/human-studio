"""Second package: the supplied boots of the pilot become a pair of the shoe system. Left boot, placed on the foot as it stands in this heel. -> boot_fit1.npz, boot_low.npz"""
import sys,os,numpy as np,bpy
from warp import *;from sheet2 import armour;from lower import decimate
z=np.load('pilot.npz');v,c=z['v'],z['comp'];T=z['lv'].reshape(-1,3);t=T[c[T[:,0]]==4];i=np.unique(t);g=v[i];tt=np.searchsorted(i,t);q=np.stack([(g[:,0]-.0885)*1.16+.106,g[:,1]*1.12-.0206,g[:,2]*1.10],1)
leg=np.array([(.1+.030*np.cos(a),-.010+.030*np.sin(a),h) for h in np.linspace(.15,.40,12) for a in np.linspace(0,2*np.pi,16,endpoint=False)]);lt=np.array([(r*16+k,r*16+(k+1)%16,(r+1)*16+k) for r in range(11) for k in range(16)]+[((r+1)*16+k,r*16+(k+1)%16,(r+1)*16+(k+1)%16) for r in range(11) for k in range(16)])
inn=armour(q,tt,(leg,lt));f=tt[~inn];print('Q boot',len(tt),'->',len(f));np.savez('boot_fit1.npz',**{'boot.i':i,'boot.q':q,'boot.t':f})
bpy.ops.wm.read_factory_settings(use_empty=True);u=np.unique(f);V,F=decimate(q[u],np.searchsorted(u,f),5200);k=np.unique(F);F=np.searchsorted(k,F);V=V[k];print('Q light',len(V),len(F),V.min(0).round(3),V.max(0).round(3));np.savez('boot_low.npz',**{'boot.v':V,'boot.f':np.c_[F,np.full(len(F),-1)]})
for a,b in(('pilot.npz','boot.npz'),*((f'pilot_{k}.png',f'boot_{k}.png') for k in('color','normal','roughness','metallic'))):
    if not os.path.exists(b):os.symlink(a,b)
