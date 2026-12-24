# Human Studio / Body Lab

Open P2.2 Work and Consistency Human_Studio_Core。3D View Center N，Open it again. Human Studio > Body Lab。Click Connection / Refresh Measurements。

cm input is used only for parameters with measurable dimensions; volume is maintained for integration control. The auxiliary curve that shows the measurement path does not participate in rendering. The grid quality test will JSON ♪ Write to Blender Text editor. Preset save to project side BodyLab_Presets。

Run Test：blender -b working.blend --python-exit-code 1 --python Human_Studio_Core/tests/test_body_lab_blender.py -- Body_Lab_Smoke_Report.json

## P2.3 Batch 1
Default display of commonly used parameters; ticking to show all current batch parameters and layers after displaying advanced local parameters. Searching supports Chinese, English and parameters ID。The sectors can be reset separately, without prejudice to other divisions. The range panel shows static recommendations, hard boundaries and the range available with the current combination changes; the excess of the assembly limit returns to the previous valid slide value and geometry does not change. Left and right symmetry controls support only the two sides, leaving the existing natural asymmetries of the master; this version does not provide single-sided editing. The shoulder tilt remains a sub-uniform control, with measurements shown in degrees.。
If enabled Tissue Lab，Yes. Body Lab . It only reads current geometry and produces non-production heat map previews, without any software solver, skin mask or animation。

## P2.3 Batch 2
The chest soft tissue area is full of upper and lower chests; the waist abdomen is wide and lower abdomen; the hips are thick and condensed. The upper local parameters are all subdivided. The six are static bi-sided aesthetic parameters; only the waist is wide enough to provide cm inversion. The waist width is horizontal, not equal to the waist.。Tissue Lab Only generate a weight preview of the current static form, not run soft tissue simulations。

## P2.3 Batch 3
The upper limbs are partially integrated into the upper arm, forearm and elbow contours; the lower limbs are partially integrated into the thigh, calibration and knee contours. The local partition is replaced without altering the overall arm length, leg length or other subdivisions. The four sub-durations support cm backsliding; the elbows, knee contours support only the uniformized two-sided static morphological adjustment, not joints, bones or movement control.。

## P2.3 Batch 4
The hand area contains a hand length, hand width, finger length and range of finger length, and the foot area contains a long foot, front foot width, bow height and toe length. The two sectors are reset without altering the overall arm length, leg length or other partition. The additional parameters support cm-resolved only the palm length, palm width, longness and front foot width. The remaining parameters are the two-sided static contour regulation, which does not represent an anatomy angle, bone posture or animation; and the nails and toenails continue to follow the parameters geometrically.。

## P2.3 Batch 5
「When you lock a double symmetry, each new local form uses only a double base value. After unlocking the lock, you keep the current form and display a left and right relative deviation; each effect value is a double base value plus the side deviation. Left and right are in the role ’s own direction. Refuse to re-lock when not zero, without average or discarding the left or left difference. Use ”Embrace right and right” only to zero and retain the double base value; area replacement is a zero base and offset. Preset save lock and complete form, and the old symmetric preset is still loaded.。
