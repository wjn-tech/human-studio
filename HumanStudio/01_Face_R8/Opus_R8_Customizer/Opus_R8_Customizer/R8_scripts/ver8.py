import bpy,numpy as np,json,sys,math,os
f=sys.argv[1];bpy.ops.wm.open_mainfile(filepath=f);sc=bpy.context.scene;pn=bpy.data.objects['FACE_PANEL'];ob=bpy.data.objects['HS_Face'];D0={k:pn[k] for k in pn.keys() if k[0]!='_'}
IDS=list(bpy.data.objects)+list(bpy.data.shape_keys)+[m.node_tree for m in bpy.data.materials if m.use_nodes]
def upd():pn.update_tag();bpy.context.view_layer.update()
def setp(**k):
    for n,v in D0.items():pn[n]=type(v)(k.get(n,v))
    if any(n.startswith('Preset_') for n in k):
        for n in D0:
            if n.startswith('Preset_') and n not in k:pn[n]=0.
    upd()
upd()
if __name__=='__main__':
    nd=0;bad=[]
    for i in IDS:
        if i.animation_data:
            for q in i.animation_data.drivers:nd+=1;(bad.append((i.name,q.data_path)) if not q.driver.is_valid else None)
    print('drivers',nd,'invalid',len(bad),bad[:4]);print('simple (no script permission needed)',all(q.driver.is_simple_expression for i in IDS if i.animation_data for q in i.animation_data.drivers))
    C=json.load(open('/home/claude/hs/work/ref8.json'));V=np.load('/home/claude/hs/work/ref8.npz')['V'];ob.modifiers[0].show_viewport=False;E=[]
    for c,v in zip(C,V):
        k={'Preset_'+a:float(b) for a,b in c['presets'].items()};k.update({'Part_'+a:int(b) for a,b in c['parts'].items()});k.update(c['sl']);k.update(c['sh']);setp(**k);q=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.zeros(len(q.vertices)*3,np.float32);q.vertices.foreach_get('co',a);E.append(float(np.abs(a.reshape(-1,3)*1000-v).max()))
    print('largest difference to the maths, mm',np.round(E,4).tolist());ob.modifiers[0].show_viewport=True
    z=np.load('/home/claude/hs/work/r8_scene.npz')
    for i,f_ in enumerate(('Face1','Face2','Face3','Face4'),1):
        setp(**{'Preset_'+f_:1.});dg=bpy.context.evaluated_depsgraph_get();r=[]
        for n,k in(('HS_EyeMakeup_','dress'),('HS_Lashes_','lash'),('HS_Brows_','brow')):
            o=bpy.data.objects[n+f_].evaluated_get(dg).data;a=np.zeros(len(o.vertices)*3,np.float32);o.vertices.foreach_get('co',a);r.append(round(float(np.abs(a.reshape(-1,3)*1000-z[f'{k}{i}_V']).max()),3))
        print(f_,'riders off by mm',r,'visible',[o.name for o in bpy.data.objects if o.type in('MESH','CURVES') and not o.evaluated_get(dg).hide_render])
