"""Muscle atlas for the female canonical body, drawn on THIS body's landmarks (left side; the right side is mirrored and
re-solved on the real right surface). Artistic surface anatomy for morphing and physics proxies. Not a medical model.

Each entry: list of (u, [control points across the muscle]). u=0 origin, u=1 insertion; points run from v=0 to v=1.
Point types are explained in geo.Body.point. Outline order is stated as 'v: a -> b'."""

MUSCLES = {
 # ---- shoulder and arm -------------------------------------------------------------------------------------------
 'deltoid': [  # v: front (clavicle) -> top (acromion) -> back (scapular spine)
  (0., [('fr', .086, 1.413), ('tp', .117, .006), ('tp', .138, .034), ('tp', .122, .064), ('bk', .086, 1.396)]),
  (.30, [('fr', .128, 1.394), ('fr', .150, 1.412), ('tp', .166, .034), ('bk', .152, 1.408), ('bk', .126, 1.378)]),
  (.62, [('arm', .190, 74), ('arm', .204, 38), ('arm', .212, 0), ('arm', .206, -40), ('arm', .194, -78)]),
  (.86, [('arm', .240, 38), ('arm', .247, 19), ('arm', .250, 0), ('arm', .248, -19), ('arm', .242, -38)]),
  (1., [('arm', .284, 10), ('arm', .287, 0), ('arm', .284, -10)])],
 'biceps': [  # v: lateral border -> medial border
  (0., [('arm', .176, 92), ('arm', .172, 112), ('arm', .170, 132)]),
  (.25, [('arm', .218, 60), ('arm', .218, 97), ('arm', .218, 135)]),
  (.5, [('arm', .286, 46), ('arm', .286, 91), ('arm', .286, 135)]),
  (.76, [('arm', .352, 53), ('arm', .352, 92), ('arm', .352, 131)]),
  (1., [('arm', .418, 80), ('arm', .421, 95), ('arm', .418, 110)])],
 'brachialis': [  # lateral strip between biceps and triceps; v: lateral -> front
  (0., [('arm', .286, 12), ('arm', .286, 46)]),
  (.5, [('arm', .352, 12), ('arm', .352, 53)]),
  (1., [('arm', .420, 40), ('arm', .420, 76)])],
 'triceps_lateral': [  # v: lateral -> back midline
  (0., [('arm', .186, -66), ('arm', .182, -98)]),
  (.28, [('arm', .236, -28), ('arm', .232, -98)]),
  (.58, [('arm', .298, -4), ('arm', .292, -94)]),
  (.84, [('arm', .354, -14), ('arm', .346, -82)]),
  (1., [('arm', .396, -46), ('arm', .384, -78)])],
 'triceps_long': [  # v: back midline -> medial (armpit side)
  (0., [('arm', .164, -104), ('arm', .168, -150)]),
  (.28, [('arm', .226, -98), ('arm', .222, -178)]),
  (.56, [('arm', .286, -94), ('arm', .284, 176)]),
  (.82, [('arm', .340, -98), ('arm', .344, -172)]),
  (1., [('arm', .384, -104), ('arm', .388, -144)])],
 'triceps_tendon': [  # flat tendon plate above the elbow point; v: lateral -> medial
  (0., [('arm', .322, -84), ('arm', .322, -102)]),
  (.55, [('arm', .384, -70), ('arm', .384, -114)]),
  (1., [('arm', .432, -72), ('arm', .432, -112)])],
 'brachioradialis': [  # v: lateral -> front
  (0., [('arm', .384, 16), ('arm', .384, 46)]),
  (.4, [('arm', .456, 26), ('arm', .456, 86)]),
  (.75, [('arm', .530, 46), ('arm', .530, 86)]),
  (1., [('arm', .612, 62), ('arm', .612, 86)])],
 'forearm_extensors': [  # v: back (ulna) -> lateral
  (0., [('arm', .420, -32), ('arm', .418, 14)]),
  (.4, [('arm', .476, -76), ('arm', .476, 26)]),
  (.75, [('arm', .540, -66), ('arm', .540, 44)]),
  (1., [('arm', .618, -46), ('arm', .618, 48)])],
 'forearm_flexors': [  # v: front -> medial -> back (ulna)
  (0., [('arm', .418, 122), ('arm', .416, 152), ('arm', .418, 182)]),
  (.4, [('arm', .474, 88), ('arm', .474, 152), ('arm', .474, 216)]),
  (.75, [('arm', .540, 88), ('arm', .540, 158), ('arm', .540, 228)]),
  (1., [('arm', .618, 112), ('arm', .618, 172), ('arm', .618, 232)])],
 # ---- trunk ------------------------------------------------------------------------------------------------------
 'sternocleidomastoid': [  # v: front -> back
  (0., [('fr', .008, 1.417), ('fr', .034, 1.421)]),
  (.5, [('fr', .022, 1.452), ('sd', .008, 1.452)]),
  (1., [('sd', .008, 1.484), ('sd', .034, 1.484)])],
 'trapezius_upper': [  # neck to shoulder top; v: front edge -> back
  (0., [('sd', .040, 1.482), ('bk', .010, 1.478), ('bk', .004, 1.402)]),
  (.5, [('tp', .062, .012), ('tp', .066, .042), ('bk', .058, 1.404)]),
  (1., [('tp', .114, .010), ('tp', .136, .036), ('tp', .118, .066)])],
 'trapezius_lower': [  # spine to scapular spine; v: upper -> lower
  (0., [('bk', .004, 1.402), ('bk', .004, 1.300), ('bk', .004, 1.190)]),
  (.5, [('bk', .056, 1.402), ('bk', .044, 1.336), ('bk', .022, 1.250)]),
  (1., [('tp', .116, .066), ('bk', .086, 1.390), ('bk', .062, 1.372)])],
 'infraspinatus_teres': [  # shoulder blade area; v: upper -> lower
  (0., [('bk', .062, 1.378), ('bk', .060, 1.330), ('bk', .070, 1.284)]),
  (.55, [('bk', .098, 1.386), ('bk', .098, 1.352), ('bk', .104, 1.316)]),
  (1., [('bk', .140, 1.384), ('bk', .143, 1.370), ('bk', .144, 1.354)])],
 'latissimus': [  # v: upper -> lower/outer edge
  (0., [('bk', .006, 1.278), ('bk', .006, 1.165), ('bk', .034, 1.080), ('bk', .072, 1.066)]),
  (.5, [('bk', .064, 1.288), ('bk', .070, 1.216), ('bk', .078, 1.162), ('sd', .010, 1.136)]),
  (.8, [('bk', .106, 1.314), ('bk', .108, 1.286), ('sd', .036, 1.262), ('sd', .014, 1.246)]),
  (1., [('bk', .142, 1.348), ('bk', .139, 1.340), ('sd', .050, 1.330), ('sd', .040, 1.322)])],
 'erector_spinae': [  # v: spine -> outer edge
  (0., [('bk', .005, .985), ('bk', .030, .995)]),
  (.25, [('bk', .006, 1.075), ('bk', .042, 1.080)]),
  (.5, [('bk', .007, 1.155), ('bk', .047, 1.160)]),
  (.78, [('bk', .007, 1.285), ('bk', .042, 1.290)]),
  (1., [('bk', .006, 1.430), ('bk', .030, 1.420)])],
 'pectoralis_major': [  # v: collarbone part -> lower breastbone part
  (0., [('fr', .072, 1.412), ('fr', .016, 1.396), ('fr', .011, 1.315), ('fr', .030, 1.246)]),
  (.5, [('fr', .102, 1.401), ('fr', .078, 1.366), ('fr', .072, 1.316), ('fr', .076, 1.264)]),
  (.8, [('fr', .136, 1.394), ('fr', .124, 1.368), ('fr', .116, 1.338), ('fr', .108, 1.304)]),
  (1., [('arm', .188, 78), ('arm', .188, 90), ('arm', .182, 102), ('arm', .172, 118)])],
 'serratus': [  # finger-like slips on the side ribs; v: upper -> lower
  (0., [('sd', -.020, 1.318), ('sd', -.040, 1.262), ('sd', -.046, 1.210)]),
  (1., [('sd', .030, 1.312), ('sd', .018, 1.262), ('sd', .004, 1.222)])],
 'rectus_abdominis': [  # v: midline -> outer edge
  (0., [('fr', .004, .908), ('fr', .026, .916)]),
  (.35, [('fr', .004, 1.020), ('fr', .046, 1.030)]),
  (.62, [('fr', .004, 1.105), ('fr', .052, 1.110)]),
  (1., [('fr', .006, 1.226), ('fr', .058, 1.214)])],
 'external_oblique': [  # v: front -> back
  (0., [('fr', .070, 1.206), ('sd', -.034, 1.222), ('sd', .000, 1.212)]),
  (.5, [('fr', .058, 1.125), ('sd', -.040, 1.132), ('sd', .000, 1.128)]),
  (1., [('fr', .078, 1.004), ('sd', -.034, 1.034), ('sd', .010, 1.058)])],
 # ---- hip --------------------------------------------------------------------------------------------------------
 'gluteus_maximus': [  # v: upper -> lower
  (0., [('bk', .060, 1.032), ('bk', .024, .985), ('bk', .012, .930), ('bk', .018, .892)]),
  (.4, [('bk', .098, 1.004), ('bk', .076, .958), ('bk', .062, .908), ('bk', .050, .872)]),
  (.75, [('bk', .142, .948), ('bk', .130, .912), ('bk', .112, .880), ('bk', .094, .860)]),
  (1., [('sd', .034, .900), ('leg', .862, 112), ('leg', .838, 122), ('leg', .826, 138)])],
 'gluteus_medius': [  # v: front -> back
  (0., [('sd', -.040, 1.012), ('sd', -.006, 1.046), ('bk', .084, 1.046)]),
  (.55, [('sd', -.030, .962), ('sd', .002, .974), ('bk', .126, .982)]),
  (1., [('sd', -.010, .900), ('sd', .008, .896), ('sd', .026, .904)])],
 'tensor_fasciae_latae': [  # v: front -> back
  (0., [('fr', .118, 1.002), ('sd', -.018, 1.024)]),
  (.5, [('leg', .868, 42), ('leg', .868, 78)]),
  (1., [('leg', .800, 66), ('leg', .800, 88)])],
 # ---- thigh ------------------------------------------------------------------------------------------------------
 'rectus_femoris': [  # v: inner -> outer
  (0., [('fr', .098, .968), ('fr', .112, .972)]),
  (.25, [('leg', .866, -14), ('leg', .866, 16)]),
  (.5, [('leg', .755, -23), ('leg', .755, 20)]),
  (.78, [('leg', .645, -14), ('leg', .645, 14)]),
  (1., [('leg', .578, -8), ('leg', .578, 9)])],
 'vastus_lateralis': [  # v: front -> back
  (0., [('leg', .866, 40), ('leg', .866, 84)]),
  (.3, [('leg', .780, 22), ('leg', .780, 103)]),
  (.6, [('leg', .690, 17), ('leg', .690, 102)]),
  (.85, [('leg', .612, 13), ('leg', .612, 74)]),
  (1., [('leg', .564, 14), ('leg', .564, 38)])],
 'vastus_medialis': [  # the teardrop above the knee; v: front -> inner
  (0., [('leg', .742, -26), ('leg', .742, -44)]),
  (.35, [('leg', .676, -17), ('leg', .676, -66)]),
  (.65, [('leg', .620, -12), ('leg', .620, -84)]),
  (.88, [('leg', .574, -12), ('leg', .574, -74)]),
  (1., [('leg', .550, -20), ('leg', .550, -54)])],
 'sartorius': [  # v: front/outer -> inner/back
  (0., [('fr', .110, .992), ('fr', .120, .996)]),
  (.25, [('leg', .868, -20), ('leg', .868, -38)]),
  (.5, [('leg', .760, -44), ('leg', .760, -64)]),
  (.75, [('leg', .650, -82), ('leg', .650, -99)]),
  (1., [('leg', .500, -112), ('leg', .500, -128)])],
 'adductors': [  # v: front -> back on the inner side
  (0., [('leg', .866, -56), ('leg', .866, -126)]),
  (.35, [('leg', .800, -52), ('leg', .800, -132)]),
  (.7, [('leg', .710, -74), ('leg', .710, -126)]),
  (1., [('leg', .622, -96), ('leg', .622, -112)])],
 'biceps_femoris': [  # outer hamstring; v: outer -> back midline
  (0., [('leg', .846, 146), ('leg', .846, 178)]),
  (.3, [('leg', .762, 114), ('leg', .762, 180)]),
  (.6, [('leg', .670, 107), ('leg', .670, 179)]),
  (.85, [('leg', .586, 104), ('leg', .586, 156)]),
  (1., [('leg', .506, 100), ('leg', .506, 122)])],
 'semitendinosus': [  # inner hamstrings (with semimembranosus); v: back midline -> inner
  (0., [('leg', .846, 182), ('leg', .846, 212)]),
  (.3, [('leg', .762, 180), ('leg', .762, 230)]),
  (.6, [('leg', .670, 181), ('leg', .670, 235)]),
  (.85, [('leg', .586, 206), ('leg', .586, 248)]),
  (1., [('leg', .500, 222), ('leg', .500, 242)])],
 # ---- lower leg --------------------------------------------------------------------------------------------------
 'gastrocnemius_lateral': [  # v: outer -> back midline
  (0., [('leg', .505, 130), ('leg', .505, 172)]),
  (.35, [('leg', .435, 94), ('leg', .435, 179)]),
  (.7, [('leg', .372, 96), ('leg', .372, 179)]),
  (1., [('leg', .326, 126), ('leg', .326, 174)])],
 'gastrocnemius_medial': [  # v: back midline -> inner
  (0., [('leg', .505, 188), ('leg', .505, 228)]),
  (.35, [('leg', .435, 181), ('leg', .435, 270)]),
  (.7, [('leg', .360, 181), ('leg', .360, 272)]),
  (1., [('leg', .306, 188), ('leg', .306, 236)])],
 'soleus': [  # with the Achilles tendon; v: outer -> back -> inner
  (0., [('leg', .330, 98), ('leg', .310, 180), ('leg', .322, 262)]),
  (.5, [('leg', .232, 116), ('leg', .232, 180), ('leg', .232, 244)]),
  (1., [('leg', .140, 154), ('leg', .140, 180), ('leg', .140, 206)])],
 'tibialis_anterior': [  # v: shin crest -> outer
  (0., [('leg', .462, 6), ('leg', .462, 40)]),
  (.4, [('leg', .360, 2), ('leg', .360, 46)]),
  (.75, [('leg', .240, -4), ('leg', .240, 32)]),
  (1., [('leg', .125, -18), ('leg', .125, 6)])],
 'peroneals': [  # v: front -> back on the outer side
  (0., [('leg', .466, 62), ('leg', .466, 90)]),
  (.5, [('leg', .340, 52), ('leg', .340, 88)]),
  (1., [('leg', .130, 92), ('leg', .130, 124)])],
}

# The regions requested in the handover, built from the muscles above where the region is muscular.
REGION_FROM_MUSCLES = {
 'trapezius': ['trapezius_upper', 'trapezius_lower'],
 'deltoid': ['deltoid'],
 'pectoralis_major': ['pectoralis_major'],
 'latissimus_dorsi': ['latissimus'],
 'erector_spinae': ['erector_spinae'],
 'rectus_abdominis': ['rectus_abdominis'],
 'external_oblique': ['external_oblique'],
 'gluteus_maximus': ['gluteus_maximus'],
 'gluteus_medius': ['gluteus_medius', 'tensor_fasciae_latae'],
 'upper_arm_anterior': ['biceps', 'brachialis'],
 'upper_arm_posterior': ['triceps_lateral', 'triceps_long', 'triceps_tendon'],
 'forearm': ['brachioradialis', 'forearm_extensors', 'forearm_flexors'],
 'thigh_anterior': ['rectus_femoris', 'vastus_lateralis', 'vastus_medialis'],
 'thigh_posterior': ['biceps_femoris', 'semitendinosus'],
 'thigh_medial': ['adductors', 'sartorius'],
 'lower_leg_anterior': ['tibialis_anterior', 'peroneals'],
 'lower_leg_posterior': ['gastrocnemius_lateral', 'gastrocnemius_medial', 'soleus'],
}
