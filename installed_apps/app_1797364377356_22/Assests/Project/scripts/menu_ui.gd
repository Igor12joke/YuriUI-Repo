extends Control

signal play_pressed
signal resume_pressed
signal main_menu_pressed
signal quit_pressed
signal sensitivity_changed(mult: float)
signal pixel_scale_changed(shrink: int)

enum Screen { NONE, MAIN, PAUSE, SETTINGS }

var current_screen: Screen = Screen.MAIN
var return_screen: Screen = Screen.MAIN

var panel_main: PanelContainer
var panel_pause: PanelContainer
var panel_settings: PanelContainer

var lbl_vol_val: Label
var lbl_sens_val: Label
var btn_pixel: Button
var btn_fullscreen: Button

var volume_val := 0.85
var sens_mult := 1.0
var pixel_options := [2, 3, 4, 1]
var pixel_labels := ["Пиксели: Высокие (x2)", "Пиксели: Средние (x3)", "Пиксели: Низкие (x4)", "Пиксели: Выкл (x1)"]
var pixel_idx := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build_ui()
	show_main_menu()

func _make_panel_style() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.06, 0.09, 0.90)
	sb.border_color = Color(0.75, 0.14, 0.18, 0.90)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(8)
	sb.set_content_margin_all(26)
	return sb

func _make_btn(text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(280, 44)
	b.add_theme_font_size_override("font_size", 18)
	b.pressed.connect(cb)
	return b

func _build_ui() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.0, 0.0, 0.0, 0.55)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	# === ГЛАВНОЕ МЕНЮ ===
	panel_main = PanelContainer.new()
	panel_main.add_theme_stylebox_override("panel", _make_panel_style())
	center.add_child(panel_main)

	var vb_main := VBoxContainer.new()
	vb_main.add_theme_constant_override("separation", 14)
	panel_main.add_child(vb_main)

	var title := Label.new()
	title.text = "MAX: НОЧНАЯ ШКОЛА"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 28)
	title.add_theme_color_override("font_color", Color(1.0, 0.28, 0.30))
	vb_main.add_child(title)

	var sub := Label.new()
	sub.text = "Найди выход и переживи встречу с Юрико"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_size_override("font_size", 14)
	sub.add_theme_color_override("font_color", Color(0.75, 0.78, 0.85))
	vb_main.add_child(sub)

	vb_main.add_child(_make_btn("ИГРАТЬ", func(): emit_signal("play_pressed")))
	vb_main.add_child(_make_btn("НАСТРОЙКИ", func(): show_settings(Screen.MAIN)))
	vb_main.add_child(_make_btn("ВЫХОД", func(): emit_signal("quit_pressed")))

	# === ПАУЗА ===
	panel_pause = PanelContainer.new()
	panel_pause.add_theme_stylebox_override("panel", _make_panel_style())
	center.add_child(panel_pause)

	var vb_pause := VBoxContainer.new()
	vb_pause.add_theme_constant_override("separation", 14)
	panel_pause.add_child(vb_pause)

	var p_title := Label.new()
	p_title.text = "ПАУЗА"
	p_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	p_title.add_theme_font_size_override("font_size", 26)
	p_title.add_theme_color_override("font_color", Color(0.95, 0.95, 1.0))
	vb_pause.add_child(p_title)

	vb_pause.add_child(_make_btn("ПРОДОЛЖИТЬ", func(): emit_signal("resume_pressed")))
	vb_pause.add_child(_make_btn("НАСТРОЙКИ", func(): show_settings(Screen.PAUSE)))
	vb_pause.add_child(_make_btn("В ГЛАВНОЕ МЕНЮ", func(): emit_signal("main_menu_pressed")))
	vb_pause.add_child(_make_btn("ВЫХОД", func(): emit_signal("quit_pressed")))

	# === НАСТРОЙКИ ===
	panel_settings = PanelContainer.new()
	panel_settings.add_theme_stylebox_override("panel", _make_panel_style())
	center.add_child(panel_settings)

	var vb_set := VBoxContainer.new()
	vb_set.add_theme_constant_override("separation", 12)
	panel_settings.add_child(vb_set)

	var s_title := Label.new()
	s_title.text = "НАСТРОЙКИ"
	s_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	s_title.add_theme_font_size_override("font_size", 24)
	vb_set.add_child(s_title)

	lbl_vol_val = Label.new()
	lbl_vol_val.text = "Громкость звука: 85%"
	vb_set.add_child(lbl_vol_val)

	var sl_vol := HSlider.new()
	sl_vol.min_value = 0.0
	sl_vol.max_value = 1.0
	sl_vol.step = 0.05
	sl_vol.value = volume_val
	sl_vol.custom_minimum_size = Vector2(280, 24)
	sl_vol.value_changed.connect(func(v: float):
		volume_val = v
		lbl_vol_val.text = "Громкость звука: %d%%" % int(round(v * 100.0))
		AudioServer.set_bus_mute(0, v <= 0.01)
		AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.01, v)))
	)
	vb_set.add_child(sl_vol)

	lbl_sens_val = Label.new()
	lbl_sens_val.text = "Чувствительность мыши: 1.0x"
	vb_set.add_child(lbl_sens_val)

	var sl_sens := HSlider.new()
	sl_sens.min_value = 0.4
	sl_sens.max_value = 2.5
	sl_sens.step = 0.1
	sl_sens.value = sens_mult
	sl_sens.custom_minimum_size = Vector2(280, 24)
	sl_sens.value_changed.connect(func(v: float):
		sens_mult = v
		lbl_sens_val.text = "Чувствительность мыши: %.1fx" % v
		emit_signal("sensitivity_changed", v)
	)
	vb_set.add_child(sl_sens)

	btn_pixel = _make_btn(pixel_labels[pixel_idx], func():
		pixel_idx = (pixel_idx + 1) % pixel_options.size()
		btn_pixel.text = pixel_labels[pixel_idx]
		emit_signal("pixel_scale_changed", pixel_options[pixel_idx])
	)
	vb_set.add_child(btn_pixel)

	btn_fullscreen = _make_btn("Экран: Оконный", func():
		var is_fs := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		if is_fs:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
			btn_fullscreen.text = "Экран: Оконный"
		else:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
			btn_fullscreen.text = "Экран: Полный экран"
	)
	vb_set.add_child(btn_fullscreen)

	vb_set.add_child(_make_btn("НАЗАД", func():
		if return_screen == Screen.PAUSE:
			show_pause_menu()
		else:
			show_main_menu()
	))

func show_main_menu() -> void:
	current_screen = Screen.MAIN
	visible = true
	panel_main.visible = true
	panel_pause.visible = false
	panel_settings.visible = false

func show_pause_menu() -> void:
	current_screen = Screen.PAUSE
	visible = true
	panel_main.visible = false
	panel_pause.visible = true
	panel_settings.visible = false

func show_settings(from_screen: Screen) -> void:
	return_screen = from_screen
	current_screen = Screen.SETTINGS
	visible = true
	panel_main.visible = false
	panel_pause.visible = false
	panel_settings.visible = true

func hide_menus() -> void:
	current_screen = Screen.NONE
	visible = false
