extends Node

@onready var pixel_container: SubViewportContainer = $PixelContainer
@onready var pixel_viewport: SubViewport = $PixelContainer/PixelViewport
@onready var current_world: Node3D = $PixelContainer/PixelViewport/House
@onready var player: CharacterBody3D = $PixelContainer/PixelViewport/Player
@onready var prompt_label: Label = $HUD/PromptLabel

var HouseScript = preload("res://scripts/house_builder.gd")
var SchoolScript = preload("res://scripts/school_builder.gd")
var ParryUIScript = preload("res://scripts/parry_ui.gd")
var MenuUIScript = preload("res://scripts/menu_ui.gd")
var MinimapUIScript = preload("res://scripts/minimap_ui.gd")

var fade_rect: ColorRect
var is_transitioning := false
var in_school := false
var parry_ui: Control = null
var active_clash_yuriko: CharacterBody3D = null
var status_banner_timer := 0.0
var menu_ui: Control = null
var minimap_ui: Control = null

var shrink_levels := [2, 3, 4, 1]
var shrink_idx := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	pixel_container.stretch_shrink = shrink_levels[shrink_idx]
	current_world.pc_exit_requested.connect(_on_exit_pc)

	# Экран затемнения для перехода между домом и ночной школой
	fade_rect = ColorRect.new()
	fade_rect.color = Color(0, 0, 0, 0)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	$HUD.add_child(fade_rect)

	parry_ui = ParryUIScript.new()
	parry_ui.parry_hit.connect(_on_parry_hit)
	parry_ui.parry_miss.connect(_on_parry_miss)
	parry_ui.clash_won.connect(_on_clash_won)
	parry_ui.clash_lost.connect(_on_clash_lost)
	$HUD.add_child(parry_ui)

	# Кинематографичная виньетка + лёгкие CRT-сканлайны поверх игры
	var fx_rect := ColorRect.new()
	fx_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fx_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	var sh := Shader.new()
	sh.code = """
shader_type canvas_item;
void fragment() {
	vec2 uv = UV - 0.5;
	float dist = length(uv * vec2(1.0, 0.85));
	float vig = smoothstep(0.32, 0.82, dist);
	float scan = sin(FRAGCOORD.y * 1.6) * 0.035;
	COLOR = vec4(0.0, 0.01, 0.02, clamp(vig * 0.52 + max(0.0, scan), 0.0, 0.72));
}
"""
	var smat := ShaderMaterial.new()
	smat.shader = sh
	fx_rect.material = smat
	$HUD.add_child(fx_rect)
	$HUD.move_child(fx_rect, 0)

	minimap_ui = MinimapUIScript.new()
	minimap_ui.player_node = player
	minimap_ui.in_school = in_school
	minimap_ui.current_world = current_world
	$HUD.add_child(minimap_ui)

	menu_ui = MenuUIScript.new()
	menu_ui.play_pressed.connect(_on_menu_play)
	menu_ui.resume_pressed.connect(_on_menu_resume)
	menu_ui.main_menu_pressed.connect(_on_menu_main)
	menu_ui.quit_pressed.connect(func(): get_tree().quit())
	menu_ui.sensitivity_changed.connect(func(mult: float): player.mouse_sens_mult = mult)
	menu_ui.pixel_scale_changed.connect(func(sh_val: int): pixel_container.stretch_shrink = sh_val)
	$HUD.add_child(menu_ui)

	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_WINDOW_FOCUS_OUT or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if menu_ui != null and menu_ui.current_screen == 0:
			get_tree().paused = true
			menu_ui.show_pause_menu()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _process(delta: float) -> void:
	if status_banner_timer > 0.0:
		status_banner_timer -= delta
	if is_transitioning or not is_instance_valid(current_world):
		prompt_label.text = ""
		return
	# Динамический атмосферный туман: лёгкий в доме, густой ночной в мини-городе и школе
	var env_node := get_node_or_null("PixelContainer/PixelViewport/WorldEnvironment")
	if env_node is WorldEnvironment and env_node.environment != null:
		var env: Environment = env_node.environment
		var target_dens := 0.012
		var target_col := Color(0.03, 0.05, 0.11)
		var target_sky := 0.30
		if in_school:
			target_dens = 0.052
			target_col = Color(0.02, 0.04, 0.09)
			target_sky = 0.70
		elif player.global_position.z > 5.0 or absf(player.global_position.x) > 5.2:
			target_dens = 0.068
			target_col = Color(0.05, 0.08, 0.15)
			target_sky = 0.88
		env.fog_enabled = true
		env.fog_density = lerpf(env.fog_density, target_dens, minf(1.0, delta * 3.5))
		env.fog_light_color = env.fog_light_color.lerp(target_col, minf(1.0, delta * 3.5))
		env.fog_sky_affect = lerpf(env.fog_sky_affect, target_sky, minf(1.0, delta * 3.5))

	if minimap_ui != null:
		minimap_ui.in_school = in_school
		minimap_ui.current_world = current_world
		minimap_ui.visible = (menu_ui == null or menu_ui.current_screen == 0) and not player.in_clash and not player.sitting_at_pc and not player.in_execution
	if player.in_clash:
		prompt_label.text = ""
		return
	if player.sitting_at_pc:
		prompt_label.text = ""
	else:
		if not in_school:
			if status_banner_timer > 0.0:
				prompt_label.text = "Ты проснулся в своей кровати... Это был кошмар?"
			elif current_world.is_near_pc(player.global_position):
				prompt_label.text = "[E] Сесть за ПК"
			elif current_world.is_near_front_door(player.global_position):
				prompt_label.text = "[E] Открыть / Закрыть дверь"
			elif current_world.is_near_school_door(player.global_position):
				prompt_label.text = "[E] Войти в ночную школу"
			elif current_world.is_near_window(player.global_position) != -1:
				prompt_label.text = "[E] Открыть / Закрыть окно"
			else:
				prompt_label.text = ""
		else:
			if player.in_locker:
				prompt_label.text = "[E] Выйти из шкафчика"
			elif status_banner_timer > 0.0:
				prompt_label.text = "ПАРИРОВАНО! БЕГИ!"
			elif current_world.is_near_exit_door(player.global_position):
				prompt_label.text = "[E] Выйти в город"
			elif current_world.is_near_locker(player.global_position) != -1:
				prompt_label.text = "[E] Спрятаться в шкафчике"
			else:
				prompt_label.text = ""

func _on_exit_pc() -> void:
	if player.sitting_at_pc:
		player.exit_pc_mode()

func _on_killer_caught() -> void:
	fade_rect.color = Color(0.65, 0.0, 0.0, 0.78)
	var tw := create_tween()
	tw.tween_property(fade_rect, "color:a", 0.0, 0.65)
	tw.tween_callback(func(): fade_rect.color = Color(0, 0, 0, 0))

func _on_clash_started(yuriko: CharacterBody3D) -> void:
	if is_transitioning or player.in_clash or player.in_locker:
		return
	active_clash_yuriko = yuriko
	player.enter_clash_mode(yuriko)
	parry_ui.start_clash()

func _on_parry_hit(side: int) -> void:
	player.play_parry_recoil(side)
	if active_clash_yuriko != null and is_instance_valid(active_clash_yuriko):
		active_clash_yuriko.on_parry_hit(side)

func _on_parry_miss() -> void:
	player.play_hit_shake()
	if active_clash_yuriko != null and is_instance_valid(active_clash_yuriko):
		active_clash_yuriko.on_slash_hit()
	fade_rect.color = Color(0.75, 0.0, 0.0, 0.42)
	var tw := create_tween()
	tw.tween_property(fade_rect, "color:a", 0.0, 0.28)
	tw.tween_callback(func(): fade_rect.color = Color(0, 0, 0, 0))

func _on_clash_won() -> void:
	player.exit_clash_mode()
	player.cam_fp.fov = 72.0
	status_banner_timer = 2.0
	if active_clash_yuriko != null and is_instance_valid(active_clash_yuriko):
		active_clash_yuriko.on_clash_won()
	active_clash_yuriko = null

func _on_clash_lost() -> void:
	is_transitioning = true
	parry_ui.trigger_execution_blood()
	player.enter_execution_fall()
	if active_clash_yuriko != null and is_instance_valid(active_clash_yuriko):
		active_clash_yuriko.start_execution()
	var tw := create_tween()
	tw.tween_interval(2.40)
	tw.tween_callback(func(): fade_rect.color = Color(0, 0, 0, 0))
	tw.tween_property(fade_rect, "color:a", 1.0, 0.45)
	tw.tween_callback(func():
		parry_ui.clear_blood()
		active_clash_yuriko = null
		if is_instance_valid(current_world):
			if current_world.get_parent() == pixel_viewport:
				pixel_viewport.remove_child(current_world)
			current_world.queue_free()
		var next_world: Node3D = HouseScript.new()
		next_world.name = "House"
		next_world.pc_exit_requested.connect(_on_exit_pc)
		in_school = false
		pixel_viewport.add_child(next_world)
		current_world = next_world
		player.wake_up_in_bed(Vector3(-2.6, 3.85, -3.3))
		var env: Environment = $PixelContainer/PixelViewport/WorldEnvironment.environment
		env.ambient_light_energy = 0.45
		env.fog_density = 0.015
		env.fog_light_color = Color(0.03, 0.05, 0.11)
		status_banner_timer = 3.2
	)
	tw.tween_interval(0.25)
	tw.tween_property(fade_rect, "color:a", 0.0, 0.85)
	tw.tween_callback(func(): is_transitioning = false)

func _switch_location(to_school: bool) -> void:
	is_transitioning = true
	player.velocity = Vector3.ZERO
	var tw := create_tween()
	tw.tween_property(fade_rect, "color:a", 1.0, 0.55)
	tw.tween_callback(func():
		if is_instance_valid(current_world):
			if current_world.get_parent() == pixel_viewport:
				pixel_viewport.remove_child(current_world)
			current_world.queue_free()
		var next_world: Node3D
		if to_school:
			next_world = SchoolScript.new()
			next_world.name = "School"
			next_world.killer_caught.connect(_on_killer_caught)
			next_world.killer_clash_started.connect(_on_clash_started)
			in_school = true
		else:
			next_world = HouseScript.new()
			next_world.name = "House"
			next_world.pc_exit_requested.connect(_on_exit_pc)
			in_school = false
		pixel_viewport.add_child(next_world)
		current_world = next_world
		if to_school:
			player.global_position = next_world.get_spawn_pos()
			player.cam_yaw = 0.0
		else:
			player.global_position = next_world.get_school_return_pos()
			player.cam_yaw = PI * 0.5
		player.cam_pitch = 0.0
		var env: Environment = $PixelContainer/PixelViewport/WorldEnvironment.environment
		if to_school:
			env.ambient_light_energy = 0.20
			env.fog_density = 0.045
			env.fog_light_color = Color(0.02, 0.04, 0.09)
		else:
			env.ambient_light_energy = 0.45
			env.fog_density = 0.015
			env.fog_light_color = Color(0.03, 0.05, 0.11)
	)
	tw.tween_interval(0.15)
	tw.tween_property(fade_rect, "color:a", 0.0, 0.55)
	tw.tween_callback(func(): is_transitioning = false)


func _on_menu_play() -> void:
	menu_ui.hide_menus()
	get_viewport().gui_release_focus()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _on_menu_resume() -> void:
	menu_ui.hide_menus()
	get_viewport().gui_release_focus()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _on_menu_main() -> void:
	if in_school:
		if is_instance_valid(current_world):
			if current_world.get_parent() == pixel_viewport:
				pixel_viewport.remove_child(current_world)
			current_world.queue_free()
		var hw: Node3D = HouseScript.new()
		hw.name = "House"
		hw.pc_exit_requested.connect(_on_exit_pc)
		in_school = false
		pixel_viewport.add_child(hw)
		current_world = hw
		player.global_position = hw.get_door_spawn_pos()
		var env: Environment = $PixelContainer/PixelViewport/WorldEnvironment.environment
		env.ambient_light_energy = 0.45
		env.fog_density = 0.015
		env.fog_light_color = Color(0.03, 0.05, 0.11)
	parry_ui.clear_blood()
	menu_ui.show_main_menu()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _input(event: InputEvent) -> void:
	if is_transitioning:
		return
	if menu_ui != null and menu_ui.current_screen != 0:
		if event.is_action_pressed("ui_cancel"):
			if menu_ui.current_screen == 2:
				_on_menu_resume()
			elif menu_ui.current_screen == 3:
				if menu_ui.return_screen == 2:
					menu_ui.show_pause_menu()
				else:
					menu_ui.show_main_menu()
			get_viewport().set_input_as_handled()
		return
	if parry_ui != null and parry_ui.active:
		if event is InputEventKey and event.pressed and not event.echo:
			if event.keycode == KEY_Q:
				parry_ui.handle_parry_input(-1)
				get_viewport().set_input_as_handled()
				return
			elif event.keycode == KEY_E:
				parry_ui.handle_parry_input(1)
				get_viewport().set_input_as_handled()
				return
		if event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_LEFT:
				parry_ui.handle_parry_input(-1)
				get_viewport().set_input_as_handled()
				return
			elif event.button_index == MOUSE_BUTTON_RIGHT:
				parry_ui.handle_parry_input(1)
				get_viewport().set_input_as_handled()
				return
	if player.sitting_at_pc:
		if event.is_action_pressed("ui_cancel") or (event is InputEventKey and event.pressed and event.keycode == KEY_TAB):
			_on_exit_pc()
			get_viewport().set_input_as_handled()
			return
		if event is InputEventMouseMotion:
			current_world.push_pc_mouse_move(event.relative)
			get_viewport().set_input_as_handled()
			return
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
			current_world.push_pc_mouse_button(event.pressed, MOUSE_BUTTON_LEFT)
			get_viewport().set_input_as_handled()
			return
		if event is InputEventKey:
			current_world.push_pc_key(event)
			get_viewport().set_input_as_handled()
			return
	if not player.in_execution and is_instance_valid(current_world):
		var is_e: bool = event.is_action_pressed("interact") or (event is InputEventKey and event.pressed and not event.echo and (event.physical_keycode == KEY_E or event.keycode == KEY_E))
		if is_e:
			_handle_interact()
			get_viewport().set_input_as_handled()
			return

func _handle_interact() -> void:
	if not in_school:
		if current_world.is_near_pc(player.global_position):
			player.enter_pc_mode(current_world.get_pc_seat_pos(), current_world.get_pc_screen_target(), current_world.get_pc_exit_pos())
		elif current_world.is_near_front_door(player.global_position):
			current_world.toggle_front_door()
		elif current_world.is_near_school_door(player.global_position):
			_switch_location(true)
		else:
			var win_idx: int = current_world.is_near_window(player.global_position)
			if win_idx != -1:
				current_world.toggle_window(win_idx)
	else:
		if player.in_locker:
			var lidx: int = player.locker_idx
			current_world.set_locker_door(lidx, true)
			player.exit_locker()
			var tw_l := create_tween()
			tw_l.tween_interval(0.35)
			tw_l.tween_callback(func():
				if is_instance_valid(current_world) and current_world.has_method("set_locker_door"):
					current_world.set_locker_door(lidx, false)
			)
		elif current_world.is_near_exit_door(player.global_position):
			_switch_location(false)
		else:
			var lidx: int = current_world.is_near_locker(player.global_position)
			if lidx != -1:
				var lk: Dictionary = current_world.lockers[lidx]
				current_world.set_locker_door(lidx, true)
				player.enter_locker(lk["inside_pos"], lk["exit_pos"], lk["look_yaw"], lidx)
				var tw_l2 := create_tween()
				tw_l2.tween_interval(0.28)
				tw_l2.tween_callback(func():
					if is_instance_valid(current_world) and current_world.has_method("set_locker_door"):
						current_world.set_locker_door(lidx, false)
				)

func _unhandled_input(event: InputEvent) -> void:
	if player.sitting_at_pc or player.in_clash or player.in_execution or is_transitioning or not is_instance_valid(current_world):
		return
	if event.is_action_pressed("toggle_pixel"):
		shrink_idx = (shrink_idx + 1) % shrink_levels.size()
		pixel_container.stretch_shrink = shrink_levels[shrink_idx]
	elif event.is_action_pressed("ui_cancel") or (event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_TAB):
		get_tree().paused = true
		menu_ui.show_pause_menu()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
