"""P2.3 Batch 5 individual toe length on canonical skin graph.

The foot is not re-topologized. Each toe plate's barycentric carrier
triangles anchor smooth material-coordinate fields. Positions translate along the
canonical toe direction only: no rotation, flexion, or widening is implied.
"""
from pathlib import Path

import numpy as np
from anatomy.fields import ramp

_DIGITS = (
    ('hallux', 'Big toe', 'Big toe.', .0028, .046),
    ('second', 'Second toe', 'Second toe.', .0026, .040),
    ('third', 'Third toe', 'Third toe.', .0024, .038),
    ('fourth', 'Fourth toe', 'Fourth toe.', .0022, .037),
    ('fifth', 'Fifth toe', 'Fifth toe.', .0019, .035),
)
_SIDES = (('l', 'Left', 'Left', 1), ('r', 'Right', 'Right', -1))
IDS = {
    'toe_length_' + key + suffix: {
        'label_zh': prefix_zh + zh + 'Length',
        'label': prefix + eng + ' length',
        'region': 'foot',
        'mode': 'normalized',
        'hard': [-1.0, 1.0],
        'soft': [-.70, .70],
        'amplitude_m': amp,
        'group': 'I',
    }
    for key, eng, zh, amp, _ in _DIGITS
    for suffix, prefix, prefix_zh in (('', '', 'Double'), ('_l', 'Left ', 'Left'), ('_r', 'Right ', 'Right'))
}


def build_fields(base, tri, nail_payload):
    """Return ten continuously tapered canonical Y coefficient fields.

    Width gates meet between adjacent plate carriers. They are evaluated as
    smooth material-coordinate functions, not as nearest-toe classifications:
    the latter can cause unstable normal rotation on skinny toe web triangles.
    """
    del tri  # geometry only; arrays are never reindexed
    fields = {}
    for side, _, _, sign in _SIDES:
        x = sign * base[:, 0]
        seeds = [np.unique(nail_payload[f'NailPlate_{side.upper()}_{i:02d}_tri']) for i in range(1, 6)]
        assert all(len(s) and np.all(x[s] > 0.) for s in seeds)
        left = [float(np.min(x[s])) for s in seeds]
        right = [float(np.max(x[s])) for s in seeds]
        if not all(r < l for r,l in zip(right[:-1],left[1:])):
            raise ValueError('Canonical toe carrier spacing changed; review support')
        boundaries = [(r+l)*.5 for r,l in zip(right[:-1],left[1:])]
        blends = [min(.004, (l-r)*.48) for r,l in zip(right[:-1],left[1:])]
        gates = [ramp(x,b-w,b+w) for b,w in zip(boundaries,blends)]
        for i,(key, _, _, amp, _) in enumerate(_DIGITS):
            # Retain exact unit motion over the full nail bed. The common
            # forefoot behind the web (Y >= -81 mm) is a strict anchor.
            y0 = float(np.max(base[seeds[i],1])) + .001
            z0 = max(.025, float(np.max(base[seeds[i],2])) + .002)
            support = (1.-ramp(base[:,1], y0, -.081))*(1.-ramp(base[:,2],z0,.058))
            if i:
                support *= gates[i-1]
            if i < 4:
                support *= 1.-gates[i]
            support *= ramp(x,.079,.097)*(1.-ramp(x,.177,.192))
            rivals = np.concatenate([s for j,s in enumerate(seeds) if i != j])
            if np.min(support[seeds[i]]) < .9999 or np.max(support[rivals]) > .0001:
                raise ValueError('Canonical toe carrier is outside its anchored plateau')
            support[seeds[i]] = 1.
            support[rivals] = 0.
            field = -amp * support
            field.setflags(write=False)
            fields[(key, side)] = field
    return fields


def deform_foot(model, verts_after_b4, controls):
    """Add the fields after B4, clamping symmetric+side at each individual toe."""
    if not any(controls.get(k, 0.) for k in IDS):
        return verts_after_b4
    fields = getattr(model, '_batch5_toe_y_fields', None)
    if fields is None:
        with np.load(Path(model.root) / 'canonical' / 'nails.npz', allow_pickle=False) as nail:
            fields = build_fields(model.base, model.tri, nail)
        model._batch5_toe_y_fields = fields
    out = np.array(verts_after_b4, dtype=np.float64, copy=True)
    for (key, side), dy in fields.items():
        name = 'toe_length_' + key
        u = float(np.clip(controls.get(name, 0.) + controls.get(name + '_' + side, 0.), -1., 1.))
        if u:
            out[:, 1] += u * dy
    return out
