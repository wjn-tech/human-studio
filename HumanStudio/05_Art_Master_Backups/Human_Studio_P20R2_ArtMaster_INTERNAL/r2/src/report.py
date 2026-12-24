from pathlib import Path
import json,hashlib,numpy as np
from scipy.spatial import cKDTree
P=Path('r2');W=P/'work';O=P/'out';Q=np.load(W/'capture.npz');V,T=Q['V'],Q['T']
r=json.loads((W/'reconstruction.json').read_text());j=json.loads((W/'integrated.json').read_text());q=json.loads((W/'qa.json').read_text())
xyz=V;r['B_reference_sections_zm_source_artmaster_B_width_depth_mm']=[x for x in r['B_reference_sections_zm_source_artmaster_B_width_depth_mm'] if x[0]>.90]
x,y,z=V.T;b=abs(x);tree=cKDTree(V);t=Q['provenance']
def out(f,k):
 (O/f).write_text(json.dumps(k,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def anchor(v):
 d,i=tree.query(v);return {'surface_m':V[i].tolist(),'vertex_id':int(i),'approx_guide_only':True,'offset_to_hint_mm':float(d*1000)}
regions={
'后颈及胸锁乳突肌':{'mask':(z>1.424)&(b<.105),'preserved':'保留原外壳上颈、下颌下方和后颅基部的连续高密度过渡。P1.8 全部面部和上颈已验收几何不变。','work':'本轮用原高模从锁骨、斜方肌到上颈整片替换旧 hm08 过渡；不是只调整旧接圈。','remaining':'请人工检查后颈 C7 / 斜方肌体块与胸锁乳突肌止点是否过锐；不能以 0 mm 接缝代替轮廓验收。'},
'锁骨与肩臂':{'mask':(z>1.318)&(z<1.453)&(b<.31),'preserved':'原肩宽、胸背接近肩部的主要体块。','work':'从三视图与源轮廓分段校正臂长，局部收束过强的上臂与前臂凸起。','remaining':'三角肌、三头肌和腋窝仍有明显重建造成的硬折；需要人工重塑结构和骨点。'},
'胸廓与胸背':{'mask':(z>1.145)&(z<1.345)&(b<.19),'preserved':'原衣物外壳提供胸廓宽度和软组织大形，不覆盖轮廓去迁就模板。','work':'依据原纹理识别训练服，以较宽局部带处理领缘和腋缘，构造有限内缩的粗人表。','remaining':'胸廓、肩胛、胸下折、腋胸过渡要人工雕刻；服装下的形体不是可从源模型直接恢复的。'},
'腰腹与骨盆':{'mask':(z>.71)&(z<1.15)&(b<.21),'preserved':'保留主要腰线、臀部侧面和胯宽。','work':'移除两块封闭内壳；原服装边缘局部曲面处理，内缩仅约 1–2 mm。','remaining':'髂嵴、腹股沟、臀沟与骨盆截面必须专业重建，当前不能当作无服装解剖母版。'},
'膝与小腿':{'mask':(z>.21)&(z<.68),'preserved':'保留双腿间距、外侧腿形与主要肌肉轮廓。','work':'在局部膝部限定带降低 AI 几何尖峰。','remaining':'髌骨、内外关节线与相邻肌腱仍有粘连般转折，需要重塑，而不是再次全局平滑。'},
'腕手与足趾':{'mask':(b>.660)|(z<.15),'preserved':'沿用源手掌、指尖和足部大形，避免换成默认手脚掩盖问题。','work':'腕部位置和手臂长度关系已校正；未重建手指分支；脚底位置不动。','remaining':'手背视图可分辨五指，但指根、指节体块与小指比例仍像重建壳；需要人工修指缝、关节、甲床和脚趾。'}
}
for k,d in regions.items():
 m=d.pop('mask');d['vertices_in_region']=int(m.sum());d['inferred_under_clothes_count']=int(((t==2)&m).sum())
hints={'C7':(0,.079,1.415),'sternal notch':(0,-.043,1.398),'left clavicle':(.106,-.017,1.421),'right clavicle':(-.106,-.017,1.421),'left iliac crest':(.137,-.050,1.017),'right iliac crest':(-.137,-.050,1.017),'left wrist':(.656,.02,1.390),'right wrist':(-.656,.02,1.390),'left patella':(.114,-.021,.52),'right patella':(-.114,-.021,.52)}
out('Body_Anatomy_Report.json',{'status':'A/B internal sculpt study; not art-approved; do not enter C or D','reference_board':'女性基础人体参考图工作板.png，原正/左/背及四分之三展示图。不是校准照片，保留参考图自带的灯光、衣物与姿态。','commercial_asset_status':'AI origin not verified; internal review only. Open-source tools and no Wrap.','regions':regions,'guides':{k:anchor(v) for k,v in hints.items()},'wardrobe':'Static outer source cutout from clothing texture region; for silhouette review only, not a wearable or fit system. No simulation or weights.','B_anatomical_comparator':r['B_reference_sections_zm_source_artmaster_B_width_depth_mm'],'B_use':'Official CC0 realistic female cross-section reference, the sole topology/vertex source is the art GLB except accepted P1.8 head and prior internals. No B triangles put into the body. Hands remain unresolved.'})
r['art_A_B']={'A':'body high-density internal prototype, art gate not met','B':'integrated bounded prototype with frozen head, art gate not met','C':'not begun','D':'not begun'}
r['head_ratio_decision']={'ratio_actual_approx':r['heads_tall_landmark_estimate'],'no_scale_applied':True,'uniform_head_scale_to_8_with_1_70m_height_fixed_estimate':1.7/(8*(1.7-1.493106)),'interpretation':'~2.7% scale candidate only; would require maintaining crown height and adjusting neck interface; no scale without explicit approval'}
r['assembly']=j;r['reopen_diagnostics']=q
r['provenance_0_1_2_4']={'0':'frozen or sub-0.25mm source delta','1':'local deformation >=0.25mm','2':'inferred because training wear covers surface','4':'new analytical upper cut vertex'}
r['exact_same_source_position_definition']='compared with registered source coordinates in metres, not original GLB object scale.'
r['limits']=['No full-surface proof or artist acceptance','Do not infer true anatomy from clothing','Hand digit topology is not repaired','CC0 Blender Body used as anatomy reference, not copied as output geometry']
out('Body_Reconstruction_Report.json',r)
a=json.loads(Path('f01/out/LICENSE_REGISTRY.json').read_text())
a['scope']+=' P2.0R2 added; source data retained in private project, not cleared for game redistribution.'
z={'id':'artifact.p20r2_source_art_master','kind':'derived_art','name':'Human Studio Body Art Master / Neck Art Master / P1.8 integrated review','source':'original GLB, reference board and prior P1.8 head; Blender v1.4.1 comparator only','version':'P2.0R2','original_license':'AI origin/asset distribution not verified','decision':'internal_only_block_release','commercial_use':'unverified','modification':'internal_prototype_only','in_game_asset_redistribution':False,'attribution_obligations':'See upstream reference registry','source_release_obligations':'No paid tools or runtime program included','other_restrictions':'AI source and reference-rights provenance remain unresolved; no production approval','evidence':['Body_Anatomy_Report.json','Body_Reconstruction_Report.json'],'depends_on':['artifact.p18_three_viseme_pilot','comparison.blender_v141_body']}
z['input_file_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [*Path('f01/in').rglob('*.glb'),*Path('f01/in').glob('*.png'),Path('viseme/out/Human_Studio_P18_Three_Visemes_INTERNAL.blend')]}
a['entries'].append(z);out('LICENSE_REGISTRY.json',a)
print('Integrated collisions in neck:',j['neck_nonadjacent_triangle_overlap_candidates'],'upper seam gap:',j['seam_position_delta_mm'])
print('Reopen exact identity on head & internal parts:',all(d['transforms_unchanged'] and max(d['geometry_max_mm'])==0 for d in q['P18_faces_rig_reopen_samples']))
