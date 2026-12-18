extends CharacterBody3D

signal clash_started(yuriko: CharacterBody3D)
signal player_caught

enum State { SITTING, STANDING_UP, PATROL, SEARCHING, CHASING, CLASH, STUNNED, EXECUTING }

const CHASE_SPEED := 3.55
const SEARCH_SPEED := 2.85
const PATROL_SPEED := 2.25
const GRAVITY := 14.0

var state: State = State.SITTING
var player_node: Node3D = null
var desk_pos := Vector3.ZERO
var floor_y := 0.0
var facing_yaw := 0.0
var base_y_offset := 0.0
var stand_timer := 0.0
var stand_start_pos := Vector3.ZERO
var stand_end_pos := Vector3.ZERO

var model_pivot: Node3D = null
var model_inst: Node3D = null
var saw_holder: Node3D = null
var chainsaw_blade: Node3D = null

var anim_player: AnimationPlayer = null
var anim_walk := ""
var anim_idle := ""
var anim_sit := ""

var skeleton: Skeleton3D = null
var bone_head := -1
var bone_spine := -1
var bone_l_arm := -1
var bone_r_arm := -1
var bone_l_forearm := -1
var bone_r_forearm := -1
var bone_r_hand := -1
var bone_l_thigh := -1
var bone_r_thigh := -1
var bone_l_shin := -1
var bone_r_shin := -1

var mesh_head: Node3D = null
var mesh_l_arm: Node3D = null
var mesh_r_arm: Node3D = null
var mesh_l_leg: Node3D = null
var mesh_r_leg: Node3D = null
var mesh_base_rots := {}

var walk_phase := 0.0
var saw_timer := 0.0
var clash_cooldown := 0.0
var stun_timer := 0.0
var lost_los_timer := 0.0
var avoid_bias := 0.0
var recoil_timer := 0.0
var recoil_side := 1
var slash_timer := 0.0
var exec_timer := 0.0
var exec_blood_tick := 0.0
var particles_3d := []
var sfx_chainsaw: AudioStreamPlayer = null

# === НАВИГАЦИЯ AStar3D (АВТО-ЗАПЕКАНИЕ ПО 3D-КОЛЛАЙДЕРАМ ШКОЛЫ) ===
const GRID_STEP := 0.65
var astar: AStar3D = AStar3D.new()
var walkable_ids := []
var grid_baked := false

var current_path := []
var path_recalc_timer := 0.0
var last_known_pos := Vector3.ZERO
var patrol_target_pos := Vector3.ZERO
var search_timer := 0.0
var stuck_timer := 0.0
var last_pos_check := Vector3.ZERO

func setup(p_desk_pos: Vector3, p_facing_dir_z: float, p_player: Node3D, p_yuriko_inst: Node3D, p_saw_inst: Node3D) -> void:
	desk_pos = p_desk_pos
	floor_y = p_desk_pos.y - 0.76
	facing_yaw = PI if p_facing_dir_z < 0.0 else 0.0
	player_node = p_player
	model_inst = p_yuriko_inst
	chainsaw_blade = p_saw_inst

func _ready() -> void:
	global_position = desk_pos
	last_pos_check = desk_pos

	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.28
	cap.height = 1.65
	col.shape = cap
	col.position = Vector3(0, 0.83, 0)
	add_child(col)
	col.disabled = true
	set_meta("col_shape", col)

	model_pivot = Node3D.new()
	model_pivot.rotation.y = facing_yaw
	add_child(model_pivot)

	if model_inst != null:
		model_pivot.add_child(model_inst)
		var aabb := _calc_model_aabb(model_inst)
		var h := maxf(0.1, aabb.size.y)
		var sc_factor := 1.68 / h
		model_inst.scale *= sc_factor
		base_y_offset = -aabb.position.y * sc_factor
		model_inst.position.y = base_y_offset - 0.48
		model_inst.rotation.y = PI
		_setup_yuriko_rig(model_inst)
	else:
		_build_fallback_yuriko()

	_attach_chainsaw()

	var kl := OmniLight3D.new()
	kl.position = Vector3(0, 1.35, 0)
	kl.light_color = Color(1.0, 0.15, 0.15)
	kl.light_energy = 0.95
	kl.omni_range = 4.8
	model_pivot.add_child(kl)

	sfx_chainsaw = AudioStreamPlayer.new()
	sfx_chainsaw.stream = _load_mp3_smart("lazychillzone-chainsaw-2-228353.mp3")
	add_child(sfx_chainsaw)
	call_deferred("_bake_astar_grid")

func reset_to_desk() -> void:
	state = State.SITTING
	velocity = Vector3.ZERO
	clash_cooldown = 2.0
	current_path.clear()
	var col: CollisionShape3D = get_meta("col_shape")
	col.disabled = true
	global_position = desk_pos
	model_pivot.rotation.y = facing_yaw
	if model_inst != null:
		model_inst.position.y = base_y_offset - 0.48
	if anim_player != null and anim_sit != "":
		anim_player.play(anim_sit)

func on_parry_hit(side: int) -> void:
	recoil_timer = 0.36
	recoil_side = side
	var fwd := Vector3(-sin(model_pivot.rotation.y), 0.0, -cos(model_pivot.rotation.y))
	_spawn_3d_burst(global_position + Vector3(0, 1.25, 0) + fwd * 0.55, Color(1.0, 0.92, 0.35), 10)

func on_slash_hit() -> void:
	slash_timer = 0.34
	var fwd := Vector3(-sin(model_pivot.rotation.y), 0.0, -cos(model_pivot.rotation.y))
	_spawn_3d_burst(global_position + Vector3(0, 1.20, 0) + fwd * 0.65, Color(0.80, 0.03, 0.03), 12)

func start_execution() -> void:
	state = State.EXECUTING
	exec_timer = 0.0
	exec_blood_tick = 0.0
	velocity = Vector3.ZERO
	if player_node != null:
		var dir := (global_position - player_node.global_position)
		dir.y = 0.0
		if dir.length() > 0.05:
			global_position = player_node.global_position + dir.normalized() * 0.92
			global_position.y = player_node.global_position.y

func on_clash_won() -> void:
	state = State.STUNNED
	stun_timer = 3.6
	clash_cooldown = 4.5
	velocity = Vector3.ZERO
	if player_node != null:
		var away := (global_position - player_node.global_position)
		away.y = 0.0
		if away.length() > 0.05:
			global_position += away.normalized() * 1.15
	if anim_player != null and anim_idle != "":
		anim_player.play(anim_idle)

func on_clash_lost() -> void:
	emit_signal("player_caught")

func _build_fallback_yuriko() -> void:
	var m_skin := _make_mat(Color(0.84, 0.80, 0.78))
	var m_hair := _make_mat(Color(0.06, 0.06, 0.08))
	var m_uniform := _make_mat(Color(0.12, 0.14, 0.22))
	var m_shirt := _make_mat(Color(0.85, 0.85, 0.88))
	var m_blood := _make_mat(Color(0.55, 0.04, 0.04))
	var m_eye := _make_mat(Color(1.0, 0.15, 0.15), 0.1, Color(1.0, 0.1, 0.1), 3.0)

	var body := Node3D.new()
	model_pivot.add_child(body)
	_add_box(Vector3(0, 0.96, 0), Vector3(0.36, 0.48, 0.22), m_shirt, body)
	_add_box(Vector3(0, 0.96, -0.115), Vector3(0.18, 0.30, 0.02), m_blood, body)
	_add_box(Vector3(0, 0.66, 0), Vector3(0.38, 0.20, 0.30), m_uniform, body)

	mesh_l_leg = Node3D.new()
	mesh_l_leg.position = Vector3(-0.11, 0.60, 0)
	body.add_child(mesh_l_leg)
	_add_box(Vector3(0, -0.28, 0), Vector3(0.13, 0.56, 0.13), m_skin, mesh_l_leg)
	mesh_base_rots[mesh_l_leg] = Vector3.ZERO

	mesh_r_leg = Node3D.new()
	mesh_r_leg.position = Vector3(0.11, 0.60, 0)
	body.add_child(mesh_r_leg)
	_add_box(Vector3(0, -0.28, 0), Vector3(0.13, 0.56, 0.13), m_skin, mesh_r_leg)
	mesh_base_rots[mesh_r_leg] = Vector3.ZERO

	mesh_l_arm = Node3D.new()
	mesh_l_arm.position = Vector3(-0.23, 1.14, 0)
	body.add_child(mesh_l_arm)
	_add_box(Vector3(0, -0.20, 0), Vector3(0.11, 0.44, 0.11), m_shirt, mesh_l_arm)
	mesh_base_rots[mesh_l_arm] = Vector3.ZERO

	mesh_r_arm = Node3D.new()
	mesh_r_arm.position = Vector3(0.23, 1.14, 0)
	body.add_child(mesh_r_arm)
	_add_box(Vector3(0, -0.20, 0), Vector3(0.11, 0.44, 0.11), m_shirt, mesh_r_arm)
	mesh_base_rots[mesh_r_arm] = Vector3.ZERO

	mesh_head = Node3D.new()
	mesh_head.position = Vector3(0, 1.34, 0)
	body.add_child(mesh_head)
	_add_box(Vector3(0, 0, 0), Vector3(0.26, 0.28, 0.26), m_skin, mesh_head)
	_add_box(Vector3(0, 0.04, 0.04), Vector3(0.30, 0.34, 0.24), m_hair, mesh_head)
	_add_box(Vector3(-0.06, 0.02, -0.135), Vector3(0.04, 0.03, 0.02), m_eye, mesh_head)
	_add_box(Vector3( 0.06, 0.02, -0.135), Vector3(0.04, 0.03, 0.02), m_eye, mesh_head)
	mesh_base_rots[mesh_head] = Vector3.ZERO

func _attach_chainsaw() -> void:
	saw_holder = Node3D.new()
	if skeleton != null and bone_r_hand != -1:
		var ba := BoneAttachment3D.new()
		ba.bone_name = skeleton.get_bone_name(bone_r_hand)
		skeleton.add_child(ba)
		ba.add_child(saw_holder)
		saw_holder.position = Vector3(0.0, 0.05, 0.02)
	elif mesh_r_arm != null:
		mesh_r_arm.add_child(saw_holder)
		saw_holder.position = Vector3(0, -0.40, -0.12)
	else:
		model_pivot.add_child(saw_holder)
		saw_holder.position = Vector3(0.25, 0.72, -0.35)

	if chainsaw_blade != null:
		saw_holder.add_child(chainsaw_blade)
		var holder_scale := maxf(0.001, saw_holder.global_transform.basis.get_scale().x)
		var s_aabb := _calc_model_aabb(chainsaw_blade)
		var max_dim := maxf(s_aabb.size.x, maxf(s_aabb.size.y, s_aabb.size.z))
		if max_dim > 0.001:
			var s_scale := (0.85 / holder_scale) / max_dim
			chainsaw_blade.scale *= s_scale
		# Авто-ориентация лезвия бензопилы вперёд (-Z)
		if s_aabb.size.x >= s_aabb.size.y and s_aabb.size.x >= s_aabb.size.z:
			chainsaw_blade.rotation.y = PI * 0.5
		elif s_aabb.size.y >= s_aabb.size.x and s_aabb.size.y >= s_aabb.size.z:
			chainsaw_blade.rotation.x = -PI * 0.5
	else:
		var m_saw_body := _make_mat(Color(0.82, 0.22, 0.08))
		var m_saw_metal := _make_mat(Color(0.65, 0.68, 0.72), 0.3)
		var m_blood := _make_mat(Color(0.55, 0.04, 0.04))
		_add_box(Vector3(0, 0, 0), Vector3(0.18, 0.16, 0.30), m_saw_body, saw_holder)
		chainsaw_blade = Node3D.new()
		chainsaw_blade.position = Vector3(0, 0, -0.42)
		saw_holder.add_child(chainsaw_blade)
		_add_box(Vector3(0, 0, 0), Vector3(0.05, 0.10, 0.56), m_saw_metal, chainsaw_blade)
		_add_box(Vector3(0, 0.03, -0.12), Vector3(0.06, 0.04, 0.22), m_blood, chainsaw_blade)

func _setup_yuriko_rig(root: Node) -> void:
	var ap := _find_node_by_type(root, "AnimationPlayer")
	if ap is AnimationPlayer:
		anim_player = ap
		var alist := anim_player.get_animation_list()
		for aname in alist:
			var low := aname.to_lower()
			if "walk" in low or "run" in low or "chase" in low or "move" in low:
				anim_walk = aname
			elif "sit" in low:
				anim_sit = aname
			elif "idle" in low or "stand" in low:
				anim_idle = aname
		if anim_sit != "":
			anim_player.play(anim_sit)

	var sk := _find_node_by_type(root, "Skeleton3D")
	if sk is Skeleton3D:
		skeleton = sk
		for i in range(skeleton.get_bone_count()):
			var b := skeleton.get_bone_name(i).to_lower()
			var is_l := (".l" in b or "_l" in b or "left" in b or b.begins_with("l_") or b.ends_with("l") or "лев" in b)
			var is_r := (".r" in b or "_r" in b or "right" in b or b.begins_with("r_") or b.ends_with("r") or "прав" in b)

			if ("head" in b or "голов" in b) and not ("top" in b or "end" in b):
				if bone_head == -1:
					bone_head = i
			elif ("spine" in b or "chest" in b or "torso" in b) and bone_spine == -1:
				bone_spine = i
			elif ("upper_arm" in b or "upperarm" in b or "shoulder" in b or ("arm" in b and not ("fore" in b or "lower" in b))) and not ("clavicle" in b or "hand" in b):
				if is_l and bone_l_arm == -1:
					bone_l_arm = i
				elif is_r and bone_r_arm == -1:
					bone_r_arm = i
			elif ("forearm" in b or "lower_arm" in b or "lowerarm" in b or "elbow" in b):
				if is_l and bone_l_forearm == -1:
					bone_l_forearm = i
				elif is_r and bone_r_forearm == -1:
					bone_r_forearm = i
			elif ("hand" in b or "wrist" in b or "palm" in b or "кист" in b) and not ("thumb" in b or "index" in b or "finger" in b or "pinky" in b or "ring" in b or "middle" in b):
				if is_r and bone_r_hand == -1:
					bone_r_hand = i
			elif ("thigh" in b or "upleg" in b or "upper_leg" in b or "upperleg" in b) and not ("foot" in b or "toe" in b):
				if is_l and bone_l_thigh == -1:
					bone_l_thigh = i
				elif is_r and bone_r_thigh == -1:
					bone_r_thigh = i
			elif ("shin" in b or "calf" in b or "lower_leg" in b or "lowerleg" in b or "knee" in b or (("leg" in b) and not ("up" in b or "foot" in b or "toe" in b))):
				if is_l and bone_l_shin == -1:
					bone_l_shin = i
				elif is_r and bone_r_shin == -1:
					bone_r_shin = i
	else:
		var nodes := []
		_collect_nodes(root, nodes)
		for n in nodes:
			if not (n is Node3D) or n == root:
				continue
			var nname: String = n.name.to_lower()
			var is_l := (".l" in nname or "_l" in nname or "left" in nname or "лев" in nname)
			var is_r := (".r" in nname or "_r" in nname or "right" in nname or "прав" in nname)
			if ("head" in nname or "голов" in nname) and mesh_head == null:
				mesh_head = n
				mesh_base_rots[n] = n.rotation
			elif "arm" in nname or "hand" in nname or "рук" in nname:
				if is_l and mesh_l_arm == null:
					mesh_l_arm = n
					mesh_base_rots[n] = n.rotation
				elif is_r and mesh_r_arm == null:
					mesh_r_arm = n
					mesh_base_rots[n] = n.rotation
			elif "leg" in nname or "foot" in nname or "ног" in nname:
				if is_l and mesh_l_leg == null:
					mesh_l_leg = n
					mesh_base_rots[n] = n.rotation
				elif is_r and mesh_r_leg == null:
					mesh_r_leg = n
					mesh_base_rots[n] = n.rotation

func _physics_process(delta: float) -> void:
	saw_timer += delta
	if clash_cooldown > 0.0:
		clash_cooldown -= delta
	if recoil_timer > 0.0:
		recoil_timer = maxf(0.0, recoil_timer - delta)
	if slash_timer > 0.0:
		slash_timer = maxf(0.0, slash_timer - delta)
	_update_3d_bursts(delta)
	_update_chainsaw_audio()

	if chainsaw_blade != null:
		chainsaw_blade.position.y = sin(saw_timer * 65.0) * 0.006
		chainsaw_blade.position.x = cos(saw_timer * 55.0) * 0.005

	if player_node == null or not is_instance_valid(player_node):
		return

	var dist_to_player := global_position.distance_to(player_node.global_position)
	var same_floor := absf(global_position.y - player_node.global_position.y) < 2.2
	var has_los := same_floor and dist_to_player < 15.0 and _has_los_to_player()

	if state == State.SITTING:
		if (same_floor and dist_to_player < 7.0) or _can_see_player(dist_to_player, same_floor) or _can_hear_player(dist_to_player):
			last_known_pos = player_node.global_position
			_start_standing_up()
		_update_head_tracking(delta)
		_apply_sitting_pose()
		return

	if state == State.STANDING_UP:
		stand_timer += delta
		var t := clampf(stand_timer / 0.55, 0.0, 1.0)
		global_position = stand_start_pos.lerp(stand_end_pos, t)
		if model_inst != null:
			model_inst.position.y = lerpf(model_inst.position.y, base_y_offset, minf(1.0, delta * 8.0))
		_update_head_tracking(delta)
		_animate_chase_limbs(delta, 1.5)
		if t >= 1.0:
			state = State.CHASING
			var col: CollisionShape3D = get_meta("col_shape")
			col.disabled = false
			if model_inst != null:
				model_inst.position.y = base_y_offset
			if anim_player != null and anim_walk != "":
				anim_player.play(anim_walk)
		return

	if state == State.EXECUTING:
		exec_timer += delta
		exec_blood_tick += delta
		var base_yaw := model_pivot.rotation.y
		if player_node != null:
			var to_p := player_node.global_position - global_position
			to_p.y = 0.0
			if to_p.length() > 0.05:
				base_yaw = atan2(-to_p.x, -to_p.z)
		model_pivot.rotation.y = base_yaw
		if exec_timer < 0.85:
			# Фаза 1: 50 сверхбыстрых движений пилой по Максу!
			if model_inst != null:
				model_inst.position.y = base_y_offset
		elif exec_timer < 1.25:
			# Фаза 2: Прыжок прямо вверх как ель и втыкание пилы прямо в тело!
			var jump_t := (exec_timer - 0.85) / 0.40
			if model_inst != null:
				model_inst.position.y = base_y_offset + sin(jump_t * PI) * 0.95
			if player_node != null:
				var dir_to := (global_position - player_node.global_position)
				dir_to.y = 0.0
				if dir_to.length() > 0.05:
					global_position = player_node.global_position + dir_to.normalized() * lerpf(0.92, 0.52, jump_t)
					global_position.y = player_node.global_position.y
		else:
			if model_inst != null:
				model_inst.position.y = base_y_offset
		_animate_execution_pose()
		if exec_blood_tick > 0.05:
			exec_blood_tick = 0.0
			var fwd := Vector3(-sin(base_yaw), 0.0, -cos(base_yaw))
			var by := 1.05 if exec_timer < 0.85 else 0.35
			_spawn_3d_burst(global_position + Vector3(0, by, 0) + fwd * 0.55, Color(0.78, 0.02, 0.02), 8)
		return

	if state == State.CLASH:
		velocity = Vector3.ZERO
		if model_inst != null:
			model_inst.position.y = base_y_offset
			model_inst.rotation.x = 0.0
			model_inst.rotation.z = 0.0
		var to_p := player_node.global_position - global_position
		to_p.y = 0.0
		if to_p.length() > 0.05:
			var target_yaw := atan2(-to_p.x, -to_p.z)
			model_pivot.rotation.y = lerp_angle(model_pivot.rotation.y, target_yaw, minf(1.0, delta * 14.0))
		_animate_clash_pose(delta)
		_update_head_tracking(delta)
		return

	if state == State.STUNNED:
		stun_timer -= delta
		if model_inst != null:
			model_inst.position.y = base_y_offset
			model_inst.rotation.x = 0.0
			model_inst.rotation.z = 0.0
		if not is_on_floor():
			velocity.y -= GRAVITY * delta
		velocity.x = move_toward(velocity.x, 0.0, 8.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, 8.0 * delta)
		move_and_slide()
		_animate_stunned_pose(delta)
		if stun_timer <= 0.0:
			state = State.CHASING
			if anim_player != null and anim_walk != "":
				anim_player.play(anim_walk)
		return

	# === STATE: PATROL / SEARCHING / CHASING ===
	if not is_on_floor():
		velocity.y -= GRAVITY * delta

	var hears_player := _can_hear_player(dist_to_player)
	var sees_player := _can_see_player(dist_to_player, same_floor)

	if sees_player or hears_player:
		last_known_pos = player_node.global_position
		lost_los_timer = 0.0
		if state != State.CHASING:
			state = State.CHASING
			current_path.clear()
			path_recalc_timer = 0.0

	if state == State.CHASING:
		if not sees_player and not hears_player:
			lost_los_timer += delta
			var stop_dist := 1.85 if player_node.get("in_locker") == true else 1.35
			if global_position.distance_to(last_known_pos) < stop_dist or lost_los_timer > 9.0:
				state = State.SEARCHING
				search_timer = 7.5
				patrol_target_pos = _pick_nearby_point(last_known_pos)
				current_path.clear()
	elif state == State.SEARCHING:
		search_timer -= delta
		if global_position.distance_to(patrol_target_pos) < 1.2:
			patrol_target_pos = _pick_nearby_point(last_known_pos)
			current_path.clear()
		if search_timer <= 0.0:
			state = State.PATROL
			patrol_target_pos = _pick_random_walkable()
			current_path.clear()
	elif state == State.PATROL:
		if patrol_target_pos == Vector3.ZERO or global_position.distance_to(patrol_target_pos) < 1.3:
			patrol_target_pos = _pick_random_walkable()
			current_path.clear()

	var move_speed := PATROL_SPEED
	if state == State.CHASING:
		move_speed = 3.80 if (sees_player and dist_to_player < 6.5) else CHASE_SPEED
	elif state == State.SEARCHING:
		move_speed = SEARCH_SPEED

	var goal_pos := last_known_pos if state == State.CHASING else patrol_target_pos
	var target_pos := _get_navigation_target(delta, sees_player, dist_to_player, goal_pos)
	var to_target := target_pos - global_position
	to_target.y = 0.0
	var desired_dir := to_target.normalized() if to_target.length() > 0.08 else Vector3.ZERO
	desired_dir = _steer_around_obstacles(desired_dir, delta)

	if desired_dir != Vector3.ZERO:
		velocity.x = desired_dir.x * move_speed
		velocity.z = desired_dir.z * move_speed
		var target_yaw := atan2(-desired_dir.x, -desired_dir.z)
		model_pivot.rotation.y = lerp_angle(model_pivot.rotation.y, target_yaw, minf(1.0, delta * 11.0))
	else:
		velocity.x = move_toward(velocity.x, 0.0, move_speed)
		velocity.z = move_toward(velocity.z, 0.0, move_speed)

	move_and_slide()

	# Анти-застревание с пересчётом AStar3D
	stuck_timer += delta
	if stuck_timer > 0.65:
		if global_position.distance_to(last_pos_check) < 0.16:
			if current_path.size() > 1:
				current_path.pop_front()
			else:
				path_recalc_timer = 0.0
				if state == State.PATROL:
					patrol_target_pos = _pick_random_walkable()
		last_pos_check = global_position
		stuck_timer = 0.0

	var horiz_speed := Vector2(velocity.x, velocity.z).length()
	_animate_chase_limbs(delta, horiz_speed)
	_update_head_tracking(delta)

	# Начало ритм-парирования при контакте с игроком!
	if state == State.CHASING and not player_node.get("in_locker") and clash_cooldown <= 0.0 and dist_to_player < 1.50 and absf(global_position.y - player_node.global_position.y) < 1.5:
		state = State.CLASH
		velocity = Vector3.ZERO
		var dir_from_p := (global_position - player_node.global_position)
		dir_from_p.y = 0.0
		if dir_from_p.length() > 0.05:
			global_position = player_node.global_position + dir_from_p.normalized() * 1.32
			global_position.y = player_node.global_position.y
		emit_signal("clash_started", self)

func _start_standing_up() -> void:
	state = State.STANDING_UP
	stand_timer = 0.0
	stand_start_pos = global_position
	var fwd := Vector3(-sin(model_pivot.rotation.y), 0.0, -cos(model_pivot.rotation.y))
	stand_end_pos = Vector3(desk_pos.x + fwd.x * 0.85, floor_y, desk_pos.z + fwd.z * 0.85)
	if anim_player != null and anim_idle != "":
		anim_player.play(anim_idle)

func _has_los_to_player() -> bool:
	var space := get_world_3d().direct_space_state
	if space == null:
		return false
	var from := global_position + Vector3(0, 1.2, 0)
	var to := player_node.global_position + Vector3(0, 1.2, 0)
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.exclude = [self.get_rid(), player_node.get_rid()]
	var hit := space.intersect_ray(q)
	return hit.is_empty()

func _can_see_player(dist: float, same_floor: bool) -> bool:
	if player_node != null and player_node.get("in_locker") == true:
		return false
	var max_see := 10.5 if (player_node != null and player_node.get("is_crouching") == true) else 16.0
	if dist > max_see:
		return false
	if not same_floor and absf(global_position.y - player_node.global_position.y) > 3.8:
		return false
	return _has_los_to_player()

func _can_hear_player(dist: float) -> bool:
	if player_node != null and player_node.get("in_locker") == true:
		return false
	if player_node != null and player_node.get("is_crouching") == true:
		return dist < 1.8
	if dist > 11.5:
		return false
	if player_node is CharacterBody3D:
		var p_spd := Vector2(player_node.velocity.x, player_node.velocity.z).length()
		if p_spd > 4.1:
			return true
	return false

func _has_clear_corridor(from_p: Vector3, to_p: Vector3) -> bool:
	if absf(from_p.y - to_p.y) > 0.6:
		return false
	var space := get_world_3d().direct_space_state
	if space == null:
		return false
	var dir := (to_p - from_p)
	dir.y = 0.0
	if dir.length() < 0.1:
		return true
	var side := Vector3(-dir.z, 0.0, dir.x).normalized() * 0.28
	for off in [Vector3.ZERO, side, -side]:
		var q := PhysicsRayQueryParameters3D.create(from_p + Vector3(0, 0.75, 0) + off, to_p + Vector3(0, 0.75, 0) + off)
		q.exclude = [self.get_rid(), player_node.get_rid()]
		if not space.intersect_ray(q).is_empty():
			return false
	return true

func _bake_astar_grid() -> void:
	var space := get_world_3d().direct_space_state
	if space == null:
		return
	astar.clear()
	walkable_ids.clear()

	var cap := CylinderShape3D.new()
	cap.radius = 0.28
	cap.height = 1.25
	var sq := PhysicsShapeQueryParameters3D.new()
	sq.shape = cap
	sq.exclude = [self.get_rid(), player_node.get_rid()]

	var nx := int(floor(22.8 / GRID_STEP)) + 1
	var nz := int(floor(24.8 / GRID_STEP)) + 1
	var x0 := -11.4
	var z0 := -13.4

	var grid_ids := [{}, {}]
	var next_id := 0

	for f_idx in range(2):
		var fy := 0.0 if f_idx == 0 else 3.6
		for ix in range(nx):
			for iz in range(nz):
				var wx := x0 + float(ix) * GRID_STEP
				var wz := z0 + float(iz) * GRID_STEP
				if f_idx == 1 and absf(wx) < 2.25 and wz >= -11.55 and wz <= -5.55:
					continue
				if f_idx == 0 and absf(wx) < 2.20 and wz >= -11.55 and wz <= -5.75:
					continue
				sq.transform = Transform3D(Basis.IDENTITY, Vector3(wx, fy + 0.90, wz))
				if space.intersect_shape(sq, 1).is_empty():
					var pid := next_id
					next_id += 1
					astar.add_point(pid, Vector3(wx, fy, wz))
					grid_ids[f_idx][Vector2i(ix, iz)] = pid
					walkable_ids.append(pid)

	# Соединяем 8 соседей без срезки углов стен
	for f_idx in range(2):
		var g: Dictionary = grid_ids[f_idx]
		for k in g.keys():
			var pid: int = g[k]
			var has_r := g.has(Vector2i(k.x + 1, k.y))
			var has_l := g.has(Vector2i(k.x - 1, k.y))
			var has_d := g.has(Vector2i(k.x, k.y + 1))
			var has_u := g.has(Vector2i(k.x, k.y - 1))
			if has_r:
				astar.connect_points(pid, g[Vector2i(k.x + 1, k.y)], true)
			if has_d:
				astar.connect_points(pid, g[Vector2i(k.x, k.y + 1)], true)
			if has_r and has_d and g.has(Vector2i(k.x + 1, k.y + 1)):
				astar.connect_points(pid, g[Vector2i(k.x + 1, k.y + 1)], true)
			if has_l and has_d and g.has(Vector2i(k.x - 1, k.y + 1)):
				astar.connect_points(pid, g[Vector2i(k.x - 1, k.y + 1)], true)
			if has_u and has_r and g.has(Vector2i(k.x + 1, k.y - 1)):
				astar.connect_points(pid, g[Vector2i(k.x + 1, k.y - 1)], true)

	# Лестничный пролёт (1 -> 2 этаж, X: -0.9..+0.9, Z: -5.4..-12.0)
	for lane_x in [-0.85, 0.85]:
		var prev_sid := -1
		var stair_steps := 10
		for s in range(stair_steps + 1):
			var t := float(s) / float(stair_steps)
			var sz := lerpf(-5.3, -12.1, t)
			var sy := t * 3.6
			var sid := next_id
			next_id += 1
			astar.add_point(sid, Vector3(lane_x, sy, sz))
			walkable_ids.append(sid)
			if prev_sid != -1:
				astar.connect_points(prev_sid, sid, true)
			if s == 0:
				var bot_c := astar.get_closest_point(Vector3(lane_x, 0.0, -4.9))
				if bot_c != -1:
					astar.connect_points(bot_c, sid, true)
			if s == stair_steps:
				var top_c := astar.get_closest_point(Vector3(lane_x, 3.6, -12.6))
				if top_c != -1:
					astar.connect_points(top_c, sid, true)
			prev_sid = sid

	grid_baked = true
	print("YURIKO_ASTAR_BAKED: ", walkable_ids.size(), " points")

func _pick_random_walkable() -> Vector3:
	if walkable_ids.is_empty():
		return Vector3(0.0, 0.0, 0.0)
	var pid: int = walkable_ids[randi() % walkable_ids.size()]
	return astar.get_point_position(pid)

func _pick_nearby_point(center: Vector3) -> Vector3:
	if walkable_ids.is_empty():
		return center
	var best_p := center
	for i in range(12):
		var cand := _pick_random_walkable()
		if absf(cand.y - center.y) < 1.8 and cand.distance_to(center) < 7.5:
			return cand
	return best_p

func _get_navigation_target(delta: float, has_los: bool, dist_to_player: float, goal_pos: Vector3) -> Vector3:
	if state == State.CHASING and has_los and dist_to_player < 9.5 and _has_clear_corridor(global_position, player_node.global_position):
		return player_node.global_position

	if not grid_baked or walkable_ids.is_empty():
		return goal_pos

	path_recalc_timer -= delta
	if path_recalc_timer <= 0.0 or current_path.is_empty():
		path_recalc_timer = 0.35
		var s_id := astar.get_closest_point(global_position)
		var g_id := astar.get_closest_point(goal_pos)
		if s_id != -1 and g_id != -1:
			var raw := astar.get_point_path(s_id, g_id)
			current_path.clear()
			for pt in raw:
				current_path.append(pt)
			# Сглаживание пути (убираем лишние промежуточные точки в прямой видимости)
			while current_path.size() > 2 and _has_clear_corridor(global_position, current_path[1]):
				current_path.pop_front()

	while current_path.size() > 0:
		var next_pt: Vector3 = current_path[0]
		if Vector2(next_pt.x - global_position.x, next_pt.z - global_position.z).length() < 0.65 and absf(next_pt.y - global_position.y) < 1.4:
			current_path.pop_front()
		else:
			return next_pt

	return goal_pos

func _steer_around_obstacles(dir: Vector3, delta: float) -> Vector3:
	if dir == Vector3.ZERO:
		return dir
	var space := get_world_3d().direct_space_state
	if space == null:
		return dir

	var origin := global_position + Vector3(0, 0.85, 0)
	var angles := [0.0, 0.48, -0.48, 0.95, -0.95]
	for a in angles:
		var test_dir := dir.rotated(Vector3.UP, a)
		var query := PhysicsRayQueryParameters3D.create(origin, origin + test_dir * 1.05)
		query.exclude = [self.get_rid(), player_node.get_rid()]
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			if a != 0.0:
				avoid_bias = lerpf(avoid_bias, signf(a), minf(1.0, delta * 6.0))
			else:
				avoid_bias = lerpf(avoid_bias, 0.0, minf(1.0, delta * 4.0))
			return test_dir

	var side := 1.0 if avoid_bias >= 0.0 else -1.0
	return dir.rotated(Vector3.UP, side * 1.35)

func _apply_sitting_pose() -> void:
	if anim_player != null and anim_sit != "":
		return
	if skeleton != null:
		skeleton.reset_bone_poses()
		_set_bone_char_rot(bone_l_thigh, 1.42, 0.0)
		_set_bone_char_rot(bone_r_thigh, 1.42, 0.0)
		_set_bone_char_rot(bone_l_shin, -1.42, 0.0)
		_set_bone_char_rot(bone_r_shin, -1.42, 0.0)
		_set_bone_char_rot(bone_r_arm, 0.78, 0.0)
		_set_bone_char_rot(bone_r_forearm, 0.65, 0.0)
		_set_bone_char_rot(bone_l_arm, 0.25, 0.0)
	else:
		_rot_mesh(mesh_l_leg, 1.42)
		_rot_mesh(mesh_r_leg, 1.42)
		_rot_mesh(mesh_r_arm, 0.78)
		_rot_mesh(mesh_l_arm, 0.25)

func _animate_clash_pose(_delta: float) -> void:
	var rec := sin((recoil_timer / 0.36) * PI) * float(recoil_side) if recoil_timer > 0.0 else 0.0
	var sl := sin((slash_timer / 0.34) * PI) if slash_timer > 0.0 else 0.0
	var swing := sin(saw_timer * 9.0) * 0.18
	if skeleton != null:
		skeleton.reset_bone_poses()
		_set_bone_char_rot(bone_spine, -0.18 - sl * 0.32 + absf(rec) * 0.22, rec * 0.45)
		_set_bone_char_rot(bone_l_thigh, 0.0, 0.0)
		_set_bone_char_rot(bone_r_thigh, 0.0, 0.0)
		_set_bone_char_rot(bone_l_shin, 0.0, 0.0)
		_set_bone_char_rot(bone_r_shin, 0.0, 0.0)
		_set_bone_char_rot(bone_r_arm, 1.22 + swing - sl * 1.15 - absf(rec) * 0.35, rec * 1.15)
		_set_bone_char_rot(bone_r_forearm, 0.68 - sl * 0.45, 0.0)
		_set_bone_char_rot(bone_l_arm, 0.55 - swing + absf(rec) * 0.65, -rec * 0.4)
	else:
		_rot_mesh(mesh_r_arm, 1.25 + swing - sl * 1.1 + absf(rec) * 0.5)
		_rot_mesh(mesh_l_arm, 0.55 - swing + absf(rec) * 0.5)

func _animate_execution_pose() -> void:
	var vib := sin(saw_timer * 85.0) * 0.14
	if exec_timer < 0.85:
		# 50 сверхбыстрых ударов пилой!
		var frenzy := sin(exec_timer * 185.0)
		if skeleton != null:
			_set_bone_char_rot(bone_spine, -0.24, frenzy * 0.35)
			_set_bone_char_rot(bone_head, 0.10, frenzy * 0.22)
			_set_bone_char_rot(bone_r_arm, 1.25 + frenzy * 0.65, frenzy * 0.75)
			_set_bone_char_rot(bone_r_forearm, 0.55 + frenzy * 0.45, 0.0)
			_set_bone_char_rot(bone_l_arm, 0.95 - frenzy * 0.55, 0.0)
		else:
			_rot_mesh(mesh_r_arm, 1.25 + frenzy * 0.65)
			_rot_mesh(mesh_l_arm, 0.95 - frenzy * 0.55)
	elif exec_timer < 1.25:
		# Прыжок прямо как ель вверх, пила над головой и вниз!
		var jt := (exec_timer - 0.85) / 0.40
		if skeleton != null:
			_set_bone_char_rot(bone_spine, lerpf(0.15, -0.75, jt), 0.0)
			_set_bone_char_rot(bone_head, -0.20, 0.0)
			_set_bone_char_rot(bone_r_arm, lerpf(2.85, 0.45, jt), 0.0)
			_set_bone_char_rot(bone_r_forearm, 0.25, 0.0)
			_set_bone_char_rot(bone_l_arm, lerpf(2.75, 0.55, jt), 0.0)
			_set_bone_char_rot(bone_l_thigh, 0.0, 0.0)
			_set_bone_char_rot(bone_r_thigh, 0.0, 0.0)
		else:
			_rot_mesh(mesh_r_arm, lerpf(2.85, 0.45, jt))
			_rot_mesh(mesh_l_arm, lerpf(2.75, 0.55, jt))
	else:
		# Пила воткнута прямо в тело!
		if skeleton != null:
			_set_bone_char_rot(bone_spine, -0.78, vib * 0.35)
			_set_bone_char_rot(bone_head, 0.32, sin(saw_timer * 24.0) * 0.18)
			_set_bone_char_rot(bone_r_arm, 0.42 + vib, 0.15)
			_set_bone_char_rot(bone_r_forearm, 0.35 + vib, 0.0)
			_set_bone_char_rot(bone_l_arm, 0.52 - vib, -0.20)
		else:
			_rot_mesh(mesh_r_arm, 0.42 + vib)
			_rot_mesh(mesh_l_arm, 0.52 - vib)

func _spawn_3d_burst(origin: Vector3, col: Color, count: int) -> void:
	var mat := _make_mat(col, 0.3, col, 2.2 if col.g > 0.4 else 0.4)
	var par := get_parent()
	if par == null:
		return
	for i in range(count):
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		var sz := randf_range(0.03, 0.065)
		bm.size = Vector3(sz, sz, sz)
		mi.mesh = bm
		mi.material_override = mat
		mi.global_position = origin
		par.add_child(mi)
		var vel := Vector3(randf_range(-2.6, 2.6), randf_range(0.6, 3.4), randf_range(-2.6, 2.6))
		particles_3d.append({"node": mi, "vel": vel, "life": 0.38})

func _update_3d_bursts(delta: float) -> void:
	for i in range(particles_3d.size() - 1, -1, -1):
		var p: Dictionary = particles_3d[i]
		p["life"] -= delta
		var n: Node3D = p["node"]
		if p["life"] <= 0.0 or not is_instance_valid(n):
			if is_instance_valid(n):
				n.queue_free()
			particles_3d.remove_at(i)
		else:
			p["vel"].y -= 9.8 * delta
			n.global_position += p["vel"] * delta

func _animate_stunned_pose(_delta: float) -> void:
	var wob := sin(saw_timer * 7.0) * 0.12
	if skeleton != null:
		skeleton.reset_bone_poses()
		_set_bone_char_rot(bone_spine, 0.32, wob)
		_set_bone_char_rot(bone_head, 0.42, wob * 1.5)
		_set_bone_char_rot(bone_l_arm, 1.15, 0.3)
		_set_bone_char_rot(bone_r_arm, 0.35, -0.4)
		_set_bone_char_rot(bone_l_thigh, 0.0, 0.0)
		_set_bone_char_rot(bone_r_thigh, 0.0, 0.0)
	else:
		_rot_mesh(mesh_l_arm, 1.15)
		_rot_mesh(mesh_r_arm, 0.35)

func _animate_chase_limbs(delta: float, horiz_speed: float) -> void:
	var blend := clampf(horiz_speed / CHASE_SPEED, 0.0, 1.35)
	walk_phase += delta * (8.5 + horiz_speed * 2.5)

	# Движение всего тела при спешке за игроком (подпрыгивание, наклон корпуса, раскачка бёдер)
	if model_inst != null and state != State.STANDING_UP:
		model_inst.position.y = base_y_offset + absf(sin(walk_phase)) * 0.075 * blend
		model_inst.rotation.z = cos(walk_phase) * 0.065 * blend
		model_inst.rotation.x = 0.14 * blend

	if anim_player != null and anim_walk != "":
		anim_player.speed_scale = clampf(horiz_speed / 2.2, 0.7, 1.9)
		return

	var leg_swing := sin(walk_phase) * 0.85 * blend
	var arm_swing := sin(walk_phase) * 0.78 * blend
	var knee_l := maxf(0.0, -sin(walk_phase)) * 0.75 * blend
	var knee_r := maxf(0.0, sin(walk_phase)) * 0.75 * blend
	var torso_twist := cos(walk_phase) * 0.18 * blend

	if skeleton != null:
		_set_bone_char_rot(bone_spine, -0.22 * blend, torso_twist)
		_set_bone_char_rot(bone_l_thigh, leg_swing, 0.0)
		_set_bone_char_rot(bone_r_thigh, -leg_swing, 0.0)
		_set_bone_char_rot(bone_l_shin, -knee_l, 0.0)
		_set_bone_char_rot(bone_r_shin, -knee_r, 0.0)
		_set_bone_char_rot(bone_l_arm, -arm_swing, 0.0)
		_set_bone_char_rot(bone_l_forearm, 0.55 * blend, 0.0)
		_set_bone_char_rot(bone_r_arm, 0.98 + arm_swing * 0.35, torso_twist * 0.5)
		_set_bone_char_rot(bone_r_forearm, 0.58, 0.0)
	else:
		_rot_mesh(mesh_l_leg, leg_swing)
		_rot_mesh(mesh_r_leg, -leg_swing)
		_rot_mesh(mesh_l_arm, -arm_swing)
		_rot_mesh(mesh_r_arm, 0.98 + arm_swing * 0.35)

func _update_head_tracking(delta: float) -> void:
	if player_node == null:
		return
	var head_origin := global_position + Vector3(0, 1.45, 0)
	var target := player_node.global_position + Vector3(0, 1.45, 0)
	var dist := head_origin.distance_to(target)
	var yaw := 0.0
	var pitch := 0.0
	if state == State.PATROL or state == State.SEARCHING:
		var spd_h := 2.8 if state == State.SEARCHING else 1.4
		yaw = sin(saw_timer * spd_h) * 0.78 + sin(saw_timer * 9.5) * 0.08
		pitch = 0.08 + sin(saw_timer * 3.1) * 0.14
	elif dist <= 16.0:
		var local_dir := (model_pivot.global_transform.basis.inverse() * (target - head_origin)).normalized()
		yaw = clampf(atan2(-local_dir.x, -local_dir.z), -1.15, 1.15)
		pitch = clampf(asin(clampf(local_dir.y, -0.95, 0.95)), -0.55, 0.55)

	if skeleton != null and bone_head != -1:
		var cur_yaw := float(get_meta("head_yaw", 0.0))
		var cur_pitch := float(get_meta("head_pitch", 0.0))
		cur_yaw = lerp_angle(cur_yaw, yaw, minf(1.0, delta * 9.0))
		cur_pitch = lerpf(cur_pitch, pitch, minf(1.0, delta * 9.0))
		set_meta("head_yaw", cur_yaw)
		set_meta("head_pitch", cur_pitch)
		_set_bone_char_rot(bone_head, cur_pitch, cur_yaw)
	elif mesh_head != null:
		var base: Vector3 = mesh_base_rots[mesh_head]
		mesh_head.rotation.y = lerp_angle(mesh_head.rotation.y, base.y + yaw, minf(1.0, delta * 9.0))
		mesh_head.rotation.x = lerpf(mesh_head.rotation.x, base.x + pitch, minf(1.0, delta * 9.0))

func _set_bone_char_rot(bone_idx: int, pitch_rad: float, yaw_rad: float) -> void:
	if bone_idx == -1 or skeleton == null:
		return
	var skel_to_pivot := model_pivot.global_transform.basis.inverse() * skeleton.global_transform.basis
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

func _rot_mesh(node: Node3D, angle_x: float) -> void:
	if node == null:
		return
	var base: Vector3 = mesh_base_rots[node]
	node.rotation = Vector3(base.x + angle_x, base.y, base.z)

func _calc_model_aabb(node: Node3D) -> AABB:
	var combined := AABB()
	var first := true
	var stack := [node]
	while stack.size() > 0:
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D and cur.mesh != null:
			var aabb: AABB = cur.mesh.get_aabb()
			var xf := _rel_transform(node, cur)
			for i in range(8):
				var p := xf * aabb.get_endpoint(i)
				if first:
					combined = AABB(p, Vector3.ZERO)
					first = false
				else:
					combined = combined.expand(p)
		for ch in cur.get_children():
			stack.append(ch)
	return combined

func _rel_transform(ancestor: Node3D, target: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = target
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = cur.transform * xf
		cur = cur.get_parent()
	return xf

func _find_node_by_type(node: Node, type_name: String) -> Node:
	if node.get_class() == type_name:
		return node
	for ch in node.get_children():
		var res := _find_node_by_type(ch, type_name)
		if res != null:
			return res
	return null

func _collect_nodes(node: Node, out: Array) -> void:
	out.append(node)
	for ch in node.get_children():
		_collect_nodes(ch, out)

func _make_mat(col: Color, roughness := 0.85, emission := Color.BLACK, emission_e := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = roughness
	if emission_e > 0.0:
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = emission_e
	return m

func _add_box(pos: Vector3, sz: Vector3, mat: Material, parent: Node3D) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)

func _load_mp3_smart(filename: String) -> AudioStream:
	var candidates := [
		"res://assets/" + filename,
		"res://" + filename,
		OS.get_environment("HOME").path_join("Downloads").path_join(filename),
	]
	for p in candidates:
		if p.begins_with("res://") and ResourceLoader.exists(p):
			var r = load(p)
			if r is AudioStream:
				if r is AudioStreamMP3:
					r.loop = true
				return r
		var abs_p: String = ProjectSettings.globalize_path(p) if p.begins_with("res://") else str(p)
		if FileAccess.file_exists(abs_p):
			var bytes := FileAccess.get_file_as_bytes(abs_p)
			if bytes.size() > 0:
				var mp3 := AudioStreamMP3.new()
				mp3.data = bytes
				mp3.loop = true
				return mp3
	return null

func _update_chainsaw_audio() -> void:
	if sfx_chainsaw == null or sfx_chainsaw.stream == null:
		return
	if state == State.CLASH or state == State.EXECUTING:
		sfx_chainsaw.volume_db = linear_to_db(0.55)
		if not sfx_chainsaw.playing:
			sfx_chainsaw.play()
	elif state == State.STANDING_UP or state == State.CHASING:
		sfx_chainsaw.volume_db = linear_to_db(0.25)
		if not sfx_chainsaw.playing:
			sfx_chainsaw.play()
	else:
		if sfx_chainsaw.playing:
			sfx_chainsaw.stop()
