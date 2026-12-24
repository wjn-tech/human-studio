import sys;args=sys.argv[:];sys.argv=['x','/home/claude/hs/work/HS_Face_Customizer_R8.blend'];exec(open('/home/claude/hs/work/ver8.py').read().split("if __name__")[0])
from mathutils import Matrix,Vector
O='/home/claude/hs/renders/blend8/';os.makedirs(O,exist_ok=True);sc.render.image_settings.file_format='PNG';cam=sc.camera;cam.parent=None;P=json.load(open('/home/claude/hs/work/poses8.json'));KN=dict(Face1='Gold',Face2='SilverShort',Face3='SilverLong',Face4='PurpleBlue')
def pose(q):
    e=1.;R=Matrix(q['R']);t=Vector((0,0,0));c=Vector((q['c'][0],0,q['c'][1]));o=R.transposed()@((c-t)/e);cam.matrix_world=Matrix.Translation((o+R.transposed()@Vector((0,-1600,0)))*.001)@(R.transposed()@Matrix.Rotation(math.pi/2,3,'X')).to_4x4();cam.data.angle=2*math.atan(q['h']/e*.001/2/1.6)
def turn(az,el=0,h=232.,c=(0,30,-24)):
    a=math.radians(az);e_=math.radians(el);d=Vector((math.sin(a)*math.cos(e_),-math.cos(a)*math.cos(e_),math.sin(e_)));cy=0 if abs(az)<10 else 12+.32*max(0,min(abs(az),90)-35);cam.matrix_world=Matrix.Translation(Vector((0,cy,c[2]))*.001+d*1.6)@(-d).to_track_quat('-Z','Y').to_matrix().to_4x4();cam.data.angle=2*math.atan(h*.001/2/1.6)
def ren(n,res=(480,560),spp=20):sc.cycles.samples=spp;sc.render.resolution_x,sc.render.resolution_y=res;sc.render.filepath=O+n+'.png';bpy.ops.render.render(write_still=True)
if args[1]=='match':
    for f in(args[2:] or KN):
        for a in(0,45,90):
            q=P[KN[f]+'|'+str(a)];setp(**{'Preset_'+f:1.,'Eyes_LookSide':max(-1,min(1,q['gaze'][0]/12)) if a==0 else 0.,'Eyes_LookUp':max(-1,min(1,q['gaze'][1]/12)) if a==0 else 0.});pose(q);ren(f'{f}_{a}')
if args[1]=='turn':
    for f in args[2:]:
        setp(**{'Preset_'+f:1.})
        for i,(a,e) in enumerate(((0,0),(-40,0),(-88,0),(150,0),(25,20),(25,-20))):turn(a,-e);ren(f'turn_{f}_{i}',(400,470),14)
MIX=[('Face 1, eyes of 4, mouth of 3',{'Preset_Face1':1.,'Part_Eyes':4,'Part_Mouth':3,'Part_Hair':1}),('Face 3, jaw and nose of 4',{'Preset_Face3':1.,'Part_Jaw':4,'Part_Nose':4,'Part_Look':1,'Part_Hair':3}),('Half Face 1, half Face 4',{'Preset_Face1':.5,'Preset_Face4':.5,'Part_Look':4,'Part_Hair':4}),('Face 2, eyes and look of 1',{'Preset_Face2':1.,'Part_Eyes':1,'Part_Look':1,'Part_Hair':1,'Look_HairHue':-.08}),
('Jaw definition -1',{'Preset_Face1':1.,'Jaw_Definition':-1.,'Part_Hair':6}),('Jaw definition 0',{'Preset_Face1':1.,'Part_Hair':6}),('Jaw definition +1',{'Preset_Face1':1.,'Jaw_Definition':1.,'Part_Hair':6}),('Jaw +1, slim V +0.7',{'Preset_Face1':1.,'Jaw_Definition':1.,'Face_Slim_V':.7,'Part_Hair':6})]
if args[1]=='mix':
    for i,(t,q) in enumerate(MIX):setp(**q);turn(-22 if i<4 else -38);ren(f'mix_{i}',(440,520),18)
if args[1]=='blink':
    for i,f in enumerate(KN):
        setp(**{'Preset_'+f:1.,'Part_Hair':6});kb=ob.data.shape_keys.key_blocks
        for v in(0.,1.):
            for n in('UprLidDnLeft','UprLidDnRight'):kb['EXPR_'+n].value=v
            upd();turn(0,0,110.,(0,0,-6));ren(f'blink_{f}_{int(v)}',(420,260),14)
