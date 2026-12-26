"""Review stage with the skeleton: the figure stage of 10_Head_Body plus the same rig that the .blend file has."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE), str(HERE.parent/'10_Head_Body/review')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
from stage_join import Figure                                                              # noqa: E402
from rig import blend, face_blend, motion                                                              # noqa: E402

from rig import face_motion as motion_face                                                 # noqa: E402
BONES = ('model_figure',)                                          # tissue controls that move the joints


class Posed(Figure):
    """state() gives the T-pose of a body, pose() moves it. Everything is done by Blender's own modifiers."""
    arm = None

    def state(self, sliders=None, tissue=None, follow=1.):
        t = {'model_figure': 1., **(tissue or {})}
        if self.arm:
            self.arm.data.pose_position = 'REST'
        super().state(sliders, t, follow); fr = self.m.deform(sliders or {}, {k: t[k] for k in BONES if k in t})[0]
        if self.arm is None:
            on_head = [o for o in self.O.values() if o.type in ('MESH', 'CURVES') and o.name != 'HS_Face' and not o.name.startswith('HS_FaceRig')]; self.arm = blend.build(self.s, self.body, self.O['HS_Face'], on_head, self.nails, fr); self.arm.hide_render = True
            face_blend.build(self.s, self.O['HS_Face'], self.O['HS_FaceRig (helper, keep)'], face_blend._basis(self.O['HS_Face'])[:15553].copy(), self.body.users_collection[0])
        else:
            blend.fit(self.s, self.body, self.O['HS_Face'], fr)
        blend.rig().body = self.v; self.arm.data.pose_position = 'POSE'; return self

    def express(self, name, **more):
        face_blend.apply({**(motion_face.expression(name) if isinstance(name, str) else name), **more}); return self

    def pose(self, name):
        blend.apply_pose(self.arm, motion.POSES[name] if isinstance(name, str) else name); bpy.context.view_layer.update(); return self
