from r8core import *;import qa_ant as KA,qa2 as K2,time
n0=KA.nrm(BASE,KA.T_skin);d=np.load('ant_blend_input.npz');EXN=[str(x) for x in d['ex']]
def test(v,ref=None):
    n_=KA.nrm(v,KA.T_skin);fo=int(((n_*n0).sum(1)<-.2).sum());h,vis,r=K2.contacts(v);q=KA.q(v,None);b=K2.aperture(v+K2.BL)['area']/max(K2.aperture(v)['area'],1);return dict(folds=fo,reg=r,teeth=int(q['lip_teeth']),eye=int(q['skin_eye']),crease=float(ridge(v)[1]),blink=round(float(b),3))
if __name__=='__main__':
    t=time.time();print('base',test(BASE),round(time.time()-t,1))
    for f in FACES:print(f,test(verts8(whole(f))),flush=True)
    rng=np.random.default_rng(4);O={};bad=lambda o,l:o['folds']>l or o['teeth']>0 or any(a not in('lips','eye') for a in o['reg']) or o['reg'].get('eye',0)>4 or o['crease']>38 or o['blink']>.2
    nb=0;w=[]
    for i in range(80):
        pk={p:{FACES[rng.integers(4)]:1.} for p in PARTS};o=test(verts8(pk));b=bad(o,14);nb+=b;w.append((o['crease'],o['folds']))
        if b:print('MIX',{p:list(q)[0][-1] for p,q in pk.items()},o,flush=True)
    print('part mixes bad',nb,'/80 worst crease %.0f folds %d'%tuple(np.max(w,0)),flush=True)
    nb=0
    for s_ in SL:
        for x in(-1,1):
            for f in(('Base',) if False else ('Base','Face1','Face4')):
                o=test(verts8(whole(f) if f!='Base' else {},{s_:x}));b=bad(o,20);nb+=b;O[f'{f}|{s_}|{x}']=o
                if b:print('SL',f,s_,x,o,flush=True)
    print('single slider bad',nb,'/',len(SL)*6)
    nb=0
    for i in range(60):
        pk={p:{FACES[rng.integers(4)]:1.} for p in PARTS};sl={s_:float(rng.uniform(-.5,.5)) for s_ in SL};o=test(verts8(pk,sl));b=bad(o,40);nb+=b
        if b:print('RND',o,flush=True)
    print('random everything bad',nb,'/60');json.dump(O,open('r8_qa.json','w'))
