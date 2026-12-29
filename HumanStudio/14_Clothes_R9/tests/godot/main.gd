extends Node3D
# HS_GLB: outfit from build/export_outfit.py, HS_OUT: folder for pictures. Loads the file as a game would, plays the movement and takes pictures of the outfit alone.
func _ready():
	var doc = GLTFDocument.new(); var st = GLTFState.new()
	print("CHK load ", doc.append_from_file(OS.get_environment("HS_GLB"), st))
	var root = doc.generate_scene(st); add_child(root)
	if root.find_children("Shoes*", "MeshInstance3D", true, false).size(): shoes(root); return
	if root.find_children("Stockings*", "MeshInstance3D", true, false).size(): stockings(root); return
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

func stockings(root):
	var x = root.find_children("Stockings*", "MeshInstance3D", true, false)[0]; var sk = root.find_children("*", "Skeleton3D", true, false)[0]; var a = x.mesh.surface_get_arrays(0); var m = x.mesh.surface_get_material(0)
	print("CHK stockings: bones ", sk.get_bone_count(), " triangles ", a[Mesh.ARRAY_INDEX].size() / 3, " size ", x.mesh.get_aabb().size, " see-through ", m.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED, " picture ", m.albedo_texture.get_size(), " one-sided ", m.cull_mode == BaseMaterial3D.CULL_BACK)
	var b = sk.find_bone("LeftLowerLeg"); sk.set_bone_pose_rotation(b, sk.get_bone_pose_rotation(b) * Quaternion(Vector3(1, 0, 0), .9))
	var cam = Camera3D.new(); cam.position = Vector3(1.1, .45, 1.5); cam.fov = 36; add_child(cam); cam.look_at(Vector3(0, .38, 0)); cam.current = true
	var l = DirectionalLight3D.new(); l.rotation_degrees = Vector3(-35, 35, 0); add_child(l); var we = WorldEnvironment.new(); var e = Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.75, .72, .70); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.8, .8, .8); we.environment = e; add_child(we)
	await get_tree().process_frame; await get_tree().process_frame; await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/g0.png"); get_tree().quit()

func shoes(root):
	var x = root.find_children("Shoes*", "MeshInstance3D", true, false)[0]; var sk = root.find_children("*", "Skeleton3D", true, false)[0]; var a = x.mesh.surface_get_arrays(0); var m = x.mesh.surface_get_material(0); var st = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("HS_GLB").replace(".glb", ".stand.json"))); var up = func(v): return Vector3(v[0], v[2], -v[1])
	print("CHK shoes: bones ", sk.get_bone_count(), " triangles ", a[Mesh.ARRAY_INDEX].size() / 3, " size ", x.mesh.get_aabb().size, " colour ", m.albedo_texture.get_size(), " relief ", m.normal_enabled, " rough and metal ", m.roughness_texture != null and m.metallic_texture != null)
	for q in ["Left", "Right"]:
		for k in [["Foot", st.foot_turn_about_side_axis_degrees, st.foot_shift_before_the_turn_of_the_shoe], ["Toes", st.toes_turn_about_side_axis_degrees, st.toes_shift]]:
			var b = sk.find_bone(q + k[0]); var g = sk.get_bone_global_rest(b).basis.orthonormalized(); var t = Basis(g.inverse() * Vector3(1, 0, 0), deg_to_rad(k[1])); sk.set_bone_pose_rotation(b, sk.get_bone_pose_rotation(b) * t.get_rotation_quaternion())
			var d = up.call(k[2]) * Vector3(1 if q == "Left" else -1, 1, 1); d = Basis(Vector3(1, 0, 0), deg_to_rad(k[1])) * d if k[0] == "Foot" else d; var pr = sk.get_bone_global_rest(sk.get_bone_parent(b)).basis.orthonormalized(); sk.set_bone_pose_position(b, sk.get_bone_pose_position(b) + pr.inverse() * d)
	var cam = Camera3D.new(); cam.position = Vector3(.75, .30, .55); cam.fov = 26; add_child(cam); cam.look_at(Vector3(0, .05, 0)); cam.current = true
	var l = DirectionalLight3D.new(); l.rotation_degrees = Vector3(-50, 60, 0); l.light_energy = 1.3; add_child(l); var we = WorldEnvironment.new(); var e = Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.75, .74, .73); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.8, .8, .8); we.environment = e; add_child(we)
	await get_tree().process_frame; await get_tree().process_frame; await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/g0.png"); get_tree().quit()
