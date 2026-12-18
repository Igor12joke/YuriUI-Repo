extends Control

signal request_exit_pc

const SCREEN_W := 320
const SCREEN_H := 180

var cursor_pos := Vector2(160, 90)
var cursor_node: Control

var start_menu: Panel
var term_win: Panel
var term_output: RichTextLabel
var term_input: LineEdit
var clock_win: Panel
var clock_big_label: Label
var taskbar_clock_btn: Button

var dragging_win: Panel = null
var drag_offset := Vector2.ZERO

func _ready() -> void:
	custom_minimum_size = Vector2(SCREEN_W, SCREEN_H)
	size = Vector2(SCREEN_W, SCREEN_H)

	var bg := ColorRect.new()
	bg.color = Color(0.06, 0.13, 0.24)
	bg.size = Vector2(SCREEN_W, SCREEN_H)
	add_child(bg)

	_make_desktop_icon("Терминал", Vector2(10, 10), Color(0.15, 0.75, 0.42), _open_terminal)
	_make_desktop_icon("Часы", Vector2(10, 48), Color(0.28, 0.65, 0.95), _open_clock)

	# Окно Терминала
	term_win = _make_window("Терминал — MAX_OS", Vector2(58, 12), Vector2(248, 134), _close_terminal)
	term_output = RichTextLabel.new()
	term_output.position = Vector2(6, 20)
	term_output.size = Vector2(236, 86)
	term_output.scroll_following = true
	term_output.add_theme_font_size_override("normal_font_size", 10)
	term_output.add_theme_color_override("default_color", Color(0.32, 0.95, 0.58))
	term_output.text = "MAX_OS v4.3 (Arch/Godot)\nВведи 'help' для списка команд.\n"
	term_win.add_child(term_output)

	term_input = LineEdit.new()
	term_input.position = Vector2(6, 108)
	term_input.size = Vector2(236, 20)
	term_input.placeholder_text = "> введи команду..."
	term_input.add_theme_font_size_override("font_size", 10)
	term_input.text_submitted.connect(_on_terminal_cmd)
	term_win.add_child(term_input)
	term_win.visible = false

	# Окно Часов
	clock_win = _make_window("Системное время", Vector2(96, 36), Vector2(150, 74), func(): clock_win.visible = false)
	clock_big_label = Label.new()
	clock_big_label.position = Vector2(8, 24)
	clock_big_label.size = Vector2(134, 42)
	clock_big_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	clock_big_label.add_theme_font_size_override("font_size", 13)
	clock_big_label.add_theme_color_override("font_color", Color(0.55, 0.92, 1.0))
	clock_win.add_child(clock_big_label)
	clock_win.visible = false

	# Панель задач внизу
	var taskbar := ColorRect.new()
	taskbar.color = Color(0.08, 0.10, 0.14)
	taskbar.position = Vector2(0, SCREEN_H - 22)
	taskbar.size = Vector2(SCREEN_W, 22)
	add_child(taskbar)

	var start_btn := Button.new()
	start_btn.text = "Пуск"
	start_btn.position = Vector2(3, 2)
	start_btn.size = Vector2(46, 18)
	start_btn.add_theme_font_size_override("font_size", 10)
	start_btn.pressed.connect(_toggle_start_menu)
	taskbar.add_child(start_btn)

	var term_tb_btn := Button.new()
	term_tb_btn.text = "Терминал"
	term_tb_btn.position = Vector2(53, 2)
	term_tb_btn.size = Vector2(68, 18)
	term_tb_btn.add_theme_font_size_override("font_size", 10)
	term_tb_btn.pressed.connect(_open_terminal)
	taskbar.add_child(term_tb_btn)

	taskbar_clock_btn = Button.new()
	taskbar_clock_btn.position = Vector2(SCREEN_W - 64, 2)
	taskbar_clock_btn.size = Vector2(61, 18)
	taskbar_clock_btn.add_theme_font_size_override("font_size", 10)
	taskbar_clock_btn.pressed.connect(_open_clock)
	taskbar.add_child(taskbar_clock_btn)

	# Меню Пуск
	start_menu = Panel.new()
	start_menu.position = Vector2(2, SCREEN_H - 22 - 86)
	start_menu.size = Vector2(126, 84)
	start_menu.visible = false
	add_child(start_menu)

	_make_menu_btn(start_menu, "Терминал", 6, func():
		start_menu.visible = false
		_open_terminal()
	)
	_make_menu_btn(start_menu, "Время и дата", 31, func():
		start_menu.visible = false
		_open_clock()
	)
	_make_menu_btn(start_menu, "Встать из-за ПК", 56, func():
		start_menu.visible = false
		request_exit_pc.emit()
	)

	# Пиксельный курсор мыши поверх всего
	cursor_node = Control.new()
	cursor_node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cursor_node.z_index = 100
	var c_outer := Polygon2D.new()
	c_outer.polygon = PackedVector2Array([
		Vector2(0, 0), Vector2(0, 12), Vector2(3, 9), Vector2(6, 14),
		Vector2(8, 13), Vector2(5, 8), Vector2(9, 8)
	])
	c_outer.color = Color.BLACK
	var c_inner := Polygon2D.new()
	c_inner.polygon = PackedVector2Array([
		Vector2(1, 2), Vector2(1, 10), Vector2(3, 8), Vector2(6, 12),
		Vector2(7, 12), Vector2(4, 7), Vector2(7, 7)
	])
	c_inner.color = Color.WHITE
	cursor_node.add_child(c_outer)
	cursor_node.add_child(c_inner)
	cursor_node.position = cursor_pos
	add_child(cursor_node)

func _process(_delta: float) -> void:
	var t := Time.get_time_string_from_system()
	var d := Time.get_date_string_from_system()
	taskbar_clock_btn.text = t
	if clock_win.visible:
		clock_big_label.text = t + "\n" + d

func move_cursor(rel: Vector2) -> Vector2:
	cursor_pos.x = clampf(cursor_pos.x + rel.x * 0.55, 0.0, SCREEN_W - 2)
	cursor_pos.y = clampf(cursor_pos.y + rel.y * 0.55, 0.0, SCREEN_H - 2)
	cursor_node.position = cursor_pos
	if dragging_win != null:
		dragging_win.position = (cursor_pos - drag_offset).clamp(Vector2.ZERO, Vector2(SCREEN_W - 40, SCREEN_H - 40))
	return cursor_pos

func handle_mouse_button(pressed: bool) -> void:
	if not pressed:
		dragging_win = null
		return
	for w in [clock_win, term_win]:
		if w.visible:
			var bar_rect := Rect2(w.position, Vector2(w.size.x - 20, 16))
			if bar_rect.has_point(cursor_pos):
				dragging_win = w
				drag_offset = cursor_pos - w.position
				w.move_to_front()
				cursor_node.move_to_front()
				return

func _make_desktop_icon(title: String, pos: Vector2, col: Color, cb: Callable) -> void:
	var btn := Button.new()
	btn.text = title
	btn.position = pos
	btn.size = Vector2(64, 30)
	btn.add_theme_font_size_override("font_size", 9)
	btn.modulate = col
	btn.pressed.connect(cb)
	add_child(btn)

func _make_window(title: String, pos: Vector2, sz: Vector2, on_close: Callable) -> Panel:
	var p := Panel.new()
	p.position = pos
	p.size = sz
	add_child(p)

	var bar := ColorRect.new()
	bar.color = Color(0.16, 0.30, 0.50)
	bar.size = Vector2(sz.x, 16)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(bar)

	var lbl := Label.new()
	lbl.text = " " + title
	lbl.position = Vector2(2, 1)
	lbl.add_theme_font_size_override("font_size", 9)
	p.add_child(lbl)

	var close_btn := Button.new()
	close_btn.text = "X"
	close_btn.position = Vector2(sz.x - 18, 1)
	close_btn.size = Vector2(16, 14)
	close_btn.add_theme_font_size_override("font_size", 8)
	close_btn.pressed.connect(on_close)
	p.add_child(close_btn)
	return p

func _make_menu_btn(parent: Control, text: String, y: float, cb: Callable) -> void:
	var b := Button.new()
	b.text = text
	b.position = Vector2(5, y)
	b.size = Vector2(116, 22)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", 10)
	b.pressed.connect(cb)
	parent.add_child(b)

func _toggle_start_menu() -> void:
	start_menu.visible = not start_menu.visible
	if start_menu.visible:
		start_menu.move_to_front()
		cursor_node.move_to_front()

func _open_terminal() -> void:
	term_win.visible = true
	term_win.move_to_front()
	cursor_node.move_to_front()
	term_input.grab_focus()

func _close_terminal() -> void:
	term_win.visible = false

func _open_clock() -> void:
	clock_win.visible = true
	clock_win.move_to_front()
	cursor_node.move_to_front()

func _on_terminal_cmd(raw: String) -> void:
	var cmd := raw.strip_edges().to_lower()
	term_input.clear()
	if cmd == "":
		return
	term_output.append_text("$ " + raw + "\n")
	match cmd:
		"help":
			term_output.append_text("Команды: help, time, whoami, ls, neofetch, clear, exit\n")
		"time", "date":
			term_output.append_text("Время: " + Time.get_time_string_from_system() + " | " + Time.get_date_string_from_system() + "\n")
		"whoami":
			term_output.append_text("max@house-arch\n")
		"ls":
			term_output.append_text("Max.blend  Max.glb  house_map.gd\n")
		"neofetch":
			term_output.append_text("MAX_OS 4.3 | Host: Bedroom PC\nCPU: i5-4200U | GPU: GT 740M\n")
		"clear":
			term_output.text = ""
		"exit":
			request_exit_pc.emit()
		_:
			term_output.append_text("Команда не найдена: " + cmd + "\n")
	term_input.grab_focus()
