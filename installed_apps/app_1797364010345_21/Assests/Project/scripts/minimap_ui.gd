extends Control

var player_node: CharacterBody3D = null
var in_school := false
var current_world: Node3D = null

var map_rect: Control
var stealth_bar: ColorRect
var danger_bar: ColorRect
var floor_label: Label
var pulse_t := 0.0

const MAP_W := 232.0
const MAP_H := 148.0
var scale_px := 11.5 # пикселей на метр

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	offset_left = 22.0
	offset_top = -182.0
	offset_right = 22.0 + MAP_W + 8.0
	offset_bottom = -16.0

	# Внешняя рамка в стиле GTA 5
	var outer := Panel.new()
	outer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	outer.position = Vector2.ZERO
	outer.size = Vector2(MAP_W + 8.0, MAP_H + 20.0)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.03, 0.04, 0.06, 0.88)
	sb.border_color = Color(0.75, 0.78, 0.84, 0.45)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(3)
	outer.add_theme_stylebox_override("panel", sb)
	add_child(outer)

	map_rect = Control.new()
	map_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map_rect.clip_contents = true
	map_rect.position = Vector2(4.0, 4.0)
	map_rect.size = Vector2(MAP_W, MAP_H)
	map_rect.draw.connect(_on_map_draw)
	outer.add_child(map_rect)

	floor_label = Label.new()
	floor_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	floor_label.position = Vector2(8.0, 6.0)
	floor_label.add_theme_font_size_override("font_size", 11)
	floor_label.add_theme_color_override("font_color", Color(0.85, 0.90, 0.96, 0.82))
	floor_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	floor_label.add_theme_constant_override("shadow_offset_x", 1)
	floor_label.add_theme_constant_override("shadow_offset_y", 1)
	outer.add_child(floor_label)

	# Полоски под радаром как в GTA 5 (Скрытность/Стамина + Опасность)
	var bar_y := MAP_H + 8.0
	var half_w := (MAP_W - 4.0) * 0.5

	var bg1 := ColorRect.new()
	bg1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg1.color = Color(0.12, 0.16, 0.14, 0.85)
	bg1.position = Vector2(4.0, bar_y)
	bg1.size = Vector2(half_w, 7.0)
	outer.add_child(bg1)

	stealth_bar = ColorRect.new()
	stealth_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stealth_bar.color = Color(0.28, 0.82, 0.45, 0.95)
	stealth_bar.position = Vector2(4.0, bar_y)
	stealth_bar.size = Vector2(half_w, 7.0)
	outer.add_child(stealth_bar)

	var bg2 := ColorRect.new()
	bg2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg2.color = Color(0.18, 0.10, 0.10, 0.85)
	bg2.position = Vector2(4.0 + half_w + 4.0, bar_y)
	bg2.size = Vector2(half_w, 7.0)
	outer.add_child(bg2)

	danger_bar = ColorRect.new()
	danger_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	danger_bar.color = Color(0.92, 0.22, 0.22, 0.95)
	danger_bar.position = Vector2(4.0 + half_w + 4.0, bar_y)
	danger_bar.size = Vector2(0.0, 7.0)
	outer.add_child(danger_bar)

func _process(delta: float) -> void:
	pulse_t += delta
	if not visible or player_node == null or not is_instance_valid(player_node):
		return

	var half_w := (MAP_W - 4.0) * 0.5
	# Полоска скрытности/выносливости
	var is_crouch: bool = bool(player_node.get("is_crouching"))
	var in_lock: bool = bool(player_node.get("in_locker"))
	var st_val := 1.0 if in_lock else (0.95 if is_crouch else (0.55 if Input.is_action_pressed("sprint") else 0.80))
	stealth_bar.size.x = lerpf(stealth_bar.size.x, half_w * st_val, minf(1.0, delta * 10.0))
	if in_lock:
		stealth_bar.color = Color(0.25, 0.85, 0.95, 0.95)
	elif is_crouch:
		stealth_bar.color = Color(0.32, 0.90, 0.50, 0.95)
	else:
		stealth_bar.color = Color(0.26, 0.72, 0.42, 0.90)

	# Полоска опасности (близость Юрико)
	var danger := 0.0
	if in_school and current_world != null and is_instance_valid(current_world):
		var killer: Node3D = current_world.get("killer_node")
		if killer != null and is_instance_valid(killer):
			var d := killer.global_position.distance_to(player_node.global_position)
			var k_state := int(killer.get("state"))
			if k_state == 4: # CHASING
				danger = clampf(1.0 - d / 18.0, 0.35, 1.0)
			else:
				danger = clampf(1.0 - d / 14.0, 0.0, 0.75)
	danger_bar.size.x = lerpf(danger_bar.size.x, half_w * danger, minf(1.0, delta * 8.0))

	var on_street := (not in_school) and (player_node.global_position.z > 5.2 or absf(player_node.global_position.x) > 5.3)
	scale_px = 5.2 if on_street else 11.5
	if in_school:
		floor_label.text = "ШКОЛА %dЭ" % (2 if player_node.global_position.y >= 2.2 else 1)
	elif on_street:
		floor_label.text = "ГОРОД"
	else:
		floor_label.text = "ДОМ %dЭ" % (2 if player_node.global_position.y >= 2.0 else 1)

	map_rect.queue_redraw()

func _world_to_map(wx: float, wz: float, px: float, pz: float, yaw: float) -> Vector2:
	# Вращаем мир вокруг игрока так, чтобы направление взгляда игрока всегда смотрело вверх (-Y на экране)
	# В Godot при yaw = 0 камера смотрит в -Z. Вектор вперёд = (-sin(yaw), -cos(yaw))
	var dx := wx - px
	var dz := wz - pz
	var c := cos(yaw)
	var s := sin(yaw)
	var rx := dx * c - dz * s
	var rz := dx * s + dz * c
	var center := Vector2(MAP_W * 0.5, MAP_H * 0.58)
	return center + Vector2(rx * scale_px, rz * scale_px)

func _draw_world_poly(pts_xz: Array, col: Color, px: float, pz: float, yaw: float) -> void:
	var pts := PackedVector2Array()
	for p in pts_xz:
		pts.append(_world_to_map(p.x, p.y, px, pz, yaw))
	map_rect.draw_colored_polygon(pts, col)

func _draw_world_box(x0: float, z0: float, x1: float, z1: float, col: Color, px: float, pz: float, yaw: float) -> void:
	_draw_world_poly([Vector2(x0, z0), Vector2(x1, z0), Vector2(x1, z1), Vector2(x0, z1)], col, px, pz, yaw)

func _draw_world_line(x0: float, z0: float, x1: float, z1: float, col: Color, w: float, px: float, pz: float, yaw: float) -> void:
	var a := _world_to_map(x0, z0, px, pz, yaw)
	var b := _world_to_map(x1, z1, px, pz, yaw)
	map_rect.draw_line(a, b, col, w, true)

func _on_map_draw() -> void:
	if player_node == null or not is_instance_valid(player_node):
		return

	var px := player_node.global_position.x
	var py := player_node.global_position.y
	var pz := player_node.global_position.z
	var yaw: float = float(player_node.get("cam_yaw"))

	var c_bg := Color(0.06, 0.08, 0.11, 1.0)
	var c_floor := Color(0.16, 0.20, 0.25, 1.0)
	var c_hall := Color(0.21, 0.25, 0.31, 1.0)
	var c_wall := Color(0.55, 0.62, 0.70, 0.95)
	var c_stair := Color(0.32, 0.36, 0.42, 1.0)

	map_rect.draw_rect(Rect2(Vector2.ZERO, Vector2(MAP_W, MAP_H)), c_bg)

	if not in_school:
		# === МИНИ-ГОРОД + ДОМ ===
		_draw_world_box(-23.0, 10.0, 30.0, 17.0, Color(0.11, 0.13, 0.16), px, pz, yaw)
		_draw_world_box(18.0, 10.0, 25.0, 44.0, Color(0.11, 0.13, 0.16), px, pz, yaw)
		_draw_world_box(28.0, 23.0, 42.0, 41.0, Color(0.24, 0.14, 0.16), px, pz, yaw)
		_draw_world_line(28.0, 23.0, 42.0, 23.0, c_wall, 1.5, px, pz, yaw)
		_draw_world_line(28.0, 41.0, 42.0, 41.0, c_wall, 1.5, px, pz, yaw)
		_draw_world_line(28.0, 23.0, 28.0, 41.0, c_wall, 1.5, px, pz, yaw)
		_draw_world_line(42.0, 23.0, 42.0, 41.0, c_wall, 1.5, px, pz, yaw)
		# Маркер миссии (Ночная школа) + индикатор на краю радара
		var sch_pt := _world_to_map(27.8, 32.0, px, pz, yaw)
		map_rect.draw_circle(sch_pt, 5.0, Color(1.0, 0.22, 0.22, 0.95))
		var c_ctr_h := Vector2(MAP_W * 0.5, MAP_H * 0.58)
		if sch_pt.x < 6 or sch_pt.x > MAP_W - 6 or sch_pt.y < 6 or sch_pt.y > MAP_H - 6:
			var dir_s := (sch_pt - c_ctr_h).normalized()
			var edge_s := c_ctr_h + dir_s * minf(MAP_W * 0.43, MAP_H * 0.43)
			map_rect.draw_circle(edge_s, 4.2, Color(1.0, 0.22, 0.22, 0.92))
		if py < 2.0:
			_draw_world_box(-5.0, -5.0, 5.0, 5.0, c_floor, px, pz, yaw)
			# Лестница
			_draw_world_box(3.4, -0.4, 4.8, 3.6, c_stair, px, pz, yaw)
			for s in range(6):
				var sz := lerpf(-0.2, 3.4, float(s) / 5.0)
				_draw_world_line(3.45, sz, 4.75, sz, c_wall, 1.0, px, pz, yaw)
			# Стены 1-го этажа
			_draw_world_line(-5.0, -5.0, 5.0, -5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line(-5.0,  5.0, 5.0,  5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line(-5.0, -5.0, -5.0, 5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line( 5.0, -5.0,  5.0, 5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line(0.0, -5.0, 0.0, 1.8, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(0.0, 3.2, 0.0, 5.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-5.0, 0.0, -3.2, 0.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-1.8, 0.0,  1.0, 0.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 2.4, 0.0,  5.0, 0.0, c_wall, 1.5, px, pz, yaw)
			# Входная дверь
			var d_pt := _world_to_map(1.5, 4.9, px, pz, yaw)
			map_rect.draw_circle(d_pt, 4.0, Color(0.95, 0.55, 0.15))
		else:
			_draw_world_box(-5.0, -5.0, 5.0, 5.0, c_floor, px, pz, yaw)
			_draw_world_box(3.3, -0.5, 5.0, 3.7, c_stair, px, pz, yaw)
			_draw_world_line(-5.0, -5.0, 5.0, -5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line(-5.0,  5.0, 5.0,  5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line(-5.0, -5.0, -5.0, 5.0, c_wall, 2.0, px, pz, yaw)
			_draw_world_line( 5.0, -5.0,  5.0, 5.0, c_wall, 2.0, px, pz, yaw)
			# ПК
			var pc_pt := _world_to_map(-1.55, 4.35, px, pz, yaw)
			map_rect.draw_rect(Rect2(pc_pt - Vector2(4, 3), Vector2(8, 6)), Color(0.25, 0.78, 1.0))
	else:
		# === НОЧНАЯ ШКОЛА ===
		var floor2 := py >= 2.2
		_draw_world_box(-12.0, -14.0, 12.0, 12.0, c_floor, px, pz, yaw)
		if not floor2:
			# Коридоры 1 этажа
			_draw_world_box(-5.0, 6.0, 5.0, 12.0, c_hall, px, pz, yaw)
			_draw_world_box(-2.6, -6.0, 2.6, 6.0, c_hall, px, pz, yaw)
			_draw_world_box(-12.0, -8.0, -2.6, -4.0, c_hall, px, pz, yaw)
			_draw_world_box(2.6, -8.0, 12.0, -4.0, c_hall, px, pz, yaw)
			# Лестница
			_draw_world_box(-2.1, -11.4, 2.1, -5.8, c_stair, px, pz, yaw)
			for s in range(7):
				var sz := lerpf(-5.9, -11.2, float(s) / 6.0)
				_draw_world_line(-2.0, sz, 2.0, sz, c_wall, 1.0, px, pz, yaw)
			# Внутренние стены 1F
			_draw_world_line(-2.6, -4.0, -2.6, -0.8, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-2.6,  0.8, -2.6,  6.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 2.6, -4.0,  2.6, -0.8, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 2.6,  0.8,  2.6,  6.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-12.0, -4.0, -2.6, -4.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(  2.6, -4.0, 12.0, -4.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-12.0,  6.0, -2.6,  6.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(  2.6,  6.0, 12.0,  6.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-2.6, -14.0, -2.6, -8.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 2.6, -14.0,  2.6, -8.0, c_wall, 1.5, px, pz, yaw)
			# Маркер EXIT
			var ex_pt := _world_to_map(0.0, 11.8, px, pz, yaw)
			map_rect.draw_circle(ex_pt, 4.5, Color(0.20, 0.95, 0.45))
			# Стрелка на край радара, если EXIT далеко
			var c_ctr := Vector2(MAP_W * 0.5, MAP_H * 0.58)
			if ex_pt.x < 6 or ex_pt.x > MAP_W - 6 or ex_pt.y < 6 or ex_pt.y > MAP_H - 6:
				var dir_ex := (ex_pt - c_ctr).normalized()
				var edge_pt := c_ctr + dir_ex * minf(MAP_W * 0.44, MAP_H * 0.44)
				map_rect.draw_circle(edge_pt, 3.5, Color(0.20, 0.95, 0.45, 0.85))
		else:
			# 2-й этаж
			_draw_world_box(-4.6, -5.0, 4.6, 12.0, c_hall, px, pz, yaw)
			_draw_world_box(-2.2, -11.5, 2.2, -5.6, c_stair, px, pz, yaw)
			_draw_world_line(-4.6, -5.0, -4.6, 0.2, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-4.6,  1.8, -4.6, 12.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 4.6, -5.0,  4.6, 0.2, c_wall, 1.5, px, pz, yaw)
			_draw_world_line( 4.6,  1.8,  4.6, 12.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-12.0, -5.0, -4.6, -5.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(  4.6, -5.0, 12.0, -5.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(-12.0,  6.0, -4.6,  6.0, c_wall, 1.5, px, pz, yaw)
			_draw_world_line(  4.6,  6.0, 12.0,  6.0, c_wall, 1.5, px, pz, yaw)

		# Внешние стены школы
		_draw_world_line(-12.0, -14.0,  12.0, -14.0, c_wall, 2.0, px, pz, yaw)
		_draw_world_line(-12.0,  12.0,  12.0,  12.0, c_wall, 2.0, px, pz, yaw)
		_draw_world_line(-12.0, -14.0, -12.0,  12.0, c_wall, 2.0, px, pz, yaw)
		_draw_world_line( 12.0, -14.0,  12.0,  12.0, c_wall, 2.0, px, pz, yaw)

		# Шкафчики на текущем этаже
		if current_world != null and is_instance_valid(current_world):
			var lks = current_world.get("lockers")
			if lks is Array:
				for l in lks:
					var lp: Vector3 = l["pos"]
					if absf(lp.y - (py + 1.0)) <= 1.9:
						var mpt := _world_to_map(lp.x, lp.z, px, pz, yaw)
						map_rect.draw_rect(Rect2(mpt - Vector2(2.5, 2.5), Vector2(5, 5)), Color(0.28, 0.72, 0.92, 0.9))

			# Блип Юрико на радаре (как враг в GTA 5!)
			var killer: Node3D = current_world.get("killer_node")
			if killer != null and is_instance_valid(killer):
				var kp := killer.global_position
				var dist_k := kp.distance_to(player_node.global_position)
				var k_state := int(killer.get("state"))
				if dist_k < 20.0 or k_state == 4:
					var kpt := _world_to_map(kp.x, kp.z, px, pz, yaw)
					var pulse := 1.0 + sin(pulse_t * 8.0) * 0.25
					var blip_col := Color(1.0, 0.16, 0.18, 0.95) if k_state == 4 else Color(0.95, 0.45, 0.20, 0.85)
					map_rect.draw_circle(kpt, 5.5 * pulse, Color(blip_col.r, blip_col.g, blip_col.b, 0.28))
					map_rect.draw_circle(kpt, 3.6, blip_col)

	# Буква N (Север = -Z) на краю радара
	var n_dir := (_world_to_map(px, pz - 10.0, px, pz, yaw) - Vector2(MAP_W * 0.5, MAP_H * 0.58)).normalized()
	var n_pos := Vector2(MAP_W * 0.5, MAP_H * 0.58) + Vector2(n_dir.x * (MAP_W * 0.44), n_dir.y * (MAP_H * 0.42))
	map_rect.draw_circle(n_pos, 7.5, Color(0.04, 0.05, 0.07, 0.92))
	var fnt := ThemeDB.fallback_font
	map_rect.draw_string(fnt, n_pos + Vector2(-4.0, 4.0), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1.0, 0.95, 0.95))

	# Стрелка игрока в центре (GTA 5 шеврон + конус взгляда)
	var ctr := Vector2(MAP_W * 0.5, MAP_H * 0.58)
	map_rect.draw_colored_polygon(PackedVector2Array([
		ctr,
		ctr + Vector2(-14, -26),
		ctr + Vector2( 14, -26),
	]), Color(0.75, 0.90, 1.0, 0.14))
	map_rect.draw_colored_polygon(PackedVector2Array([
		ctr + Vector2(0, -8),
		ctr + Vector2(-5.5, 5.5),
		ctr + Vector2(0, 2.5),
		ctr + Vector2(5.5, 5.5),
	]), Color(0.96, 0.98, 1.0, 1.0))
