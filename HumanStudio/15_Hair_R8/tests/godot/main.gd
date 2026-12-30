extends Node3D
# HS_GLB: hair from build/export_hair.py, HS_BODY: a character from 11_Rig_R5/build/export_glb.py (may be left out), HS_OUT: folder for pictures. Loads both as a game would, hangs the hair on the skeleton of the character, plays the movement.
func load_glb(p):
	var doc = GLTFDocument.new(); var st = GLTFState.new(); print("CHK load ", doc.append_from_file(p, st)); var r = doc.generate_scene(st); add_child(r); return r

func _ready():
	var root = load_glb(OS.get_environment("HS_GLB")); var x = root.find_children("Hair_*", "MeshInstance3D", true, false)[0]; var sk = root.find_children("*", "Skeleton3D", true, false)[0]; var a = x.mesh.surface_get_arrays(0); var m = x.mesh.surface_get_material(0); var free = 0
	for c in a[Mesh.ARRAY_TEX_UV2]:
		if c.x > .5: free += 1
	print("CHK bones ", sk.get_bone_count(), " triangles ", a[Mesh.ARRAY_INDEX].size() / 3, " free points ", free, " size ", x.mesh.get_aabb().size)
	print("CHK material picture ", m.albedo_texture.get_size(), " cut out ", m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR, " at ", m.alpha_scissor_threshold, " both sides ", m.cull_mode == BaseMaterial3D.CULL_DISABLED, " relief ", m.normal_enabled, " roughness ", m.roughness_texture != null)
	var ap = root.find_children("*", "AnimationPlayer", true, false)[0]; var n = ap.get_animation_list()[0]; var clip = ap.get_animation(n); ap.play(n); var low = {}; var high = {}
	for f in 40:
		ap.seek(clip.length * f / 40.0, true)
		for i in x.mesh.get_blend_shape_count(): var w = x.get_blend_shape_value(i); low[i] = min(low.get(i, 9.0), w); high[i] = max(high.get(i, -9.0), w)
	print("CHK animation ", n, " ", clip.length, " s, shapes ", low.size(), " moving ", range(low.size()).filter(func(i): return high[i] - low[i] > .2).size())
	var body = null; var bp = OS.get_environment("HS_BODY")
	if bp != "": body = load_glb(bp)
	var ap2 = body.find_children("*", "AnimationPlayer", true, false)[0] if body else null; var n2 = ap2.get_animation_list()[0] if ap2 else ""
	if ap2: ap2.play(n2)
	var cam = Camera3D.new(); cam.fov = 26; add_child(cam); cam.current = true
	var l = DirectionalLight3D.new(); l.rotation_degrees = Vector3(-35, -35, 0); l.light_energy = .45; l.shadow_enabled = true; add_child(l); var l2 = DirectionalLight3D.new(); l2.rotation_degrees = Vector3(-20, 150, 0); l2.light_energy = .22; add_child(l2)
	var we = WorldEnvironment.new(); var e = Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.33, .33, .33); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.7, .7, .75); e.ambient_light_energy = .25; get_viewport().msaa_3d = Viewport.MSAA_8X; m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE; we.environment = e; add_child(we); var h = sk.find_bone("Head"); var k = 0
	for v in [[0.0, 25.0], [.33, 90.0], [.66, 150.0]]:
		ap.seek(clip.length * v[0], true)
		if ap2: ap2.seek(clip.length * v[0], true)
		await get_tree().process_frame; var p = (sk.global_transform * sk.get_bone_global_pose(h)).origin; var t = deg_to_rad(v[1]); cam.position = p + Vector3(sin(t) * 1.75, .02, cos(t) * 1.75); cam.look_at(p + Vector3(0, -.04, 0))
		await get_tree().process_frame; await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/g%d.png" % k); k += 1
	get_tree().quit()
