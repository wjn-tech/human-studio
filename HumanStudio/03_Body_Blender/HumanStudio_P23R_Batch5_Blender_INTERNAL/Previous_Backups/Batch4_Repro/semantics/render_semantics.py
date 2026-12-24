"""Actual Blender semantic review on temporary copy of exact approved head. Source never saved."""
import bpy,numpy as np,json,sys,argparse
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--weights');ap.add_argument('--output');ap.add_argument('--broad-only',action='store_true');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []);R=Path(args.output or D/'renders');R.mkdir(exist_ok=True)
s=bpy.context.scene;head=next(o for o in s.objects if o.name.startswith('Head Canonical V2'))
for o in s.objects:
 if o.type=='MESH':o.hide_render=True
copy=head.copy();copy.data=head.data.copy();copy.name='TEMP | semantic visualization only';s.collection.objects.link(copy);copy.hide_render=False;copy.hide_set(False)
m=copy.data;N=len(m.vertices);weights=np.load(args.weights or D/'Head_Region_Weights_V2.npz');assert all(weights[k].shape==(N,) for k in weights.files)
attr=m.color_attributes.new(name='HS_semantic_display',type='FLOAT_COLOR',domain='POINT');m.color_attributes.active_color=attr
s.render.engine='BLENDER_WORKBENCH';d=s.display.shading;d.light='STUDIO';d.studio_light='paint.sl';d.color_type='VERTEX';d.show_shadows=False;d.show_cavity=True;d.cavity_type='BOTH';d.cavity_ridge_factor=.10;d.curvature_valley_factor=.08;d.background_type='WORLD';s.world=bpy.data.worlds.new('Semantic QA') if not s.world else s.world;s.world.color=(.095,.095,.095);s.display.render_aa='16'
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.resolution_x=s.render.resolution_y=1000;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';s.camera=cam
base=np.array([.24,.24,.24])
def composite(fields):
 # Use peak semantic confidence as blend opacity and weighted RGB, overlap intentional.
 ww=np.stack([weights[k] for k,col in fields]);cols=np.array([col for k,col in fields]);total=ww.sum(0)
 color=ww.T@cols/np.maximum(total[:,None],1e-12)
 a=np.minimum(1,ww.max(0))[:,None];return base[None,:]*(1-a)+a*color
def paint(colors):
 rgba=np.c_[colors,np.ones(N)];attr.data.foreach_set('color',rgba.astype(np.float32).ravel());m.update()
def render(name,dr,p,sc):
 p=Vector(p);cam.location=p+Vector(dr).normalized()*3;cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=sc;s.render.filepath=str(R/(name+'.png'));bpy.ops.render.render(write_still=True)
broad=[('forehead',(.16,.50,.95)),('temple_L',(.65,.32,.96)),('temple_R',(.65,.32,.96)),('cheek_L',(.95,.25,.21)),('cheek_R',(.95,.25,.21)),('eye_orbit_L',(.10,.88,.87)),('eye_orbit_R',(.10,.88,.87)),('nose',(.95,.65,.12)),('perioral',(.95,.30,.7)),('chin',(.20,.88,.32)),('jaw_L',(.44,.30,.84)),('jaw_R',(.44,.30,.84)),('ear_L',(.84,.48,.22)),('ear_R',(.84,.48,.22)),('neck',(.18,.54,.50))]
paint(composite(broad));render('Semantic_Regions_Front',(0,-1,0),(0,-.005,1.598),.245);render('Semantic_Regions_45',(1,-1,0),(0,-.005,1.598),.245)
if args.broad_only:raise SystemExit(0)
local=[('brow_L',(.12,.84,.95)),('brow_R',(.12,.84,.95)),('eyelid_upper_L',(.94,.25,.18)),('eyelid_upper_R',(.94,.25,.18)),('eyelid_lower_L',(.16,.42,1)),('eyelid_lower_R',(.16,.42,1)),('nose_ala_L',(.92,.72,.12)),('nose_ala_R',(.92,.72,.12)),('lips_upper',(.96,.30,.68)),('lips_lower',(.87,.60,.95))]
paint(composite(local));render('Local_Eye_Lip_Masks_Front',(0,-1,0),(0,-.055,1.574),.13);render('Local_Eye_Lip_Masks_45',(1,-1,0),(0,-.055,1.574),.13)
def heat(w):
 # Dark blue zero -> cyan mid -> yellow/red high.
 stops=np.array([[.10,.12,.20],[.10,.40,.90],[.12,.83,.73],[.98,.86,.16],[.95,.16,.12]])
 t=np.clip(w,0,1)*4;i=np.minimum(np.floor(t).astype(int),3);f=(t-i)[:,None];return stops[i]*(1-f)+stops[i+1]*f
paint(heat(weights['neck_attachment']));render('Neck_Attachment_45',(1,-1,0),(0,.01,1.53),.145)
paint(heat(weights['tissue_mobility_art']));render('Tissue_Mobility_45',(1,-1,0),(0,-.005,1.598),.245)
# Landmark review: exact source vertex positions, markers offset 0.35 mm along
# surface normal for visibility. Cyan=authored trace/extrema, amber=surface proxy.
paint(np.tile(.42,(N,3)))
land=json.load(open(D/'Head_Landmarks_V2.json'));verts=m.vertices
for name,a in land['landmarks'].items():
 i=a['vertexId'];p=Vector(a['positionWorldM'])+verts[i].normal*.00035
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.0011,location=p);o=bpy.context.object;o.name='TEMP landmark '+name;color=(.12,.85,.87,1) if a['confidence']=='high_authored_topology' else (.98,.56,.12,1)
 c=o.data.color_attributes.new(name='landmark color',type='FLOAT_COLOR',domain='POINT');o.data.color_attributes.active_color=c
 arr=np.tile(np.array(color,np.float32),(len(o.data.vertices),1));c.data.foreach_set('color',arr.ravel())
render('Landmarks_Front',(0,-1,0),(0,-.005,1.598),.245);render('Landmarks_45',(1,-1,0),(0,-.005,1.598),.245)
# Only renders saved; no .blend from this temporary scene.
print('SEMANTIC RENDERS',len(list(R.glob('*.png'))),flush=True)
