extends Node3D
# HS_GLB: outfit from build/export_outfit.py, HS_OUT: folder for pictures. Loads the file as a game would, plays the movement and takes pictures of the outfit alone.
func _ready():
	var doc = GLTFDocument.new(); var st = GLTFState.new()
	print("CHK load ", doc.append_from_file(OS.get_environment("HS_GLB"), st))
	var root = doc.generate_scene(st); add_child(root)
	var sk = root.find_children("*", "Skeleton3D", true, false)[0]
	var x = root.find_children("Outfit*", "MeshInstance3D", true, false)[0]
	var a = x.mesh.surface_get_arrays(0); var paint = {"hard armor": 0, "soft armor": 0, "free cloth": 0}
	for c in a[Mesh.ARRAY_TEX_UV2]:
		if c.y > .9: paint["hard armor"] += 1
		elif c.y > .4: paint["soft armor"] += 1
		if c.x > .3: paint["free cloth"] += 1
	print("CHK bones ", sk.get_bone_count(), " triangles ", a[Mesh.ARRAY_INDEX].size() / 3, " painted points ", paint, " size ", x.mesh.get_aabb().size)
	var ap = root.find_children("*", "AnimationPlayer", true, false)[0]; var n = ap.get_animation_list()[0]; var clip = ap.get_animation(n); ap.play(n); var low = {}; var high = {}
	for f in 40:
		ap.seek(clip.length * f / 40.0, true)
		for i in x.mesh.get_blend_shape_count(): var w = x.get_blend_shape_value(i); low[i] = min(low.get(i, 9.0), w); high[i] = max(high.get(i, -9.0), w)
	print("CHK animation ", n, " ", clip.length, " s, cloth shapes ", low.size(), " moving ", range(low.size()).filter(func(i): return high[i] - low[i] > .2).size(), " range ", low.values().min(), " to ", high.values().max())
	var m = x.mesh.surface_get_material(0); print("CHK material colour ", m.albedo_texture != null, " relief ", m.normal_enabled, " roughness ", m.roughness_texture != null, " metal ", m.metallic_texture != null)
	var cam = Camera3D.new(); cam.position = Vector3(0, .92, 3.3); cam.fov = 36; add_child(cam); cam.current = true
	var l = DirectionalLight3D.new(); l.rotation_degrees = Vector3(-35, -35, 0); l.shadow_enabled = true; add_child(l)
	var we = WorldEnvironment.new(); var e = Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.33, .33, .33); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.6, .6, .65); e.ambient_light_energy = .7; we.environment = e; add_child(we)
	for k in 3:
		ap.seek(clip.length * k / 3.0, true); root.rotation_degrees.y = 30.0
		await get_tree().process_frame; await get_tree().process_frame; await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/g%d.png" % k)
	get_tree().quit()
