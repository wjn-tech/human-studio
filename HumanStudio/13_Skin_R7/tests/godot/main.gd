extends Node3D
func _ready():
	var doc = GLTFDocument.new(); var st = GLTFState.new()
	print("CHK load ", doc.append_from_file(OS.get_environment("HS_GLB"), st))
	var root = doc.generate_scene(st); add_child(root)
	var sk = root.find_children("*", "Skeleton3D", true, false)[0]
	var pr = SkeletonProfileHumanoid.new(); var miss = []; var have = 0
	for i in pr.bone_size:
		var n = pr.get_bone_name(i)
		if sk.find_bone(n) >= 0: have += 1
		else: miss.append(n)
	print("CHK bones ", sk.get_bone_count(), " humanoid ", have, "/", pr.bone_size, " missing ", miss)
	var body = root.find_children("Body*", "MeshInstance3D", true, false)[0]
	print("CHK shapes ", body.mesh.get_blend_shape_count(), " aabb ", body.mesh.get_aabb())
	var ap = root.find_children("*", "AnimationPlayer", true, false)[0]
	print("CHK animations ", ap.get_animation_list(), " length ", ap.get_animation(ap.get_animation_list()[0]).length)
	var soft = []
	for i in body.mesh.get_blend_shape_count():
		if String(body.mesh.get_blend_shape_name(i)).begins_with("soft_"): soft.append(i)
	var low = {}; var high = {}; var clip = ap.get_animation(ap.get_animation_list()[0]); ap.play(ap.get_animation_list()[0])
	for f in 40:
		ap.seek(clip.length * f / 40.0, true)
		for i in soft: var w = body.get_blend_shape_value(i); low[i] = min(low.get(i, 9.0), w); high[i] = max(high.get(i, -9.0), w)
	print("CHK soft tissue shapes ", soft.size(), " moving ", soft.filter(func(i): return high[i] - low[i] > .2).size(), " range ", low.values().min(), " to ", high.values().max())
	var cam = Camera3D.new(); cam.position = Vector3(0, .92, 3.3); cam.fov = 36; add_child(cam); cam.current = true
	var l = DirectionalLight3D.new(); l.rotation_degrees = Vector3(-35, -35, 0); l.light_energy = .62; add_child(l); get_viewport().msaa_3d = Viewport.MSAA_8X
	var we = WorldEnvironment.new(); var e = Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.33, .33, .33); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.6, .6, .65); e.ambient_light_energy = .55; we.environment = e; add_child(we)
	var a = ap.get_animation_list()[0]; ap.play(a)
	var k = 0
	for t in [0.0, .27, .53, .8]:
		ap.seek(t, true); root.rotation_degrees.y = 60.0 if k % 2 == 0 else 20.0
		await get_tree().process_frame; await get_tree().process_frame; await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/g%d.png" % k); k += 1
		print("CHK pose ", t, " knee ", sk.get_bone_pose_rotation(sk.find_bone("LeftLowerLeg")).get_angle(), " shape0 ", body.get_blend_shape_value(0))
	# the face: every movement of the ARKit list is a blend shape of the head, eyeballs turn with their bones
	ap.stop(); root.rotation_degrees.y = 12.0; var head = root.find_children("Head*", "MeshInstance3D", true, false)[0]; var n = head.mesh.get_blend_shape_count(); var names = []
	for i in n: names.append(String(head.mesh.get_blend_shape_name(i)))
	var want = ["jawOpen", "eyeBlinkLeft", "mouthSmileRight", "browInnerUpLeft", "eyeLookOutLeft", "tongueOut", "mouthFunnel"]; print("CHK head shapes ", n, " wanted found ", want.all(func(x): return x in names))
	for i in sk.get_bone_count(): sk.reset_bone_pose(i)
	cam.position = Vector3(0.02, 1.57, 0.62); cam.fov = 26
	var sets = [{}, {"mouthSmile": .85, "jawOpen": .35, "mouthUpperUp": .4, "mouthLowerDown": .3, "cheekSquint": .75}, {"browInnerUp": .85, "browOuterUp": .8, "eyeWide": .75, "jawOpen": .35, "mouthFunnel": .25}, {"eyeBlink": 1.0, "mouthSmile": .3}]
	var parts = [head]
	for x in ["Brows*", "Lashes*", "EyeMakeup*"]: parts.append_array(root.find_children(x, "MeshInstance3D", true, false))
	print("CHK face meshes ", parts.size(), " pictures ", head.mesh.surface_get_material(0).albedo_texture != null and head.mesh.surface_get_material(0).normal_texture != null and head.mesh.surface_get_material(0).roughness_texture != null, " body picture ", body.mesh.surface_get_material(0).albedo_texture != null)
	for j in sets.size():
		for h in parts:
			for i in h.mesh.get_blend_shape_count():
				var name = String(h.mesh.get_blend_shape_name(i)); var plain = name.trim_suffix("Left").trim_suffix("Right"); h.set_blend_shape_value(i, sets[j].get(plain, sets[j].get(name, 0.0)))
		await get_tree().process_frame; await get_tree().process_frame; await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_environment("HS_OUT") + "/f%d.png" % j)
	get_tree().quit()
