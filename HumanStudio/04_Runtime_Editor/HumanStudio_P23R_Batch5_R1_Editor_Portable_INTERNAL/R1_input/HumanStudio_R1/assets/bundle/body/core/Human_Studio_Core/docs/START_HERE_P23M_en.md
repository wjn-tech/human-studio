# Human Studio P2.3M Skin material master
This is a runable internal projector prototype, not AAA Final issue, no access P2.4。

## Open Materials Project
- Whole package, keep the original. P2.3 Batch 5 The bag. Open it. Female_Parametric_Master_P23M.blend；Character Default Geometry UV Keep As You。
- Blender 4.3.2：From Preferences → Add-ons → Install from Disk Install Body_Lab_Addon_v02b5.zip and Material_Lab_v01.zip。Body Lab of Core Path to Same Directory Human_Studio_Core。Two panels in. N → Human Studio。
- Material Lab Colored, gray-molerated.、Base Color、Line of law, roughness、SSS Factor, area mask and UV。Grey model reversible; none UV The head doesn’t show a fake. UV。It’s recommended to look at the face, ears, neck and arms, and then light the side.。
- Human_Studio_Skin_Master.blend Only material/Node data, available Append → Material Check out; complete available examples use the main project. Independent nodes depend on the same name list properties and no area colours are given to any non- attribute models directly.。
- There’s a picture in the sticker. UV of 11 Body. UDIM。Normal scheme of colour, roughness and colour mapping and high and low model/Offset/AO Separated. Not put AO You’re not even moving your position to geometry.。
- If the independent baking test project is available, it must be depressed with the package catalogue. Default project maintenance of program material to avoid the error of toe baking pending review. No head. UV，There is no head. UV Baking paste; 3D head color is not a fake scan。
- The head, eyeball and mouth are homemade materials on geometry. GLB Nodal point or delivery package not entered by original map。

## Quality boundary
- Current art is a programme of colour and microsurfaces made from zero. If follow-up requires closer alignment with the actual colored texture, blood vessels and real hair holes, it is recommended that explicit cross-flank shiver reference, near-view microsurface samples and artificial retrofitting be added.。
- Body-defined partitions can be baking, not using low-trust pixels near toes for default display; see specific tiles and ranges Texture_Baking_Report.json。UV The small areas of extreme combinations may still stretch as the body changes.。
- Colours and macroforms follow static shape variations. The micro-details are kept in scale by actual rice coordinates, and parameter variations may cause details to slide; they do not represent animation or soft tissue simulation of accepted。
- Unreal Engine、Unity、Godot Colour and packing have not yet been validated. All source derivatives remain isolated according to authorized records and do not mean they can be issued directly。
- Grey training drawings using static project project project film costumes, not new clothing systems。

## Rewind
Repro/ It includes material construction, eye and lips, independence. UV Launch baking, microsurface texture, review lights and geometric validation. Start with a copy of the project。Repro/render_skin.py Default to find adjacent Human_Studio_Core and QA/Material_Review_Preset_Manifest.json，Available environment variables to specify models and outputs。
