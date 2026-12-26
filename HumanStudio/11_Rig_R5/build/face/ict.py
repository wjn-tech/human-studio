"""ICT FaceKit (MIT licence) -> ict.npz: neutral head, 100 identity shapes, expression shapes, all as differences.   HS_ICT = folder FaceXModel"""
import glob,os,numpy as np
D=os.environ['HS_ICT']
def read(p,faces=False):
    v,f=[],[]
    for l in open(p):
        if l.startswith('v '):v.append([float(x) for x in l.split()[1:4]])
        elif faces and l.startswith('f '):f.append([int(x.split('/')[0])-1 for x in l.split()[1:]])
    return (np.array(v),np.array([x+[-1]*(4-len(x)) for x in f])) if faces else np.array(v)
n,F=read(D+'/generic_neutral_mesh.obj',True);I=np.stack([read(p)-n for p in sorted(glob.glob(D+'/identity*.obj'))]).astype(np.float32);q=sorted(p for p in glob.glob(D+'/*.obj') if 'identity' not in p and 'generic' not in p);names=[os.path.basename(p)[:-4] for p in q]
np.savez('ict.npz',n=n,F=F,I=I,names=np.array(names),E=np.stack([read(p)-n for p in q]).astype(np.float32));print('ICT',n.shape,F.shape,len(I),len(names))
