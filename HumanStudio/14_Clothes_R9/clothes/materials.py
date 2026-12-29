"""What cloth, leather and metal do. The numbers are choices for a believable look, set by eye, not measurements of real cloth.

mass     kilograms on a square metre, only the relation to the air counts
stretch  how much longer it gets under pull (0.02 = 2 %)
fold     0 limp .. 1 stiff: how much it resists bending
air      how strongly the air brakes it, 1/s
grip     friction on the skin and on other cloth, 0..1
shape    pull towards the cut of the garment, 1/s2: heavy stiff cloth keeps its fall, silk forgets it
swing    how freely a part that lies on the skin may lag behind, metres
hard     1: never bends. The piece moves as one body"""
from collections import namedtuple

Cloth = namedtuple('Cloth', 'title soft mass stretch fold air grip shape swing hard')
CLOTH = {
    'knit': Cloth('Knit wool', 'cloth', .35, .10, .12, 2.4, .50, 26., .0035, 0),
    'jersey': Cloth('Cotton jersey', 'cloth', .18, .08, .06, 3.2, .45, 18., .0040, 0),
    'denim': Cloth('Denim', 'cloth', .40, .015, .55, 1.8, .55, 45., .0020, 0),
    'canvas': Cloth('Heavy canvas', 'cloth', .32, .02, .30, 2.0, .50, 14., .0030, 0),
    'gabardine': Cloth('Trench coat gabardine', 'cloth', .38, .012, .50, 1.6, .45, 15., .0040, 0),
    'satin': Cloth('Satin', 'cloth', .16, .02, .14, 2.4, .25, 9., .0050, 0),
    'brocade': Cloth('Heavy embroidered silk', 'cloth', .30, .012, .50, 2.0, .35, 24., .0040, 0),
    'leather': Cloth('Leather, soft armor', 'soft armor', .90, .010, .85, 1.0, .60, 90., .0010, 0),
    'metal': Cloth('Metal, hard armor', 'hard armor', 6.0, .0, 1., .3, .30, 0., .0, 1),
    'box': Cloth('Stiff leather box on a belt', 'hard armor', 3.0, .0, 1., .5, .50, 0., .0, 1),
    'cotton': Cloth('Cotton blouse', 'cloth', .16, .02, .22, 2.8, .40, 22., .0035, 0),
    'pleats': Cloth('Pleated wool', 'cloth', .26, .015, .42, 2.0, .35, 26., .0040, 0),
    'chiffon': Cloth('Chiffon', 'cloth', .07, .02, .05, 4.2, .30, 5., .0060, 0),
    'stretch': Cloth('Stretch fabric, tight', 'cloth', .25, .12, .10, 2.0, .60, 40., .0015, 0),
    'shell': Cloth('Composite shell, hard armor', 'hard armor', 3.5, .0, 1., .4, .35, 0., .0, 1),
    'tassel': Cloth('Tassels, cords, straps', 'cloth', .50, .01, .04, 1.4, .30, 2., .0, 0)}


def table(kinds, field):
    return [getattr(CLOTH[k], field) for k in kinds]
