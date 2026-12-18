extends CharacterBody3D

const SPEED := 3.6
const SPRINT_SPEED := 5.4
const CROUCH_SPEED := 2.0
const JUMP_VELOCITY := 4.8
const GRAVITY := 14.0
const MOUSE_SENS := 0.0028
const MAX_SCALE := 1.45

var cam_yaw := 0.0
var mouse_sens_mult := 1.0
var cam_pitch := 0.0
var is_crouching := false
var crouch_blend := 0.0
var bob_phase := 0.0
var idle_time := 0.0
var strafe_tilt := 0.0
var stand_cap_height := 1.85
var sitting_at_pc := false
var in_clash := false
var in_execution := false
var in_locker := false
var locker_idx := -1
var locker_exit_pos := Vector3.ZERO
var locker_base_yaw := 0.0
var clash_target: Node3D = null
var clash_recoil := 0.0
var hit_shake := 0.0
var fov_punch := 0.0
var exec_timer := 0.0
var wake_timer := 0.0

var eye_height := 1.45 * MAX_SCALE
var model_height := 1.65 * MAX_SCALE

var head: Node3D
var cam_fp: Camera3D
var flashlight: SpotLight3D
var model_root: Node3D
var col_shape: CollisionShape3D

var anim_player: AnimationPlayer = null
var walk_anim_name := ""
var idle_anim_name := ""

var skeleton: Skeleton3D = null
var bone_spine := -1
var bone_head := -1
var bone_l_arm := -1
var bone_r_arm := -1
var bone_l_forearm := -1
var bone_r_forearm := -1
var bone_l_leg := -1
var bone_r_leg := -1
var bone_l_shin := -1
var bone_r_shin := -1
var bone_rest_rots := {}

var mesh_l_arm: Node3D = null
var mesh_r_arm: Node3D = null
var mesh_l_leg: Node3D = null
var mesh_r_leg: Node3D = null
var mesh_base_rots := {}

var walk_phase := 0.0
var move_blend := 0.0
var pc_exit_pos := Vector3(-2.45, 3.25, 3.45)

func _ready() -> void:
	col_shape = CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.28
	cap.height = 1.85
	col_shape.shape = cap
	col_shape.position = Vector3(0, 0.92, 0)
	add_child(col_shape)

	head = Node3D.new()
	add_child(head)

	# Только 1-е лицо: видит слой 1 (дом/школа), но НЕ слой 2 (модель Макса). Зеркало видит оба!
	cam_fp = Camera3D.new()
	cam_fp.fov = 72.0
	cam_fp.near = 0.04
	cam_fp.cull_mask = 1
	cam_fp.current = true
	head.add_child(cam_fp)

	flashlight = SpotLight3D.new()
	flashlight.light_color = Color(0.92, 0.96, 1.0)
	flashlight.light_energy = 3.2
	flashlight.spot_range = 16.0
	flashlight.spot_angle = 36.0
	flashlight.spot_attenuation = 1.15
	flashlight.shadow_enabled = true
	flashlight.visible = false
	cam_fp.add_child(flashlight)

	model_root = Node3D.new()
	add_child(model_root)

	var loaded := false
	var max_inst := _load_max_glb_smart()
	if max_inst != null:
		max_inst.scale *= MAX_SCALE
		model_root.add_child(max_inst)
		_setup_character_rig(max_inst)
		_fit_camera_to_model(max_inst)
		loaded = true

	if not loaded:
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(0.5 * MAX_SCALE, 1.6 * MAX_SCALE, 0.35 * MAX_SCALE)
		mi.mesh = box
		mi.position = Vector3(0, 0.8 * MAX_SCALE, 0)
		model_root.add_child(mi)

	_set_visual_layer(model_root, 2)
	model_root.visible = true
	head.position = Vector3(0, eye_height, 0)

func _set_visual_layer(node: Node, layer_mask: int) -> void:
	if node is VisualInstance3D:
		node.layers = layer_mask
	for child in node.get_children():
		_set_visual_layer(child, layer_mask)

func _fit_camera_to_model(inst: Node3D) -> void:
	var min_y := INF
	var max_y := -INF
	var nodes := []
	_collect_nodes(inst, nodes)
	for n in nodes:
		if n is MeshInstance3D and n.mesh != null:
			var aabb: AABB = n.mesh.get_aabb()
			var xform: Transform3D = _rel_transform(inst, n)
			for corner_idx in range(8):
				var c := aabb.get_endpoint(corner_idx)
				var p := xform * c
				min_y = minf(min_y, p.y)
				max_y = maxf(max_y, p.y)

	if min_y < INF and max_y > min_y:
		inst.position.y -= min_y
		model_height = max_y - min_y
		eye_height = model_height * 0.87

		if skeleton != null:
			for i in range(skeleton.get_bone_count()):
				var bn := skeleton.get_bone_name(i).to_lower()
				if "head" in bn or "голов" in bn:
					var head_y := (skeleton.get_bone_global_pose(i).origin.y * MAX_SCALE - min_y)
					if head_y > model_height * 0.5 and head_y < model_height:
						eye_height = head_y + model_height * 0.04
					break

		var cap := col_shape.shape as CapsuleShape3D
		cap.height = clampf(model_height, 0.8, 2.25)
		cap.radius = clampf(model_height * 0.16, 0.20, 0.30)
		if cap.height < cap.radius * 2.0:
			cap.height = cap.radius * 2.01
		stand_cap_height = cap.height
		col_shape.position = Vector3(0, cap.height * 0.5, 0)

func _rel_transform(ancestor: Node3D, target: Node3D) -> Transform3D:
	var xf := target.transform
	var cur: Node = target.get_parent()
	while cur != null and cur != ancestor.get_parent():
		if cur is Node3D:
			xf = cur.transform * xf
		cur = cur.get_parent()
	return xf

func enter_pc_mode(seat_pos: Vector3, screen_target: Vector3, exit_pos: Vector3 = Vector3(-2.45, 3.25, 3.45)) -> void:
	sitting_at_pc = true
	pc_exit_pos = exit_pos
	velocity = Vector3.ZERO
	col_shape.disabled = true
	global_position = seat_pos
	head.position = Vector3(0, 1.08, 0)
	cam_fp.fov = 45.0
	head.look_at(screen_target, Vector3.UP)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func enter_clash_mode(target: Node3D) -> void:
	in_clash = true
	clash_target = target
	velocity = Vector3.ZERO
	clash_recoil = 0.0

func exit_clash_mode() -> void:
	in_clash = false
	clash_target = null
	var e := head.rotation
	cam_yaw = e.y
	cam_pitch = clampf(e.x, -1.45, 1.45)
	head.rotation.z = 0.0

func play_parry_recoil(side: int) -> void:
	clash_recoil = 0.24 * float(side)
	fov_punch = -7.0

func play_hit_shake() -> void:
	hit_shake = 0.32
	fov_punch = 6.0

func enter_execution_fall() -> void:
	in_clash = false
	in_execution = true
	exec_timer = 0.0
	velocity = Vector3.ZERO
	col_shape.disabled = true

func enter_locker(inside_pos: Vector3, exit_pos: Vector3, look_yaw: float, idx: int) -> void:
	in_locker = true
	locker_idx = idx
	locker_exit_pos = exit_pos
	locker_base_yaw = look_yaw
	velocity = Vector3.ZERO
	col_shape.disabled = true
	global_position = inside_pos
	head.position = Vector3(0, 1.48, 0)
	cam_yaw = look_yaw
	cam_pitch = 0.0
	head.rotation = Vector3(cam_pitch, cam_yaw, 0.0)

func exit_locker() -> void:
	in_locker = false
	locker_idx = -1
	global_position = locker_exit_pos
	velocity = Vector3.ZERO
	col_shape.disabled = false
	head.position = Vector3(0, eye_height, 0)
	head.rotation = Vector3(cam_pitch, cam_yaw, 0.0)

func wake_up_in_bed(bed_pos: Vector3) -> void:
	in_clash = false
	in_execution = false
	in_locker = false
	locker_idx = -1
	col_shape.disabled = false
	global_position = bed_pos
	velocity = Vector3.ZERO
	cam_yaw = 0.0
	cam_pitch = 0.12
	cam_fp.fov = 72.0
	wake_timer = 1.1

func exit_pc_mode() -> void:
	sitting_at_pc = false
	global_position = pc_exit_pos
	velocity = Vector3.ZERO
	col_shape.disabled = false
	head.position = Vector3(0, eye_height, 0)
	cam_fp.fov = 72.0
	cam_yaw = PI
	cam_pitch = 0.0
	head.rotation = Vector3(cam_pitch, cam_yaw, 0.0)

func _setup_character_rig(root: Node) -> void:
	var ap := _find_node_by_type(root, "AnimationPlayer")
	if ap is AnimationPlayer:
		anim_player = ap
		for anim_name in anim_player.get_animation_list():
			var low: String = anim_name.to_lower()
			if "walk" in low or "run" in low or "move" in low:
				walk_anim_name = anim_name
			elif "idle" in low or "stand" in low:
				idle_anim_name = anim_name

	var sk := _find_node_by_type(root, "Skeleton3D")
	if sk is Skeleton3D:
		skeleton = sk
		for i in range(skeleton.get_bone_count()):
			var bname := skeleton.get_bone_name(i).to_lower()
			var is_left := (".l" in bname or "_l" in bname or "left" in bname or bname.ends_with("l"))
			var is_right := (".r" in bname or "_r" in bname or "right" in bname or bname.ends_with("r"))

			if ("spine" in bname or "chest" in bname or "torso" in bname) and bone_spine == -1:
				bone_spine = i
			elif ("head" in bname or "голов" in bname) and bone_head == -1:
				bone_head = i
			elif "forearm" in bname or "lower_arm" in bname or "lowerarm" in bname or "elbow" in bname:
				if is_left and bone_l_forearm == -1:
					bone_l_forearm = i
				elif is_right and bone_r_forearm == -1:
					bone_r_forearm = i
			elif ("upper_arm" in bname or "upperarm" in bname or "shoulder" in bname or ("arm" in bname and not "fore" in bname)):
				if is_left and bone_l_arm == -1:
					bone_l_arm = i
				elif is_right and bone_r_arm == -1:
					bone_r_arm = i
			elif "shin" in bname or "calf" in bname or "lower_leg" in bname or "lowerleg" in bname or "knee" in bname:
				if is_left and bone_l_shin == -1:
					bone_l_shin = i
				elif is_right and bone_r_shin == -1:
					bone_r_shin = i
			elif ("thigh" in bname or "upleg" in bname or "upper_leg" in bname or ("leg" in bname and not "lower" in bname)):
				if is_left and bone_l_leg == -1:
					bone_l_leg = i
				elif is_right and bone_r_leg == -1:
					bone_r_leg = i

		for idx in [bone_spine, bone_head, bone_l_arm, bone_r_arm, bone_l_forearm, bone_r_forearm, bone_l_leg, bone_r_leg, bone_l_shin, bone_r_shin]:
			if idx != -1:
				bone_rest_rots[idx] = skeleton.get_bone_rest(idx).basis.get_rotation_quaternion()

	if skeleton == null:
		var nodes := []
		_collect_nodes(root, nodes)
		for n in nodes:
			if not (n is Node3D) or n == root:
				continue
			var nname: String = n.name.to_lower()
			var is_left := (".l" in nname or "_l" in nname or "left" in nname or "лев" in nname)
			var is_right := (".r" in nname or "_r" in nname or "right" in nname or "прав" in nname)
			if "arm" in nname or "hand" in nname or "рук" in nname:
				if is_left and mesh_l_arm == null:
					mesh_l_arm = n
					mesh_base_rots[n] = n.rotation
				elif is_right and mesh_r_arm == null:
					mesh_r_arm = n
					mesh_base_rots[n] = n.rotation
			elif "leg" in nname or "foot" in nname or "ног" in nname:
				if is_left and mesh_l_leg == null:
					mesh_l_leg = n
					mesh_base_rots[n] = n.rotation
				elif is_right and mesh_r_leg == null:
					mesh_r_leg = n
					mesh_base_rots[n] = n.rotation

func _find_node_by_type(node: Node, type_name: String) -> Node:
	if node.get_class() == type_name:
		return node
	for child in node.get_children():
		var res := _find_node_by_type(child, type_name)
		if res != null:
			return res
	return null

func _collect_nodes(node: Node, out: Array) -> void:
	out.append(node)
	for child in node.get_children():
		_collect_nodes(child, out)

func _unhandled_input(event: InputEvent) -> void:
	if sitting_at_pc or in_clash or in_execution:
		return
	if event.is_action_pressed("flashlight"):
		flashlight.visible = not flashlight.visible
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		cam_yaw -= event.relative.x * MOUSE_SENS * mouse_sens_mult
		if in_locker:
			cam_yaw = clampf(cam_yaw, locker_base_yaw - 0.68, locker_base_yaw + 0.68)
		cam_pitch = clamp(cam_pitch - event.relative.y * MOUSE_SENS * mouse_sens_mult, -1.45, 1.45)

func _physics_process(delta: float) -> void:
	if sitting_at_pc:
		return
	if in_locker:
		head.rotation = Vector3(cam_pitch, cam_yaw, 0.0)
		return
	if wake_timer > 0.0:
		wake_timer = maxf(0.0, wake_timer - delta)
		var wt := wake_timer / 1.1
		head.position.y = lerpf(eye_height, 0.65, wt)
		head.rotation.z = 0.42 * wt

	if in_execution:
		exec_timer += delta
		var fall_t := clampf((exec_timer - 0.55) / 0.38, 0.0, 1.0)
		head.position.y = lerpf(eye_height, 0.28, fall_t)
		if clash_target != null and is_instance_valid(clash_target):
			var look_y := 1.35 if exec_timer < 0.85 else 1.05
			head.look_at(clash_target.global_position + Vector3(0, look_y, 0), Vector3.UP)
		var shake := sin(exec_timer * 95.0) * 0.11 if exec_timer < 0.85 else (sin(exec_timer * 70.0) * 0.14 if exec_timer > 1.25 else 0.0)
		head.rotation.z = 0.55 * fall_t + shake
		cam_fp.fov = lerpf(cam_fp.fov, 84.0, minf(1.0, delta * 5.0))
		return

	if in_clash:
		if clash_target != null and is_instance_valid(clash_target):
			var look_pt := clash_target.global_position + Vector3(0, 1.38, 0)
			head.look_at(look_pt, Vector3.UP)
			clash_recoil = lerpf(clash_recoil, 0.0, minf(1.0, delta * 10.0))
			hit_shake = maxf(0.0, hit_shake - delta)
			fov_punch = lerpf(fov_punch, 0.0, minf(1.0, delta * 10.0))
			var hs := sin(hit_shake * 90.0) * 0.16 * (hit_shake / 0.32) if hit_shake > 0.0 else 0.0
			head.rotation.z = clash_recoil + hs
			cam_fp.fov = 72.0 + fov_punch
		return

	var want_crouch := Input.is_action_pressed("crouch")
	if want_crouch:
		is_crouching = true
	elif is_crouching:
		# Проверяем, не упирается ли голова в потолок при вставании
		var can_stand := not test_move(global_transform, Vector3(0.0, 0.55, 0.0))
		if can_stand:
			is_crouching = false

	crouch_blend = lerpf(crouch_blend, 1.0 if is_crouching else 0.0, minf(1.0, delta * 11.0))
	var cap := col_shape.shape as CapsuleShape3D
	if cap != null:
		var crouch_h := maxf(cap.radius * 2.1, stand_cap_height * 0.58)
		cap.height = lerpf(stand_cap_height, crouch_h, crouch_blend)
		col_shape.position.y = cap.height * 0.5

	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	elif Input.is_action_just_pressed("jump") and not is_crouching:
		velocity.y = JUMP_VELOCITY

	var input_dir := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var basis_yaw := Basis(Vector3.UP, cam_yaw)
	var dir := (basis_yaw * Vector3(input_dir.x, 0.0, input_dir.y)).normalized()

	var is_sprinting := Input.is_action_pressed("sprint") and not is_crouching
	var spd := CROUCH_SPEED if is_crouching else (SPRINT_SPEED if is_sprinting else SPEED)
	if dir != Vector3.ZERO:
		velocity.x = dir.x * spd
		velocity.z = dir.z * spd
		var target_yaw := atan2(dir.x, dir.z)
		model_root.rotation.y = lerp_angle(model_root.rotation.y, target_yaw, minf(1.0, delta * 14.0))
	else:
		velocity.x = move_toward(velocity.x, 0.0, spd)
		velocity.z = move_toward(velocity.z, 0.0, spd)
		model_root.rotation.y = lerp_angle(model_root.rotation.y, cam_yaw + PI, minf(1.0, delta * 12.0))

	# Head-bobbing и лёгкий крен камеры при стрейфе
	var h_spd := Vector2(velocity.x, velocity.z).length()
	var bob_y := 0.0
	if h_spd > 0.2 and is_on_floor():
		bob_phase += delta * (6.5 + h_spd * 1.55)
		var bob_amp := 0.024 if is_crouching else (0.052 if is_sprinting else 0.032)
		bob_y = sin(bob_phase * 2.0) * bob_amp
	else:
		bob_y = sin(idle_time * 1.8) * 0.006
	head.position.y = lerpf(eye_height, eye_height * 0.56, crouch_blend) + bob_y
	strafe_tilt = lerpf(strafe_tilt, -input_dir.x * 0.028, minf(1.0, delta * 10.0))
	head.rotation = Vector3(cam_pitch, cam_yaw, strafe_tilt)

	move_and_slide()
	_animate_limbs(delta)

func _animate_limbs(delta: float) -> void:
	idle_time += delta
	var horiz_speed := Vector2(velocity.x, velocity.z).length()
	var is_moving := horiz_speed > 0.25 and is_on_floor()
	var in_air := not is_on_floor()

	if anim_player != null and walk_anim_name != "":
		if is_moving:
			if anim_player.current_animation != walk_anim_name:
				anim_player.play(walk_anim_name)
			anim_player.speed_scale = horiz_speed / SPEED
		elif idle_anim_name != "":
			if anim_player.current_animation != idle_anim_name:
				anim_player.play(idle_anim_name)
			anim_player.speed_scale = 1.0
		else:
			anim_player.stop()
		return

	var target_blend := clampf(horiz_speed / SPEED, 0.0, 1.55) if is_moving else 0.0
	move_blend = lerpf(move_blend, target_blend, minf(1.0, delta * 10.0))

	if is_moving:
		walk_phase += delta * (7.2 + horiz_speed * 1.55)
	else:
		walk_phase = lerpf(walk_phase, roundf(walk_phase / PI) * PI, minf(1.0, delta * 8.0))

	var breath := sin(idle_time * 2.2) * 0.045 * (1.0 - minf(1.0, move_blend))
	var swing := sin(walk_phase) * 0.68 * move_blend
	var knee_l := maxf(0.0, -sin(walk_phase)) * 0.65 * move_blend
	var knee_r := maxf(0.0, sin(walk_phase)) * 0.65 * move_blend
	var elbow_l := (0.28 + maxf(0.0, sin(walk_phase)) * 0.38) * move_blend
	var elbow_r := (0.28 + maxf(0.0, -sin(walk_phase)) * 0.38) * move_blend

	# Поправки на приседание и прыжок
	var c_lean := -0.36 * crouch_blend
	var c_thigh := 0.78 * crouch_blend
	var c_shin := -1.12 * crouch_blend
	var spine_pitch := c_lean - (0.14 * maxf(0.0, move_blend - 0.8)) + breath
	var spine_yaw := cos(walk_phase) * 0.14 * move_blend

	if in_air:
		swing = 0.0
		knee_l = 0.75
		knee_r = 0.35

	if skeleton != null:
		skeleton.reset_bone_poses()
		_set_bone_char_rot(bone_spine, spine_pitch, spine_yaw)
		_set_bone_char_rot(bone_head, -c_lean * 0.6, 0.0)
		_set_bone_char_rot(bone_l_arm, -swing + (0.45 if in_air else breath * 1.4), 0.0)
		_set_bone_char_rot(bone_r_arm,  swing + (0.45 if in_air else -breath * 1.4), 0.0)
		_set_bone_char_rot(bone_l_forearm, elbow_l + crouch_blend * 0.35, 0.0)
		_set_bone_char_rot(bone_r_forearm, elbow_r + crouch_blend * 0.35, 0.0)
		_set_bone_char_rot(bone_l_leg,  swing * 0.9 + c_thigh + (0.45 if in_air else 0.0), 0.0)
		_set_bone_char_rot(bone_r_leg, -swing * 0.9 + c_thigh - (0.15 if in_air else 0.0), 0.0)
		_set_bone_char_rot(bone_l_shin, -knee_l + c_shin, 0.0)
		_set_bone_char_rot(bone_r_shin, -knee_r + c_shin, 0.0)

	_rot_mesh(mesh_l_arm, -swing)
	_rot_mesh(mesh_r_arm, swing)
	_rot_mesh(mesh_l_leg, swing + c_thigh)
	_rot_mesh(mesh_r_leg, -swing + c_thigh)

	model_root.position.y = absf(sin(walk_phase)) * 0.045 * move_blend - crouch_blend * (model_height * 0.28)

func _set_bone_char_rot(bone_idx: int, pitch_rad: float, yaw_rad: float) -> void:
	if bone_idx == -1 or skeleton == null:
		return
	var skel_to_pivot := model_root.global_transform.basis.inverse() * skeleton.global_transform.basis
	var inv_skel := skel_to_pivot.inverse()
	var char_up := (inv_skel * Vector3.UP).normalized()
	var char_right := (inv_skel * Vector3.RIGHT).normalized()
	var p_idx := skeleton.get_bone_parent(bone_idx)
	var parent_g := skeleton.get_bone_global_pose(p_idx).basis if p_idx != -1 else Basis.IDENTITY
	var rest_b := skeleton.get_bone_rest(bone_idx).basis
	var global_rest_b := parent_g * rest_b
	var delta_b := Basis(char_up, yaw_rad) * Basis(char_right, pitch_rad)
	var desired_global := delta_b * global_rest_b
	var local_b := (parent_g.inverse() * desired_global).orthonormalized()
	skeleton.set_bone_pose_rotation(bone_idx, local_b.get_rotation_quaternion())

func _rot_bone(idx: int, angle: float) -> void:
	if idx == -1 or skeleton == null:
		return
	var rest: Quaternion = bone_rest_rots[idx]
	skeleton.set_bone_pose_rotation(idx, rest * Quaternion(Vector3.RIGHT, angle))

func _rot_mesh(node: Node3D, angle: float) -> void:
	if node == null:
		return
	var base: Vector3 = mesh_base_rots[node]
	node.rotation = Vector3(base.x + angle, base.y, base.z)

func _load_max_glb_smart() -> Node3D:
	for path in ["res://assets/Max.glb", "res://Max.glb", "res://assets/Max.blend", "res://Max.blend"]:
		if ResourceLoader.exists(path):
			var scene = load(path)
			if scene is PackedScene:
				print("LOADED_MAX_RES: ", path)
				return scene.instantiate()
	var dirs := ["res://assets", "res://", OS.get_environment("HOME").path_join("Downloads")]
	for folder in dirs:
		var da := DirAccess.open(folder)
		if da == null:
			continue
		da.list_dir_begin()
		var fn := da.get_next()
		while fn != "":
			if not da.current_is_dir() and fn.to_lower().ends_with(".glb") and "max" in fn.to_lower():
				var full: String = folder.path_join(fn)
				if full.begins_with("res://") and ResourceLoader.exists(full):
					var r = load(full)
					if r is PackedScene:
						print("LOADED_MAX_SCAN: ", full)
						return r.instantiate()
				var gltf := GLTFDocument.new()
				var state := GLTFState.new()
				var abs_p: String = ProjectSettings.globalize_path(full) if full.begins_with("res://") else full
				if gltf.append_from_file(abs_p, state) == OK:
					print("LOADED_MAX_GLTF: ", abs_p)
					return gltf.generate_scene(state) as Node3D
			fn = da.get_next()
	print("FALLBACK_USED_FOR: max")
	return null
