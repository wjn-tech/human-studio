"""Every value of the skin, eyes and makeup, and the ready looks. No Blender here."""
import json

# name: (start, least, most, text, what it does)        colours: three numbers, linear light
SKIN = {
    'tone': (.05, 0., 1., 'Skin tone', 'Melanin: from porcelain to very deep. Face and body together'),
    'warmth': (-.45, -1., 1., 'Undertone', 'Left rosy and cool, right golden'),
    'rosy': (.23, .05, .60, 'Blood under the skin', 'Pale or rosy skin, everywhere'),
    'regions': (1., 0., 2., 'Natural variation', 'Redder cheeks, nose, chin, ears and hands, fine unevenness. 0 is one flat colour'),
    'freckles': (0., 0., 1., 'Freckles', 'Off at 0. They appear one after the other. No look switches them on'),
    'pores': (1., 0., 2., 'Pores', 'Depth of the pores, furrows and small bumps of the face'),
    'grain': (1., 0., 2., 'Skin grain', 'The fine net of lines on the whole body'),
    'uneven': (.45, 0., 1.5, 'Uneven colour', 'Fine redness and small vessels. 0 looks like makeup out of a bottle'),
    'spots': (0., 0., 1., 'Small moles', 'Off at 0. More and more small dark marks, on face and body. No look switches them on'),
    'fuzz': (.50, 0., 1., 'Fine fuzz', 'The soft edge that tiny hairs give the skin against the light'),
    'lines': (0., 0., 1., 'Fine lines', 'Forehead, brow and eye lines that stay, for a riper face'),
    'shine': (.45, 0., 1., 'Shine', 'Left powdered, right dewy'),
    'flush': (0., 0., 1., 'Flushed', 'Blood rushes to cheeks, nose, ears, neck and chest: heat, sport, shyness'),
    'feel': (.6, 0., 1., 'Blushes with feeling', 'Laughing and anger bring blood to the face by themselves'),
}
MAKEUP = {
    'blush': (.30, 0., 1., 'Blush', 'From the cheek up to the temple'), 'blush_colour': ((.72, .24, .22), None, None, 'Blush colour', ''),
    'contour': (.15, 0., 1., 'Contour', 'Shade under the cheekbones, along the jaw and the nose'), 'glow': (.25, 0., 1., 'Highlighter', 'Cheekbones, bridge and tip of the nose, upper lip'),
    'shadow': (.60, 0., 1., 'Eye shadow', 'Upper lid, fading towards the brow'), 'shadow_colour': ((.50, .185, .12), None, None, 'Eye shadow colour', ''),
    'liner': (.75, 0., 1., 'Eyeliner', 'Line along the lashes'), 'liner_colour': ((.016, .009, .007), None, None, 'Eyeliner colour', ''),
    'lipstick': (.55, 0., 1., 'Lipstick', '0 is the natural lip'), 'lipstick_colour': ((.79, .18, .19), None, None, 'Lipstick colour', ''),
    'gloss': (.80, 0., 1., 'Lip gloss', 'Matt to wet'), 'lip_blood': (.50, .3, 1., 'Natural lip colour', 'Pale or full of blood, under the lipstick'),
    'mark': (0., 0., 1., 'Beauty mark', ''), 'mark_x': (.0, -1., 1., 'Side', ''), 'mark_y': (.0, -1., 1., 'Height', ''),
    'nails': (0., 0., 1., 'Nail polish', '0 is the natural nail'), 'nail_colour': ((.45, .06, .07), None, None, 'Nail colour', ''),
}
EYES = {
    'iris': ((.115, .20, .29), None, None, 'Eye colour', ''), 'iris_inner': ((.24, .24, .16), None, None, 'Colour around the pupil', ''), 'iris_ring': (.6, 0., 1., 'Dark ring', 'Around the iris. Strong rings look young'),
    'iris_light': (.5, 0., 1., 'Brightness', ''), 'veins': (.3, 0., 1., 'Veins', 'In the white of the eye'), 'brow': ((.15, .085, .05), None, None, 'Brow colour', ''), 'lash': ((.012, .008, .006), None, None, 'Lash colour', ''),
}
ALL = {**SKIN, **MAKEUP, **EYES}; START = {k: v[0] for k, v in ALL.items()}
MARKS = {'Under the eye': (.30, .20), 'Above the lip': (.17, -.36), 'Cheek': (.52, -.14), 'Chin': (.12, -.66)}          # place of the beauty mark: half widths of the face, from the bridge of the nose

TONES = {'Porcelain': (0., -.8, .15), 'Fair': (.05, -.45, .23), 'Light': (.18, -.2, .24), 'Medium': (.34, .0, .27), 'Tan': (.46, .05, .29), 'Brown': (.64, -.05, .30), 'Deep': (.80, .0, .32), 'Ebony': (.92, 0., .32)}          # tone, undertone, blood
LIPS = {'Nude': (.50, .20, .15), 'Peach': (.66, .19, .12), 'Rose': (.79, .18, .19), 'Pink': (.70, .10, .20), 'Berry': (.30, .025, .065), 'Red': (.50, .016, .018), 'Wine': (.17, .012, .022), 'Brown': (.24, .080, .050)}
SHADOWS = {'Sand': (.42, .25, .16), 'Copper': (.40, .15, .06), 'Rose': (.46, .13, .15), 'Brown': (.15, .070, .042), 'Smoke': (.050, .044, .046), 'Plum': (.14, .035, .080), 'Green': (.060, .110, .062), 'Blue': (.050, .085, .200)}
IRIS = {'Blue': ((.115, .20, .29), (.24, .24, .16)), 'Ice': ((.30, .40, .46), (.34, .36, .34)), 'Green': ((.13, .22, .10), (.30, .20, .06)), 'Hazel': ((.20, .15, .055), (.24, .11, .030)), 'Amber': ((.36, .16, .035), (.40, .22, .06)), 'Brown': ((.115, .050, .020), (.18, .080, .028)), 'Dark': ((.036, .017, .010), (.060, .026, .013)), 'Violet': ((.17, .12, .31), (.26, .18, .30))}
HAIRS = {'Blond': (.30, .19, .105), 'Light brown': (.15, .085, .05), 'Brown': (.075, .040, .024), 'Black': (.016, .012, .011), 'Red': (.21, .070, .025), 'Silver': (.33, .32, .33)}

# ready looks: only what differs from the start
LOOKS = {
    'Natural': dict(blush=.12, contour=0., glow=.12, shadow=0., liner=.25, lipstick=0., gloss=.25),
    'Soft glam': dict(),
    'Evening': dict(blush=.30, contour=.40, glow=.45, shadow=.85, shadow_colour=(.10, .055, .05), liner=1., lipstick=.92, lipstick_colour=(.36, .018, .022), gloss=.30, nails=1., nail_colour=(.33, .012, .018), shine=.35),
    'Sun kissed': dict(tone=.36, warmth=.12, rosy=.28, blush=.30, blush_colour=(.66, .22, .13), glow=.55, shadow=.30, shadow_colour=(.42, .20, .09), lipstick=.30, lipstick_colour=(.52, .15, .10), gloss=.55, shine=.60, iris=(.20, .27, .13), iris_inner=(.36, .22, .07), brow=(.09, .05, .028)),
    'Porcelain': dict(tone=.0, warmth=-.8, rosy=.15, blush=.28, blush_colour=(.80, .26, .30), glow=.35, contour=.10, shadow=.40, shadow_colour=(.44, .16, .19), lipstick=.60, lipstick_colour=(.62, .10, .13), gloss=.70, iris=(.20, .22, .30), iris_inner=(.30, .30, .36), brow=(.10, .07, .06)),
    'Rose': dict(tone=.06, warmth=-.7, rosy=.20, blush=.34, blush_colour=(.80, .20, .24), shadow=.55, shadow_colour=(.46, .13, .15), liner=.6, lipstick=.70, lipstick_colour=(.60, .055, .10), gloss=.80, flush=.05),
    'Honey': dict(tone=.54, warmth=-.05, rosy=.30, blush=.30, blush_colour=(.60, .16, .09), shadow=.45, shadow_colour=(.24, .10, .05), lipstick=.55, lipstick_colour=(.36, .085, .06), gloss=.55, glow=.50, shine=.55, iris=(.14, .065, .025), iris_inner=(.24, .11, .035), brow=(.030, .018, .012), lip_blood=.60),
    'Ebony': dict(tone=.86, warmth=.0, rosy=.32, blush=.45, blush_colour=(.42, .06, .05), shadow=.50, shadow_colour=(.20, .085, .03), lipstick=.65, lipstick_colour=(.20, .022, .035), gloss=.70, glow=.75, shine=.70, iris=(.055, .024, .012), iris_inner=(.10, .042, .016), brow=(.010, .007, .006), lip_blood=.55),
    'Sport': dict(blush=0., contour=0., glow=0., shadow=0., liner=0., lipstick=0., gloss=.15, flush=.55, shine=.90),
    'Bare skin': dict(blush=0., contour=0., glow=0., shadow=0., liner=0., lipstick=0., gloss=.10, shine=.40, nails=0.),
}
KEEP = ('tone', 'warmth', 'rosy', 'regions', 'feel', 'freckles', 'pores', 'grain', 'uneven', 'spots', 'fuzz', 'lines', 'iris', 'iris_inner', 'iris_ring', 'iris_light', 'veins', 'brow', 'lash', 'mark', 'mark_x', 'mark_y')          # the person: "Makeup only" leaves these alone


OWN = ('freckles', 'spots', 'mark', 'mark_x', 'mark_y')          # only the user switches these on or off, never a look or a random look
AMOUNT = {'None': 0., 'A few': .30, 'Many': .70}


def own(d):
    return {k: v for k, v in d.items() if k not in OWN}


def look(name):
    return own({**START, **LOOKS[name]})


def chance(seed, person=True):
    """A look at random that still fits together: colours are chosen for the skin."""
    import random
    r = random.Random(seed); o = dict(START); pick = lambda d: d[r.choice(list(d))]
    if person:
        t = r.choice(list(TONES)); a, w, b = TONES[t]; o.update(tone=min(max(a+r.gauss(0, .04), 0.), 1.), warmth=min(max(w+r.gauss(0, .2), -1.), 1.), rosy=min(max(b+r.gauss(0, .03), .05), .6))
        o['iris'], o['iris_inner'] = pick(IRIS if a < .4 else {k: IRIS[k] for k in ('Hazel', 'Amber', 'Brown', 'Dark')}); o['brow'] = pick(HAIRS if a < .3 else {k: HAIRS[k] for k in ('Brown', 'Black')}); o['shine'] = r.uniform(.35, .65)
    deep = min(max((o['tone']-.35)/.5, 0.), 1.); full = r.random(); o['lipstick_colour'] = tuple(x*(1-.45*deep) for x in pick(LIPS)); o['lipstick'] = r.uniform(.15, .55)+.4*(full > .6); o['gloss'] = r.uniform(.2, .8); o['shadow_colour'] = tuple(x*(1-.35*deep) for x in pick(SHADOWS)); o['shadow'] = r.uniform(0., .4)+.45*(full > .6); o['liner'] = r.uniform(.3, 1.); o['blush'] = r.uniform(.05, .4); o['blush_colour'] = tuple(x*(1-.35*deep) for x in ((.72, .24, .22), (.80, .22, .27), (.66, .24, .14))[r.randrange(3)]); o['contour'] = r.uniform(0., .3); o['glow'] = r.uniform(.1, .5); return own(check(o))


def check(d):
    """Values from a file or a hand-written list: unknown names are dropped, numbers kept inside their limits."""
    out = {}
    for k, v in d.items():
        if k in ALL:
            s, lo, hi = ALL[k][:3]; out[k] = tuple(min(max(float(x), 0.), 1.) for x in v[:3]) if lo is None else min(max(float(v), lo), hi)
    return out


def dumps(d):
    return json.dumps(dict(schema='humanstudio.skin.r7', values={k: (list(v) if hasattr(v, '__len__') else v) for k, v in check(d).items()}), indent=1)
