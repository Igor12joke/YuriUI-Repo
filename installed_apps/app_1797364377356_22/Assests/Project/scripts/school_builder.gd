extends Node3D

signal killer_caught
signal killer_clash_started(yuriko: CharacterBody3D)

var YurikoScript = preload("res://scripts/yuriko_ai.gd")

var door_pos := Vector3(0.0, 1.15, 11.85)
var flicker_lights := []
var lockers := []
var flicker_timer := 0.0

var killer_node: CharacterBody3D = null
var killer_room_name := ""
var player_node: Node3D = null

func _ready() -> void:
	randomize()
	player_node = get_parent().get_node_or_null("Player")
	_build_school()
	_build_lighting()

func _process(delta: float) -> void:
	flicker_timer += delta
	for idx in range(flicker_lights.size()):
		var fl: OmniLight3D = flicker_lights[idx]
		var s := sin(flicker_timer * (17.0 + idx * 5.0)) * sin(flicker_timer * (6.3 + idx * 2.1))
		fl.light_energy = 0.12 if s > 0.58 else 0.95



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

func _wall_door(axis: String, fixed_c: float, s: float, e: float, y_base: float, h: float, ds: float, de: float, dh: float, thick: float, mat: Material) -> void:
	if ds > s:
		var l := ds - s
		var c := s + l * 0.5
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + h * 0.5, c), Vector3(thick, h, l), mat)
		else:
			_add_box(Vector3(c, y_base + h * 0.5, fixed_c), Vector3(l, h, thick), mat)
	if e > de:
		var l := e - de
		var c := de + l * 0.5
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + h * 0.5, c), Vector3(thick, h, l), mat)
		else:
			_add_box(Vector3(c, y_base + h * 0.5, fixed_c), Vector3(l, h, thick), mat)
	var th := h - dh
	if th > 0.05:
		var dw := de - ds
		var dc := ds + dw * 0.5
		if axis == "x":
			_add_box(Vector3(fixed_c, y_base + dh + th * 0.5, dc), Vector3(thick, th, dw), mat)
		else:
			_add_box(Vector3(dc, y_base + dh + th * 0.5, fixed_c), Vector3(dw, th, thick), mat)

func _build_classroom(cx: float, cz: float, y_base: float, dir_z: float, m_wood: Material, m_dark: Material, m_board: Material) -> Vector3:
	# dir_z = -1 (доска у северной стены кабинета) или +1 (у южной)
	var board_z := cz + dir_z * 2.65
	var desk_z := cz + dir_z * 1.65
	_add_box(Vector3(cx, y_base + 1.7, board_z), Vector3(3.4, 1.3, 0.06), m_board, false)
	# Учительский стол (возвращаем позицию верха стола, чтобы посадить туда убийцу!)
	_add_box(Vector3(cx, y_base + 0.38, desk_z), Vector3(1.6, 0.76, 0.8), m_wood)

	# Парты учеников (2x2)
	for r in range(2):
		for c in range(2):
			var px := cx - 1.1 + c * 2.2
			var pz := cz - dir_z * (0.2 + r * 1.5)
			_add_box(Vector3(px, y_base + 0.37, pz), Vector3(1.15, 0.74, 0.62), m_wood)
			_add_box(Vector3(px, y_base + 0.23, pz - dir_z * 0.52), Vector3(0.45, 0.46, 0.45), m_dark)

	return Vector3(cx, y_base + 0.76, desk_z)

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

func _find_anim_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for ch in node.get_children():
		var res := _find_anim_player(ch)
		if res != null:
			return res
	return null

func _load_glb_smart(exact_paths: Array, keyword: String) -> Node3D:
	for p in exact_paths:
		if ResourceLoader.exists(p):
			var res = load(p)
			if res is PackedScene:
				print("LOADED_RES: ", p)
				return res.instantiate()
	for folder in ["res://assets", "res://", OS.get_environment("HOME").path_join("Downloads")]:
		var da := DirAccess.open(folder)
		if da != null:
			da.list_dir_begin()
			var fn := da.get_next()
			while fn != "":
				if not da.current_is_dir() and fn.to_lower().ends_with(".glb") and keyword in fn.to_lower():
					var full: String = folder.path_join(fn)
					if ResourceLoader.exists(full):
						var r = load(full)
						if r is PackedScene:
							print("LOADED_SCAN_RES: ", full)
							return r.instantiate()
					var gltf := GLTFDocument.new()
					var state := GLTFState.new()
					var abs_path: String = ProjectSettings.globalize_path(full) if full.begins_with("res://") else full
					if gltf.append_from_file(abs_path, state) == OK:
						print("LOADED_GLTF_RUNTIME: ", full)
						return gltf.generate_scene(state) as Node3D
				fn = da.get_next()
	print("FALLBACK_USED_FOR: ", keyword)
	return null

func _spawn_killer_on_desk(desk_top: Vector3, facing_dir_z: float) -> void:
	var y_inst := _load_glb_smart(["res://assets/Yuriko.glb", "res://Yuriko.glb"], "yuriko")
	var s_inst := _load_glb_smart(["res://assets/Blood_Chainsaw.glb", "res://Blood_Chainsaw.glb"], "chainsaw")
	killer_node = YurikoScript.new()
	killer_node.setup(desk_top, facing_dir_z, player_node, y_inst, s_inst)
	killer_node.player_caught.connect(_on_killer_caught)
	killer_node.clash_started.connect(func(y): emit_signal("killer_clash_started", y))
	add_child(killer_node)

func _on_killer_caught() -> void:
	if player_node != null and is_instance_valid(player_node):
		player_node.global_position = get_spawn_pos()
		player_node.velocity = Vector3.ZERO
	if killer_node != null and is_instance_valid(killer_node):
		killer_node.reset_to_desk()
	emit_signal("killer_caught")

func _build_school() -> void:
	var m_floor := _make_mat(Color(0.18, 0.22, 0.23), 0.35)
	var m_wall_low := _make_mat(Color(0.36, 0.44, 0.42))
	var m_wall_top := _make_mat(Color(0.56, 0.58, 0.57))
	var m_ceil := _make_mat(Color(0.45, 0.47, 0.48))
	var m_locker := _make_mat(Color(0.16, 0.24, 0.32), 0.4)
	var m_wood := _make_mat(Color(0.40, 0.28, 0.16))
	var m_dark := _make_mat(Color(0.12, 0.13, 0.16))
	var m_board := _make_mat(Color(0.08, 0.20, 0.13))
	var m_rail := _make_mat(Color(0.22, 0.24, 0.26), 0.3)
	var m_glass := _make_mat(Color(0.35, 0.55, 0.85), 0.1, Color.BLACK, 0.0, 0.25)

	# === ЗДАНИЕ: X[-12..12], Z[-14..12] ===
	# Пол 1-го этажа
	_add_box(Vector3(0, -0.1, -1.0), Vector3(24.2, 0.2, 26.2), m_floor)

	# Внешние стены 1-го этажа
	_add_box(Vector3(-12.0, 1.7, -1.0), Vector3(0.2, 3.4, 26.0), m_wall_top)
	_add_box(Vector3( 12.0, 1.7, -1.0), Vector3(0.2, 3.4, 26.0), m_wall_top)
	_add_box(Vector3(0, 1.7, -14.0), Vector3(24.2, 3.4, 0.2), m_wall_top)
	_add_box(Vector3(0, 1.7,  12.0), Vector3(24.2, 3.4, 0.2), m_wall_top)

	# === 5 ХОЛЛОВ: ===
	# Холл 1: Главный входной вестибюль (Z: 6..12, X: -5..5)
	# Холл 2: Центральный коридор 1-го этажа (Z: -6..6, X: -2.6..2.6)
	# Холл 3: Западный холл 1-го этажа (Z: -8..-4, X: -12..-2.6)
	# Холл 4: Восточный холл 1-го этажа (Z: -8..-4, X: 2.6..12)
	# Холл 5: Верхний холл / Коридор 2-го этажа (Z: -14..12)

	# Стены вестибюля (Холл 1) и центрального коридора (Холл 2)
	_wall_door("x", -2.6, -4.0, 6.0, 0.0, 3.4, -0.8, 0.8, 2.3, 0.2, m_wall_low) # дверь в Кабинет 1
	_wall_door("x",  2.6, -4.0, 6.0, 0.0, 3.4, -0.8, 0.8, 2.3, 0.2, m_wall_low) # дверь в Кабинет 2

	# Проходы из Холла 2 в Западный (Холл 3) и Восточный (Холл 4) холлы (Z: -8..-4 без стен!)
	# Перегородки кабинетов 1 и 2 (Z = -4 и Z = 6)
	_add_box(Vector3(-7.3, 1.7, -4.0), Vector3(9.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3(-7.3, 1.7,  6.0), Vector3(9.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3( 7.3, 1.7, -4.0), Vector3(9.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3( 7.3, 1.7,  6.0), Vector3(9.4, 3.4, 0.2), m_wall_top)

	# Перегородки северных кабинетов 3 и 4 (Z = -8, с дверями из Холлов 3 и 4!)
	_wall_door("z", -8.0, -12.0, -2.6, 0.0, 3.4, -8.2, -6.6, 2.3, 0.2, m_wall_low) # дверь в Кабинет 3
	_wall_door("z", -8.0,   2.6, 12.0, 0.0, 3.4,  6.6,  8.2, 2.3, 0.2, m_wall_low) # дверь в Кабинет 4
	_add_box(Vector3(-2.6, 1.7, -11.0), Vector3(0.2, 3.4, 6.0), m_wall_top)
	_add_box(Vector3( 2.6, 1.7, -11.0), Vector3(0.2, 3.4, 6.0), m_wall_top)

	# Выходная дверь (Холл 1) + EXIT
	_add_box(Vector3(0.0, 1.15, 11.88), Vector3(1.8, 2.3, 0.08), m_wood, false)
	_add_box(Vector3(0.0, 2.55, 11.85), Vector3(0.75, 0.24, 0.06), _make_mat(Color(0.9, 0.1, 0.1), 0.2, Color(1.0, 0.1, 0.1), 2.8), false)

	# Рабочие шкафчики в Холле 2 (1 этаж)
	for i in range(4):
		var lz := 4.8 - i * 1.15
		_build_locker(Vector3(-2.22, 0.0, lz),  1.0, m_locker)
		_build_locker(Vector3( 2.22, 0.0, lz), -1.0, m_locker)

	# === ЛЕСТНИЦА НА 2-Й ЭТАЖ (в центре, Z: -5.8 .. -11.4, Y: 0 .. 3.6) ===
	var m_tread := _make_mat(Color(0.11, 0.13, 0.15), 0.55)
	var steps := 18
	var z_start := -5.8
	var run := 5.6
	var rise := 3.6
	var step_d := run / steps
	var step_h := rise / steps
	for i in range(steps):
		var top_y := (i + 1) * step_h
		var cz := z_start - (i + 0.5) * step_d
		_add_box(Vector3(0.0, (top_y - step_h * 0.5) * 0.5, cz), Vector3(4.18, maxf(0.05, top_y - step_h * 0.5), step_d), m_floor, false)
		_add_box(Vector3(0.0, top_y - 0.025, cz), Vector3(4.20, 0.05, step_d), m_tread, false)

	# Гладкая наклонная коллизия лестницы (чтобы и Макс, и Юрико бегали без зацепов)
	var ramp_len := sqrt(run * run + rise * rise)
	var ramp_ang := atan2(rise, run)
	var ramp_sb := StaticBody3D.new()
	var ramp_cs := CollisionShape3D.new()
	var ramp_box := BoxShape3D.new()
	ramp_box.size = Vector3(4.2, 0.24, ramp_len)
	ramp_cs.shape = ramp_box
	ramp_sb.position = Vector3(0.0, rise * 0.5 - 0.12, z_start - run * 0.5)
	ramp_sb.rotation.x = ramp_ang
	ramp_sb.add_child(ramp_cs)
	add_child(ramp_sb)

	# Нормальные наклонные перила (по центру и по бокам) + стойки
	for rx in [-2.06, 0.0, 2.06]:
		var rail_bar := _add_box(Vector3(rx, rise * 0.5 + 0.88, z_start - run * 0.5), Vector3(0.08, 0.08, ramp_len + 0.15), m_rail, false)
		rail_bar.rotation.x = ramp_ang
		for p_idx in range(4):
			var pt := float(p_idx) / 3.0
			var py := pt * rise
			var pz := z_start - pt * run
			_add_box(Vector3(rx, py + 0.44, pz), Vector3(0.07, 0.88, 0.07), m_rail, false)

	# === ПЕРЕКРЫТИЕ 2-ГО ЭТАЖА (Y: 3.4..3.6) С ПРОЁМОМ ТОЛЬКО НАД ЛЕСТНИЦЕЙ (X[-2.2..2.2], Z[-11.5..-5.6]) ===
	_add_box(Vector3(-7.1, 3.5, -1.0), Vector3(9.8, 0.2, 26.0), m_floor)    # Левая половина (X: -12..-2.2)
	_add_box(Vector3( 7.1, 3.5, -1.0), Vector3(9.8, 0.2, 26.0), m_floor)    # Правая половина (X: 2.2..12)
	_add_box(Vector3(0.0, 3.5, 3.2), Vector3(4.4, 0.2, 17.6), m_floor)      # Южнее проёма (Z: -5.6..12)
	_add_box(Vector3(0.0, 3.5, -12.75), Vector3(4.4, 0.2, 2.5), m_floor)    # Северная площадка (Z: -14..-11.5)

	# Перила на 2-м этаже (только слева, справа и на южном краю проёма — север открыт для выхода с лестницы!)
	_add_box(Vector3(-2.15, 4.05, -8.55), Vector3(0.10, 0.9, 5.9), m_rail)
	_add_box(Vector3( 2.15, 4.05, -8.55), Vector3(0.10, 0.9, 5.9), m_rail)
	_add_box(Vector3(0.0,   4.05, -5.60), Vector3(4.40, 0.9, 0.10), m_rail)

	# === 2-Й ЭТАЖ (ХОЛЛ 5 + КАБИНЕТЫ 5 и 6, Y: 3.6 .. 7.0) ===
	_add_box(Vector3(-12.0, 5.3, -1.0), Vector3(0.2, 3.4, 26.0), m_wall_top)
	_add_box(Vector3( 12.0, 5.3, -1.0), Vector3(0.2, 3.4, 26.0), m_wall_top)
	_add_box(Vector3(0, 5.3, -14.0), Vector3(24.2, 3.4, 0.2), m_wall_top)
	_add_box(Vector3(-7.0, 5.3, 12.0), Vector3(10.2, 3.4, 0.2), m_wall_top)
	_add_box(Vector3( 7.0, 5.3, 12.0), Vector3(10.2, 3.4, 0.2), m_wall_top)
	_add_box(Vector3(0.0, 4.1, 12.0), Vector3(3.8, 1.0, 0.2), m_wall_low)
	_add_box(Vector3(0.0, 6.6, 12.0), Vector3(3.8, 0.8, 0.2), m_wall_top)
	_add_box(Vector3(0.0, 5.4, 12.0), Vector3(3.8, 1.6, 0.04), m_glass, false)
	_add_box(Vector3(0, 7.1, -1.0), Vector3(24.2, 0.2, 26.2), m_ceil)

	# Коридор 2-го этажа (Холл 5: X=-4.6 и +4.6, Z:-5.6..12) -> остаётся проход вокруг лестничного проёма!
	_wall_door("x", -4.6, -5.0, 12.0, 3.6, 3.4, 0.2, 1.8, 2.3, 0.2, m_wall_low) # Кабинет 5
	_wall_door("x",  4.6, -5.0, 12.0, 3.6, 3.4, 0.2, 1.8, 2.3, 0.2, m_wall_low) # Кабинет 6
	_add_box(Vector3(-8.3, 5.3, -5.0), Vector3(7.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3(-8.3, 5.3,  6.0), Vector3(7.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3( 8.3, 5.3, -5.0), Vector3(7.4, 3.4, 0.2), m_wall_top)
	_add_box(Vector3( 8.3, 5.3,  6.0), Vector3(7.4, 3.4, 0.2), m_wall_top)

	# Рабочие шкафчики в Холле 5 (2 этаж)
	for i in range(4):
		var lz := 9.2 - i * 1.15
		_build_locker(Vector3(-4.22, 3.6, lz),  1.0, m_locker)
		_build_locker(Vector3( 4.22, 3.6, lz), -1.0, m_locker)

	# === СТРОИМ ВСЕ 6 КАБИНЕТОВ И СОБИРАЕМ УЧИТЕЛЬСКИЕ СТОЛЫ ===
	var desk_spots := [
		{"pos": _build_classroom(-7.3,  1.0, 0.0,  1.0, m_wood, m_dark, m_board), "dir": -1.0, "name": "Кабинет 1 (1 этаж)"},
		{"pos": _build_classroom( 7.3,  1.0, 0.0,  1.0, m_wood, m_dark, m_board), "dir": -1.0, "name": "Кабинет 2 (1 этаж)"},
		{"pos": _build_classroom(-7.3, -11.0, 0.0, -1.0, m_wood, m_dark, m_board), "dir":  1.0, "name": "Кабинет 3 (1 этаж)"},
		{"pos": _build_classroom( 7.3, -11.0, 0.0, -1.0, m_wood, m_dark, m_board), "dir":  1.0, "name": "Кабинет 4 (1 этаж)"},
		{"pos": _build_classroom(-8.3,  0.5, 3.6,  1.0, m_wood, m_dark, m_board), "dir": -1.0, "name": "Кабинет 5 (2 этаж)"},
		{"pos": _build_classroom( 8.3,  0.5, 3.6,  1.0, m_wood, m_dark, m_board), "dir": -1.0, "name": "Кабинет 6 (2 этаж)"},
	]

	# Спавним убийцу с бензопилой на столе в 1 РАНДОМНОМ кабинете!
	var chosen = desk_spots[randi() % desk_spots.size()]
	killer_room_name = chosen["name"]
	_spawn_killer_on_desk(chosen["pos"], chosen["dir"])

func _build_lighting() -> void:
	var lights := [
		[Vector3(0.0, 3.15, 9.0), Color(0.60, 0.78, 0.90), 0.75, 9.0, false],
		[Vector3(0.0, 3.15, 0.5), Color(0.65, 0.85, 0.88), 0.85, 9.0, true],
		[Vector3(-7.0, 3.15, -6.0), Color(0.60, 0.78, 0.90), 0.70, 9.0, false],
		[Vector3( 7.0, 3.15, -6.0), Color(0.60, 0.78, 0.90), 0.70, 9.0, false],
		[Vector3(0.0, 5.20, -9.5), Color(0.55, 0.72, 0.95), 0.80, 11.0, false],
		[Vector3(-7.3, 3.15, 1.0), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
		[Vector3( 7.3, 3.15, 1.0), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
		[Vector3(-7.3, 3.15, -11.0), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
		[Vector3( 7.3, 3.15, -11.0), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
		# 2-й этаж
		[Vector3(0.0, 6.75, 7.5), Color(0.58, 0.76, 0.92), 0.75, 10.0, true],
		[Vector3(0.0, 6.75, -1.5), Color(0.62, 0.82, 0.88), 0.75, 9.5, false],
		[Vector3(-8.3, 6.75, 0.5), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
		[Vector3( 8.3, 6.75, 0.5), Color(0.65, 0.82, 0.78), 0.65, 9.0, false],
	]
	for l in lights:
		var omni := OmniLight3D.new()
		omni.position = l[0]
		omni.light_color = l[1]
		omni.light_energy = l[2]
		omni.omni_range = l[3]
		omni.shadow_enabled = true
		add_child(omni)
		if l[4]:
			flicker_lights.append(omni)
		_add_box(l[0] + Vector3(0, 0.18, 0), Vector3(0.75, 0.07, 0.22), _make_mat(l[1], 0.2, l[1], 1.4), false)

	# Кровавые следы и атмосфера коридора
	var m_blood_floor := _make_mat(Color(0.32, 0.02, 0.02), 0.25)
	for bs in [
		[Vector3(-0.6, 0.006, 2.8), Vector3(0.75, 0.01, 0.9)],
		[Vector3( 0.8, 0.006, -1.5), Vector3(0.55, 0.01, 0.6)],
		[Vector3(-0.3, 0.006, -4.8), Vector3(0.95, 0.01, 0.8)],
		[Vector3( 1.2, 3.606, 4.2), Vector3(0.85, 0.01, 0.7)],
		[Vector3(-1.4, 3.606, -2.2), Vector3(0.65, 0.01, 0.9)],
	]:
		_add_box(bs[0], bs[1], m_blood_floor, false)

	var exit_light := OmniLight3D.new()
	exit_light.position = Vector3(0.0, 2.55, 11.5)
	exit_light.light_color = Color(1.0, 0.15, 0.12)
	exit_light.light_energy = 1.1
	exit_light.omni_range = 5.0
	add_child(exit_light)

func is_near_exit_door(pos: Vector3) -> bool:
	return pos.y < 2.0 and Vector2(pos.x - door_pos.x, pos.z - door_pos.z).length() < 2.4

func get_spawn_pos() -> Vector3:
	return Vector3(0.0, 0.1, 10.2)

func _build_locker(base_pos: Vector3, face_x: float, mat: Material) -> void:
	# Полый шкафчик с дверцей на петле и смотровой прорезью на уровне глаз
	var w := 0.62
	var h := 2.15
	var d := 0.96
	var t := 0.05
	var y0 := base_pos.y
	# Задняя стенка, боковые стенки, верх и низ
	_add_box(Vector3(base_pos.x - face_x * (w * 0.5 - t * 0.5), y0 + h * 0.5, base_pos.z), Vector3(t, h, d), mat)
	_add_box(Vector3(base_pos.x, y0 + h * 0.5, base_pos.z - d * 0.5 + t * 0.5), Vector3(w, h, t), mat)
	_add_box(Vector3(base_pos.x, y0 + h * 0.5, base_pos.z + d * 0.5 - t * 0.5), Vector3(w, h, t), mat)
	_add_box(Vector3(base_pos.x, y0 + h - t * 0.5, base_pos.z), Vector3(w, t, d), mat)

	# Петля дверцы
	var hinge := Node3D.new()
	hinge.position = Vector3(base_pos.x + face_x * (w * 0.5 - t * 0.5), y0, base_pos.z - d * 0.5 + t)
	add_child(hinge)

	# Дверца (с прорезью на уровне глаз Y=1.42..1.58 чтобы выглядывать наружу!)
	var door_w := d - t * 2.0
	_add_box(Vector3(0.0, 0.70, door_w * 0.5), Vector3(0.04, 1.40, door_w), mat, false, hinge)
	_add_box(Vector3(0.0, 1.88, door_w * 0.5), Vector3(0.04, 0.52, door_w), mat, false, hinge)
	# Тёмная ручка
	_add_box(Vector3(face_x * 0.03, 1.05, door_w - 0.12), Vector3(0.03, 0.14, 0.04), _make_mat(Color(0.08, 0.08, 0.10)), false, hinge)

	var look_yaw := -PI * 0.5 if face_x > 0.0 else PI * 0.5
	lockers.append({
		"pos": Vector3(base_pos.x, y0 + 1.0, base_pos.z),
		"inside_pos": Vector3(base_pos.x, y0 + 0.05, base_pos.z),
		"exit_pos": Vector3(base_pos.x + face_x * 0.85, y0 + 0.05, base_pos.z),
		"look_yaw": look_yaw,
		"hinge": hinge,
		"face_x": face_x,
		"open": false,
	})

func is_near_locker(pos: Vector3) -> int:
	var best_idx := -1
	var best_d := 2.45
	for i in range(lockers.size()):
		var lp: Vector3 = lockers[i]["pos"]
		if absf(lp.y - (pos.y + 1.0)) > 1.8:
			continue
		var d := Vector2(lp.x - pos.x, lp.z - pos.z).length()
		if d < best_d:
			best_d = d
			best_idx = i
	return best_idx

func set_locker_door(idx: int, open_it: bool) -> void:
	if idx < 0 or idx >= lockers.size():
		return
	var l: Dictionary = lockers[idx]
	l["open"] = open_it
	var hinge: Node3D = l["hinge"]
	var target_rot := (1.45 * float(l["face_x"])) if open_it else 0.0
	var tw := create_tween()
	tw.tween_property(hinge, "rotation:y", target_rot, 0.22)
