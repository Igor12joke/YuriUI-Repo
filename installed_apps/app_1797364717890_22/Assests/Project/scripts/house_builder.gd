extends Node3D

signal pc_exit_requested

var pc_on := true
var pc_light: OmniLight3D
var pc_screen_mat: StandardMaterial3D
var pc_vp: SubViewport
var pc_desktop: Control
var pc_pos := Vector3(-1.55, 3.2, 4.35)

var mirror_cam: Camera3D
var mirror_vp: SubViewport
var front_door_pos := Vector3(1.5, 1.15, 5.0)
var front_door_hinge: Node3D = null
var front_door_open := false
var school_door_pos := Vector3(27.8, 1.15, 32.0)
var window_pivots := [] # {node: Node3D, open: bool, pos: Vector3}

func _ready() -> void:
	_build_structure()
	_build_mini_city()
	_build_lighting()
	_build_bathroom_mirror.call_deferred()
	_build_bedroom_pc.call_deferred()

func _make_mat(col: Color, roughness := 0.85, emission := Color.BLACK, emission_e := 0.0, alpha := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col.r, col.g, col.b, alpha)
	m.roughness = roughness
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if emission_e > 0.0:
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = emission_e
	return m

func _add_box(pos: Vector3, sz: Vector3, mat: Material, collide := true, parent: Node3D = self) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)

	if collide:
		var sb := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = sz
		cs.shape = bs
		sb.position = pos
		sb.add_child(cs)
		parent.add_child(sb)
	return mi

func _wall_opening(axis: String, fixed_c: float, s: float, e: float, y_base: float, h: float,
		os: float, oe: float, ob: float, ot: float, thick: float, mat: Material, glass := false) -> void:
	if os > s:
		var l := os - s
		var c := s + l * 0.5
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + h * 0.5, c), Vector3(thick, h, l), mat)
		else:
			_add_box(Vector3(c, y_base + h * 0.5, fixed_c), Vector3(l, h, thick), mat)
	if e > oe:
		var l := e - oe
		var c := oe + l * 0.5
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + h * 0.5, c), Vector3(thick, h, l), mat)
		else:
			_add_box(Vector3(c, y_base + h * 0.5, fixed_c), Vector3(l, h, thick), mat)
	var ow := oe - os
	var oc := os + ow * 0.5
	if ob > 0.05:
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + ob * 0.5, oc), Vector3(thick, ob, ow), mat)
		else:
			_add_box(Vector3(oc, y_base + ob * 0.5, fixed_c), Vector3(ow, ob, thick), mat)
	var th := h - ot
	if th > 0.05:
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + ot + th * 0.5, oc), Vector3(thick, th, ow), mat)
		else:
			_add_box(Vector3(oc, y_base + ot + th * 0.5, fixed_c), Vector3(ow, th, thick), mat)
	if glass:
		var wh := ot - ob
		var wy := y_base + ob + wh * 0.5
		var glass_mat := _make_mat(Color(0.45, 0.7, 0.95), 0.1, Color.BLACK, 0.0, 0.28)
		var frame_mat := _make_mat(Color(0.28, 0.19, 0.12))
		var pivot := Node3D.new()
		add_child(pivot)
		if axis == "x":
			pivot.position = Vector3(fixed_c, wy, os)
			_add_box(Vector3(0, 0, ow * 0.5), Vector3(0.03, wh, ow), glass_mat, false, pivot)
			_add_box(Vector3(0, 0, ow * 0.5), Vector3(0.06, wh, 0.05), frame_mat, false, pivot)
			window_pivots.append({"node": pivot, "open": false, "pos": Vector3(fixed_c, wy, oc)})
		else:
			pivot.position = Vector3(os, wy, fixed_c)
			_add_box(Vector3(ow * 0.5, 0, 0), Vector3(ow, wh, 0.03), glass_mat, false, pivot)
			_add_box(Vector3(ow * 0.5, 0, 0), Vector3(0.05, wh, 0.06), frame_mat, false, pivot)
			window_pivots.append({"node": pivot, "open": false, "pos": Vector3(oc, wy, fixed_c)})

func _build_structure() -> void:
	var m_floor_wood := _make_mat(Color(0.55, 0.39, 0.25))
	var m_floor_tile := _make_mat(Color(0.82, 0.85, 0.88), 0.4)
	var m_wall := _make_mat(Color(0.88, 0.84, 0.77))
	var m_wall_bath := _make_mat(Color(0.75, 0.86, 0.90))
	var m_wall_bed := _make_mat(Color(0.82, 0.79, 0.86))
	var m_wood_dark := _make_mat(Color(0.38, 0.24, 0.14))
	var m_wood_light := _make_mat(Color(0.64, 0.45, 0.28))
	var m_sofa := _make_mat(Color(0.25, 0.39, 0.54))
	var m_white := _make_mat(Color(0.95, 0.96, 0.98), 0.3)
	var m_metal := _make_mat(Color(0.14, 0.15, 0.18), 0.4)

	_add_box(Vector3(15.0, -0.15, 18.0), Vector3(130, 0.2, 130), _make_mat(Color(0.05, 0.08, 0.06)))

	_add_box(Vector3(-2.5, -0.1, 2.5), Vector3(5, 0.2, 5), m_floor_wood)
	_add_box(Vector3(2.5, -0.1, 2.5), Vector3(5, 0.2, 5), m_floor_wood)
	_add_box(Vector3(-2.5, -0.1, -2.5), Vector3(5, 0.2, 5), m_floor_tile)
	_add_box(Vector3(2.5, -0.1, -2.5), Vector3(5, 0.2, 5), m_floor_tile)

	_wall_opening("z", -5.0, -5.0, 5.0, 0.0, 3.0, -3.3, -1.7, 1.0, 2.2, 0.2, m_wall, true)
	# Южная стена с окном (-3.3..-1.7) и настоящим дверным проёмом (0.95..2.05)
	_wall_opening("z", 5.0, -5.0, 0.95, 0.0, 3.0, -3.3, -1.7, 1.0, 2.2, 0.2, m_wall, true)
	_add_box(Vector3(1.5, 2.65, 5.0), Vector3(1.1, 0.70, 0.2), m_wall)
	_add_box(Vector3(3.525, 1.5, 5.0), Vector3(2.95, 3.0, 0.2), m_wall)
	_add_box(Vector3(-5.0, 1.5, 0), Vector3(0.2, 3.0, 10.0), m_wall)
	_add_box(Vector3(5.0, 1.5, 0), Vector3(0.2, 3.0, 10.0), m_wall)

	_wall_opening("x", 0.0, 0.0, 5.0, 0.0, 3.0, 1.8, 3.2, 0.0, 2.3, 0.18, m_wall)
	_add_box(Vector3(0.0, 1.5, -2.5), Vector3(0.18, 3.0, 5.0), m_wall)
	_wall_opening("z", 0.0, -5.0, 0.0, 0.0, 3.0, -3.2, -1.8, 0.0, 2.3, 0.18, m_wall)
	_wall_opening("z", 0.0, 0.0, 5.0, 0.0, 3.0, 1.0, 2.4, 0.0, 2.3, 0.18, m_wall_bath)

	_add_box(Vector3(-2.5, 0.01, 2.5), Vector3(2.2, 0.02, 1.6), _make_mat(Color(0.58, 0.22, 0.20)), false)
	_add_box(Vector3(-2.5, 0.22, 4.25), Vector3(2.2, 0.44, 0.85), m_sofa)
	_add_box(Vector3(-2.5, 0.55, 4.58), Vector3(2.2, 0.65, 0.22), m_sofa)
	_add_box(Vector3(-2.5, 0.22, 3.05), Vector3(1.1, 0.44, 0.65), m_wood_light)
	_add_box(Vector3(-4.58, 0.28, 2.5), Vector3(0.55, 0.56, 1.6), m_wood_dark)
	_add_box(Vector3(-4.62, 0.95, 2.5), Vector3(0.08, 0.75, 1.3), m_metal)

	# Открывающаяся входная дверь на петле + ступенька на крыльцо
	front_door_hinge = Node3D.new()
	front_door_hinge.position = Vector3(0.95, 0.0, 5.0)
	add_child(front_door_hinge)
	_add_box(Vector3(0.55, 1.15, 0.0), Vector3(1.10, 2.3, 0.07), m_wood_dark, true, front_door_hinge)
	_add_box(Vector3(0.94, 1.05, 0.05), Vector3(0.06, 0.14, 0.04), m_metal, false, front_door_hinge)
	_add_box(Vector3(0.94, 1.05, -0.05), Vector3(0.06, 0.14, 0.04), m_metal, false, front_door_hinge)
	_add_box(Vector3(1.5, -0.03, 5.65), Vector3(1.8, 0.10, 1.3), _make_mat(Color(0.32, 0.34, 0.36)))
	_add_box(Vector3(0.45, 1.0, 0.85), Vector3(0.55, 2.0, 1.1), m_wood_dark)
	var steps := 16
	for i in range(steps):
		var top_y := (i + 1) * (3.2 / steps)
		var cz := 3.6 - (i + 0.5) * (4.0 / steps)
		_add_box(Vector3(4.1, top_y * 0.5, cz), Vector3(1.4, top_y, 0.25), m_wood_light, false)
	var hr_len := sqrt(4.0 * 4.0 + 3.2 * 3.2)
	var hr_sb := StaticBody3D.new()
	var hr_cs := CollisionShape3D.new()
	var hr_box := BoxShape3D.new()
	hr_box.size = Vector3(1.4, 0.22, hr_len)
	hr_cs.shape = hr_box
	hr_sb.position = Vector3(4.1, 1.6 - 0.11, 1.6)
	hr_sb.rotation.x = atan2(3.2, 4.0)
	hr_sb.add_child(hr_cs)
	add_child(hr_sb)

	_add_box(Vector3(-4.45, 0.45, -2.8), Vector3(0.85, 0.9, 3.8), m_white)
	_add_box(Vector3(-0.65, 1.0, -4.4), Vector3(0.85, 2.0, 0.85), _make_mat(Color(0.76, 0.80, 0.85), 0.3))
	_add_box(Vector3(-2.2, 0.38, -2.6), Vector3(1.3, 0.76, 1.0), m_wood_light)

	_add_box(Vector3(4.1, 0.28, -3.9), Vector3(1.5, 0.56, 1.8), m_white)
	_add_box(Vector3(4.5, 0.45, -1.6), Vector3(0.65, 0.9, 0.9), m_white)
	_add_box(Vector3(0.65, 0.38, -4.3), Vector3(0.5, 0.76, 0.65), m_white)

	_add_box(Vector3(-0.85, 3.1, 0.0), Vector3(8.3, 0.2, 10.0), m_floor_wood)
	_add_box(Vector3(4.15, 3.1, -2.75), Vector3(1.7, 0.2, 4.5), m_floor_wood)
	_add_box(Vector3(4.15, 3.1, 4.35), Vector3(1.7, 0.2, 1.3), m_floor_wood)
	_add_box(Vector3(3.3, 3.65, 1.6), Vector3(0.1, 0.9, 4.2), m_wood_dark)
	_add_box(Vector3(4.15, 3.65, 3.7), Vector3(1.7, 0.9, 0.1), m_wood_dark)

	_wall_opening("z", -5.0, -5.0, 5.0, 3.2, 3.0, -1.2, 1.2, 0.9, 2.2, 0.2, m_wall_bed, true)
	_add_box(Vector3(0.0, 4.7, 5.0), Vector3(10.2, 3.0, 0.2), m_wall_bed)
	_wall_opening("x", -5.0, -5.0, 5.0, 3.2, 3.0, -1.1, 1.1, 0.9, 2.2, 0.2, m_wall_bed, true)
	_add_box(Vector3(5.0, 4.7, 0.0), Vector3(0.2, 3.0, 10.0), m_wall_bed)
	_add_box(Vector3(0.0, 6.3, 0.0), Vector3(10.2, 0.2, 10.2), m_wall_bed)

	_add_box(Vector3(-2.0, 3.21, -1.5), Vector3(3.4, 0.02, 2.8), _make_mat(Color(0.32, 0.35, 0.55)), false)
	_add_box(Vector3(-2.6, 3.42, -3.6), Vector3(2.1, 0.44, 2.4), m_wood_dark)
	_add_box(Vector3(-2.6, 3.70, -3.6), Vector3(1.95, 0.18, 2.25), m_white)
	_add_box(Vector3(-2.6, 3.74, -3.3), Vector3(1.96, 0.14, 1.55), _make_mat(Color(0.22, 0.36, 0.56)), false)
	_add_box(Vector3(-4.05, 3.48, -4.4), Vector3(0.6, 0.56, 0.55), m_wood_light)
	_add_box(Vector3(-4.45, 4.25, 2.4), Vector3(0.9, 2.1, 2.0), m_wood_dark)

func _build_lighting() -> void:
	var lights := [
		[Vector3(-2.5, 2.75, 2.5), Color(1.0, 0.84, 0.62), 1.6, 8.5],
		[Vector3(2.4, 2.75, 2.2), Color(1.0, 0.86, 0.68), 1.4, 8.0],
		[Vector3(-2.5, 2.75, -2.5), Color(1.0, 0.90, 0.75), 1.4, 8.0],
		[Vector3(2.5, 2.75, -2.5), Color(0.85, 0.94, 1.0), 1.7, 7.5],
		[Vector3(-2.0, 5.95, -1.5), Color(1.0, 0.80, 0.58), 1.4, 9.0],
		[Vector3(-4.05, 4.0, -4.4), Color(1.0, 0.72, 0.45), 0.9, 4.0],
	]
	for l in lights:
		var omni := OmniLight3D.new()
		omni.position = l[0]
		omni.light_color = l[1]
		omni.light_energy = l[2]
		omni.omni_range = l[3]
		omni.shadow_enabled = true
		add_child(omni)
		_add_box(l[0] + Vector3(0, 0.18, 0), Vector3(0.28, 0.1, 0.28), _make_mat(l[1], 0.2, l[1], 2.0), false)

func _build_bathroom_mirror() -> void:
	_add_box(Vector3(4.86, 1.48, -1.6), Vector3(0.05, 1.05, 0.90), _make_mat(Color(0.35, 0.22, 0.14)), false)

	mirror_vp = SubViewport.new()
	var vp := mirror_vp
	vp.size = Vector2i(256, 256)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	get_tree().root.add_child(vp)

	mirror_cam = Camera3D.new()
	mirror_cam.position = Vector3(4.80, 1.48, -1.6)
	mirror_cam.fov = 75.0
	vp.add_child(mirror_cam)
	mirror_cam.look_at(Vector3(1.0, 1.48, -1.6), Vector3.UP)

	var mirror_mesh := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.80, 0.95)
	mirror_mesh.mesh = quad
	mirror_mesh.position = Vector3(4.83, 1.48, -1.6)
	mirror_mesh.rotation.y = -PI * 0.5

	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_texture = vp.get_texture()
	mat.uv1_scale = Vector3(-1, 1, 1)
	mat.uv1_offset = Vector3(1, 0, 0)
	mirror_mesh.material_override = mat
	add_child(mirror_mesh)

func _build_bedroom_pc() -> void:
	var m_wood := _make_mat(Color(0.64, 0.45, 0.28))
	var m_dark := _make_mat(Color(0.14, 0.15, 0.18), 0.4)

	_add_box(Vector3(-1.55, 3.93, 4.35), Vector3(1.8, 0.06, 0.85), m_wood)
	_add_box(Vector3(-2.35, 3.55, 4.0), Vector3(0.06, 0.70, 0.06), m_dark, false)
	_add_box(Vector3(-0.75, 3.55, 4.0), Vector3(0.06, 0.70, 0.06), m_dark, false)
	_add_box(Vector3(-0.82, 4.19, 4.38), Vector3(0.22, 0.46, 0.46), m_dark)
	_add_box(Vector3(-0.82, 4.32, 4.14), Vector3(0.04, 0.12, 0.02), _make_mat(Color(0.2, 0.9, 0.5), 0.2, Color(0.2, 0.9, 0.5), 2.5), false)
	_add_box(Vector3(-1.55, 4.02, 4.55), Vector3(0.16, 0.12, 0.14), m_dark, false)
	_add_box(Vector3(-1.55, 4.28, 4.58), Vector3(0.82, 0.50, 0.05), m_dark)
	_add_box(Vector3(-1.58, 3.975, 4.22), Vector3(0.44, 0.03, 0.16), m_dark, false)
	_add_box(Vector3(-1.20, 3.975, 4.22), Vector3(0.07, 0.03, 0.11), m_dark, false)
	_add_box(Vector3(-1.55, 3.65, 3.55), Vector3(0.54, 0.08, 0.52), m_dark)
	_add_box(Vector3(-1.55, 4.02, 3.31), Vector3(0.52, 0.68, 0.08), m_dark)

	# Выносим SubViewport в root (НЕ вложенный в PixelViewport!), чтобы экран рефрешился каждый кадр!
	pc_vp = SubViewport.new()
	pc_vp.size = Vector2i(320, 180)
	pc_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	pc_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	pc_vp.gui_disable_input = false
	get_tree().root.add_child(pc_vp)

	var DesktopScript = load("res://scripts/pc_desktop.gd")
	pc_desktop = DesktopScript.new()
	pc_desktop.request_exit_pc.connect(func(): pc_exit_requested.emit())
	pc_vp.add_child(pc_desktop)

	var scr := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.76, 0.44)
	scr.mesh = q
	scr.position = Vector3(-1.55, 4.28, 4.55)
	scr.rotation.y = PI

	pc_screen_mat = StandardMaterial3D.new()
	pc_screen_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pc_screen_mat.albedo_texture = pc_vp.get_texture()
	scr.material_override = pc_screen_mat
	add_child(scr)

	pc_light = OmniLight3D.new()
	pc_light.position = Vector3(-1.55, 4.28, 4.25)
	pc_light.light_color = Color(0.28, 0.72, 1.0)
	pc_light.light_energy = 1.4
	pc_light.omni_range = 4.5
	add_child(pc_light)

func is_near_pc(pos: Vector3) -> bool:
	return pos.y > 2.5 and Vector2(pos.x - pc_pos.x, pos.z - pc_pos.z).length() < 2.2

func is_near_window(pos: Vector3) -> int:
	for i in range(window_pivots.size()):
		var wp: Vector3 = window_pivots[i]["pos"]
		if abs(pos.y + 1.4 - wp.y) < 1.5 and Vector2(pos.x - wp.x, pos.z - wp.z).length() < 2.0:
			return i
	return -1

func toggle_window(idx: int) -> void:
	if idx < 0 or idx >= window_pivots.size():
		return
	var w = window_pivots[idx]
	w["open"] = not w["open"]
	var node: Node3D = w["node"]
	var tw := create_tween()
	tw.tween_property(node, "rotation:y", deg_to_rad(75.0) if w["open"] else 0.0, 0.25)

func get_pc_seat_pos() -> Vector3:
	return Vector3(-1.55, 3.25, 3.60)

func get_pc_exit_pos() -> Vector3:
	return Vector3(-2.45, 3.25, 3.45)

func get_pc_screen_target() -> Vector3:
	return Vector3(-1.55, 4.28, 4.55)

func push_pc_mouse_move(rel: Vector2) -> void:
	if pc_desktop == null or pc_vp == null:
		return
	var p: Vector2 = pc_desktop.move_cursor(rel)
	var ev := InputEventMouseMotion.new()
	ev.position = p
	ev.global_position = p
	ev.relative = rel
	pc_vp.push_input(ev)

func push_pc_mouse_button(pressed: bool, button_index: MouseButton = MOUSE_BUTTON_LEFT) -> void:
	if pc_desktop == null or pc_vp == null:
		return
	pc_desktop.handle_mouse_button(pressed)
	var ev := InputEventMouseButton.new()
	ev.position = pc_desktop.cursor_pos
	ev.global_position = pc_desktop.cursor_pos
	ev.button_index = button_index
	ev.pressed = pressed
	pc_vp.push_input(ev)

func push_pc_key(ev: InputEventKey) -> void:
	if pc_vp != null:
		pc_vp.push_input(ev)

func _exit_tree() -> void:
	if is_instance_valid(pc_vp):
		pc_vp.queue_free()
	if is_instance_valid(mirror_vp):
		mirror_vp.queue_free()


func _build_mini_city() -> void:
	var m_asphalt := _make_mat(Color(0.09, 0.10, 0.12), 0.9)
	var m_sidewalk := _make_mat(Color(0.24, 0.26, 0.29), 0.85)
	var m_stripe := _make_mat(Color(0.85, 0.72, 0.22), 0.5)
	var m_bldg1 := _make_mat(Color(0.18, 0.19, 0.24))
	var m_bldg2 := _make_mat(Color(0.22, 0.18, 0.17))
	var m_bldg3 := _make_mat(Color(0.15, 0.20, 0.22))
	var m_win_warm := _make_mat(Color(0.95, 0.78, 0.42), 0.2, Color(0.95, 0.75, 0.35), 1.3)
	var m_pole := _make_mat(Color(0.14, 0.15, 0.18), 0.5)
	var m_lamp := _make_mat(Color(1.0, 0.88, 0.65), 0.1, Color(1.0, 0.85, 0.55), 2.8)
	var m_trunk := _make_mat(Color(0.26, 0.17, 0.11))
	var m_leaf := _make_mat(Color(0.07, 0.18, 0.09))
	var m_fence := _make_mat(Color(0.22, 0.16, 0.12))

	# Дорожка от крыльца дома к тротуару
	_add_box(Vector3(1.5, -0.04, 7.2), Vector3(1.8, 0.06, 2.4), m_sidewalk)

	# Тротуары и главная улица (вдоль X: -22..30, Z: 10..17)
	_add_box(Vector3(4.0, -0.04, 9.2), Vector3(54.0, 0.07, 1.8), m_sidewalk)
	_add_box(Vector3(4.0, -0.04, 17.8), Vector3(54.0, 0.07, 1.8), m_sidewalk)
	_add_box(Vector3(4.0, -0.06, 13.5), Vector3(54.0, 0.04, 7.0), m_asphalt)
	for sx in range(-18, 28, 4):
		_add_box(Vector3(float(sx), -0.038, 13.5), Vector3(2.0, 0.01, 0.18), m_stripe, false)

	# Проспект к Ночной Школе (вдоль Z: 10..44, X: 18..25)
	_add_box(Vector3(17.1, -0.04, 29.0), Vector3(1.8, 0.07, 30.0), m_sidewalk)
	_add_box(Vector3(25.9, -0.04, 29.0), Vector3(1.8, 0.07, 30.0), m_sidewalk)
	_add_box(Vector3(21.5, -0.06, 29.0), Vector3(7.0, 0.04, 30.0), m_asphalt)
	for sz in range(18, 42, 4):
		_add_box(Vector3(21.5, -0.038, float(sz)), Vector3(0.18, 0.01, 2.0), m_stripe, false)

	# Забор вокруг участка Макса
	_add_box(Vector3(-5.8, 0.45, 0.0), Vector3(0.15, 0.9, 13.0), m_fence)
	_add_box(Vector3( 5.8, 0.45, 0.0), Vector3(0.15, 0.9, 13.0), m_fence)
	_add_box(Vector3(0.0, 0.45, -6.5), Vector3(11.8, 0.9, 0.15), m_fence)

	# Уличные фонари
	var lamps := [
		Vector3(-4.0, 0.0, 8.8),
		Vector3( 6.0, 0.0, 8.8),
		Vector3(15.0, 0.0, 8.8),
		Vector3( 2.0, 0.0, 18.2),
		Vector3(17.2, 0.0, 22.0),
		Vector3(25.8, 0.0, 24.0),
		Vector3(25.8, 0.0, 32.0),
		Vector3(17.2, 0.0, 35.0),
	]
	for lp in lamps:
		_add_box(lp + Vector3(0, 2.1, 0), Vector3(0.16, 4.2, 0.16), m_pole)
		_add_box(lp + Vector3(0, 4.25, 0), Vector3(0.45, 0.18, 0.45), m_lamp, false)
		var sl := OmniLight3D.new()
		sl.position = lp + Vector3(0, 4.0, 0)
		sl.light_color = Color(1.0, 0.84, 0.56)
		sl.light_energy = 1.65
		sl.omni_range = 13.0
		sl.shadow_enabled = false
		add_child(sl)

	# Соседние здания и магазин 24/7
	var buildings := [
		[Vector3(-12.0, 3.2, 2.0), Vector3(7.5, 6.4, 8.0), m_bldg1],
		[Vector3(-11.0, 4.0, 22.5), Vector3(9.0, 8.0, 7.5), m_bldg2],
		[Vector3(  2.0, 3.5, 22.5), Vector3(10.0, 7.0, 7.5), m_bldg3],
		[Vector3( 11.5, 2.8,  2.5), Vector3(7.0, 5.6, 7.5), m_bldg2],
		[Vector3( 12.0, 4.2, 28.0), Vector3(7.5, 8.4, 9.0), m_bldg1],
		[Vector3( 12.0, 3.6, 39.0), Vector3(7.5, 7.2, 8.0), m_bldg3],
	]
	for b in buildings:
		_add_box(b[0], b[1], b[2])
		# Светящиеся окна
		var bp: Vector3 = b[0]
		var bs: Vector3 = b[1]
		_add_box(Vector3(bp.x - 1.5, bp.y + 0.6, bp.z + (bs.z * 0.5 + 0.03 if bp.z < 13.0 else -bs.z * 0.5 - 0.03)), Vector3(1.1, 1.3, 0.05), m_win_warm, false)
		_add_box(Vector3(bp.x + 1.5, bp.y + 0.6, bp.z + (bs.z * 0.5 + 0.03 if bp.z < 13.0 else -bs.z * 0.5 - 0.03)), Vector3(1.1, 1.3, 0.05), m_win_warm, false)

	# Неоновая вывеска магазина 24/7 на доме (2, 3.5, 22.5)
	_add_box(Vector3(2.0, 2.6, 18.7), Vector3(2.6, 0.7, 0.12), _make_mat(Color(0.2, 0.95, 0.8), 0.2, Color(0.15, 0.9, 0.75), 2.2), false)

	# Припаркованная машина у обочины
	var m_car := _make_mat(Color(0.16, 0.22, 0.34), 0.35)
	_add_box(Vector3(-3.5, 0.45, 11.2), Vector3(3.8, 0.8, 1.75), m_car)
	_add_box(Vector3(-3.3, 1.05, 11.2), Vector3(2.0, 0.55, 1.55), m_car)
	_add_box(Vector3(-1.58, 0.5, 10.6), Vector3(0.05, 0.2, 0.3), _make_mat(Color(1.0, 0.9, 0.6), 0.1, Color(1.0, 0.9, 0.5), 2.5), false)
	_add_box(Vector3(-1.58, 0.5, 11.8), Vector3(0.05, 0.2, 0.3), _make_mat(Color(1.0, 0.9, 0.6), 0.1, Color(1.0, 0.9, 0.5), 2.5), false)

	# Деревья вдоль дороги
	for tp in [Vector3(-7.5, 0, 8.8), Vector3(8.5, 0, 18.2), Vector3(16.8, 0, 18.8), Vector3(26.2, 0, 19.5), Vector3(26.2, 0, 28.0)]:
		_add_box(tp + Vector3(0, 1.3, 0), Vector3(0.35, 2.6, 0.35), m_trunk)
		_add_box(tp + Vector3(0, 3.1, 0), Vector3(2.1, 2.0, 2.1), m_leaf, false)

	# === ЗДАНИЕ НОЧНОЙ ШКОЛЫ В КОНЦЕ ПРОСПЕКТА (X: 28..42, Z: 23..41) ===
	var m_sch_wall := _make_mat(Color(0.24, 0.28, 0.30))
	var m_sch_dark := _make_mat(Color(0.10, 0.12, 0.15))
	_add_box(Vector3(35.0, 3.6, 32.0), Vector3(14.0, 7.2, 18.0), m_sch_wall)
	# Крыльцо и ступени перед входом школы
	_add_box(Vector3(27.2, 0.05, 32.0), Vector3(2.4, 0.20, 4.4), m_sidewalk)
	# Двойные двери школы
	_add_box(Vector3(27.95, 1.25, 32.0), Vector3(0.14, 2.4, 2.4), m_sch_dark)
	# Тёмные окна фасада школы
	for wz in [25.5, 28.5, 35.5, 38.5]:
		_add_box(Vector3(27.96, 2.1, wz), Vector3(0.08, 1.4, 1.6), m_sch_dark, false)
		_add_box(Vector3(27.96, 5.2, wz), Vector3(0.08, 1.4, 1.6), m_sch_dark, false)
	# Красная вывеска SCHOOL над входом
	_add_box(Vector3(27.85, 3.25, 32.0), Vector3(0.14, 0.55, 2.6), _make_mat(Color(0.95, 0.12, 0.12), 0.2, Color(1.0, 0.12, 0.12), 3.0), false)
	var sch_light := OmniLight3D.new()
	sch_light.position = Vector3(26.8, 3.0, 32.0)
	sch_light.light_color = Color(1.0, 0.22, 0.18)
	sch_light.light_energy = 1.8
	sch_light.omni_range = 10.0
	add_child(sch_light)

func toggle_front_door() -> void:
	if front_door_hinge == null:
		return
	front_door_open = not front_door_open
	var tw := create_tween()
	tw.tween_property(front_door_hinge, "rotation:y", deg_to_rad(-95.0) if front_door_open else 0.0, 0.28)

func is_near_school_door(pos: Vector3) -> bool:
	return pos.y < 2.0 and Vector2(pos.x - school_door_pos.x, pos.z - school_door_pos.z).length() < 2.8

func get_school_return_pos() -> Vector3:
	return Vector3(26.2, 0.15, 32.0)

func is_near_front_door(pos: Vector3) -> bool:
	return pos.y < 2.0 and Vector2(pos.x - front_door_pos.x, pos.z - front_door_pos.z).length() < 2.2

func get_door_spawn_pos() -> Vector3:
	return Vector3(1.5, 0.1, 3.7)
