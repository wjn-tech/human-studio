"""expression values -> face"""
from face import *
_z=np.load('shapes.npz');SH={n:np.vstack([d,np.zeros((len(B)-nh,3),np.float32)]).astype(float) for n,d in zip(_z['names'],_z['D'])};CL=clearance([f'face{i}' for i in range(5)]+[n for n in H['snames'] if n[0].isupper()])
def both(**k):
    o={}
    for a,b in k.items():
        if a+'Left' in SH or a in('eyeBlink',):o[a+'Left']=o[a+'Right']=b
        else:o[a]=b
    return o
def live(V,e=None,side=0.,up=0.):
    """e: values by name; side/up: gaze in degrees (+ = her left, + = up)"""
    e=dict(e or {});V=V+SH['HS_bite']
    for n,g in (('Left',1),('Right',-1)):
        o=max(side*g,0)/28.;i=max(-side*g,0)/28.;e['eyeLookOut'+n]=e.get('eyeLookOut'+n,0)+o;e['eyeLookIn'+n]=e.get('eyeLookIn'+n,0)+i;e['eyeLookUp'+n]=e.get('eyeLookUp'+n,0)+max(up,0)/22.;e['eyeLookDown'+n]=e.get('eyeLookDown'+n,0)+max(-up,0)/28.
    V=V+sum(SH[k]*b for k,b in e.items() if k in SH and b);q=rot(side,up);return lids(V,(e.get('eyeBlinkLeft',0),e.get('eyeBlinkRight',0)),(q,q),CL)
