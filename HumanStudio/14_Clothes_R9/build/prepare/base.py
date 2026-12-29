import sys;R_='/home/claude/repo/human-studio/HumanStudio/';sys.path[:0]=[R_+'12_Soft_R6',R_+'11_Rig_R5',R_+'08_R4_Tissue'];sys.dont_write_bytecode=True
import numpy as np
from tissue.layer import load
from rig.core import Rig,Flesh,key_weights
from rig import motion as P
from soft import moves as V
model=load();R=Rig();flesh=Flesh();B0=np.load('/home/claude/w/body0.npz');TRI=B0['tri'];HEAD=B0['h'];HTRI=B0['ht']
def figure(s=None,t=None):
    t={'model_figure':1.,**(t or {})};s=s or {};v=np.asarray(model.deform(s,t)[0],float).copy();h=model.deform(s,t)[1];return v,R.rest(np.asarray(model.deform(s,{'model_figure':1.})[0],float)),h
def apose(a):
    d={k:v for k,v in P.POSES['Standing']['angles'].items() if 'Arm' not in k};d['L.UpperArm']=[(0,90-a-6,0)];d['R.UpperArm']=[(0,-(90-a-6),0)];d['L.LowerArm']=(0,0,-4);d['R.LowerArm']=(0,0,4)
    return {'angles':d,'hips':(0,0,0)}
def posed(v,J,pose):
    R.now=J;ang,root=P.solve(R,J,pose);M=R.pose(J,ang,root);return R.skin(flesh.add(v,key_weights(R,J,R.local)),M),M
def normals(v,t):
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);o=np.zeros_like(v)
    for k in range(3):np.add.at(o,t[:,k],n)
    return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-12)
