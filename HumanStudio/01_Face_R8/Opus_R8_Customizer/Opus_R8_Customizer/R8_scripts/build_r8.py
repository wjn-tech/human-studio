import bpy,numpy as np,json,math,sys
from mathutils import Vector
W='/home/claude/hs/work/';T='/home/claude/hs/vendor/CharMorph-db/characters/antonia/textures/';d=np.load(W+'ant_blend_input.npz');z=np.load(W+'r8_scene.npz');J=json.load(open(W+'r8_panel.json'));SL,SH,FACES,PARTS,IRIS,STY=[J[k] for k in('SL','SH','FACES','PARTS','IRIS','STY')]
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;col=bpy.context.collection;M=bpy.data.materials
QZ=lambda a,b=20:(np.round(np.asarray(a,np.float64)*2**b)/2**b).astype(np.float32)
pn=bpy.data.objects.new('FACE_PANEL',None);pn.empty_display_size=.03;pn.location=(.2,0,.05);col.objects.link(pn)
def prop(n,v,lo,hi,desc):
    pn[n]=v;u=pn.id_properties_ui(n);u.update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=desc,default=v)
WP=['Preset_Base']+['Preset_'+f for f in FACES]
for k in WP:prop(k,float(k=='Preset_Face1'),0.,1.,'How much of this face goes into the mix. The five values are balanced automatically.')
PD='0 = follow the presets above. 1, 2, 3, 4 = take this part from Face 1, 2, 3 or 4. 5 = base face.'
for p in PARTS:prop('Part_'+p,0,0,5,PD)
prop('Part_Look',0,0,5,'Skin, make-up, brows, lashes and eye colour. '+PD);prop('Part_Hair',0,0,6,PD.replace('5 = base face','5 = Face 1 hair')+' 6 = no hair.')
prop('Face2_Metal',0,0,2,'Metal pieces of Face 2. 0 = automatic (shown with Face 2 look), 1 = always, 2 = never.')
for k in SH:prop(k,0.,0.,1.,'Face-shape type, added on top of the active face')
for s in SL:prop(s,0.,-1.,1.,'Fine-tuning, works on top of any face or mix')
for n,v,lo,hi,t in(('Look_EyeMakeup',1.,0.,1.5,'Liner, shadow and lash strength'),('Look_LipColour',1.,0.,1.6,'Lip colour strength'),('Look_Blush',0.,0.,1.,'Extra blush'),('Look_JawShadow',1.,0.,1.8,'Soft shadow under the jaw. More = sharper jawline.'),('Look_SkinLightness',0.,-1.,1.,'Darker / lighter skin'),('Look_SkinWarmth',0.,-1.,1.,'Cooler / warmer skin'),('Look_LipHue',0.,-.5,.5,'Turns the lip colour'),('Look_EyeHue',0.,-.5,.5,'Turns the eye colour'),('Look_HairHue',0.,-.5,.5,'Turns the hair colour')):prop(n,v,lo,hi,t)
def drive(t,path,expr,vs,ix=-1):
    fc=t.driver_add(path,ix) if ix>=0 else t.driver_add(path);dr=fc.driver;dr.type='SCRIPTED';seen=set()
    for a,p in vs:
        if a in seen:continue
        seen.add(a);q=dr.variables.new();q.name=a;q.type='SINGLE_PROP';q.targets[0].id=pn;q.targets[0].data_path=f'["{p}"]'
    assert len(expr)<256,(len(expr),expr);dr.expression=expr
PV=[(f'p{i}',k) for i,k in enumerate(WP)];SUM='max(p0+p1+p2+p3+p4,.001)'
def pick(i,part):
    """weight of face i (1..4; 0 = base) for one part"""
    n=5 if i==0 else i;return f'(p{i}/{SUM} if x<.5 else abs(x-{n})<.5)',PV+[('x','Part_'+part)]
def slider_expr(m):
    e=[];v=[]
    for i,k in enumerate(SH):
        if m in SH[k]:e.append(f'h{i}*{SH[k][m]:.3g}');v.append((f'h{i}',k))
    for i,(s,(p,n)) in enumerate(SL.items()):
        if m in p or m in n:
            a=f's{i}';v.append((a,s))
            if m in p and m in n and abs(p[m]+n[m])<1e-9:e.append(f'{a}*{p[m]:.3g}');continue
            if m in p:e.append(f'max({a},0)*{p[m]:.3g}')
            if m in n:e.append(f'max(-{a},0)*{n[m]:.3g}')
    return '+'.join(e).replace('+-','-'),v
def img(p,cs='sRGB'):i=bpy.data.images.load(p);i.colorspace_settings.name=cs;i.pack();return i
skins=[img(W+f'skin8_{f}.jpg') for f in FACES];nat=img(W+'skin4_warm.jpg');bm=img(T+'head_bump.png','Non-Color');ey=img(W+'eye8.png');ey.alpha_mode='CHANNEL_PACKED';mo=img(T+'mouth.png')
def mat(n,c=(.5,.5,.5),r=.5,sp=.4):
    m=M.new('HS_'+n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Specular IOR Level'].default_value=sp;m.diffuse_color=(*c,1);return m,m.node_tree,b
def tex(nt,i,scale=None):
    t=nt.nodes.new('ShaderNodeTexImage');t.image=i
    if scale:u=nt.nodes.new('ShaderNodeUVMap');p=nt.nodes.new('ShaderNodeMapping');p.inputs['Scale'].default_value=(scale,scale,1);p.inputs['Location'].default_value=(.5-.5*scale,.5-.5*scale,0);nt.links.new(u.outputs[0],p.inputs[0]);nt.links.new(p.outputs[0],t.inputs[0])
    return t
def blend(nt,socks,part='Look',base=0):
    """weighted sum of five colours, weights from the panel"""
    pr=None
    for i,s in enumerate(socks):
        v=nt.nodes.new('ShaderNodeVectorMath');v.operation='SCALE'
        if isinstance(s,(list,tuple)):v.inputs[0].default_value=s
        else:nt.links.new(s,v.inputs[0])
        e,vs=pick(i,part);drive(v.inputs['Scale'],'default_value',e,vs)
        if pr is None:pr=v.outputs[0]
        else:a=nt.nodes.new('ShaderNodeVectorMath');a.operation='ADD';nt.links.new(pr,a.inputs[0]);nt.links.new(v.outputs[0],a.inputs[1]);pr=a.outputs[0]
    return pr
def layer(nt,src,at,colr,fac=None,mode='MIX',label=''):
    a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name=at;f=a.outputs['Fac']
    if fac:q=nt.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.use_clamp=True;nt.links.new(f,q.inputs[0]);drive(q.inputs[1],'default_value',*fac);f=q.outputs[0]
    x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type=mode;x.label=label;nt.links.new(f,x.inputs[0]);nt.links.new(src,x.inputs[6])
    if isinstance(colr,(list,tuple)):x.inputs[7].default_value=(*colr,1)
    else:nt.links.new(colr,x.inputs[7])
    return x.outputs[2]
def hsv(nt,src,h=None,s=None,v=None):
    n=nt.nodes.new('ShaderNodeHueSaturation');nt.links.new(src,n.inputs['Color'])
    for k,e in(('Hue',h),('Saturation',s),('Value',v)):
        if e:drive(n.inputs[k],'default_value',*e)
    return n.outputs[0]
S=[STY[f] for f in FACES]
def tone(nt,src):
    """skin lightness and warmth"""
    g=nt.nodes.new('ShaderNodeVectorMath');g.operation='MULTIPLY';nt.links.new(src,g.inputs[0]);vs=[('l','Look_SkinLightness'),('w','Look_SkinWarmth')]
    for c,e in enumerate(('(1+l*(.16 if l>0 else .45))*(1+w*.05)','(1+l*(.18 if l>0 else .52))*(1-w*.01)','(1+l*(.20 if l>0 else .58))*(1-w*.13)')):drive(g.inputs[1],'default_value',e,vs,c)
    return g.outputs[0]
def bump(nt,b,s):q=tex(nt,bm);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=s;bp.inputs['Distance'].default_value=.0006;nt.links.new(q.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
# ------------------------------------------------ materials
V=QZ(z['BASE']*.001);F=d['F'];me=bpy.data.meshes.new('HS_Face');me.from_pydata(V.tolist(),[],F.tolist())
m0,nt,b=mat('Skin',(.80,.60,.54),.5,.32);bump(nt,b,.10);b.inputs['Subsurface Weight'].default_value=.35;b.inputs['Subsurface Radius'].default_value=(1,.32,.16);b.inputs['Subsurface Scale'].default_value=.0032
s=blend(nt,[tex(nt,nat).outputs[0]]+[tex(nt,i).outputs[0] for i in skins]);pl=blend(nt,[[.72,.53,.45]]+[q['plain'] for q in S])
s=layer(nt,s,'plain',pl,label='Plain skin on back and shoulders');s=layer(nt,s,'browtint',(.32,.27,.25),(pick(2,'Look')[0],pick(2,'Look')[1]),label='Brow tint Face 2')
s=layer(nt,s,'jawsh',blend(nt,[[.62,.43,.36]]+[[c*(.86 if q is S[0] else .93) for c in q['jaw'][1]] for q in S]),('m*1.1',[('m','Look_JawShadow')]),'MULTIPLY','Jaw shadow');s=layer(nt,s,'blush',(.86,.42,.40),('m*.6',[('m','Look_Blush')]),label='Blush')
hcol=blend(nt,[S[0]['hair']]+[q['hair'] for q in S],'Look');hx=nt.nodes.new('ShaderNodeVectorMath');hx.operation='SCALE';hx.inputs['Scale'].default_value=.7;nt.links.new(hcol,hx.inputs[0]);s=layer(nt,s,'scalp',hx.outputs[0],('x<5.5',[('x','Part_Hair')]),label='Scalp under hair');nt.links.new(tone(nt,s),b.inputs['Base Color'])
m1,nt,b=mat('Sclera',(.8,.8,.8),.25);nt.links.new(tex(nt,ey).outputs[0],b.inputs['Base Color'])
m2,nt,b=mat('Iris',(.4,.25,.1),.6,0);t=tex(nt,ey,1.04);x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.label='Eye colour';nt.links.new(t.outputs[1],x.inputs[0]);nt.links.new(t.outputs[0],x.inputs[6]);ec=blend(nt,[[.45,.26,.13]]+[[c*1.39 for c in q['iris']] for q in S]);nt.links.new(hsv(nt,ec,h=('.5+m',[('m','Look_EyeHue')])),x.inputs[7]);nt.links.new(x.outputs[2],b.inputs['Base Color'])
src=open(W+'look.py').read()
def grab(name):
    i=src.index('def '+name+'(');j=src.index('\ndef ',i+5);return src[i:j].split('\nLASH=')[0]
exec(grab('catchlights'));m4,nt,b=mat('Cornea',(1,1,1),.03);catchlights(m4);m4.diffuse_color=(1,1,1,.05)
m5,nt,b=mat('Mouth',(.5,.3,.25),.3);nt.links.new(tex(nt,mo).outputs[0],b.inputs['Base Color'])
m7,nt,b=mat('Lips',(.75,.32,.30),.34);li=blend(nt,[[.60,.28,.25]]+[tex(nt,i).outputs[0] for i in skins]);li=hsv(nt,li,h=('.5+m',[('m','Look_LipHue')]),s=('.30+.70*m',[('m','Look_LipColour')]),v=('1.12-.12*m',[('m','Look_LipColour')]));nt.links.new(li,b.inputs['Base Color']);b.inputs['Subsurface Weight'].default_value=.35;b.inputs['Subsurface Radius'].default_value=(1,.32,.16);b.inputs['Subsurface Scale'].default_value=.0032;b.inputs['Coat Weight'].default_value=.45;b.inputs['Coat Roughness'].default_value=.16
tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1300,260,130);nt.links.new(tc.outputs['Object'],mp.inputs[0]);nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=2.;nt.links.new(mp.outputs[0],nz.inputs[0]);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.22;bp.inputs['Distance'].default_value=.0006;nt.links.new(nz.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal']);nt.links.new(bp.outputs[0],b.inputs['Coat Normal'])
m8,nt,b=mat('TearDuct',(.50,.27,.26),.18);b.inputs['Subsurface Weight'].default_value=.3;b.inputs['Subsurface Scale'].default_value=.002
for m in(m0,m1,m2,m2,m4,m5,m5,m7,m8):me.materials.append(m)
mi=d['mat'].copy();fc=d['V'][F].mean(1);mi[(mi==6)&(fc[:,2]>-12)&(np.abs(fc[:,0])>8)]=8;me.polygons.foreach_set('material_index',mi.astype(np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',d['uv'].astype(np.float32).ravel())
a=me.attributes.new('native_index','INT','POINT');a.data.foreach_set('value',d['orig'].astype(np.int32))
for n in('plain','browtint','jawsh','blush','scalp'):a=me.attributes.new(n,'FLOAT','POINT');a.data.foreach_set('value',z[n].astype(np.float32))
me.update();ob=bpy.data.objects.new('HS_Face',me);col.objects.link(ob)
# ------------------------------------------------ shape keys: parts of the four faces, sliders, expressions
ob.shape_key_add(name='Basis',from_mix=False);mxl=0
def key(n,D,b=20):k=ob.shape_key_add(name=n,from_mix=False);k.data.foreach_set('co',QZ(V+D*.001,b).ravel());k.slider_min=-4;k.slider_max=4;k.value=0;return k
for i,n in enumerate(z['part_names']):p,f=str(n).split('_');k=key('PART_'+p+'_'+f,z['parts'][i]);e,v=pick(FACES.index(f)+1,p);drive(k,'value',e,v);mxl=max(mxl,len(e))
for i,n in enumerate(z['used']):
    n=str(n);k=key(n,z['DU'][i]);e,v=slider_expr(n)
    if n=='EYE_Iris':
        w=[IRIS['Base']]+[IRIS[f] for f in FACES];e0='+'.join(f'p{q}*{c:.3g}' for q,c in enumerate(w)).replace('+-','-');lst='+'.join(f'(abs(x-{5 if q==0 else q})<.5)*{c:.3g}' for q,c in enumerate(w)).replace('+-','-');e=f'(({e0})/{SUM} if x<.5 else {lst})'+('+'+e if e else '');v=v+PV+[('x','Part_Eyes')]
    if e:drive(k,'value',e,v);mxl=max(mxl,len(e))
for i,n in enumerate(d['ex']):k=key('EXPR_'+str(n),d['E'][i]);k.slider_min=0;k.slider_max=1
s_=ob.modifiers.new('Subdivision (display only)','SUBSURF');s_.levels=1;s_.render_levels=2
rig=bpy.data.objects.new('HS_FaceRig (helper, keep)',me);col.objects.link(rig);rig.hide_render=True;rig.hide_select=True;rig.display_type='BOUNDS';rig.hide_viewport=False;rig.scale=(1,1,1)
# ------------------------------------------------ geometry nodes: brows, lashes, eye make-up and metal ride on the face mesh
ng=bpy.data.node_groups.new('HS_FollowFace','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=ng.nodes;K=ng.links;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput');oi=N.new('GeometryNodeObjectInfo');oi.transform_space='ORIGINAL';oi.inputs['Object'].default_value=rig;pos=N.new('GeometryNodeInputPosition')
def attr(n,t):q=N.new('GeometryNodeInputNamedAttribute');q.data_type=t;q.inputs['Name'].default_value=n;return next(o for o in q.outputs if o.enabled and o.name=='Attribute')
def vm(op,a,b=None,s=None):
    q=N.new('ShaderNodeVectorMath');q.operation=op;K.new(a,q.inputs[0])
    if b is not None:K.new(b,q.inputs[1])
    if s is not None:K.new(s,q.inputs['Scale'])
    return q.outputs[0]
Pp=[]
for c in 'abc':
    si=N.new('GeometryNodeSampleIndex');si.data_type='FLOAT_VECTOR';si.domain='POINT';K.new(oi.outputs['Geometry'],si.inputs['Geometry']);K.new(pos.outputs[0],next(i for i in si.inputs if i.name=='Value' and i.enabled));K.new(attr('i'+c,'INT'),si.inputs['Index']);Pp.append(next(o for o in si.outputs if o.enabled))
w=N.new('ShaderNodeSeparateXYZ');K.new(attr('bw','FLOAT_VECTOR'),w.inputs[0]);o_=N.new('ShaderNodeSeparateXYZ');K.new(attr('off','FLOAT_VECTOR'),o_.inputs[0]);c_=vm('ADD',vm('ADD',vm('SCALE',Pp[0],s=w.outputs[0]),vm('SCALE',Pp[1],s=w.outputs[1])),vm('SCALE',Pp[2],s=w.outputs[2]));e1=vm('SUBTRACT',Pp[1],Pp[0]);n3=vm('NORMALIZE',vm('CROSS_PRODUCT',e1,vm('SUBTRACT',Pp[2],Pp[0])));e1=vm('NORMALIZE',e1);e2=vm('CROSS_PRODUCT',n3,e1);r=vm('ADD',vm('ADD',vm('ADD',c_,vm('SCALE',e1,s=o_.outputs[0])),vm('SCALE',e2,s=o_.outputs[1])),vm('SCALE',n3,s=o_.outputs[2]));sp=N.new('GeometryNodeSetPosition');K.new(gi.outputs[0],sp.inputs['Geometry']);K.new(r,sp.inputs['Position']);K.new(sp.outputs[0],go.inputs[0])
for i_,q in enumerate(N):q.location=((i_%8)*190,-(i_//8)*170)
def rider(key_,name,mt,extra=()):
    m=bpy.data.meshes.new(name);m.from_pydata(QZ(z[key_+'_V']*.001).tolist(),[],z[key_+'_F'].tolist());m.materials.append(mt);m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    for j,c in enumerate('abc'):a=m.attributes.new('i'+c,'INT','POINT');a.data.foreach_set('value',z[key_+'_T'][:,j].astype(np.int32))
    for n,q in(('bw',z[key_+'_W']),('off',z[key_+'_O']*.001)):a=m.attributes.new(n,'FLOAT_VECTOR','POINT');a.data.foreach_set('vector',QZ(q,22).ravel())
    for n in extra:
        q=z[key_+'_'+n]
        if n=='col':a=m.attributes.new('col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[q,np.ones(len(q))].astype(np.float32).ravel())
        else:a=m.attributes.new(n,'FLOAT','POINT');a.data.foreach_set('value',q)
    m.update();o=bpy.data.objects.new(name,m);col.objects.link(o);g=o.modifiers.new('Follow face','NODES');g.node_group=ng;return o
def strongest(i,part='Look'):
    """expression that is true when face i leads"""
    q='and'.join(f' p{i}>={"p"+str(j)} ' if i<j else f' p{i}>p{j} ' for j in range(1,5) if j!=i);return q
def show(o,i,part='Look',extra=''):
    # base face borrows Face 1's lashes and brows
    e=f'0 if ({strongest(i)} if x<.5 else abs(x-{i})<.5 {"or x>4.5" if i==1 else ""}) else 1'
    if part=='Hair':e=f'0 if ({strongest(i)} if x<.5 else abs(x-{i})<.5 {"or abs(x-5)<.5" if i==1 else ""}) else 1'
    for p in('hide_render','hide_viewport'):drive(o,p,e,PV[1:]+[('x','Part_'+part)])
exec(grab('alphamat'))
md=M.new('HS_EyeMakeup');md.use_nodes=True;nt=md.node_tree;N2=nt.nodes;b=N2['Principled BSDF'];b.inputs['Roughness'].default_value=.55;b.inputs['Specular IOR Level'].default_value=.25;ca=N2.new('ShaderNodeAttribute');ca.attribute_name='col';nt.links.new(ca.outputs['Color'],b.inputs['Base Color']);t=N2.new('ShaderNodeBsdfTransparent');a=N2.new('ShaderNodeAttribute');a.attribute_name='a';k_=N2.new('ShaderNodeAttribute');k_.attribute_name='mk';mr=N2.new('ShaderNodeMix');mr.inputs[2].default_value=1.;nt.links.new(k_.outputs['Fac'],mr.inputs[0]);drive(mr.inputs[3],'default_value','m',[('m','Look_EyeMakeup')]);mu=N2.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.use_clamp=True;nt.links.new(a.outputs['Fac'],mu.inputs[0]);nt.links.new(mr.outputs[0],mu.inputs[1]);x=N2.new('ShaderNodeMixShader');nt.links.new(mu.outputs[0],x.inputs[0]);nt.links.new(t.outputs[0],x.inputs[1]);nt.links.new(b.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],N2['Material Output'].inputs[0]);md.surface_render_method='BLENDED';md.diffuse_color=(.2,.05,.04,.4)
for i,f in enumerate(FACES,1):
    o=rider(f'dress{i}','HS_EyeMakeup_'+f,md,('col','a','mk'));o.visible_shadow=False;show(o,i)
    ml,nt,b=mat('Lashes_'+f,S[i-1]['lash'],.45,.45);o=rider(f'lash{i}','HS_Lashes_'+f,ml);show(o,i);mb,nt,b=mat('Brows_'+f,S[i-1]['brow'],.55,.4);o=rider(f'brow{i}','HS_Brows_'+f,mb);show(o,i)
mm,nt,b=mat('Metal',(.62,.29,.135),.27);b.inputs['Metallic'].default_value=1.;o=rider('metal','HS_Face2_Metal',mm)
for p in('hide_render','hide_viewport'):drive(o,p,f'0 if ((({strongest(2)} if x<.5 else abs(x-2)<.5) if y<.5 else y<1.5)) else 1',PV[1:]+[('x','Part_Look'),('y','Face2_Metal')])
# ------------------------------------------------ hair
hc=bpy.data.collections.new('HAIR (one per face, does not follow the sliders)');sc.collection.children.link(hc);hm=M.new('HS_Hair');hm.use_nodes=True;nt=hm.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.5;b.inputs['Specular IOR Level'].default_value=.18;a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name='col';g=nt.nodes.new('ShaderNodeVectorMath');g.operation='SCALE';g.inputs['Scale'].default_value=.95;nt.links.new(a.outputs['Color'],g.inputs[0]);nt.links.new(hsv(nt,g.outputs[0],h=('.5+m',[('m','Look_HairHue')])),b.inputs['Base Color'])
for i,f in enumerate(FACES,1):
    X=z[f'hair{i}_X'];n_,k_,_=X.shape;cu=bpy.data.hair_curves.new('HS_Hair_'+f);cu.add_curves([k_]*n_);cu.points.foreach_set('position',QZ(X*.001,15).ravel());a=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',QZ(z[f'hair{i}_r']*.001,20).ravel());a=cu.attributes.new('col','BYTE_COLOR','POINT');c=z[f'hair{i}_c'].reshape(-1,3);a.data.foreach_set('color',np.c_[np.clip(c,0,1),np.ones(len(c))].astype(np.float32).ravel());cu.materials.append(hm);o=bpy.data.objects.new('HS_Hair_'+f,cu);hc.objects.link(o);o.visible_shadow=False;o.visible_diffuse=False;show(o,i,'Hair')
# ------------------------------------------------ camera, light, world
cd=bpy.data.cameras.new('HS_Camera');cam=bpy.data.objects.new('HS_Camera',cd);piv=bpy.data.objects.new('CAMERA_TURN (rotate Z to look around)',None);piv.empty_display_size=.05;piv.location=(0,.03,-.022);col.objects.link(piv);col.objects.link(cam);cam.parent=piv;sc.camera=cam;cd.sensor_fit='VERTICAL';cd.angle=2*math.atan(.262/2/1.6);cam.location=(0,-1.63,0);cam.rotation_euler=(math.pi/2,0,0)
for loc,size,e in [((-.40,.52,-.10),.85,12.4),((.70,.10,-.20),1.3,3.8),((0,-.75,-.45),1.0,.45),((.95,.75,-2.7),.5,4.5),((-.95,.6,-2.8),.5,3.5),((-.22,.40,-.02),.10,.9)]:
    l=bpy.data.lights.new('HS_Light','AREA');l.size=size;l.energy=e;o=bpy.data.objects.new('HS_Light',l);col.objects.link(o);o.parent=cam;o.location=loc;o.rotation_euler=(Vector((0,0,-1.6))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
wd=bpy.data.worlds.new('HS_World');sc.world=wd;wd.use_nodes=True;nt=wd.node_tree;bg=nt.nodes['Background'];bg.inputs[0].default_value=(.42,.43,.45,1);bg.inputs[1].default_value=.40;b2=nt.nodes.new('ShaderNodeBackground');b2.inputs[0].default_value=(.80,.81,.83,1);b2.inputs[1].default_value=.86;lp=nt.nodes.new('ShaderNodeLightPath');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);nt.links.new(bg.outputs[0],mx.inputs[1]);nt.links.new(b2.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['World Output'].inputs[0])
sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.preview_samples=24;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6;sc.cycles.transparent_max_bounces=12;sc.render.resolution_x,sc.render.resolution_y=900,1050;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=.72
t=bpy.data.texts.new('README');t.write("""HUMAN STUDIO - face customizer R8. Waiting for owner art review. NOT production.

Click FACE_PANEL, then open Object Properties > Custom Properties.

1  PRESETS   Preset_Face1 .. Preset_Face4 are the four reference faces, Preset_Base is the plain base face. Mix them freely, they are balanced automatically.
2  PARTS     Part_Eyes, Part_Nose, Part_Mouth, Part_Jaw, Part_Ears, Part_Face: 0 follows the presets, 1-4 takes that part from Face 1-4, 5 takes the base face.
             Part_Look is skin, make-up, brows, lashes and eye colour. Part_Hair picks the hair (6 = none).
3  SLIDERS   Every other face slider runs from -1 to 1 and works on top of any face or mix. Shape_* adds a face-shape type.
4  LOOK      Look_* changes make-up strength, jaw shadow, skin tone, and lip, eye and hair colour.
Blink and other expressions are the EXPR_ shape keys on HS_Face.
To look around, rotate the empty called CAMERA_TURN around Z.

Keep the object HS_FaceRig: brows, lashes and eye make-up ride on it.
Hair is one fixed set per face and does not follow the sliders.
Skin, make-up and hair colours were sampled from the owner's reference pictures. Get the artists' permission before any public release.

Base mesh, UV, morphs, bump, mouth texture: Antonia Polygon by Olaf Delgado-Friedrichs (odf), with phantom3D, MikeJ, DieTrying (morphs), Fenrissa and others. CC BY 3.0. Credit is REQUIRED when shipped.
Changes: cropped to head and bust, reshaped to four new faces, new textures, new HS_ controls.
""")
for o in bpy.data.objects:o.select_set(False)
pn.select_set(True);bpy.context.view_layer.objects.active=pn;print('longest driver',mxl,'keys',len(me.shape_keys.key_blocks));bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
import os;print('MB %.1f'%(os.path.getsize(sys.argv[-1])/1e6))
