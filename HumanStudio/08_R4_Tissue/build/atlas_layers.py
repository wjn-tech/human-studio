"""Skeleton proxies, skin adherence zones and fat areas for the female canonical body (left side; mirrored for the right).

SOURCES (facts only, nothing copied):
 [K] Kirwan L. Aesthetic Units and Zones of Adherence, 2023, PMC10448935, table 4: names and places of adherence zones.
 [R] The five classic lower-body zones as listed in PMC4186292 and Cleveland Clinic J Med 87(6):367.
 [U] Ultrasound thickness of 6,270 images, J Transl Med 2025, PMC11869708. Women, normal weight: abdomen 17.5 mm,
     thigh 15.5, hip 10.8, triceps 14.5. Women, obesity: 45.0, 23.7, 24.1, 22.1. Used for PROPORTIONS between areas.
 [A] General surface anatomy, placed by eye on this sculpt.
All positions, widths, strengths and thicknesses on this body are artistic engineering proxies, not measurements of a person."""

# Tubes: (name, side 'M' midline or 'B' both sides, bone id, [(point, radius_mm)]).
# point = ('skin', control point, depth_mm) puts the bone surface that far under the skin; ('raw', x, y, z) is its centre.
BONES = [
 ('clavicle', 'B', 'clavicle', [(('skin', ('fr', .018, 1.415), 4), 6), (('skin', ('fr', .058, 1.424), 4), 6), (('skin', ('tp', .096, .004), 4), 6), (('skin', ('tp', .132, .024), 3.5), 6)]),
 ('acromion_spine', 'B', 'scapula', [(('skin', ('tp', .142, .036), 3.5), 6), (('skin', ('tp', .130, .058), 4), 5), (('skin', ('bk', .098, 1.406), 5), 5), (('skin', ('bk', .066, 1.392), 7), 5)]),
 ('scapula_medial', 'B', 'scapula', [(('skin', ('bk', .062, 1.390), 9), 4), (('skin', ('bk', .062, 1.335), 10), 4), (('skin', ('bk', .072, 1.288), 9), 4)]),
 ('scapula_lateral', 'B', 'scapula', [(('skin', ('bk', .072, 1.288), 9), 4), (('skin', ('bk', .100, 1.330), 17), 5), (('raw', .146, .040, 1.382), 12)]),
 ('scapula_blade', 'B', 'scapula', [(('skin', ('bk', .078, 1.365), 15), 5), (('skin', ('bk', .084, 1.330), 15), 5)]),
 ('humerus', 'B', 'humerus', [(('raw', .158, .034, 1.386), 20), (('raw', .186, .032, 1.382), 12), (('raw', .280, .030, 1.377), 9.5), (('raw', .380, .030, 1.378), 11), (('raw', .426, .031, 1.378), 14)]),
 ('epicondyles', 'B', 'humerus', [(('skin', ('arm', .424, 174), 3.5), 6), (('raw', .426, .031, 1.378), 10), (('skin', ('arm', .424, 2), 4), 6)]),
 ('ulna', 'B', 'forearm', [(('skin', ('arm', .438, -92), 2), 8), (('skin', ('arm', .470, -104), 3), 7), (('skin', ('arm', .545, -114), 3), 6), (('skin', ('arm', .624, -118), 2), 5)]),
 ('radius', 'B', 'forearm', [(('raw', .448, .022, 1.392), 9), (('raw', .530, .018, 1.392), 7), (('skin', ('arm', .624, 68), 3), 7)]),
 ('sternum', 'M', 'thorax', [(('skin', ('fr', 0., 1.398), 4), 9), (('skin', ('fr', 0., 1.330), 5), 9), (('skin', ('fr', 0., 1.248), 5), 7)]),
 ('spinous_processes', 'M', 'spine', [(('skin', ('bk', 0., z), 4.5), 4) for z in (1.47, 1.43, 1.38, 1.32, 1.26, 1.20, 1.14, 1.08, 1.02)]),
 ('cervical_bodies', 'M', 'spine', [(('raw', 0., .026, 1.488), 17), (('raw', 0., .030, 1.44), 18)]),
 ('lumbar_bodies', 'M', 'spine', [(('raw', 0., -.010, 1.18), 24), (('raw', 0., -.004, 1.08), 26), (('raw', 0., .020, 1.01), 26)]),
 ('sacrum', 'M', 'pelvis', [(('skin', ('bk', 0., 1.005), 6), 10), (('skin', ('bk', 0., .955), 8), 9), (('skin', ('bk', 0., .930), 14), 5)]),
 ('iliac_crest', 'B', 'pelvis', [(('skin', ('bk', .046, 1.018), 8), 7), (('skin', ('bk', .088, 1.044), 13), 7), (('skin', ('sd', .002, 1.044), 8), 7), (('skin', ('fr', .121, 1.000), 5), 7)]),
 ('ilium', 'B', 'pelvis', [(('skin', ('sd', .002, 1.030), 18), 8), (('raw', .092, .004, .945), 24)]),
 ('pubis', 'B', 'pelvis', [(('skin', ('fr', .006, .922), 16), 9), (('raw', .050, -.012, .915), 11), (('raw', .092, .004, .945), 20)]),
 ('ischium', 'B', 'pelvis', [(('raw', .055, .036, .882), 15), (('raw', .092, .004, .945), 20)]),
 ('femur', 'B', 'femur', [(('raw', .090, .002, .922), 22), (('raw', .134, .006, .872), 15), (('raw', .118, .000, .740), 13.5), (('raw', .104, .004, .600), 15), (('raw', .098, .008, .540), 24)]),
 ('greater_trochanter', 'B', 'femur', [(('skin', ('sd', .010, .888), 15), 14), (('raw', .134, .006, .872), 14)]),
 ('femoral_condyles', 'B', 'femur', [(('skin', ('leg', .528, -94), 5), 17), (('raw', .098, .010, .528), 24), (('skin', ('leg', .528, 88), 5), 17)]),
 ('patella', 'B', 'patella', [(('skin', ('leg', .552, 0), 3.5), 10), (('skin', ('leg', .535, 0), 2.5), 13), (('skin', ('leg', .516, 0), 4), 8)]),
 ('tibial_plateau', 'B', 'tibia', [(('skin', ('leg', .492, -78), 4), 14), (('raw', .106, .012, .492), 22), (('skin', ('leg', .492, 78), 6), 13)]),
 ('shin_crest', 'B', 'tibia', [(('skin', ('leg', .470, 0), 3), 8), (('skin', ('leg', .410, -6), 3), 8), (('skin', ('leg', .320, -10), 3), 8), (('skin', ('leg', .220, -16), 3), 8), (('skin', ('leg', .120, -28), 3), 8)]),
 ('shin_medial_face', 'B', 'tibia', [(('skin', ('leg', .455, -48), 4), 9), (('skin', ('leg', .380, -44), 3.5), 9), (('skin', ('leg', .280, -46), 3), 9), (('skin', ('leg', .180, -56), 3), 9), (('skin', ('leg', .092, -78), 2), 9)]),
 ('fibula', 'B', 'fibula', [(('skin', ('leg', .476, 98), 4), 8), (('skin', ('leg', .380, 90), 16), 5), (('skin', ('leg', .220, 92), 10), 5), (('skin', ('leg', .082, 98), 2), 8)]),
]

# (name, source, code in the source, side, [control points], strength 0..1, radius mm)
ADHERENCE = [
 ('axilla', 'K', 'AX', 'B', [('pt', .140, .018, 1.352), ('pt', .146, .040, 1.345)], .50, 14),
 ('deltoid_insertion', 'K', 'D', 'B', [('arm', .272, 2), ('arm', .300, 2)], .30, 11),
 ('bicipital_groove', 'K', 'BG', 'B', [('arm', .195, 154), ('arm', .300, 156), ('arm', .400, 150)], .35, 9),
 ('medial_condyle_olecranon', 'K', 'MHC-OL', 'B', [('arm', .424, 174), ('arm', .433, -140), ('arm', .440, -100)], .75, 10),
 ('lateral_condyle_olecranon', 'K', 'LHC-OL', 'B', [('arm', .424, 0), ('arm', .433, -46), ('arm', .440, -86)], .70, 10),
 ('antecubital_crease', 'K', 'AC', 'B', [('arm', .428, 36), ('arm', .431, 82), ('arm', .428, 130)], .60, 9),
 ('ulna_border', 'K', 'UL', 'B', [('arm', .455, -104), ('arm', .545, -114), ('arm', .620, -118)], .60, 8),
 ('sternum', 'K', 'ST', 'M', [('fr', 0., 1.400), ('fr', 0., 1.330), ('fr', 0., 1.252)], .80, 11),
 ('inframammary_fold', 'K', 'IM', 'B', [('fr', .026, 1.250), ('fr', .060, 1.238), ('fr', .092, 1.246), ('sd', -.046, 1.262)], .70, 9),
 ('pectoral_lower_edge', 'K', 'IP', 'B', [('fr', .112, 1.338), ('arm', .162, 112)], .35, 10),
 ('lateral_breast', 'K', 'LB', 'B', [('sd', -.040, 1.264), ('sd', -.028, 1.306)], .35, 10),
 ('lateral_rectus', 'K', 'LR', 'B', [('fr', .058, 1.200), ('fr', .054, 1.110), ('fr', .047, 1.030), ('fr', .030, .940)], .22, 9),
 ('linea_alba', 'A', '', 'M', [('fr', 0., 1.225), ('fr', 0., 1.120), ('fr', 0., 1.010), ('fr', 0., .940)], .30, 8),
 ('umbilicus', 'A', '', 'M', [('fr', 0., 1.099)], .90, 6),
 ('iliac_crest', 'K', 'IC', 'B', [('fr', .121, 1.000), ('sd', -.020, 1.038), ('sd', .008, 1.046), ('bk', .088, 1.044), ('bk', .046, 1.018)], .45, 10),
 ('inguinal_ligament', 'K', 'IL', 'B', [('fr', .080, .940), ('fr', .050, .912), ('fr', .024, .894)], .70, 9),
 ('inguinal_ligament_outer', 'K', 'IL', 'B', [('fr', .117, .990), ('fr', .090, .952)], .45, 9),
 ('pubic_symphysis', 'K', 'PSYM', 'M', [('fr', 0., .912)], .40, 14),
 ('scapular_spine', 'K', 'SC', 'B', [('bk', .066, 1.392), ('bk', .100, 1.407), ('tp', .138, .046)], .50, 10),
 ('spinous_midline', 'K', 'MLT', 'M', [('bk', 0., 1.470), ('bk', 0., 1.340), ('bk', 0., 1.200), ('bk', 0., 1.080), ('bk', 0., .965)], .85, 9),
 ('sacral_triangle', 'A', '', 'M', [('bk', 0., 1.010), ('bk', 0., .960)], .55, 20),
 ('gluteal_cleft', 'A', '', 'M', [('bk', 0., .955), ('bk', 0., .925), ('bk', 0., .900)], 1.0, 10),
 ('gluteal_crease', 'K,R', 'GC', 'B', [('bk', .034, .862), ('bk', .062, .856), ('bk', .096, .855), ('bk', .118, .858)], .90, 8),
 ('ischiopubic_ramus', 'K', 'IPR', 'B', [('pt', .018, -.010, .878), ('pt', .022, .020, .876)], .60, 9),
 ('greater_trochanter', 'K', 'GT', 'B', [('sd', .010, .888)], .35, 16),
 ('lateral_gluteal_depression', 'R', '', 'B', [('sd', .036, .945), ('sd', .036, .905)], .50, 15),
 ('inferolateral_iliotibial_tract', 'R', '', 'B', [('leg', .690, 96), ('leg', .600, 92), ('leg', .520, 88)], .50, 11),
 ('mid_medial_thigh', 'K,R', 'MT', 'B', [('leg', .720, -100), ('leg', .650, -100)], .35, 12),
 ('distal_posterior_thigh', 'R', '', 'B', [('leg', .620, 146), ('leg', .618, 180), ('leg', .620, 214)], .35, 14),
 ('suprapatellar', 'K', 'SP', 'B', [('leg', .570, -34), ('leg', .574, 0), ('leg', .570, 34)], .60, 9),
 ('patella', 'A', '', 'B', [('leg', .548, 0), ('leg', .520, 0)], .85, 14),
 ('popliteal_fossa', 'K', 'PF', 'B', [('leg', .522, 140), ('leg', .518, 180), ('leg', .522, 222)], .70, 11),
 ('inferior_knee_medial', 'K', 'IKN', 'B', [('leg', .482, -56), ('leg', .484, -104)], .50, 10),
 ('shin', 'K', 'ML', 'B', [('leg', .462, -6), ('leg', .380, -22), ('leg', .280, -30), ('leg', .180, -38), ('leg', .100, -50)], .85, 14),
 ('lateral_leg', 'K', 'LL', 'B', [('leg', .468, 84), ('leg', .340, 72), ('leg', .160, 88)], .30, 9),
 ('gastrocnemius_end', 'K', 'GA', 'B', [('leg', .322, 118), ('leg', .318, 156), ('leg', .306, 204), ('leg', .300, 240)], .30, 9),
 ('achilles_heel', 'A', '', 'B', [('leg', .170, 180), ('leg', .110, 180), ('leg', .070, 180)], .75, 10),
 ('malleolus_inner', 'A', '', 'B', [('leg', .092, -80)], .90, 12),
 ('malleolus_outer', 'A', '', 'B', [('leg', .082, 98)], .90, 12),
 ('wrist', 'A', '', 'B', [('arm', .632, a) for a in range(-180, 181, 45)], .70, 9),
 ('clavicle', 'A', '', 'B', [('fr', .018, 1.415), ('fr', .058, 1.424), ('tp', .096, .004), ('tp', .132, .024)], .65, 8),
 ('acromion', 'A', '', 'B', [('tp', .140, .036)], .65, 12),
]

# Fat areas. curves as in the muscle atlas. mid=True: the area meets its mirror image at the midline (v=0).
# peak: (u, v) position of the fullest point.
#  base  mm of fat at the fullest point on the default body (lean, so below the normal-weight means of [U])
#  gain  mm added at the fullest point when its control is at +1 (areas keep the order and rough ratios of [U])
#  lean  mm removed at the fullest point at -1
FAT = {
 'abdomen_lower': dict(mid=True, peak=(.44, 0.), soft=22, base=10.0, gain=24., lean=5.0, curves=[
   (0., [('fr', .001, 1.165), ('fr', .050, 1.163), ('sd', -.044, 1.160), ('sd', -.012, 1.155)]),
   (.5, [('fr', .001, 1.035), ('fr', .064, 1.035), ('fr', .112, 1.040), ('sd', -.012, 1.045)]),
   (1., [('fr', .001, .912), ('fr', .034, .920), ('fr', .080, .950), ('fr', .122, .990)])]),
 'abdomen_upper': dict(mid=True, peak=(.60, 0.), soft=22, base=8.0, gain=15., lean=4.0, curves=[
   (0., [('fr', .001, 1.250), ('fr', .042, 1.240), ('fr', .084, 1.214), ('sd', -.008, 1.205)]),
   (.5, [('fr', .001, 1.155), ('fr', .048, 1.153), ('sd', -.044, 1.150), ('sd', -.006, 1.148)]),
   (1., [('fr', .001, 1.060), ('fr', .056, 1.062), ('sd', -.052, 1.068), ('sd', -.006, 1.075)])]),
 'flank': dict(peak=(.50, .50), soft=22, base=8.0, gain=21., lean=4.0, curves=[
   (0., [('fr', .060, 1.262), ('sd', -.012, 1.262), ('bk', .050, 1.262)]),
   (.5, [('fr', .066, 1.120), ('sd', -.010, 1.120), ('bk', .040, 1.120)]),
   (1., [('fr', .108, .982), ('sd', -.008, .990), ('bk', .086, .998)])]),
 'lumbar': dict(peak=(.52, .52), soft=16, base=7.0, gain=12., lean=2.5, curves=[
   (0., [('bk', .008, 1.185), ('bk', .046, 1.185), ('bk', .082, 1.182)]),
   (1., [('bk', .010, 1.000), ('bk', .052, 1.008), ('bk', .108, 1.018)])]),
 'upper_back': dict(peak=(.56, .50), soft=16, base=6.0, gain=9., lean=2.0, curves=[
   (0., [('bk', .016, 1.340), ('bk', .016, 1.262), ('bk', .016, 1.184)]),
   (1., [('sd', .012, 1.330), ('sd', -.006, 1.255), ('sd', -.018, 1.184)])]),
 'gluteal': dict(peak=(.52, .66), soft=17, base=19.0, gain=22., lean=8.0, drop=3.5, curves=[   # settles low; the muscle is fullest higher up
   (0., [('bk', .012, 1.004), ('bk', .010, .936), ('bk', .018, .878)]),
   (.5, [('bk', .080, 1.022), ('bk', .088, .928), ('bk', .072, .858)]),
   (1., [('sd', .022, .980), ('sd', .016, .908), ('leg', .850, 108)])]),
 'outer_thigh': dict(peak=(.46, .50), soft=17, base=14.0, gain=15., lean=5.0, curves=[
   (0., [('sd', -.040, .950), ('sd', .002, .955), ('sd', .044, .945)]),
   (.45, [('leg', .845, 40), ('leg', .845, 94), ('leg', .845, 146)]),
   (1., [('leg', .690, 62), ('leg', .690, 96), ('leg', .690, 130)])]),
 'inner_thigh': dict(peak=(.40, .50), soft=16, base=12.0, gain=8., lean=4.0, curves=[
   (0., [('leg', .868, -34), ('leg', .868, -92), ('leg', .868, -146)]),
   (.45, [('leg', .795, -28), ('leg', .795, -92), ('leg', .795, -154)]),
   (1., [('leg', .650, -60), ('leg', .650, -98), ('leg', .650, -136)])]),
 'front_thigh': dict(peak=(.38, .50), soft=16, base=9.5, gain=8., lean=3.5, curves=[
   (0., [('fr', .070, .925), ('fr', .108, .945), ('sd', -.040, .940)]),
   (.5, [('leg', .770, -58), ('leg', .770, 8), ('leg', .770, 74)]),
   (1., [('leg', .590, -44), ('leg', .590, 4), ('leg', .590, 54)])]),
 'back_thigh': dict(peak=(.34, .50), soft=16, base=11.0, gain=11., lean=4.0, curves=[
   (0., [('leg', .850, 108), ('leg', .850, 174), ('leg', .850, 236)]),
   (.5, [('leg', .740, 104), ('leg', .740, 176), ('leg', .740, 244)]),
   (1., [('leg', .590, 116), ('leg', .590, 176), ('leg', .590, 234)])]),
 'inner_knee': dict(peak=(.45, .50), soft=12, base=8.0, gain=6., lean=2.5, curves=[
   (0., [('leg', .620, -56), ('leg', .620, -98), ('leg', .620, -140)]),
   (1., [('leg', .478, -54), ('leg', .478, -94), ('leg', .478, -134)])]),
 'calf': dict(peak=(.40, .50), soft=14, base=6.5, gain=6., lean=2.0, curves=[
   (0., [('leg', .505, 80), ('leg', .505, 180), ('leg', .505, 274)]),
   (1., [('leg', .230, 92), ('leg', .230, 180), ('leg', .230, 264)])]),
 'upper_arm_back': dict(peak=(.42, .55), soft=11, base=9.0, gain=12., lean=3.2, curves=[
   (0., [('arm', .168, -40), ('arm', .162, -110), ('arm', .168, -178)]),
   (.5, [('arm', .268, -14), ('arm', .268, -112), ('arm', .268, 150)]),
   (1., [('arm', .412, -50), ('arm', .412, -112), ('arm', .412, -172)])]),
 'upper_arm_front': dict(peak=(.45, .50), soft=11, base=5.0, gain=6.5, lean=2.0, curves=[
   (0., [('arm', .184, 22), ('arm', .184, 92), ('arm', .184, 156)]),
   (1., [('arm', .410, 16), ('arm', .410, 88), ('arm', .410, 158)])]),
 'shoulder': dict(peak=(.45, .50), soft=13, base=5.5, gain=6., lean=2.0, curves=[
   (0., [('fr', .104, 1.400), ('tp', .144, .034), ('bk', .104, 1.386)]),
   (1., [('arm', .280, 66), ('arm', .280, 0), ('arm', .280, -66)])]),
 'forearm': dict(peak=(.35, .50), soft=10, base=4.0, gain=4., lean=1.2, curves=[
   (0., [('arm', .420, -178), ('arm', .420, 0), ('arm', .420, 178)]),
   (1., [('arm', .610, -178), ('arm', .610, 0), ('arm', .610, 178)])]),
}
