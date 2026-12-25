# SPDX-License-Identifier: GPL-2.0-or-later
"""Human Studio Face Lab: one panel that drives the face in HS_Face_Customizer_R9.blend.
It stores nothing of its own: every control reads and writes the properties of the object FACE_PANEL."""
bl_info={"name":"Human Studio Face Lab","author":"Human Studio","version":(9,0,0),"blender":(4,3,0),"location":"3D View > Sidebar (N) > Face Lab","description":"Mix, shape, dress, save and randomize faces","category":"Object"}
import bpy,json,math,random,os
import bpy.utils.previews
from bpy.props import FloatProperty,IntProperty,BoolProperty,EnumProperty,StringProperty,PointerProperty
from bpy_extras.io_utils import ExportHelper,ImportHelper
# ------------------------------------------------------------------ conditional safe ranges (same rules as the test scripts)
GROUPS={'Face shape':('Face_','Chin_','Jaw_','Neck_'),'Eyes':('Eyes_','Eye_','Lid_'),'Brows':('Brow_',),'Nose':('Nose_',),'Mouth':('Mouth_','Lip_'),'Ears':('Ear_',)}
FREE=('Eyes_LookSide','Eyes_LookUp','Eyes_IrisSize')
BUDGET={'Face shape':.58,'Eyes':.50,'Brows':.80,'Nose':.62,'Mouth':.70,'Ears':1.}     # mean strength a whole group may reach
SHAPE_SUM=1.5
def group_of(s):
    for g,p in GROUPS.items():
        if s.startswith(p):return g
def one(s,pick,sl):
    """allowed (low, high) of one slider, given the face mix and the other sliders"""
    w=lambda part,f:pick.get(part,{}).get(f,0.)
    lo,hi=-1.,1.
    if s=='Ear_Height':hi=.85-.50*w('Ears','Face2')-.45*w('Ears','Face3')-.15*w('Ears','Face4')-.20*max(sl.get('Ear_Size',0.),0.)
    elif s=='Neck_Width':hi=.80
    elif s=='Mouth_Corners':hi=1.-.55*w('Mouth','Face2')
    elif s=='Nose_Width':lo=-1.+.35*w('Nose','Face3')+.25*max(-sl.get('Nose_Size',0.),0.)+.2*max(-sl.get('Nose_Wings',0.),0.)
    elif s=='Nose_BridgeNarrow':hi=1.-.25*max(0.,1.-sum(w('Nose',f) for f in('Face1','Face2','Face3','Face4')))
    elif s=='Eyes_UpperLid':hi=1.-.45*max(-sl.get('Eyes_Size',0.),0.)-.30*max(-sl.get('Eyes_Round_Almond',0.),0.)
    return max(lo,-1.),min(max(hi,.2),1.)
def room(s,sl,names):
    """how far this slider may go before its whole group is too busy"""
    if s in FREE:return 1.
    g=group_of(s);m=[n for n in names if group_of(n)==g and n not in FREE];return max(0.,min(1.,BUDGET[g]*len(m)-sum(abs(sl.get(n,0.)) for n in m if n!=s)))
def clamp(s,x,pick,sl,names):
    lo,hi=one(s,pick,sl);r=room(s,sl,names);return max(max(lo,-r),min(min(hi,r),x))
def apply(pick,sl,sh=None,names=None):
    """pull a whole character back into the safe range, keeping its proportions"""
    names=list(names or sl);o=dict(sl)
    for g in GROUPS:
        m=[n for n in names if group_of(n)==g and n not in FREE];t=sum(abs(o.get(n,0.)) for n in m);b=BUDGET[g]*len(m)
        if t>b:
            for n in m:
                if n in o:o[n]*=b/t
    for n in names:
        if n in o:lo,hi=one(n,pick,o);o[n]=max(lo,min(hi,o[n]))
    return o
def shapes(sh):
    t=sum(sh.values());return {k:v*SHAPE_SUM/t for k,v in sh.items()} if t>SHAPE_SUM else dict(sh)
FACES=['Face1','Face2','Face3','Face4']
PARTS=[('Face','Face outline'),('Eyes','Eyes'),('Nose','Nose'),('Mouth','Mouth'),('Jaw','Jaw and neck'),('Ears','Ears'),('Look','Skin and make-up'),('Hair','Hair')]
SHAPES=['Shape_SlimV','Shape_Oval','Shape_Round','Shape_Heart','Shape_Square','Shape_Long','Shape_Diamond']
PAIR=["Eye_OuterCorner", "Eye_InnerCorner", "Lid_Upper_Inner", "Lid_Upper_Middle", "Lid_Upper_Outer", "Lid_Lower_Inner", "Lid_Lower_Middle", "Lid_Lower_Outer", "Brow_Height", "Brow_Arch", "Brow_Angle", "Brow_Ridge", "Ear_Size", "Ear_Height", "Eyes_Size", "Eyes_Spacing", "Eyes_Height", "Eyes_Tilt", "Eyes_Round_Almond", "Eyes_Depth", "Eyes_UpperLid", "Mouth_Corners", "Nose_Wings", "Face_LowerCheek", "Face_Cheekbones", "Face_CheekVolume", "Face_CheekHollow", "Face_JawCorner", "Face_Fullness", "Jaw_Definition"]
# (panel title, [(property, label, what minus does, what plus does)])
SETS=[
('Face',[('Face_Width','Width','narrower','wider'),('Face_Slim_V','Slim V','softer, rounder','slimmer with a V chin'),('Face_Fullness','Fullness','leaner cheeks','fuller cheeks'),('Face_LowerHeight','Lower face height','shorter','longer'),('Face_MidHeight','Middle face height','shorter','longer'),('Face_Forehead','Forehead height','lower','higher'),('Face_Temples','Temples','narrower','wider'),('Face_Cheekbones','Cheekbone width','narrower','wider'),('Face_CheekVolume','Cheek volume','flatter','more forward'),('Face_CheekHollow','Cheek hollow','filled','hollow'),('Face_LowerCheek','Lower cheek','slimmer','fuller')]),
('Jaw, chin and neck',[('Jaw_Definition','Jawline definition','softer','sharper'),('Face_JawTaper','Jaw taper','straighter','tapers more'),('Face_JawCorner','Jaw corner','rounder','squarer'),('Chin_Width','Chin width','narrower','wider'),('Chin_Height','Chin height','shorter','longer'),('Chin_Forward','Chin forward','back','forward'),('Chin_V','Chin point','blunter','more pointed'),('Neck_Width','Neck width','slimmer','wider')]),
('Eyes',[('Eyes_Size','Size','smaller','bigger'),('Eyes_Spacing','Spacing','closer','wider apart'),('Eyes_Height','Height','lower','higher'),('Eyes_Tilt','Tilt','outer corners down','outer corners up'),('Eyes_Round_Almond','Round to almond','rounder','almond'),('Eyes_Depth','Depth','forward','deeper set'),('Eyes_UpperLid','Upper lid fold','open, larger lid','hooded'),('Eye_OuterCorner','Outer corner','lower','higher'),('Eye_InnerCorner','Inner corner','lower','higher'),('Eyes_IrisSize','Iris size','smaller','bigger'),('Eyes_LookSide','Look sideways','to one side','to the other'),('Eyes_LookUp','Look up or down','down','up')]),
('Eyelid lines',[('Lid_Upper_Inner','Upper, inner third','lower','higher'),('Lid_Upper_Middle','Upper, middle','lower','higher'),('Lid_Upper_Outer','Upper, outer third','lower','higher'),('Lid_Lower_Inner','Lower, inner third','lower','higher'),('Lid_Lower_Middle','Lower, middle','lower','higher'),('Lid_Lower_Outer','Lower, outer third','lower','higher')]),
('Brows',[('Brow_Height','Height','lower','higher'),('Brow_Arch','Arch','flatter','more arched'),('Brow_Angle','Angle','outer end down','outer end up'),('Brow_Ridge','Brow bone','flatter','stronger')]),
('Nose',[('Nose_Size','Size','smaller','bigger'),('Nose_Width','Width','narrower','wider'),('Nose_Length','Length','shorter','longer'),('Nose_Projection','Projection','flatter','further out'),('Nose_Bridge','Bridge height','lower','higher'),('Nose_BridgeNarrow','Bridge width','wider','narrower'),('Nose_Tip','Tip up or down','down','up'),('Nose_TipSize','Tip size','finer','rounder'),('Nose_Wings','Nostril wings','smaller','larger')]),
('Mouth',[('Mouth_Width','Width','narrower','wider'),('Mouth_Height','Height','lower','higher'),('Mouth_Forward','Forward','back','forward'),('Mouth_Corners','Corners','down','up'),('Lip_Thickness','Lip thickness','thinner','fuller'),('Lip_Upper','Upper lip','thinner','fuller'),('Lip_Lower','Lower lip','thinner','fuller'),('Lip_Cupid',"Cupid's bow",'softer','sharper')]),
('Ears',[('Ear_Size','Size','smaller','bigger'),('Ear_Height','Height','lower','higher')])]
LOOK=[('Look_EyeMakeup','Eye make-up'),('Look_LipColour','Lip colour strength'),('Look_LipHue','Lip hue'),('Look_Blush','Blush'),('Look_JawShadow','Jaw shadow'),('Look_SkinLightness','Skin lightness'),('Look_SkinWarmth','Skin warmth'),('Look_EyeHue','Eye hue'),('Look_HairHue','Hair hue')]
NAMES=[s[0] for g in SETS for s in g[1]]
SKIP=('Clay_View','Safe_Limits')
CHAR_TEXT='HS_Characters.json'
# ------------------------------------------------------------------ the face object
def panel():
    p=bpy.data.objects.get('FACE_PANEL');return p if p is not None and 'Refine' in p else None
def face():return bpy.data.objects.get('HS_Face')
_note=['']
def put(k,v):
    p=panel()
    if p is None or k not in p:return
    p[k]=int(round(v)) if isinstance(p[k],int) else float(v);p.update_tag()
def get(k,d=0.):
    p=panel();return p.get(k,d) if p is not None else d
def default(k):
    try:return panel().id_properties_ui(k).as_dict().get('default',0)
    except Exception:return 0
def values():
    p=panel();return {k:p[k] for k in p.keys() if isinstance(p[k],(int,float))}
def weights():
    """how much of each face every part really uses"""
    w={f:max(get('Preset_'+f),0.) for f in FACES+['Base']};t=max(sum(w.values()),1e-3);w={f:x/t for f,x in w.items()};o={}
    for p,_ in PARTS[:6]:i=int(get('Part_'+p,0));o[p]=dict(w) if i==0 else {(FACES+['Base'])[i-1]:1.}
    return o
def sliders():return {s:get(s) for s in NAMES}
def set_slider(s,x):
    _note[0]=''
    if get('Safe_Limits',1):
        c=clamp(s,x,weights(),sliders(),NAMES)
        if abs(c-x)>1e-4:_note[0]=group_of(s)+', '+label(s).lower()+': at its safe limit for this face'
        x=c
    put(s,x)
def settle():
    """after a change of face or part, pull sliders back inside the limits of the new face"""
    if not get('Safe_Limits',1):return
    w=weights();sl=sliders()
    for s in NAMES:
        if sl[s]:
            lo,hi=one(s,w,sl);c=max(lo,min(hi,sl[s]))
            if abs(c-sl[s])>1e-6:put(s,c);sl[s]=c
def label(s):return next((q[1] for g in SETS for q in g[1] if q[0]==s),s)
# ------------------------------------------------------------------ controls: they read and write FACE_PANEL directly
def P_float(k,name,lo,hi,desc,setter=None,df=0.):
    def g(self):return float(get(k,df))
    def s(self,v):(setter(k,v) if setter else put(k,v))
    return FloatProperty(name=name,description=desc,min=lo,max=hi,default=df,get=g,set=s,options=set(),precision=2,step=5)
def P_left(k,name,desc):
    def g(self):return max(-1.,min(1.,get(k)+get('Side_'+k)))
    def s(self,v):put('Side_'+k,v-get(k))
    return FloatProperty(name=name,description=desc+'. Her left side only',min=-1.,max=1.,get=g,set=s,options=set(),precision=2,step=5)
def P_enum(k,items,desc,after=None):
    def g(self):return int(get(k,0))
    def s(self,v):
        put(k,v)
        if after:after()
    return EnumProperty(name=k,description=desc,items=items,get=g,set=s,options=set())
def P_bool(k,name,desc,after=None):
    def g(self):return bool(get(k,0))
    def s(self,v):
        put(k,int(v))
        if after:after()
    return BoolProperty(name=name,description=desc,get=g,set=s,options=set())
def preset_set(k,v):put(k,v);settle()
def symmetric_changed():_note[0]=''
def clay_changed():apply_clay(bool(get('Clay_View',0)))
def sculpt_g(self):return 1 if get('Refine')>.5 else 0
def sculpt_s(self,v):put('Refine',float(v))
def blink_g(self):
    o=face();k=o.data.shape_keys.key_blocks.get('EXPR_UprLidDnLeft') if o else None;return k.value if k else 0.
def blink_s(self,v):
    for q in('Left','Right'):face().data.shape_keys.key_blocks['EXPR_UprLidDn'+q].value=v
A={}
A['sculpt']=EnumProperty(name='Sculpt',items=[('R8','R8 original','The accepted R8 faces, unchanged',0),('R9','Refined','R9 sculpt: finer nose, cheekbones, lips, chin and neck. Sliders also reach a little further',1)],get=sculpt_g,set=sculpt_s,options=set())
A['refine']=P_float('Refine','Refined sculpt',0.,1.,'Blend between the R8 sculpt (0) and the refined sculpt (1)')
A['safe']=P_bool('Safe_Limits','Safe','Stop each slider before the skin folds or touches. The limit depends on the face and on the other sliders',settle)
A['symmetric']=P_bool('Symmetry','Symmetry','On: both sides alike. Off: her left side gets its own sliders',symmetric_changed)
A['clay']=P_bool('Clay_View','Clay','Plain clay without hair, brows, lashes and make-up, to judge the sculpt',clay_changed)
A['hair_follow']=P_float('Hair_Follow','Hair follows head',0.,1.,'Hair moves with the head shape. Set to 0 to speed up sliders',df=1.)
A['blink']=FloatProperty(name='Blink test',description='Close the eyes to check the lids. Not part of the character',min=0.,max=1.,get=blink_g,set=blink_s,options=set())
A['metal']=P_enum('Face2_Metal',[('0','Auto','Shown with the Face 2 look',0),('1','On','Always shown',1),('2','Off','Never shown',2)],'Metal pieces of Face 2')
for f in FACES+['Base']:A['Preset_'+f]=P_float('Preset_'+f,'Base face' if f=='Base' else 'Face '+f[-1],0.,1.,'Share of this face in the mix. The shares are balanced automatically',preset_set)
for p,t in PARTS:
    it=[('0','Mix','Follow the mix above',0)]+[(str(i),str(i),f'Take this from Face {i}',i) for i in(1,2,3,4)]
    it+=[('5','B','Take this from the plain base face',5)] if p!='Hair' else [('6','None','No hair',6)]
    A['Part_'+p]=P_enum('Part_'+p,it,t,settle if p not in('Look','Hair') else None)
for s in SHAPES:A[s]=P_float(s,{'Shape_SlimV':'Slim V'}.get(s,s[6:]),0.,1.,'Face-shape type, added on top of the current face')
for _,g in SETS:
    for s,t,a,b in g:
        A[s]=P_float(s,t,-1.,1.,f'Minus: {a}. Plus: {b}',set_slider)
        if s in PAIR:A['L_'+s]=P_left(s,t,f'Minus: {a}. Plus: {b}')
for s,t in LOOK:lo,hi={'Look_EyeMakeup':(0,1.5),'Look_LipColour':(0,1.6),'Look_Blush':(0,1),'Look_JawShadow':(0,1.8)}.get(s,(-1,1) if s.startswith('Look_Skin') else (-.5,.5));A[s]=P_float(s,t,lo,hi,t,df=1. if s in('Look_EyeMakeup','Look_LipColour','Look_JawShadow') else 0.)
A['strength']=FloatProperty(name='Strength',description='How far random characters move away from the four faces',min=0.,max=1.,default=.5)
A['seed']=IntProperty(name='Number',description='Same number, same character',default=1,min=0)
A['r_mix']=BoolProperty(name='Face mix',default=True);A['r_parts']=BoolProperty(name='Swap features',default=True);A['r_shape']=BoolProperty(name='Sliders',default=True);A['r_look']=BoolProperty(name='Make-up',default=True);A['r_hair']=BoolProperty(name='Hair',default=True)
A['back']=StringProperty(options={'HIDDEN'})
A['char_name']=StringProperty(name='Name',description='Name for the character you save',default='My character')
A['frame']=EnumProperty(name='Framing',items=[('HEAD','Head','Whole head'),('FACE','Face','Face only'),('EYES','Eyes','Close on the eyes'),('MOUTH','Mouth','Close on nose and mouth')],default='HEAD',update=lambda s,c:frame_view(s.frame))
HSL_Props=type('HSL_Props',(bpy.types.PropertyGroup,),{'__annotations__':A})
# ------------------------------------------------------------------ characters
def character(name='Character'):
    v=values();return dict(format='HumanStudio.FaceLab.Character',version=1,name=name,values={k:(round(x,4) if isinstance(x,float) else x) for k,x in v.items() if k not in SKIP and (x!=default(k) or k in('Refine','Preset_Face1','Preset_Base','Preset_Face2','Preset_Face3','Preset_Face4'))})
def load_character(d):
    """unknown names are skipped, missing ones go back to their default, numbers are kept inside the slider range"""
    v=d.get('values') if isinstance(d,dict) else None
    if not isinstance(v,dict) or d.get('format')!='HumanStudio.FaceLab.Character':raise ValueError('This is not a Face Lab character file')
    p=panel();bad=[]
    for k in list(p.keys()):
        if k in SKIP or not isinstance(p[k],(int,float)):continue
        x=v.get(k,default(k))
        if isinstance(x,bool) or not isinstance(x,(int,float)) or x!=x:bad.append(k);x=default(k)
        u=p.id_properties_ui(k).as_dict();put(k,max(u.get('min',-1e9),min(u.get('max',1e9),x)))
    _note[0]='';return bad+[k for k in v if k not in p]
def store():
    t=bpy.data.texts.get(CHAR_TEXT)
    try:return json.loads(t.as_string()) if t else []
    except Exception:return []
def store_write(L):
    t=bpy.data.texts.get(CHAR_TEXT) or bpy.data.texts.new(CHAR_TEXT);t.clear();t.write(json.dumps(L,indent=1))
# where random characters stay at normal strength (low, high); above strength 0.6 they open up towards the full range
NICE={'Face_JawTaper':(-.12,.6),'Face_LowerHeight':(-.6,.2),'Face_MidHeight':(-.55,.25),'Face_LowerCheek':(-.55,.35),'Face_Fullness':(-.5,.6),'Face_Slim_V':(-.3,.6),'Face_JawCorner':(-.4,.25),'Face_Forehead':(-.4,.3),'Face_Temples':(-.35,.3),'Chin_Width':(-.5,.2),'Chin_Height':(-.35,.35),'Chin_Forward':(-.25,.45),'Chin_V':(-.3,.45),'Jaw_Definition':(-.1,.7),'Neck_Width':(-.5,.05),
'Eyes_Size':(-.25,.8),'Eyes_Spacing':(-.45,.35),'Eyes_Height':(-.35,.25),'Eyes_Tilt':(-.3,.65),'Eyes_Depth':(-.4,.25),'Eyes_IrisSize':(-.2,.6),'Eye_InnerCorner':(-.5,.2),'Brow_Height':(-.35,.35),'Brow_Arch':(-.4,.5),'Brow_Angle':(-.1,.45),'Brow_Ridge':(-.5,.15),
'Nose_Size':(-.65,.12),'Nose_Width':(-.5,.15),'Nose_Length':(-.55,.25),'Nose_Projection':(-.4,.3),'Nose_Tip':(-.1,.7),'Nose_TipSize':(-.7,.1),'Nose_Wings':(-.7,.1),'Nose_Bridge':(-.35,.4),'Mouth_Width':(-.45,.35),'Mouth_Height':(-.3,.35),'Mouth_Forward':(-.25,.3),'Mouth_Corners':(.0,.65),'Lip_Thickness':(-.35,.55),'Lip_Upper':(-.2,.6),'Lip_Lower':(-.4,.45),'Ear_Size':(-.5,.25),'Ear_Height':(-.2,.3)}
def random_values(rg,a,what=('mix','parts','shape','look','hair'),base=None):
    """a new character as plain numbers. a = strength 0..1. Kept inside the conditional limits"""
    v=dict(base or {});F5=FACES+['Base']
    if 'mix' in what:
        lead=rg.random()<.35;w=[rg.gammavariate(.8,1.) for _ in FACES]
        if lead:w[rg.randrange(4)]+=2.
        t=sum(w) or 1.
        for f,x in zip(FACES,w):v['Preset_'+f]=round(x/t,3)
        v['Preset_Base']=0.
    if 'parts' in what:
        for p,_ in PARTS[:6]:v['Part_'+p]=rg.randint(1,4) if rg.random()<.12+.30*a else 0
    if 'shape' in what:
        for s in SHAPES:v[s]=0.
        if rg.random()<.25+.35*a:v[rg.choice([s for s in SHAPES if s!='Shape_Square' or rg.random()<.25])]=round(rg.uniform(.2,.75)*(.4+.8*a),3)
        for s in NAMES:
            v[s]=0.
            if s in('Eyes_LookSide','Eyes_LookUp'):continue
            if rg.random()<.60:
                lo,hi=NICE.get(s,(-.45,.45));t=max(0.,(a-.6)/.4);lo+=(-.85-lo)*t;hi+=(.85-hi)*t;m=(lo+hi)/2;v[s]=round(max(lo,min(hi,rg.gauss(m,(hi-lo)*.42)))*min(1.,.25+1.1*a),3)
        w={f:max(v.get('Preset_'+f,0.),0.) for f in F5};t=max(sum(w.values()),1e-3);pk={p:({f:x/t for f,x in w.items()} if not v.get('Part_'+p,0) else {F5[int(v['Part_'+p])-1]:1.}) for p,_ in PARTS[:6]}
        q=apply(pk,{s:v[s] for s in NAMES},names=NAMES);v.update({s:round(x,3) for s,x in q.items()})
    if 'look' in what:
        k=rg.randint(1,4);v['Part_Look']=k;v['Look_EyeMakeup']=round(rg.uniform(.4,1.1),2);v['Look_LipColour']=round(rg.uniform(.65,1.1),2);v['Look_LipHue']=round(rg.uniform(-.035,.01),3);v['Look_Blush']=round(max(0,rg.uniform(-.2,.35)),2);v['Look_JawShadow']=1.
        # the four skins were lit differently in the pictures, so start from an evened-out tone
        v['Look_SkinLightness']=round({1:0.,2:.05,3:.55,4:-.05}[k]+rg.uniform(-.35,.15),2);v['Look_SkinWarmth']=round({1:-.1,2:.55,3:.55,4:0.}[k]+rg.uniform(-.2,.3),2);v['Look_EyeHue']=round(rg.uniform(-.5,.5),2) if rg.random()<.45 else 0.;v['Face2_Metal']=2
    if 'hair' in what:v['Part_Hair']=rg.randint(1,4);v['Look_HairHue']=round(rg.uniform(-.02,.02) if v['Part_Hair']==1 else rg.uniform(-.12,.12),3)
    v['Refine']=1.;return v
# ------------------------------------------------------------------ clay view, cameras
CLAY={'HS_Skin':'LAB_Clay','HS_Lips':'LAB_Clay','HS_TearDuct':'LAB_Clay','HS_Sclera':'LAB_ClayEye','HS_Mouth':'LAB_ClayEye','HS_Iris':'LAB_ClayIris','HS_Cornea':'LAB_ClayCornea'}
KEYLIGHT={False:((-.40,.52,-.10),.85,12.4,3.8),True:((-.80,.80,-.35),.42,15.5,2.1)}
def apply_clay(on):
    from mathutils import Vector
    me=face().data;back={b:a for a,b in CLAY.items()}
    if on:
        me['LAB_slots']=json.dumps([m.name if m else '' for m in me.materials])
        for i,m in enumerate(me.materials):
            if m and m.name in CLAY:m.use_fake_user=True;me.materials[i]=bpy.data.materials[CLAY[m.name]]
    elif 'LAB_slots' in me:
        for i,n in enumerate(json.loads(me['LAB_slots'])):
            if n in bpy.data.materials:me.materials[i]=bpy.data.materials[n]
        del me['LAB_slots']
    k,f=bpy.data.objects.get('HS_Light'),bpy.data.objects.get('HS_Light.001');loc,size,e,fill=KEYLIGHT[on]
    if k and f:k.location=loc;k.data.size=size;k.data.energy=e;f.data.energy=fill;k.rotation_euler=(Vector((0,0,-1.6))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
FRAMES={'HEAD':(.262,(0,.03,-.022)),'FACE':(.185,(0,.0,-.034)),'EYES':(.088,(0,0.,.002)),'MOUTH':(.095,(0,0.,-.058))}
def turner():return next((o for o in bpy.data.objects if o.name.startswith('CAMERA_TURN')),None)
def frame_view(n):
    c=bpy.context.scene.camera;t=turner()
    if c and t:h,l=FRAMES[n];c.data.angle=2*math.atan(h/2/1.6);t.location=l
def camera_view(ctx):
    for w in ctx.window_manager.windows:
        for a in w.screen.areas:
            if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA'
VIEWS=[('L90','Side L',90,0),('L45','45 L',45,0),('FRONT','Front',0,0),('R45','45 R',-45,0),('R90','Side R',-90,0),('LOW','Below',0,-22),('HIGH','Above',0,22)]
# ------------------------------------------------------------------ buttons
class Base_:
    bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return panel() is not None
def keep_back(c):c.scene.hs_lab.back=json.dumps(character('Before'))
class HSL_OT_preset(Base_,bpy.types.Operator):
    """Use this face for everything: sliders, features and make-up go back to its own look"""
    bl_idname='hsl.preset';bl_label='Use this face';face_:StringProperty()
    def execute(s,c):
        keep_back(c)
        for f in FACES+['Base']:put('Preset_'+f,float(f==s.face_))
        for p,_ in PARTS:put('Part_'+p,0)
        reset('SLIDERS');reset('LOOK');return {'FINISHED'}
class HSL_OT_equal(Base_,bpy.types.Operator):
    """Give all four faces the same share"""
    bl_idname='hsl.equal';bl_label='Equal mix'
    def execute(s,c):
        for f in FACES:put('Preset_'+f,.25)
        put('Preset_Base',0.);settle();return {'FINISHED'}
def reset(scope):
    g=next((q[1] for q in SETS if q[0]==scope),None);k=[]
    if g:k=[s[0] for s in g]
    elif scope in('SLIDERS','ALL'):k=NAMES+SHAPES
    elif scope=='SHAPES':k=SHAPES
    elif scope=='SIDES':k=[]
    elif scope in A:k=[scope]
    for s in k:
        put(s,default(s))
        if s in PAIR:put('Side_'+s,0.)
    if scope=='SIDES':[put('Side_'+s,0.) for s in PAIR]
    if scope in('LOOK','ALL'):[put(s,default(s)) for s,_ in LOOK]+[put('Face2_Metal',0),put('Part_Look',0),put('Part_Hair',0)]
    if scope in('PARTS','ALL'):[put('Part_'+p,0) for p,_ in PARTS[:6 if scope=='PARTS' else 8]]
    if scope=='ALL':
        for f in FACES+['Base']:put('Preset_'+f,float(f=='Face1'))
        put('Symmetry',1);put('Hair_Follow',1.);blink_s(None,0.)
    _note[0]=''
class HSL_OT_reset(Base_,bpy.types.Operator):
    """Back to the starting value"""
    bl_idname='hsl.reset';bl_label='Reset';scope:StringProperty()
    def execute(s,c):
        if s.scope in('ALL','SLIDERS'):keep_back(c)
        reset(s.scope);return {'FINISHED'}
class HSL_OT_mirror(Base_,bpy.types.Operator):
    """Copy one side of the face to the other"""
    bl_idname='hsl.mirror';bl_label='Mirror';to:StringProperty()
    def execute(s,c):
        for k in PAIR:
            if s.to=='RIGHT':put(k,max(-1.,min(1.,get(k)+get('Side_'+k))))
            put('Side_'+k,0.)
        return {'FINISHED'}
class HSL_OT_view(Base_,bpy.types.Operator):
    """Turn the camera"""
    bl_idname='hsl.view';bl_label='View';v:StringProperty()
    def execute(s,c):
        _,_,z,x=next(q for q in VIEWS if q[0]==s.v);t=turner()
        if t is None:s.report({'WARNING'},'Camera helper not found');return {'CANCELLED'}
        t.rotation_mode='ZXY';t.rotation_euler=(math.radians(-x),0,math.radians(z));camera_view(c);return {'FINISHED'}
class HSL_OT_shading(Base_,bpy.types.Operator):
    """Look through the camera with this viewport shading"""
    bl_idname='hsl.shading';bl_label='Viewport';t:StringProperty()
    def execute(s,c):
        for a in c.screen.areas if c.screen else []:
            if a.type=='VIEW_3D':a.spaces.active.shading.type=s.t;a.spaces.active.overlay.show_overlays=False;a.spaces.active.show_gizmo=False
        camera_view(c);return {'FINISHED'}
class HSL_OT_random(Base_,bpy.types.Operator):
    """Make a new character. The number above decides which one, and goes up by one each time"""
    bl_idname='hsl.random';bl_label='Random character';vary:BoolProperty(options={'SKIP_SAVE'})
    def execute(s,c):
        L=c.scene.hs_lab;keep_back(c);rg=random.Random(L.seed);b=values()
        if s.vary:
            sl=sliders()
            for k in NAMES:
                if k not in('Eyes_LookSide','Eyes_LookUp'):sl[k]=max(-1.,min(1.,sl[k]+rg.gauss(0,.05+.20*L.strength)))
            for k,x in apply(weights(),sl,names=NAMES).items():put(k,x)
        else:
            w=[k for k in('mix','parts','shape','look','hair') if getattr(L,'r_'+k)];v=random_values(rg,L.strength,w,b)
            for k in v:
                if k not in SKIP and v[k]!=b.get(k):put(k,v[k])
            if 'shape' in w:[put('Side_'+k,0.) for k in PAIR]
            settle()
        L.seed+=1;_note[0]='';return {'FINISHED'}
class HSL_OT_back(Base_,bpy.types.Operator):
    """Return to the character before the last preset, random or reset button"""
    bl_idname='hsl.back';bl_label='Previous'
    @classmethod
    def poll(cls,c):return panel() is not None and bool(c.scene.hs_lab.back)
    def execute(s,c):
        L=c.scene.hs_lab;d=json.loads(L.back);keep_back(c);load_character(d);return {'FINISHED'}
class HSL_OT_keep(Base_,bpy.types.Operator):
    """Add the current character to the list in this Blender file"""
    bl_idname='hsl.keep';bl_label='Keep in this file'
    def execute(s,c):
        L=store();n=c.scene.hs_lab.char_name.strip() or 'Character';u=n;i=2
        while any(q['name']==u for q in L):u=f'{n} {i}';i+=1
        L.append(character(u));store_write(L);s.report({'INFO'},u+' added');return {'FINISHED'}
class HSL_OT_pick(Base_,bpy.types.Operator):
    """Load this character"""
    bl_idname='hsl.pick';bl_label='Load character';i:IntProperty()
    def execute(s,c):keep_back(c);load_character(store()[s.i]);return {'FINISHED'}
class HSL_OT_drop(Base_,bpy.types.Operator):
    """Remove this character from the list"""
    bl_idname='hsl.drop';bl_label='Remove character';i:IntProperty()
    def execute(s,c):L=store();L.pop(s.i);store_write(L);return {'FINISHED'}
class HSL_OT_save(Base_,bpy.types.Operator,ExportHelper):
    """Save the current character as a small file"""
    bl_idname='hsl.save';bl_label='Save character file';filename_ext='.json';filter_glob:StringProperty(default='*.json',options={'HIDDEN'})
    def execute(s,c):
        with open(s.filepath,'w',encoding='utf-8') as f:json.dump(character(c.scene.hs_lab.char_name),f,indent=1)
        s.report({'INFO'},'Saved '+os.path.basename(s.filepath));return {'FINISHED'}
class HSL_OT_load(Base_,bpy.types.Operator,ImportHelper):
    """Load a character file"""
    bl_idname='hsl.load';bl_label='Load character file';filename_ext='.json';filter_glob:StringProperty(default='*.json',options={'HIDDEN'})
    def execute(s,c):
        keep_back(c)
        try:
            with open(s.filepath,encoding='utf-8') as f:d=json.load(f)
            bad=load_character(d)
        except (OSError,ValueError) as e:s.report({'ERROR'},'Could not load: '+str(e));return {'CANCELLED'}
        c.scene.hs_lab.char_name=str(d.get('name','Character'))
        if bad:s.report({'WARNING'},f'{len(bad)} unknown values skipped')
        return {'FINISHED'}
# ------------------------------------------------------------------ pictures on the preset buttons
_pc=[None]
def icon(n):
    im=bpy.data.images.get(n)
    if im is None:return 0
    try:
        if _pc[0] is None:
            _pc[0]=bpy.utils.previews.new()
        if n not in _pc[0]:q=_pc[0].new(n);q.image_size=im.size[:];q.image_pixels_float=im.pixels[:]
        return _pc[0][n].icon_id
    except Exception:return 0
# ------------------------------------------------------------------ the panel
class V_:bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Face Lab'
class HSL_PT_main(V_,bpy.types.Panel):
    bl_idname='HSL_PT_main';bl_label='Face Lab'
    def draw(s,c):
        l=s.layout
        if panel() is None:l.label(text='Open HS_Face_Customizer_R9.blend',icon='INFO');return
        L=c.scene.hs_lab;r=l.row();r.scale_y=1.25;r.prop(L,'sculpt',expand=True);r=l.row(align=True);r.prop(L,'safe',toggle=True,icon='CHECKMARK' if L.safe else 'BLANK1');r.prop(L,'symmetric',toggle=True,icon='MOD_MIRROR');r.prop(L,'clay',toggle=True,icon='SHADING_SOLID')
        if _note[0]:l.label(text=_note[0],icon='INFO')
        r=l.row(align=True);r.operator('hsl.back',icon='LOOP_BACK');r.operator('hsl.reset',text='Start over',icon='FILE_REFRESH').scope='ALL'
class Sub(V_):
    bl_parent_id='HSL_PT_main'
    @classmethod
    def poll(cls,c):return panel() is not None
class HSL_PT_identity(Sub,bpy.types.Panel):
    bl_label='Identity'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab;g=l.grid_flow(row_major=True,columns=5,even_columns=True,align=True)
        for f in FACES+['Base']:
            b=g.column(align=True);i=icon('HS_Thumb_'+f)
            if i:b.template_icon(icon_value=i,scale=3.6)
            b.operator('hsl.preset',text=f[-1] if f!='Base' else 'Base',depress=get('Preset_'+f)>.999).face_=f
        w=weights_all();q=l.column(align=True)
        for f in FACES+['Base']:r=q.row(align=True);r.prop(L,'Preset_'+f,slider=True);t=r.row();t.ui_units_x=2.2;t.label(text=f'{w[f]*100:.0f}%')
        l.operator('hsl.equal')
def weights_all():w={f:max(get('Preset_'+f),0.) for f in FACES+['Base']};t=max(sum(w.values()),1e-3);return {f:x/t for f,x in w.items()}
class HSL_PT_parts(Sub,bpy.types.Panel):
    bl_label='Take features from'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab;q=l.column(align=True)
        for p,t in PARTS[:6]:r=q.split(factor=.34,align=True);r.label(text=t);r.row(align=True).prop(L,'Part_'+p,expand=True)
        l.operator('hsl.reset',text='All follow the mix').scope='PARTS'
class HSL_PT_shape(Sub,bpy.types.Panel):
    bl_label='Shape the face'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab
        if not L.symmetric:
            l.label(text='Columns: her right, her left');r=l.row(align=True);r.operator('hsl.mirror',text='Copy right to left').to='LEFT';r.operator('hsl.mirror',text='Copy left to right').to='RIGHT'
        l.operator('hsl.reset',text='Reset all sliders',icon='LOOP_BACK').scope='SLIDERS'
class HSL_PT_types(Sub,bpy.types.Panel):
    bl_parent_id='HSL_PT_shape';bl_label='Face-shape types';bl_options={'DEFAULT_CLOSED'}
    def draw_header_preset(s,c):s.layout.operator('hsl.reset',text='',icon='LOOP_BACK',emboss=False).scope='SHAPES'
    def draw(s,c):
        q=s.layout.column(align=True)
        for k in SHAPES:q.prop(c.scene.hs_lab,k,slider=True)
def group_panel(n,g):
    def head(s,c):s.layout.operator('hsl.reset',text='',icon='LOOP_BACK',emboss=False).scope=n
    def draw(s,c):
        L=c.scene.hs_lab;q=s.layout.column(align=True);two=not L.symmetric
        for k,t,_,_ in g:
            r=q.row(align=True);r.prop(L,k,slider=True)
            if two and k in PAIR:r.prop(L,'L_'+k,slider=True,text='')
            b=r.row(align=True);b.enabled=abs(get(k))>1e-4 or abs(get('Side_'+k))>1e-4;b.operator('hsl.reset',text='',icon='X').scope=k
    return type('HSL_PT_g_'+''.join(ch for ch in n if ch.isalpha()),(Sub,bpy.types.Panel),dict(bl_parent_id='HSL_PT_shape',bl_label=n,bl_options={'DEFAULT_CLOSED'},draw=draw,draw_header_preset=head))
GP=[group_panel(*q) for q in SETS]
class HSL_PT_look(Sub,bpy.types.Panel):
    bl_label='Hair and make-up';bl_options={'DEFAULT_CLOSED'}
    def draw_header_preset(s,c):s.layout.operator('hsl.reset',text='',icon='LOOP_BACK',emboss=False).scope='LOOK'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab;q=l.column(align=True)
        for p,t in PARTS[6:]:r=q.split(factor=.34,align=True);r.label(text=t);r.row(align=True).prop(L,'Part_'+p,expand=True)
        r=q.split(factor=.34,align=True);r.label(text='Face 2 metal');r.row(align=True).prop(L,'metal',expand=True);q=l.column(align=True)
        for k,_ in LOOK:q.prop(L,k,slider=True)
        l.prop(L,'hair_follow',slider=True)
class HSL_PT_chars(Sub,bpy.types.Panel):
    bl_label='Characters'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab;S=store();b=l.box();b.label(text='Random',icon='FILE_REFRESH');r=b.row(align=True);r.prop(L,'strength',slider=True);r.prop(L,'seed');g=b.grid_flow(columns=2,align=True)
        for k in('r_mix','r_parts','r_shape','r_look','r_hair'):g.prop(L,k)
        r=b.row(align=True);r.scale_y=1.2;r.operator('hsl.random');r.operator('hsl.random',text='Vary this one').vary=True
        l.label(text='In this file');g=l.grid_flow(row_major=True,columns=4,even_columns=True,align=True)
        for i,q in enumerate(S):
            k=g.column(align=True);n=icon('HS_Char_'+q['name'])
            if n:k.template_icon(icon_value=n,scale=4.2)
            r=k.row(align=True);r.operator('hsl.pick',text=q['name']).i=i
            if not n:r.operator('hsl.drop',text='',icon='X').i=i
        l.prop(L,'char_name');l.operator('hsl.keep',icon='ADD');r=l.row(align=True);r.operator('hsl.save',text='Save file',icon='EXPORT');r.operator('hsl.load',text='Load file',icon='IMPORT')
class HSL_PT_view(Sub,bpy.types.Panel):
    bl_label='View'
    def draw(s,c):
        l=s.layout;L=c.scene.hs_lab;q=l.column(align=True);r=q.row(align=True)
        for i,t,_,_ in VIEWS[:5]:r.operator('hsl.view',text=t).v=i
        r=q.row(align=True)
        for i,t,_,_ in VIEWS[5:]:r.operator('hsl.view',text=t).v=i
        l.row(align=True).prop(L,'frame',expand=True);r=l.row(align=True)
        for t,n in(('SOLID','Solid'),('MATERIAL','Material'),('RENDERED','Rendered')):r.operator('hsl.shading',text=n).t=t
        l.prop(L,'blink',slider=True);l.operator('render.render',text='Render picture',icon='RENDER_STILL')
CLASSES=[HSL_Props,HSL_OT_preset,HSL_OT_equal,HSL_OT_reset,HSL_OT_mirror,HSL_OT_view,HSL_OT_shading,HSL_OT_random,HSL_OT_back,HSL_OT_keep,HSL_OT_pick,HSL_OT_drop,HSL_OT_save,HSL_OT_load,HSL_PT_main,HSL_PT_identity,HSL_PT_view,HSL_PT_parts,HSL_PT_shape,HSL_PT_types]+GP+[HSL_PT_look,HSL_PT_chars]
def register():
    # the same script may be inside the file and installed as an add-on: the later one replaces the earlier one
    if hasattr(bpy.types.Scene,'hs_lab'):del bpy.types.Scene.hs_lab
    for k in reversed(CLASSES):
        t=next(q for q in(bpy.types.PropertyGroup,bpy.types.Operator,bpy.types.Panel) if issubclass(k,q));o=t.bl_rna_get_subclass_py(k.__name__) or getattr(bpy.types,k.__name__,None)
        if o is not None:
            try:bpy.utils.unregister_class(o)
            except Exception:pass
    for k in CLASSES:bpy.utils.register_class(k)
    bpy.types.Scene.hs_lab=PointerProperty(type=HSL_Props)
def unregister():
    if hasattr(bpy.types.Scene,'hs_lab'):del bpy.types.Scene.hs_lab
    for k in reversed(CLASSES):
        try:bpy.utils.unregister_class(k)
        except Exception:pass
    if _pc[0] is not None:
        bpy.utils.previews.remove(_pc[0]);_pc[0]=None
if __name__=='__main__':register()
