"""Build data-oriented Texture_Baking_Report.json from repeatable bake QA."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
MASTER=R.parents[2]/'p235/out/Female_Parametric_Master_v02b5.blend'
IMMUTABLE=R.parents[2]/'p235/Art_Master_Immutable/Female_Body_ArtMaster_HighPoly.blend'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def read(n,default=None):
 p=R/n
 return json.loads(p.read_text()) if p.exists() else default
def png(p):
 a=p.read_bytes()[:26]
 assert a[:8]==b'\x89PNG\r\n\x1a\n' and a[12:16]==b'IHDR'
 w,h,b,c=struct.unpack('>IIBB',a[16:26])
 return {'file':str(p.relative_to(R)),'size':[w,h],'depth_bits':b,'png_color_type':c,'sha256':sha(p)}
ray=read('Ray_Bake_Report_1024_UDIM.json')
n=len(ray); assert n==11
gate=read('Body_BakeConfidence_Manifest.json')
normal=read('_Normal_QA.json',{})
ao=read('_Cycles_Bake_AO_1024.json',{})
zones={}
for z in ray[0]['zones']:
 a=sum(q['zones'][z]['eligible_texels'] for q in ray)
 b=sum(q['zones'][z]['valid_texels'] for q in ray)
 zones[z]={'eligible_texels':a,'valid_texels':b,'hit_pct':100*b/max(a,1)}
total=sum(q['eligible_texels'] for q in ray);hits=sum(q['valid_texels'] for q in ray)
# Only publish AO if a full family actually baked. Partial outputs stay private.
work=R/'_work_sequential_AO_1024'
ao_ready=len(ao)==11 and all((work/f'Body_AO.{i}.png').exists() for i in range(1001,1012))
if ao_ready:
 for i in range(1001,1012):
  p=work/f'Body_AO.{i}.png'
  (R/p.name).write_bytes(p.read_bytes())
files={
 'viewport_normal':sorted(R.glob('Body_TangentNormal_OpenGL.10??.png')),
 'raw_normal':sorted((R/'raw_normal').glob('*.png')),
 'signed_displacement':sorted(R.glob('Body_Displacement_Signed_MM.10??.png')),
 'projection_confidence':sorted(R.glob('Body_BakeConfidence.10??.png')),
 'ambient_occlusion':sorted(R.glob('Body_AO.10??.png')) if ao_ready else [],
}
report={
 'stage':'P2.3M','scope':'Actual neutral high-to-low body projection and independently retained AO. No scan detail synthesized.',
 'source':{'master':MASTER.name,'sha256':sha(MASTER),'immutable_body_file':IMMUTABLE.name,'immutable_sha256':sha(IMMUTABLE),'high_object':'Body Art Master | R9 final axilla','vertices':218576,'polygons':436888,'source_type':'project-owned geometry; no external texture supplied to bake'},
 'target':{'object':'Body Canonical | P2.1 v14 Long Arc Toe Ends','vertices':43642,'polygons':54627,'triangles':86988,
  'uv_layer':'Body_UV_v14','uv_hash':ray[0]['uv_sha256_float32_le'],'preserved_production_topology_uv':True,
  'occupied_udim':list(range(1001,1012)),'cross_tile_triangles':0,
  'method':'Original production polygon/corner data copied to temporary per-tile objects. Integer tile offsets applied only to scratch copies. The deliverable/master input blend was not overwritten.'},
 'evidence_scale':{'body_normal_per_tile':[2048,2048],'body_AO_displacement_confidence_per_tile':[1024,1024],
  'note':'11 original UDIMs. Intentional pilot resolution rather than unverified upsampling. 4K–8K per tile is not claimed.'},
 'cycles':{'version':'Blender 4.3.2 Cycles CPU','use_selected_to_active':True,'cage_extrusion_m':.006,'max_ray_m':.013,
  'normal_tangent_channels':['+X','+Y','+Z'],'normal_padding_px':12,'ao_padding_px':8,'normal_samples':1,'ao_samples':24,
  'sequential_reason':'Simultaneous 11×2048 tiled bake was killed by memory limit; sequential same-UV subset bake completed with low memory.',
  'normal_jobs':read('_Cycles_Bake_NORMAL_2048.json',{}),'ao_jobs':ao},
 'ray_geometry_QA':{'sample_resolution_each_tile':1024,'atlas_sample_points':total,'accepted_bidirectional_normal_ray_samples':hits,'misses':total-hits,
  'hit_pct':100*hits/total,'sampled_overlap_texels':sum(q['overlap_texels'] for q in ray),
  'zones':zones,'distance_limit_m':.006,'face_normal_dot_cutoff':.55,
  'note':'Independent signed ray probe is a conservative geometric gate, not a claim to reconstruct the exact Cycles ray per texel. Could not rule out all same-direction cross-projections. More severe risks at thin axilla/feet and open neck.', 'tile_breakdown':ray},
 'viewport_normal':{'status':'pre-gated optional; default disabled until art review' if len(normal)==11 else 'pending',
  'source_decode':'Raw 16-bit Cycles tangent OpenGL; normalize after weighted mix toward (0,0,1).',
  'confidence':'Ray not found / signed<-2 mm / signed>+2 mm /UV ambiguity = zero. Smooth fade 1-2 mm displacement; nearest invalid/UV-island edge attenuation over 0.9–4.4 texels at 1K. Additionally attenuate raw z tangent value between .15 and .67 and suspicious vector norms; negative-Z raw components do not reach viewport output.',
  'forced_flat_tiles':[1009,1010,1011],
  'reason':'Distal remodeled foot-only tiles, high disagreement and missed rays; use existing geometric shape and procedural micro detail there.',
  'runtime_limits':'Non-Color. Optional. Initial Strength 0.25 and an extra independent rest-Z neck fade to zero by rim recommended. Real-time export contract OpenGL +Y; invert G for +Y→-Y tangent convention if needed. No displacement from this map alone.',
  'normal_qa':normal},
 'signed_displacement':{'status':'diagnostic; not connected by default','color_space':'Non-Color','neutral':.5,'linear_total_scale_m':.004,
  'physical_equation':'(encoded/65535 - .5)*.004 m','fill':'Invalid samples and >2 mm offsets set to neutral rather than guessed geometry. 16-bit unorm. Separate confidence map recommended; no geometry modifier invoked.','confidence_manifest':gate},
 'ambient_occlusion':{'status':'baked high source; independent reference, not base color' if ao_ready else 'in progress / not published',
   'color_space':'Non-Color','source_options':'Selected actual high body only. No scene art shadow, training suit, head, nails, or cavity geometry contributed. Do not multiply into skin Base Color or claim dynamic AO under deformation.'},
 'curvature_mask':{'status':'No curvature from unavailable finer scan; projection coverage documented by real confidence maps. Runtime regional procedural masks are a different asset.'},
 'head':{'status':'blocked for texture-space high-to-low bake','standard_name':'P1.8 head | frozen, no scaling','vertices':25453,'polygons':48448,
  'reason':'No UV on preserved head. Immutable file contains identical head, not separate higher-resolution sculpt. Other eye/oral surfaces lack a usable common UV atlas. Do not unwrap or change geometry under phase constraints, or mislabel procedural pores as a scan. Optional live head shader is separate.'},
 'verified_files':{key:[png(p) for p in v] for key,v in files.items()},
}
(R/'Texture_Baking_Report.json').write_text(json.dumps(report,indent=2))
print('report files', {k:len(v) for k,v in files.items()}, 'total/rays',total,hits,'AO ready',ao_ready)
