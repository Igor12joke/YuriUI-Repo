extends Control

signal clash_won
signal clash_lost
signal parry_hit(side: int)
signal parry_miss

const BASE_PARRIES := 10
const MAX_MISSES := 3

var active := false
var beat_queue := []
var elapsed := 0.0
var parries := 0
var need_parries := BASE_PARRIES
var misses := 0
var current_interval := 0.78
var last_beat_time := 0.0
var feedback_text := ""
var feedback_color := Color.WHITE
var feedback_timer := 0.0
var spark_flash := 0.0
var spark_side := 1
var last_tick_idx := -1

var blood_splatters := []
var screen_blood_particles := [] # 500 частичек крови прямо на экране при финальном трюке!
var blood_flash := 0.0
var keep_blood_visible := false
var exec_impact_timer := 0.0
var exec_impact_count := 0
var exec_elapsed := 0.0
var exec_bone_burst_done := false

var sfx_tick: AudioStreamPlayer
var sfx_clang: AudioStreamPlayer
var sfx_parry_bass: AudioStreamPlayer
var sfx_impact: AudioStreamPlayer
var sfx_bone: AudioStreamPlayer

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_init_sfx()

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
				return r
		var abs_p: String = ProjectSettings.globalize_path(p) if p.begins_with("res://") else str(p)
		if FileAccess.file_exists(abs_p):
			var bytes := FileAccess.get_file_as_bytes(abs_p)
			if bytes.size() > 0:
				var mp3 := AudioStreamMP3.new()
				mp3.data = bytes
				return mp3
	return null

func _load_mp3_by_keyword(keyword: String) -> AudioStream:
	var dirs := [
		"res://assets",
		"res://",
		OS.get_environment("HOME").path_join("Downloads"),
	]
	for d in dirs:
		var da := DirAccess.open(d)
		if da == null:
			continue
		da.list_dir_begin()
		var fn := da.get_next()
		while fn != "":
			if not da.current_is_dir() and fn.to_lower().ends_with(".mp3") and keyword.to_lower() in fn.to_lower():
				var full: String = d.path_join(fn)
				if full.begins_with("res://") and ResourceLoader.exists(full):
					var r = load(full)
					if r is AudioStream:
						print("LOADED_AUDIO_KW_RES: ", full)
						return r
				var abs_p: String = ProjectSettings.globalize_path(full) if full.begins_with("res://") else full
				if FileAccess.file_exists(abs_p):
					var bytes := FileAccess.get_file_as_bytes(abs_p)
					if bytes.size() > 0:
						var mp3 := AudioStreamMP3.new()
						mp3.data = bytes
						print("LOADED_AUDIO_KW_FILE: ", abs_p)
						return mp3
			fn = da.get_next()
	return null

func _init_sfx() -> void:
	var bus_idx := AudioServer.get_bus_index("ParryBass")
	if bus_idx == -1:
		AudioServer.add_bus()
		bus_idx = AudioServer.get_bus_count() - 1
		AudioServer.set_bus_name(bus_idx, "ParryBass")
		var eq := AudioEffectEQ6.new()
		eq.set_band_gain_db(0, 12.0)
		eq.set_band_gain_db(1, 9.0)
		eq.set_band_gain_db(2, 3.0)
		eq.set_band_gain_db(3, -2.0)
		AudioServer.add_bus_effect(bus_idx, eq)

	sfx_tick = AudioStreamPlayer.new()
	sfx_tick.stream = _make_tone_wav(880.0, 0.055, 0.35, false)
	add_child(sfx_tick)

	sfx_clang = AudioStreamPlayer.new()
	sfx_clang.stream = _make_clang_wav()
	sfx_clang.volume_db = -4.0
	add_child(sfx_clang)

	sfx_parry_bass = AudioStreamPlayer.new()
	sfx_parry_bass.stream = _load_mp3_smart("qualitymusic-33-4-598147.mp3")
	sfx_parry_bass.bus = "ParryBass"
	sfx_parry_bass.pitch_scale = 0.65
	add_child(sfx_parry_bass)

	sfx_impact = AudioStreamPlayer.new()
	var imp := _load_mp3_smart("dev_guy-bullet-gunshot-impact-390253.mp3")
	sfx_impact.stream = imp if imp != null else _make_slash_wav()
	add_child(sfx_impact)

	sfx_bone = AudioStreamPlayer.new()
	sfx_bone.stream = _load_mp3_by_keyword("bone")
	add_child(sfx_bone)

func _make_tone_wav(freq: float, dur: float, amp: float, is_low: bool) -> AudioStreamWAV:
	var rate := 22050
	var count := int(rate * dur)
	var data := PackedByteArray()
	data.resize(count * 2)
	for i in range(count):
		var t := float(i) / float(rate)
		var env := exp(-t * (14.0 if is_low else 45.0))
		var f := freq * (1.0 - t * 2.2) if is_low else freq
		var s := sin(TAU * f * t) * env * amp
		var v := clampi(int(s * 32767.0), -32768, 32767)
		data[i * 2] = v & 0xFF
		data[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.data = data
	return wav

func _make_clang_wav() -> AudioStreamWAV:
	var rate := 22050
	var dur := 0.28
	var count := int(rate * dur)
	var data := PackedByteArray()
	data.resize(count * 2)
	for i in range(count):
		var t := float(i) / float(rate)
		var env := exp(-t * 14.0)
		var s := (sin(TAU * 1180.0 * t) * 0.45 + sin(TAU * 1760.0 * t) * 0.35 + sin(TAU * 2680.0 * t) * 0.25) * env * 0.6
		var v := clampi(int(s * 32767.0), -32768, 32767)
		data[i * 2] = v & 0xFF
		data[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.data = data
	return wav

func _make_slash_wav() -> AudioStreamWAV:
	var rate := 22050
	var dur := 0.30
	var count := int(rate * dur)
	var data := PackedByteArray()
	data.resize(count * 2)
	for i in range(count):
		var t := float(i) / float(rate)
		var env := exp(-t * 10.0)
		var buzz := sin(TAU * 95.0 * t) * 0.5 + sin(TAU * 190.0 * t) * 0.3
		var noise := (randf() * 2.0 - 1.0) * 0.45
		var s := (buzz + noise) * env * 0.65
		var v := clampi(int(s * 32767.0), -32768, 32767)
		data[i * 2] = v & 0xFF
		data[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.data = data
	return wav

func _current_hit_window() -> float:
	return maxf(0.15, 0.23 - float(parries) * 0.007)

func _schedule_next_beat() -> void:
	current_interval = maxf(0.35, 0.78 - float(parries) * 0.045)
	var next_t := maxf(elapsed + current_interval * 0.65, last_beat_time + current_interval)
	last_beat_time = next_t
	var side := -1 if (randi() % 2 == 0) else 1
	beat_queue.append({
		"time": next_t,
		"lead": current_interval,
		"side": side,
		"resolved": false,
		"ticked": false,
	})

func start_clash() -> void:
	active = true
	keep_blood_visible = false
	visible = true
	elapsed = 0.0
	parries = 0
	misses = 0
	need_parries = BASE_PARRIES
	current_interval = 0.78
	last_beat_time = 0.0
	last_tick_idx = -1
	feedback_text = "ПАРИРУЙ В РИТМ! (10 РАЗ)"
	feedback_color = Color(1.0, 0.9, 0.4)
	feedback_timer = 0.8
	spark_flash = 0.0
	blood_flash = 0.0
	blood_splatters.clear()
	screen_blood_particles.clear()
	beat_queue.clear()
	_schedule_next_beat()
	_schedule_next_beat()
	queue_redraw()

func clear_blood() -> void:
	keep_blood_visible = false
	blood_splatters.clear()
	screen_blood_particles.clear()
	blood_flash = 0.0
	if not active:
		visible = false
	queue_redraw()

func trigger_execution_blood() -> void:
	keep_blood_visible = true
	visible = true
	blood_flash = 0.25
	# Убираем лишние брызги в начале добивания, чтобы чётко было видно 50 ударов и прыжок Юрико!
	blood_splatters.clear()
	screen_blood_particles.clear()
	exec_elapsed = 0.0
	exec_bone_burst_done = false
	exec_impact_timer = 0.0
	exec_impact_count = 0
	sfx_impact.play()
	queue_redraw()

func _spawn_screen_particles(count: int) -> void:
	var sz := get_viewport_rect().size
	if sz.x <= 10.0:
		sz = Vector2(1280, 720)
	var center := Vector2(sz.x * 0.5, sz.y * 0.55)
	for i in range(count):
		var ang := randf_range(0.0, TAU)
		var spd := randf_range(160.0, 1150.0)
		screen_blood_particles.append({
			"pos": center + Vector2(randf_range(-90.0, 90.0), randf_range(-70.0, 70.0)),
			"vel": Vector2(cos(ang), sin(ang)) * spd + Vector2(0.0, randf_range(-240.0, 80.0)),
			"r": randf_range(3.0, 14.0),
			"alpha": randf_range(0.70, 0.98),
		})

func _spawn_blood_splatters(count: int, scale_mult: float = 1.0) -> void:
	var sz := get_viewport_rect().size
	if sz.x <= 10.0:
		sz = Vector2(1280, 720)
	for i in range(count):
		blood_splatters.append({
			"pos": Vector2(randf_range(0.03, 0.97) * sz.x, randf_range(0.03, 0.92) * sz.y),
			"r": randf_range(16.0, 58.0) * scale_mult,
			"drip": randf_range(35.0, 160.0) * scale_mult,
			"alpha": randf_range(0.60, 0.94),
		})

func handle_parry_input(side: int) -> void:
	if not active:
		return
	var target_idx := -1
	var best_diff := 999.0
	for i in range(beat_queue.size()):
		var b: Dictionary = beat_queue[i]
		if b["resolved"]:
			continue
		var diff := absf(float(b["time"]) - elapsed)
		if diff < best_diff:
			best_diff = diff
			target_idx = i

	if target_idx == -1:
		return

	var win := _current_hit_window()
	var beat: Dictionary = beat_queue[target_idx]
	if best_diff <= win and int(beat["side"]) == side:
		beat["resolved"] = true
		parries += 1
		spark_flash = 1.0
		spark_side = side
		feedback_text = "ПАРИРОВАНО! (%d/%d)" % [parries, need_parries]
		feedback_color = Color(0.35, 1.0, 0.55)
		feedback_timer = 0.42
		sfx_clang.play()
		if sfx_parry_bass.stream != null:
			sfx_parry_bass.play()
		emit_signal("parry_hit", side)
		if parries >= need_parries:
			_finish_clash(true)
		else:
			_schedule_next_beat()
	elif best_diff <= win * 1.4:
		beat["resolved"] = true
		_register_miss("НЕ ТА СТОРОНА!")
		if active:
			_schedule_next_beat()
	else:
		_register_miss("РАНО!")

func _register_miss(msg: String) -> void:
	misses += 1
	if misses < MAX_MISSES:
		need_parries += 1
		feedback_text = msg + " (+1 ПАРИР.)"
	else:
		feedback_text = msg
	feedback_color = Color(1.0, 0.20, 0.20)
	feedback_timer = 0.48
	blood_flash = 0.85
	# Каждый мисс даёт ВСЁ БОЛЬШЕ крови на экран (на 3-м промахе сразу запускается добивание без перекрытия экрана)
	if misses < MAX_MISSES:
		_spawn_blood_splatters(10 + misses * 14, 1.0 + float(misses) * 0.20)
	sfx_impact.play()
	emit_signal("parry_miss")
	if misses >= MAX_MISSES:
		_finish_clash(false)

func _finish_clash(won: bool) -> void:
	active = false
	if won:
		blood_splatters.clear()
		screen_blood_particles.clear()
		visible = false
		queue_redraw()
		emit_signal("clash_won")
	else:
		keep_blood_visible = true
		queue_redraw()
		emit_signal("clash_lost")

func _process(delta: float) -> void:
	if not active and not keep_blood_visible:
		return

	if blood_flash > 0.0:
		blood_flash = maxf(0.0, blood_flash - delta * 2.2)

	for sp in blood_splatters:
		sp["pos"].y += delta * 20.0

	for p in screen_blood_particles:
		p["vel"].y += 980.0 * delta
		p["pos"] += p["vel"] * delta
		p["vel"] *= 0.97

	if keep_blood_visible:
		exec_elapsed += delta
		# Через 0.1 сек после удара пилой в тело (1.25s + 0.1s = 1.35s) — 350 частиц крови + звук разлома!
		if not exec_bone_burst_done and exec_elapsed >= 1.35:
			exec_bone_burst_done = true
			blood_flash = 1.0
			_spawn_screen_particles(350)
			_spawn_blood_splatters(24, 1.35)
			sfx_impact.play()
			if sfx_bone.stream != null:
				sfx_bone.play()
		if exec_impact_count > 0:
			exec_impact_timer -= delta
			if exec_impact_timer <= 0.0:
				exec_impact_timer = 0.22
				exec_impact_count -= 1
				blood_flash = 0.75
				_spawn_blood_splatters(10, 1.1)
				sfx_impact.play()

	if not active:
		queue_redraw()
		return

	elapsed += delta
	if feedback_timer > 0.0:
		feedback_timer -= delta
	if spark_flash > 0.0:
		spark_flash = maxf(0.0, spark_flash - delta * 4.5)

	var win := _current_hit_window()
	for i in range(beat_queue.size()):
		var b: Dictionary = beat_queue[i]
		if not b["resolved"]:
			if not b["ticked"] and elapsed >= float(b["time"]) - 0.02:
				b["ticked"] = true
				sfx_tick.play()
			if elapsed > float(b["time"]) + win:
				b["resolved"] = true
				_register_miss("ПРОПУСК!")
				if not active:
					return
				_schedule_next_beat()

	queue_redraw()

func _draw() -> void:
	if not active and not keep_blood_visible:
		return
	var sz := get_viewport_rect().size
	var cx := sz.x * 0.5
	var cy := sz.y * 0.68

	if blood_flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, sz), Color(0.65, 0.0, 0.0, blood_flash * 0.48))

	for sp in blood_splatters:
		var p: Vector2 = sp["pos"]
		var r: float = sp["r"]
		var a: float = sp["alpha"]
		draw_circle(p, r, Color(0.50, 0.02, 0.02, a))
		draw_rect(Rect2(p.x - r * 0.18, p.y, r * 0.36, sp["drip"]), Color(0.42, 0.01, 0.01, a * 0.85))

	for pt in screen_blood_particles:
		draw_circle(pt["pos"], pt["r"], Color(0.75, 0.02, 0.02, pt["alpha"]))

	if not active:
		return

	draw_rect(Rect2(Vector2.ZERO, sz), Color(0.08, 0.0, 0.0, 0.25 + spark_flash * 0.12))

	if spark_flash > 0.0:
		var sx := cx + float(spark_side) * 45.0
		var sy := cy - 120.0
		draw_circle(Vector2(sx, sy), 95.0 * spark_flash, Color(1.0, 0.92, 0.55, spark_flash * 0.48))
		for k in range(10):
			var ang := float(k) * (TAU / 10.0) + spark_flash * 2.0
			var p1 := Vector2(sx, sy) + Vector2(cos(ang), sin(ang)) * (25.0 + (1.0 - spark_flash) * 90.0)
			var p2 := Vector2(sx, sy) + Vector2(cos(ang), sin(ang)) * (65.0 + (1.0 - spark_flash) * 160.0)
			draw_line(p1, p2, Color(1.0, 0.95, 0.7, spark_flash), 3.5)

	var font := ThemeDB.fallback_font
	var speed_x := 0.78 / current_interval
	var header := "АТАКА ЮРИКО!   ОТБИТО: %d / %d   |   РАНЫ: %d / %d   (x%.1f)" % [parries, need_parries, misses, MAX_MISSES, speed_x]
	draw_string(font, Vector2(cx - 260.0, cy - 125.0), header, HORIZONTAL_ALIGNMENT_CENTER, 520.0, 20, Color(1.0, 0.92, 0.85))

	var bar_w := 440.0
	var bar_rect := Rect2(cx - bar_w * 0.5, cy - 18.0, bar_w, 36.0)
	draw_rect(bar_rect, Color(0.08, 0.09, 0.12, 0.85))
	draw_rect(bar_rect, Color(0.45, 0.48, 0.55, 0.8), false, 2.0)

	var zone_w := 56.0
	draw_rect(Rect2(cx - zone_w * 0.5, cy - 22.0, zone_w, 44.0), Color(0.25, 0.95, 0.45, 0.22))
	draw_rect(Rect2(cx - zone_w * 0.5, cy - 22.0, zone_w, 44.0), Color(0.4, 1.0, 0.6, 0.9), false, 2.5)

	var win := _current_hit_window()
	for b in beat_queue:
		if b["resolved"]:
			continue
		var dt := float(b["time"]) - elapsed
		var lead := float(b["lead"])
		if dt > lead * 1.4 or dt < -win:
			continue
		var side := int(b["side"])
		var norm := dt / lead
		var bx := cx + (float(side) * norm * (bar_w * 0.46))
		var col := Color(0.25, 0.85, 1.0) if side == -1 else Color(1.0, 0.72, 0.2)
		var label := "Q / ЛКМ" if side == -1 else "E / ПКМ"
		var r := 18.0 if absf(dt) > win else 23.0
		draw_circle(Vector2(bx, cy), r, col)
		draw_circle(Vector2(bx, cy), r, Color.WHITE, false, 2.0)
		draw_string(font, Vector2(bx - 42.0, cy + 44.0), label, HORIZONTAL_ALIGNMENT_CENTER, 84.0, 16, col)

	draw_string(font, Vector2(cx - bar_w * 0.5, cy - 36.0), "← [Q / ЛКМ]", HORIZONTAL_ALIGNMENT_LEFT, 160.0, 18, Color(0.25, 0.85, 1.0))
	draw_string(font, Vector2(cx + bar_w * 0.5 - 160.0, cy - 36.0), "[E / ПКМ] →", HORIZONTAL_ALIGNMENT_RIGHT, 160.0, 18, Color(1.0, 0.72, 0.2))

	if feedback_timer > 0.0 and feedback_text != "":
		draw_string(font, Vector2(cx - 180.0, cy - 72.0), feedback_text, HORIZONTAL_ALIGNMENT_CENTER, 360.0, 26, feedback_color)
