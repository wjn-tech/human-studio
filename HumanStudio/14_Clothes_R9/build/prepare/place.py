"""The map of every piece. Result: <outfit>_fit.npz with the outer sheets on our figure."""
from warp import *;import sys
CUT=.012
def sleeves(v,t,p):
    """Weight of the sleeves: 1 where they hang free, 0 on the trunk, in between as even as possible over the mesh."""
    from scipy.sparse.linalg import cg,LinearOperator
    from scipy.sparse import diags
    N=len(v);x=np.abs(v[:,0]);z=v[:,2];one=np.zeros(N,bool);zero=np.zeros(N,bool);use=np.zeros(N,bool);use[t]=True
    if p=='shirt':one=x>.190;zero=(x<.120)|(z<1.295)
    else:
        L=.200+(1.2-z)*.135;axis=np.interp(z,[.70,1.075,1.385],[.318,.262,.188]);one=(z<1.15)&(z>.69)&(x>axis+.004);zero=((z<1.2)&(x<L-.055))|(z<.60)|(x<.150)          # sure places; the narrow spot where sleeve and pocket are fused gets the step
    e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]];W=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr();W.data[:]=1;D=np.asarray(W.sum(1)).ravel();free=use&~one&~zero;i=np.flatnonzero(free);L=diags(D)-W;A=L[i][:,i];r=-L[i][:,np.flatnonzero(one)]@np.ones(one.sum());g=np.clip((x[i]-(.12 if p=='shirt' else .15))/.07,0,1);s,_=cg(A,r,x0=g,rtol=1e-4,maxiter=1500,M=diags(1/D[i]));w=one.astype(float);w[i]=np.clip(s,0,1);return w*w*(3-2*w)
def run(n):
    z=np.load(n+'_sheet.npz');v=z['v'].copy();o=O[n];out={};use=lambda p:np.unique(z[p+'.t'])
    for p in o['pieces']:
        t=z[p+'.t'];i=np.unique(t);g=v[i];s=1 if p.endswith('_L') else -1;arm=o['arm'];b,M,nb=her(arm)
        if n=='knit':q=stations(g,nb,[(1.47,1.500,0,dict(g=(0,.076,.050,.113),b=(0,.062,-.052,.074))),(1.395,1.432,0,dict(g=(0,.090,-.018,.117),b=(0,.082,-.036,.088))),(1.35,1.392,0,dict(g=(0,.136,-.034,.127),b=(0,.140,-.050,.100))),(1.205,1.272,.006),(1.06,1.135,.006),(.86,.90,.007),(.72,.735,.012,dict(b=(0,.160,-.082,.075)))])(g)
        elif p=='jeans':L=.845;q=stations(g,nb,[(1.055,1.050,.006),(.90,.90,.006),(.84,.872,.006,dict(legs=L,g=(.0,.179,-.082,.103))),(.70,.72,.009,dict(legs=L)),(.52,.515,.012,dict(legs=L)),(.40,.38,.012,dict(legs=L)),(.16,.105,.016,dict(legs=L))])(g)
        elif p=='shirt':
            w=sleeves(v,t,p)[i];q=stations(g,nb,[(1.495,1.452,.004,dict(g=(0,.052,-.002,.045),b=(0,.062,-.020,.068))),(1.44,1.418,.004,dict(g=(0,.160,-.047,.097),b=(0,.142,-.030,.092))),(1.33,1.283,.008,dict(g=(0,.140,-.105,.095))),(1.19,1.135,.010,dict(g=(0,.106,-.085,.060))),(1.10,1.055,.012,dict(g=(0,.120,-.077,.067)))])(g);a=np.zeros_like(g)
            for e,S in((1,'Left'),(-1,'Right')):
                k=g[:,0]*e>0;d=np.r_[joints(arm,[S+'UpperArm']),joints(arm,[S+'UpperArm+'])];u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0]);a[k]=limb(g[k],[(.150*e,.020,1.425),(.212*e,.020,1.345)],[d[0]+u*.012,d[0]+u*.115],[.86,.82])
            q=q*(1-w[:,None])+a*w[:,None]
        elif p=='coat':
            w=sleeves(v,t,p)[i];q=stations(g,nb,[(1.495,1.478,0,dict(g=(0,.052,0,.042),b=(0,.068,.068,.102))),(1.415,1.425,0,dict(g=(0,.200,-.047,.060),b=(0,.175,-.042,.100))),(1.26,1.275,.018,dict(g=(0,.150,-.081,.100))),(1.06,1.130,.016,dict(g=(0,.122,-.112,.070),b=(0,.106,-.104,.045))),(.90,.905,.022,dict(g=(0,.200,-.131,.085))),(0.,.215,None)])(g);a=np.zeros_like(g)
            for e,S in((1,'Left'),(-1,'Right')):
                k=g[:,0]*e>0;d=joints(arm,[S+'UpperArm',S+'LowerArm',S+'Hand']);a[k]=limb(g[k],[(.188*e,.010,1.385),(.262*e,.012,1.075),(.318*e,-.005,.76)],[d[0]+(0,0,.006),d[1],d[2]-(d[2]-d[1])*.10],[.80,.80,.74])
            q=q*(1-w[:,None])+a*w[:,None]
        elif n=='qipao_armor' and p=='dress':q=stations(g,nb,[(1.495,1.500,.006,dict(g=(0,.052,-.020,.046),b=(0,.050,-.030,.064))),(1.40,1.436,.006,dict(g=(0,.075,-.076,.055),b=(0,.078,-.018,.072))),(1.35,1.392,.004,dict(g=(0,.130,-.086,.069),b=(0,.128,-.050,.094))),(1.235,1.275,.007,dict(g=(0,.135,-.177,.048))),(1.12,1.135,.007,dict(g=(0,.104,-.147,.036))),(.92,.915,.012,dict(g=(0,.192,-.173,.126))),(.25,.29,None)])(g)
        elif n=='qipao_flower':
            S='Left' if s>0 else 'Right'
            if p.startswith('sleeve'):d=joints(arm,[S+'LowerArm',S+'Hand']);u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0]);q=limb(g,[(.245*s,.054,1.08),(.275*s,.052,.99),(.311*s,.056,.88)],[d[0]-u*.035+(0,-.004,0),d[0]+u*.075+(0,-.006,0),d[1]+u*.0+(0,.004,0)],[1.04,1.0,.96])
            elif p.startswith('tassel'):q=(g-g.mean(0))*.9+np.array([.155*s,-.012,1.335])
            else:
                if p=='dress':keep=stations(g,nb,[(1.485,1.500,0,dict(g=(0,.054,-.040,.026),b=(0,.052,-.048,.064))),(1.435,1.440,0,dict(g=(0,.080,-.060,.043),b=(0,.080,-.030,.082))),(1.38,1.392,.003,dict(g=(0,.104,-.068,.065),b=(0,.112,-.052,.096))),(1.245,1.274,.006,dict(g=(0,.164,-.131,.066))),(1.09,1.135,.006,dict(g=(0,.103,-.111,.022))),(.93,.915,.008,dict(g=(0,.176,-.113,.074))),(.80,.800,.012,dict(g=(0,.190,-.105,.088),b=(0,.176,-.086,.080))),(.01,.105,None)])
                q=keep(g)
        elif p=='trousers':L=.725;q=stations(g,nb,[(.895,1.030,.010,dict(g=(0,.140,-.092,.066))),(.82,.915,.009,dict(g=(0,.172,-.115,.095))),(.72,.868,.008,dict(legs=L,g=(0.,.176,-.092,.090))),(.58,.70,.010,dict(legs=L,g=(.016,.165,-.080,.075))),(.44,.510,.012,dict(legs=L,g=(.035,.170,-.085,.070))),(.29,.235,.016,dict(legs=L,g=(.045,.175,-.045,.080)))])(g)
        elif p=='corset':q=stations(g,nb,[(1.17,1.345,.004,dict(g=(0,.125,-.090,.060),b=(0,.118,-.100,.088))),(1.09,1.272,.007,dict(g=(0,.148,-.133,.078))),(.955,1.135,.006,dict(g=(0,.1175,-.111,.046))),(.885,1.030,.010,dict(g=(0,.128,-.106,.060)))])(g)
        elif p=='hood':q=stations(g,nb,[(1.495,1.765,0,dict(g=(0,.04,-.05,.05),b=(0,.052,-.05,.07))),(1.40,1.640,.0,dict(g=(0,.085,-.085,.085),b=(0,.122,-.095,.128))),(1.30,1.500,0,dict(g=(0,.100,-.075,.085),b=(0,.110,-.060,.105))),(1.235,1.425,.012,dict(g=(0,.165,-.090,.085),b=(0,.155,-.040,.092))),(1.15,1.345,.02,dict(g=(0,.185,-.10,.09),b=(0,.170,-.105,.095))),(.85,1.02,None)])(g)
        elif p=='mask':q=np.stack([(g[:,0]-.205)*1.09,g[:,1]*1.40-.0315,1.590+(g[:,2]-1.381)*.86],1)
        elif p[:-2] in('glove','arm'):
            S='Left' if s>0 else 'Right';m,ax,k,c=line(g);d=joints(arm,[S+'LowerArm',S+'Hand',S+'MiddleProximal',S+'MiddleDistal+']);L=np.linalg.norm(np.diff(d,axis=0),axis=1);tot=k[-1]-k[0];f=.60 if n=='qipao_armor' else .63;src=[np.array([np.interp(x,k-k[0],c[:,j]) for j in range(3)]) for x in(0,.30*tot,f*tot,.78*tot,tot)];u=(d[1]-d[0])/L[0];top=.80 if n=='qipao_armor' else 1.02;q=limb(g,src,[d[1]-u*L[0]*top,d[1]-u*L[0]*top*.5,d[1],d[2],d[3]],[.80,.80,.80,.86,.86] if n=='qipao_armor' else [.80,.80,.78,.84,.84])
        elif p[:-2]=='boot' or p[:-2]=='shoe':
            S='Left' if s>0 else 'Right';f=np.array([M[R.row[S+'Foot']],M[R.row[S+'LowerLeg']]]);lx=b[(~ISARM)&(b[:,0]*s>0)];foot=lx[lx[:,2]<.05];cx=(foot[:,0].min()+foot[:,0].max())/2;fy=(foot[:,1].min(),foot[:,1].max());lo=g[g[:,2]<.05];gx=(lo[:,0].min()+lo[:,0].max())/2;gy=(lo[:,1].min(),lo[:,1].max());LF=O[n]['heel'];ky=(fy[1]-fy[0]+(.022 if p[:-2]=='shoe' else .030))/(gy[1]-gy[0]);kx=min(1.,((foot[:,0].max()-foot[:,0].min())+.020)/(lo[:,0].max()-lo[:,0].min()));q=np.stack([cx+(g[:,0]-gx)*kx,(fy[0]-.012)+(g[:,1]-gy[0])*ky,g[:,2]-LF],1)
            if p[:-2]=='boot':
                hz=.24-LF;top=lx[np.abs(lx[:,2]-hz)<.01];tc=((top[:,0].min()+top[:,0].max())/2,(top[:,1].min()+top[:,1].max())/2);h=np.clip((q[:,2]+LF-.07)/.12,0,1) if LF<.05 else np.ones(len(q));gt=q[np.abs(q[:,2]-min(hz,q[:,2].max()-.02))<.012];gc=((gt[:,0].min()+gt[:,0].max())/2,(gt[:,1].min()+gt[:,1].max())/2);w=(h*h*(3-2*h));q[:,0]+=w*(tc[0]-gc[0]);q[:,1]+=w*(tc[1]-gc[1])
        elif p[:-2]=='pauldron' or p[:-2]=='shoulder':
            S='Left' if s>0 else 'Right';m,ax,k,c=line(g);d=joints(arm,[S+'UpperArm',S+'UpperArm+']);u=(d[1]-d[0])/np.linalg.norm(d[1]-d[0])
            if p[:-2]=='pauldron':q=limb(g,[c[0],c[-1]],[d[0]-u*.030+(0,0,.010),d[0]+u*.150],[.86,.80])
            else:gm,ga,gk,gc=line(v[np.unique(z['glove_L.t' if s>0 else 'glove_R.t'])]);ga=(gc[-1]-gc[0])/np.linalg.norm(gc[-1]-gc[0]);q=limb(g,[gc[0]-ga*.225,gc[0]-ga*.095],[d[0]+u*.022+(.006*s,0,0),d[0]+u*.132+(.006*s,0,0)],[(1.02,1.42),(1.02,1.42)])          # round the arm of the original
        elif p[:-2]=='pouch':q=(g-g.mean(0))*.86+g.mean(0)*(.76,.8,1)+(0,0,.0)
        elif p=='cape_side':q=(g-(.225,.0,.845))*.92@np.array([[.82,.57,0],[-.57,.82,0],[0,0,1.]])+(.150,.055,.985)
        else:q=g
        T=np.searchsorted(i,t);L=lambda a:np.max([np.linalg.norm(a[T[:,k]]-a[T[:,(k+1)%3]],axis=1) for k in range(3)],0);T=T[L(q)<np.maximum(3.2*L(g),.004)]               # threads between two parts that were fused
        if p=='coat':T=T[(L(q)<np.maximum(1.9*L(g),.004))|(g[T][:,:,2].min(1)>.84)]
        if p=='sleeve_L':u=q@np.array([.45,0,-.893]);T=T[u[T].max(1)<CUT]
        if p=='coat':out[p+'.w']=w
        out[p+'.i']=i;out[p+'.q']=q;out[p+'.t']=T
    np.savez(n+'_fit.npz',**out);return out
if __name__=='__main__':
    for n in sys.argv[1:]:run(n);print('Q',n)
