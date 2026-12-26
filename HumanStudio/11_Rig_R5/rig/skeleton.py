"""The skeleton: names, order, joints on the default body. Names follow the humanoid profile of Godot, which Unity and VRM share in most parts.
Places are metres in the T-pose of the default body, left side (x > 0); the right side is the mirror image."""
import numpy as np

# name: (parent, joint, end of the bone). 'L:' stands for Left and Right.
MIDDLE = {'Hips': (None, (0., .004, .965), (0., .004, 1.045)), 'Spine': ('Hips', (0., .006, 1.045), (0., .006, 1.150)), 'Chest': ('Spine', (0., .006, 1.150), (0., .012, 1.265)), 'UpperChest': ('Chest', (0., .012, 1.265), (0., .032, 1.432)),
          'Neck': ('UpperChest', (0., .032, 1.432), (0., .020, 1.528)), 'Head': ('Neck', (0., .020, 1.528), (0., .020, 1.700))}
SIDE = {'Shoulder': ('UpperChest', (.022, .004, 1.412), (.140, .034, 1.395)), 'UpperArm': ('Shoulder', (.140, .034, 1.395), (.410, .032, 1.379)), 'LowerArm': ('UpperArm', (.410, .032, 1.379), (.640, .021, 1.389)), 'Hand': ('LowerArm', (.640, .021, 1.389), (.735, .008, 1.386)),
        'UpperLeg': ('Hips', (.085, .006, .935), (.099, .013, .520)), 'LowerLeg': ('UpperLeg', (.099, .013, .520), (.131, .024, .098)), 'Foot': ('LowerLeg', (.131, .024, .098), (.137, -.082, .018)), 'Toes': ('Foot', (.137, -.082, .018), (.128, -.135, .012)),
        'UpperArmTwist': ('UpperArm', (.140, .034, 1.395), (.275, .033, 1.387)), 'LowerArmTwist': ('LowerArm', (.525, .0265, 1.384), (.640, .021, 1.389)), 'UpperLegTwist': ('UpperLeg', (.085, .006, .935), (.092, .0095, .728)), 'LowerLegTwist': ('LowerLeg', (.115, .0185, .309), (.131, .024, .098)),
        'Breast': ('UpperChest', (.066, -.060, 1.290), (.078, -.130, 1.282)), 'Eye': ('Head', None, None)}
FINGERS = dict(Thumb=('Metacarpal', 'Proximal', 'Distal'), Index=('Proximal', 'Intermediate', 'Distal'), Middle=('Proximal', 'Intermediate', 'Distal'), Ring=('Proximal', 'Intermediate', 'Distal'), Little=('Proximal', 'Intermediate', 'Distal'))
FINGER_JOINTS = dict(Thumb=((.674, -.015, 1.380), (.693, -.028, 1.377), (.708, -.043, 1.376), (.725, -.055, 1.376)), Index=((.740, -.011, 1.383), (.768, -.011, 1.380), (.785, -.012, 1.378), (.804, -.013, 1.380)), Middle=((.748, .005, 1.386), (.777, .006, 1.382), (.798, .007, 1.379), (.820, .005, 1.380)),
                     Ring=((.747, .022, 1.386), (.776, .023, 1.383), (.798, .024, 1.380), (.819, .025, 1.381)), Little=((.741, .038, 1.380), (.758, .040, 1.380), (.777, .041, 1.378), (.796, .042, 1.380)))
OLD = dict(Hips=('Hip', 'Pelvis'), Spine=('Waist',), Chest=('Spine01',), UpperChest=('Spine02', 'RibsTwist', 'Breast'), Neck=('NeckTwist01', 'NeckTwist02'), Head=('Head', 'FacialBone', 'JawRoot', 'UpperJaw'), Shoulder=('Clavicle',), UpperArmTwist=('Upperarm', 'UpperarmTwist01'), UpperArm=('UpperarmTwist02',),
           LowerArm=('Forearm', 'ForearmTwist01', 'ElbowShareBone'), LowerArmTwist=('ForearmTwist02',), Hand=('Hand',), UpperLegTwist=('Thigh', 'ThighTwist01'), UpperLeg=('ThighTwist02',), LowerLeg=('Calf', 'CalfTwist01', 'KneeShareBone'), LowerLegTwist=('CalfTwist02',), Foot=('Foot', 'ToeBase', 'ToeBaseShareBone', 'BigToe1', 'IndexToe1', 'MidToe1', 'RingToe1', 'PinkyToe1'),
           Thumb=('Thumb',), Index=('Index',), Middle=('Mid',), Ring=('Ring',), Little=('Pinky',))      # which bones of the owner's example each one takes its weights from
TWIST = {'UpperArmTwist': 'cancel', 'UpperLegTwist': 'cancel', 'LowerArmTwist': 'Hand'}      # leaf bones: the upper half does not turn with the limb, the lower half of the forearm turns with the hand


def bones():
    """[(name, parent, joint, end)] in an order where parents come first."""
    out = [(n, p, np.array(a), np.array(b)) for n, (p, a, b) in MIDDLE.items()]
    for s, m in (('Left', 1.), ('Right', -1.)):
        f = lambda q: None if q is None else np.array(q)*(m, 1., 1.); top = set(MIDDLE)
        for n, (p, a, b) in SIDE.items():
            out.append((s+n, p if p in top else s+p, f(a), f(b)))
        for n, parts in FINGERS.items():
            for i, q in enumerate(parts):
                out.append((f'{s}{n}{q}', s+'Hand' if not i else f'{s}{n}{parts[i-1]}', f(FINGER_JOINTS[n][i]), f(FINGER_JOINTS[n][i+1])))
    return out


NAMES = [b[0] for b in bones()]; PARENT = [NAMES.index(b[1]) if b[1] else -1 for b in bones()]
UNREAL = {'Hips': 'pelvis', 'Spine': 'spine_01', 'Chest': 'spine_02', 'UpperChest': 'spine_03', 'Neck': 'neck_01', 'Head': 'head', 'Shoulder': 'clavicle', 'UpperArm': 'upperarm', 'LowerArm': 'lowerarm', 'Hand': 'hand', 'UpperLeg': 'thigh', 'LowerLeg': 'calf', 'Foot': 'foot', 'Toes': 'ball', 'UpperArmTwist': 'upperarm_twist_01', 'LowerArmTwist': 'lowerarm_twist_01', 'UpperLegTwist': 'thigh_twist_01', 'LowerLegTwist': 'calf_twist_01'}
UNREAL.update({f'{n}{q}': f"{dict(Little='pinky').get(n, n.lower())}_0{i+1}" for n, p in FINGERS.items() for i, q in enumerate(p)})


def other_names():
    """This skeleton's names -> the names many Unreal and Mixamo animations use. For retargeting."""
    u, x = {}, {}; mx = dict(Hips='Hips', Spine='Spine', Chest='Spine1', UpperChest='Spine2', Neck='Neck', Head='Head', Shoulder='Shoulder', UpperArm='Arm', LowerArm='ForeArm', Hand='Hand', UpperLeg='UpLeg', LowerLeg='Leg', Foot='Foot', Toes='ToeBase', **{f'{n}{q}': f"Hand{dict(Little='Pinky').get(n, n)}{i+1}" for n, p in FINGERS.items() for i, q in enumerate(p)})
    for n in NAMES:
        s = next((k for k in ('Left', 'Right') if n.startswith(k)), ''); r = n[len(s):]
        if r in UNREAL:
            u[n] = UNREAL[r]+('_'+s[0].lower() if s else '')
        if r in mx:
            x[n] = 'mixamorig:'+s+mx[r]
    return dict(unreal=u, mixamo=x)
