"""Native Blender Material Lab for the reversible P2.3M skin review."""
bl_info = {
    "name":"Human Studio Material Lab","author":"Human Studio","version":(0,1,0),
    "blender":(4,3,0),"location":"3D View > N > Human Studio",
    "description":"Reversible skin material and diagnostic previews","category":"3D View",
}

import json
import math
import re
from pathlib import Path

import bpy
from bpy.props import EnumProperty, FloatProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

SURFACES=("HS_Skin_Head","HS_Skin_Body")
MASTER="HS_SKIN_MASTER"
DETAIL="Detail Strength"
_TAG="hs_material_lab_preview"
_REST="hs_material_lab_detail_neutral_v1"
_LAST="_hs_material_lab_last"
_BUSY=set()
MODES=(
    ("SKIN","Skin-skin-skin.","Skin · original authored shader"),
    ("CLAY","Clay preview","Clay · neutral studio surface"),
    ("BASE_COLOR","Base Color","Base Color · unlit"),
    ("NORMAL","Front Line","Normal · encoded color, not object axis"),
    ("ROUGHNESS","Roughness","Roughness · black to white"),
    ("SSS","Subsurface dispersion","SSS factor only; not lit scattering"),
    ("MASK","Area Mask","Region mask preview"),
    ("UV","UV Inspect","UV coordinates · checker"),
)
_MODE={p[0] for p in MODES}
_OUTPUTS={
    "SKIN":"Shader","BASE_COLOR":"Base Color","NORMAL":"Normal Preview",
    "ROUGHNESS":"Roughness","SSS":"SSS Factor","MASK":"Region Preview",
}
_SCHEMA="human-studio-material-lab-v1"
_ACTOR="HS_material_actor"
_ACTOR_BACKUP="_hsml_original_slot_links_v1"
_ACTOR_MAT_TAG="_hsml_actor_clay_v1"


def _targets(scene):
    """Find both named masters and the unique authored Material Output sink."""
    answer=[]
    for name in SURFACES:
        mat=bpy.data.materials.get(name)
        if not mat or not mat.use_nodes:
            raise ValueError(f"No skin master installed {name}。Open it, please. P2.3M Engineering。")
        tree=mat.node_tree
        master=tree.nodes.get(MASTER)
        if not master or master.type!="GROUP" or master.inputs.get(DETAIL) is None:
            raise ValueError(f"{name}: Missing known master mass or Detail Strength。")
        if master.inputs[DETAIL].is_linked:
            raise ValueError(f"{name}: Detail Strength Driverd by external nodes, not covered。")
        missing=set(_OUTPUTS.values())-set(s.name for s in master.outputs)
        if missing:
            raise ValueError(f"{name}: Missing master output {', '.join(sorted(missing))}。")
        primary=[n for n in tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output and n.target=="ALL"]
        if not primary:
            primary=[n for n in tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output]
        if len(primary)!=1:
            raise ValueError(f"{name}: Activities Material Output Not Unique, Uncovered。")
        slot=primary[0].inputs["Surface"]
        if len(slot.links)!=1:
            raise ValueError(f"{name}: Surface Enter not only expected connection。")
        link=slot.links[0]
        if link.from_node!=master or link.from_socket!=master.outputs["Shader"]:
            if not link.from_node.get(_TAG):
                raise ValueError(f"{name}: Surface Connection is not a known master, not overwrited。")
        neutral=float(mat.get(_REST,master.inputs[DETAIL].default_value))
        answer.append((mat,tree,master,slot,neutral))
    return answer


def _debug(tree, kind):
    name="HSML "+kind
    old=next((n for n in tree.nodes if n.get(_TAG)==kind),None)
    if old:
        return old
    types={"Preview Emission":"ShaderNodeEmission","Clay":"ShaderNodeBsdfPrincipled",
           "UV Map":"ShaderNodeUVMap","UV Checker":"ShaderNodeTexChecker",
           "Tile Split":"ShaderNodeSeparateXYZ","Tile U":"ShaderNodeMath","Tile V":"ShaderNodeMath",
           "Tile ×10":"ShaderNodeMath","Tile Number":"ShaderNodeMath","Tile Hue Scale":"ShaderNodeMath",
           "Tile Hue":"ShaderNodeMath","Tile Color":"ShaderNodeCombineColor"}
    node=tree.nodes.new(types[kind])
    node.name=name
    node.label="Material Lab · "+kind
    node[_TAG]=kind
    node.hide=True
    node.location=((-340 if kind=="UV Map" else -120),-725-80*len([n for n in tree.nodes if n.get(_TAG)]))
    return node


def _link(tree, a, b):
    for old in list(b.links):
        tree.links.remove(old)
    tree.links.new(a,b)


def _uv_layer(scene, mat):
    users=[ob for ob in scene.objects if ob.type=="MESH" and
           (mat.name in ob.data.materials or any(slot.material==mat for slot in ob.material_slots))]
    maps={uv.name for ob in users for uv in ob.data.uv_layers}
    if mat.name=="HS_Skin_Body" and "Body_UV_v14" in maps:
        return "Body_UV_v14"
    return "" if maps else None


def _tile_tint(tree,uv):
    split=_debug(tree,"Tile Split")
    _link(tree,uv.outputs["UV"],split.inputs["Vector"])
    u=_debug(tree,"Tile U")
    v=_debug(tree,"Tile V")
    m=_debug(tree,"Tile ×10")
    total=_debug(tree,"Tile Number")
    hue_scale=_debug(tree,"Tile Hue Scale")
    hue=_debug(tree,"Tile Hue")
    rgb=_debug(tree,"Tile Color")
    for node,op in ((u,"FLOOR"),(v,"FLOOR"),(m,"MULTIPLY"),(total,"ADD"),
                    (hue_scale,"MULTIPLY"),(hue,"FRACT")):
        node.operation=op
    rgb.mode="HSV"
    m.inputs[1].default_value=10.
    hue_scale.inputs[1].default_value=.6180339887
    rgb.inputs[1].default_value=.53
    rgb.inputs[2].default_value=.89
    for src,dst in ((split.outputs["X"],u.inputs[0]),(split.outputs["Y"],v.inputs[0]),
                    (v.outputs[0],m.inputs[0]),(u.outputs[0],total.inputs[0]),(m.outputs[0],total.inputs[1]),
                    (total.outputs[0],hue_scale.inputs[0]),(hue_scale.outputs[0],hue.inputs[0]),(hue.outputs[0],rgb.inputs[0])):
        _link(tree,src,dst)
    return rgb.outputs[0]


def _source(tree, master, mode, uv_layer):
    if mode=="SKIN":
        return master.outputs["Shader"]
    if mode=="CLAY":
        c=_debug(tree,"Clay")
        c.inputs["Base Color"].default_value=(.39,.39,.39,1)
        c.inputs["Roughness"].default_value=.65
        return c.outputs["BSDF"]
    render=_debug(tree,"Preview Emission")
    render.inputs["Strength"].default_value=1.
    if mode=="UV":
        if uv_layer is None:
            # Intentionally UV-less surface; no fake generated checker.
            for old in list(render.inputs["Color"].links):
                tree.links.remove(old)
            render.inputs["Color"].default_value=(.19,.19,.19,1.)
            return render.outputs["Emission"]
        uv=_debug(tree,"UV Map")
        uv.uv_map=uv_layer
        check=_debug(tree,"UV Checker")
        check.inputs["Color1"].default_value=(.025,.025,.025,1.)
        check.inputs["Scale"].default_value=24.
        _link(tree,uv.outputs["UV"],check.inputs["Vector"])
        _link(tree,_tile_tint(tree,uv),check.inputs["Color2"])
        source=check.outputs["Color"]
    else:
        source=master.outputs[_OUTPUTS[mode]]
    _link(tree,source,render.inputs["Color"])
    return render.outputs["Emission"]


def _actor_state(scene):
    acts=[o for o in scene.objects if o.type=="MESH" and (o.get(_ACTOR) or o.get(_ACTOR_BACKUP))]
    return acts


def _actor_preview_material():
    existing=next((m for m in bpy.data.materials if m.get(_ACTOR_MAT_TAG)),None)
    if existing:
        return existing
    mat=bpy.data.materials.new("HSML Actor Clay Preview")
    mat.use_nodes=True
    mat[_ACTOR_MAT_TAG]=True
    mat.diffuse_color=(.39,.39,.39,1)
    shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value=mat.diffuse_color
    shader.inputs["Roughness"].default_value=.65
    return mat


def _prepare_actor(actors, apply_clay):
    actions=[]
    for obj in actors:
        # Linked library geometry must not have its object link modified.
        if obj.library and not obj.override_library:
            raise ValueError(f"Gray Motion Preview requires local objects：{obj.name}。")
        raw=obj.get(_ACTOR_BACKUP)
        original=json.loads(raw) if raw else None
        if original is not None and len(original)!=len(obj.material_slots):
            raise ValueError(f"{obj.name}: The material slot changes. Not yet covered。")
        if apply_clay and not obj.material_slots:
            raise ValueError(f"{obj.name}: No reversible material slots。")
        if original is not None:
            for slot,(kind,name) in zip(obj.material_slots,original):
                if slot.link!="OBJECT" or not slot.material or not slot.material.get(_ACTOR_MAT_TAG):
                    raise ValueError(f"{obj.name}: Manually modified material slot after grey model overlay. Not written。")
                if kind=="OBJECT" and name and bpy.data.materials.get(name) is None:
                    raise ValueError(f"{obj.name}: Source Subject Material {name} Deleted or renamed。")
        actions.append((obj,original))
    return actions


def _update_actor(actions, apply_clay):
    if apply_clay:
        clay=_actor_preview_material()
        for obj,original in actions:
            if original is not None:
                continue
            original=[(slot.link, slot.material.name if slot.material else "") for slot in obj.material_slots]
            obj[_ACTOR_BACKUP]=json.dumps(original,ensure_ascii=False)
            for slot in obj.material_slots:
                slot.link="OBJECT"
                slot.material=clay
    else:
        for obj,original in actions:
            if original is None:
                continue
            for slot,(kind,name) in zip(obj.material_slots,original):
                if kind=="OBJECT":
                    slot.material=bpy.data.materials.get(name) if name else None
                else:
                    # Clear the temporary object pointer before relinking data.
                    # Blender otherwise silently retains a hidden object-user.
                    slot.material=None
                    slot.link="DATA"
            del obj[_ACTOR_BACKUP]
        for mat in list(bpy.data.materials):
            if mat.get(_ACTOR_MAT_TAG) and mat.users==0:
                bpy.data.materials.remove(mat)


def _assign(scene, mode, detail=None, *, clean=False):
    if mode not in _MODE:
        raise ValueError("Unknown material preview mode。")
    if detail is not None:
        detail=float(detail)
        if not math.isfinite(detail) or not 0.<=detail<=2.:
            raise ValueError("The detail must be strong. 0 to 2 Between。")
    data=_targets(scene)
    neutral=data[0][-1]
    actors=_actor_state(scene)
    actor_on=(mode=="CLAY" and bool(actors))
    actions=_prepare_actor(actors,actor_on)
    effective="SKIN" if actor_on else mode
    for mat,tree,master,slot,value in data:
        if _REST not in mat:
            mat[_REST]=value
        master.inputs[DETAIL].default_value=value if detail is None else detail
        source=_source(tree,master,effective,_uv_layer(scene,mat) if effective=="UV" else None)
        _link(tree,source,slot)
        if clean and mode=="SKIN":
            for node in list(tree.nodes):
                if node.get(_TAG):
                    tree.nodes.remove(node)
        mat.update_tag()
    _update_actor(actions,actor_on)
    return neutral if detail is None else detail


def apply(scene, mode=None, detail=None, *, reset=False, authored_detail=False):
    """Public Blender API. No calls into Body Lab or mesh data."""
    q=scene.hs_material_lab
    ptr=scene.as_pointer()
    _BUSY.add(ptr)
    try:
        prior=scene.get(_LAST)
        if reset:
            mode="SKIN"
            use_authored=True
            applied=_assign(scene,mode,None,clean=True)
        else:
            mode=mode if mode is not None else q.mode
            if detail is None and not authored_detail and prior and not prior.get("use_authored_detail",False):
                detail=float(prior["detail_strength"])
            use_authored=detail is None
            applied=_assign(scene,mode,detail)
        q.mode=mode
        q.detail_strength=applied
        scene[_LAST]={"mode":mode,"detail_strength":applied,"use_authored_detail":use_authored}
        q.status=f"Applyd：{dict((k,n) for k,n,_ in MODES)[mode]}"
    finally:
        _BUSY.discard(ptr)


def _update(self,context,detail_changed):
    scene=self.id_data if isinstance(self.id_data,bpy.types.Scene) else getattr(context,"scene",None)
    if scene is None or scene.as_pointer() in _BUSY:
        return
    try:
        apply(scene,self.mode,self.detail_strength if detail_changed else None)
    except (ValueError,RuntimeError,KeyError) as err:
        ptr=scene.as_pointer()
        _BUSY.add(ptr)
        try:
            old=scene.get(_LAST)
            self.mode=old.get("mode","SKIN") if old else "SKIN"
            self.detail_strength=float(old.get("detail_strength",1.)) if old else 1.
            self.status=str(err)
        finally:
            _BUSY.discard(ptr)


def _mode_update(self,context):
    _update(self,context,False)


def _detail_update(self,context):
    _update(self,context,True)


def _preset_file(scene):
    if not bpy.data.filepath:
        raise ValueError("Save it first. Blender Engineering。")
    name=scene.hs_material_lab.preset_name.strip()
    if not name or len(name)>64 or name in {".",".."} or re.search(r'[\\/:*?"<>|\x00-\x1f]',name):
        raise ValueError("Presets as empty, long or contains path characters。")
    return Path(bpy.path.abspath("//MaterialLab_Presets"))/(name+".json")


def _payload(scene):
    q=scene.hs_material_lab
    _targets(scene)
    return {"schema":_SCHEMA,"materials":list(SURFACES),"mode":q.mode,
            "detail_strength":float(q.detail_strength),
            "use_authored_detail":bool(scene.get(_LAST,{}).get("use_authored_detail",True))}


class HSMaterialLabState(PropertyGroup):
    mode: EnumProperty(name="Show Mode",items=MODES,default="SKIN",update=_mode_update)
    detail_strength: FloatProperty(name="Details intensity",default=1.,min=0.,max=2.,precision=3,update=_detail_update)
    preset_name: StringProperty(name="Material preset",default="Skin Review 01")
    status: StringProperty(default="Run Connection / Refresh to read materials。",options={"SKIP_SAVE"})


def _run(op,context,callback):
    try:
        callback(context.scene)
        return {"FINISHED"}
    except (ValueError,RuntimeError,KeyError,OSError) as err:
        context.scene.hs_material_lab.status=str(err)
        op.report({"ERROR"},str(err))
        return {"CANCELLED"}


class HSMLRefresh(Operator):
    bl_idname="hs_material_lab.refresh"
    bl_label="Connect / Refresh Materials"
    def execute(self,context):
        return _run(self,context,apply)


class HSMLReset(Operator):
    bl_idname="hs_material_lab.reset"
    bl_label="Restore master material"
    def execute(self,context):
        return _run(self,context,lambda s:apply(s,reset=True))


class HSMLSave(Operator):
    bl_idname="hs_material_lab.save_preset"
    bl_label="Save Material Presets"
    def execute(self,context):
        def job(scene):
            path=_preset_file(scene)
            data=_payload(scene)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("x",encoding="utf8") as out:
                json.dump(data,out,indent=2,ensure_ascii=False,allow_nan=False)
            scene.hs_material_lab.status=f"Saved Presets：{path.stem}"
        return _run(self,context,job)


class HSMLLoad(Operator):
    bl_idname="hs_material_lab.load_preset"
    bl_label="Loading materials preset"
    def execute(self,context):
        def job(scene):
            path=_preset_file(scene)
            data=json.loads(path.read_text(encoding="utf8"))
            if not isinstance(data,dict) or data.get("schema")!=_SCHEMA or data.get("materials")!=list(SURFACES):
                raise ValueError("Different versions of materials preset or material identifiers。")
            if type(data.get("detail_strength")) not in (int,float):
                raise ValueError("The material presets the detail strength of the material.。")
            authored=data.get("use_authored_detail",False)
            if not isinstance(authored,bool):
                raise ValueError("The default detail mode for material presets is not valid。")
            apply(scene,data["mode"],None if authored else data["detail_strength"],authored_detail=authored)
            scene.hs_material_lab.status=f"Loaded preset：{path.stem}"
        return _run(self,context,job)


class HSMLViewport(Operator):
    bl_idname="hs_material_lab.viewport"
    bl_label="Enable material visualization"
    @classmethod
    def poll(cls,context):
        return context.area is not None and context.area.type=="VIEW_3D"
    def execute(self,context):
        context.space_data.shading.type="MATERIAL"
        return {"FINISHED"}


class HSMLPanel(Panel):
    bl_idname="HSVIEW3D_PT_material_lab"
    bl_label="Material Lab"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Human Studio"

    def draw(self,context):
        q=context.scene.hs_material_lab
        l=self.layout
        l.operator("hs_material_lab.refresh",icon="FILE_REFRESH")
        l.operator("hs_material_lab.viewport",icon="MATERIAL")
        l.prop(q,"mode")
        l.prop(q,"detail_strength",slider=True)
        if q.mode=="CLAY" and not _actor_state(context.scene):
            l.label(text="The current project does not have role object tags, only covers skin。")
        if q.mode=="SSS":
            l.label(text="Greyscale shows only the dispersive weight, not the light result。")
        if q.mode=="UV":
            l.label(text="Color-based UDIM，Do Not Modify UV。")
            l.label(text="None UV The head, iris and mouth do not show the board。")
        l.operator("hs_material_lab.reset",icon="LOOP_BACK")
        box=l.box()
        box.prop(q,"preset_name")
        row=box.row(align=True)
        row.operator("hs_material_lab.save_preset",text="Save")
        row.operator("hs_material_lab.load_preset",text="Load")
        for i in range(0,len(q.status),25):
            l.label(text=q.status[i:i+25])


_CLASSES=(HSMaterialLabState,HSMLRefresh,HSMLReset,HSMLSave,HSMLLoad,HSMLViewport,HSMLPanel)


def register():
    if hasattr(bpy.types.Scene,"hs_material_lab"):
        return
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.hs_material_lab=PointerProperty(type=HSMaterialLabState)


def unregister():
    if hasattr(bpy.types.Scene,"hs_material_lab"):
        del bpy.types.Scene.hs_material_lab
    for cls in reversed(_CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
    _BUSY.clear()
