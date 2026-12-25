extends RefCounted
## Thunder to the strokes of lightning in Weather.strokes. The channel is laid out in space, from its foot up to the cloud and then some way through it; every part of it is heard when its sound has come
## through the air to where the car is then, at 343 m/s: the nearest first, the farthest last, so the length of the rumble is the length of the channel. Air takes the high notes, more with every
## kilometre: near parts clap, far ones only roll. The walls of the gorge give the strong claps back from where they stand. Nothing here is a recording of a whole thunder: each is laid
## together anew out of 35 pieces of real ones. docs/audio.md, "Thunder".
const Voices := preload("res://game/audio/voices.gd")
const Contact := preload("res://game/audio/contact_bank.gd")
const BUS := &"Thunder"
const AIR := 343.0
const LOUD := 0.26                         ## loudest tenth of a second of the strongest part of a full stroke 1 km away, in the car
const RAYS := 16
const FADE := 0.7                          ## s in which it goes when the drive begins anew

var player: Voices
var bank: Contact
var takes := {}                            ## family -> [streams, gains, bag, last]
var pan: AudioEffectPanner
var rng := RandomNumberGenerator.new()
var parts := []                            ## what is still on its way: [place, moment on Weather.clock, gain, seconds after it (return strokes)]
var late := []                             ## echoes: [moment, gain, metres it has come, share of high notes, side]
var seen := -1e9
var walls := PackedVector3Array()          ## where the ground stands up round the car, by direction; y = -1e9: nothing
var size := PackedFloat32Array()
var ray := 0
var side := 0.0
var dying := 0.0
var level := 1.0
var ids := PackedInt64Array()
var spent := 0
var tracing := false
var trace := []

func open(owner: Node) -> void:
	bank = Contact.of(owner, "weather"); rng.seed = 73310; seen = Weather.clock; var b := AudioServer.bus_count; AudioServer.add_bus(); AudioServer.set_bus_name(b, BUS); AudioServer.set_bus_send(b, &"GameAudio")
	pan = AudioEffectPanner.new(); AudioServer.add_bus_effect(b, pan); player = Voices.new(); owner.add_child(player); player.open(28, BUS); walls.resize(RAYS); size.resize(RAYS)
	for f: String in ["clap_", "peal_", "roll_"]:
		var s: Array[AudioStreamWAV] = []; var g := PackedFloat32Array(); var i := 0
		while bank.info.has(f + str(i)): s.append(bank.stream(f + str(i))); g.append(bank.gain(f + str(i))); i += 1
		takes[f] = [s, g, [], -1]

func close() -> void:
	player.stop(); player.stream = null; player.pb = null
	if AudioServer.get_bus_index(BUS) >= 0: AudioServer.remove_bus(AudioServer.get_bus_index(BUS))

## a new drive: what rolls dies away, what is on its way is not heard any more
func reset() -> void: parts.clear(); late.clear(); seen = Weather.clock; dying = FADE if not ids.is_empty() else 0.0

func fade(x: float) -> void: level = x; player.volume_db = linear_to_db(maxf(x * (dying / FADE if dying > 0.0 else 1.0), 0.000001))

static func _far(way: float) -> float: return pow(1000.0 / maxf(way, 300.0), 0.55)          ## less than 1/r: the ground and the cloud keep some of it together

func step(st: CarState, dt: float, gain: float) -> void:
	for s: Array in Weather.strokes: if s[0] > seen: seen = s[0]; _lay(s, st.xform.origin)
	if dying > 0.0:
		dying -= dt; fade(level)
		if dying <= 0.0: for i in ids: player.pb.stop_stream(i)
		if dying <= 0.0: dying = 0.0; ids.clear(); fade(level)
	if parts.is_empty() and late.is_empty(): spent = 0; return
	var begin := Time.get_ticks_usec() if tracing else 0; var ear := st.xform.origin + Vector3(0.0, 1.1, 0.0); var now := Weather.clock; _scan(ear)
	var i := 0
	while i < parts.size():
		var p: Array = parts[i]; var way := ear.distance_to(p[0])
		if now - p[1] - p[3] < way / AIR: i += 1; continue
		parts.remove_at(i)
		if now - p[1] - p[3] > way / AIR + 1.0: continue
		var to: Vector3 = p[0] - ear; var a := st.xform.basis.x.dot(to) / way; _play(p[2] * _far(way), way, 1.0, a, gain); _answer(p, ear, way, st.xform.basis.x)
	i = 0
	while i < late.size():
		var e: Array = late[i]
		if now < e[0]: i += 1; continue
		late.remove_at(i); _play(e[1], e[2], e[3], e[4], gain)
	if tracing: spent = Time.get_ticks_usec() - begin

## the channel in pieces, each with a strength of its own: what lies across the line to the ear claps, what points to it only draws the thunder out
func _lay(s: Array, ear: Vector3) -> void:
	var foot: Vector3 = s[1]; var h := clampf(s[2], 200.0, 5000.0); var strength := clampf(s[3], 0.05, 1.0); var ground: bool = s.size() < 7 or s[6]; var at := foot; var made := []
	if ground:
		var n := clampi(int(h / 130.0), 2, 12); var up := h / n
		for i in n: var next := at + Vector3(rng.randfn(0.0, 0.42) * up, up, rng.randfn(0.0, 0.42) * up); made.append([at, next, 1.0]); at = next
	else: at.y += h
	# in the cloud it runs on, level and crooked, one or two arms, never towards the ear: what is seen is heard first
	var away := atan2(foot.z - ear.z, foot.x - ear.x)
	var arms := 1 + int(rng.randf() < 0.3 + 0.5 * strength)
	for a in arms:
		var from := at; var angle := away + rng.randf_range(-1.5, 1.5); var far := lerpf(700.0, 2300.0, strength) * rng.randf_range(0.7, 1.3) / sqrt(arms); var n := clampi(int(far / 170.0), 3, 12)
		for i in n: angle += rng.randfn(0.0, 0.45); var next := from + Vector3(cos(angle), rng.randfn(0.03, 0.12), sin(angle)) * far / n; made.append([from, next, 0.80]); from = next
	var o := []
	for m: Array in made:
		var mid: Vector3 = (m[0] + m[1]) * 0.5; var way := (mid - ear).normalized(); var along := absf(way.dot((m[1] - m[0]).normalized())); o.append([mid, s[0], strength * m[2] * lerpf(1.0, 0.45, along * along) * db_to_linear(clampf(rng.randfn(-3.0, 6.0), -18.0, 6.0)), 0.0])
	o.sort_custom(func(x: Array, y: Array) -> bool: return ear.distance_squared_to(x[0]) < ear.distance_squared_to(y[0]))
	# two parts less than a third of a second apart are one for the ear
	var last := -1e9; var kept := []
	for p: Array in o:
		var way := ear.distance_to(p[0])
		if way - last < 0.32 * AIR and not kept.is_empty(): var q: Array = kept[-1]; q[2] = sqrt(q[2] * q[2] + p[2] * p[2]); continue
		last = way; kept.append(p)
	# chance shapes the thunder, not how loud its strongest part is
	var top := 0.0; for p: Array in kept: top = maxf(top, p[2] * _far(ear.distance_to(p[0])))
	var scale := LOUD * pow(strength, 0.6) * _far(ear.distance_to(foot)) / maxf(top, 1e-6); for p: Array in kept: p[2] *= scale
	parts.append_array(kept)
	# return strokes run through the lower channel once more
	var after: PackedFloat32Array = s[5] if s.size() > 5 else PackedFloat32Array()
	if ground:
		for i in range(1, mini(after.size(), 3)): var p: Array = kept[rng.randi_range(0, mini(1, kept.size() - 1))]; parts.append([p[0], s[0], p[2] * rng.randf_range(0.35, 0.75), after[i]])
	if tracing: trace.append([Weather.clock, "stroke", ear.distance_to(foot), parts.size()])

## where the ground stands up round the car: one direction in every picture
func _scan(ear: Vector3) -> void:
	ray = (ray + 1) % RAYS; walls[ray] = Vector3(0.0, -1e9, 0.0); size[ray] = 0.0
	if ear.x < -40.0 or not Track.blocks.has("land"): return
	var a := TAU * ray / RAYS; var x := cos(a); var z := sin(a); var d := 14.0
	while d < 420.0:
		var h := Track.land_at(ear.x + x * d, ear.z + z * d) - ear.y
		if h > 9.0 and h > 0.30 * d:
			var top := Track.land_at(ear.x + x * (d + 30.0), ear.z + z * (d + 30.0)) - ear.y; walls[ray] = Vector3(ear.x + x * d, ear.y + h * 0.7, ear.z + z * d); size[ray] = clampf(maxf(h, top) / (d * 0.55 + 12.0), 0.0, 1.0); return
		d += 7.0 + 0.06 * d

## a strong part comes back from the walls, each at its own time: way to the wall and from there to the ear, less the straight way
func _answer(p: Array, ear: Vector3, way: float, right: Vector3) -> void:
	var g: float = p[2] * _far(way)
	if g < 0.012: return
	var best := []
	for i in RAYS:
		if size[i] < 0.15: continue
		var more: float = walls[i].distance_to(p[0]) + walls[i].distance_to(ear) - way
		if more > 25.0: best.append([size[i] * rng.randf_range(0.6, 1.4), more, right.dot((walls[i] - ear).normalized())])
	best.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	for e: Array in best.slice(0, 2 if g > 0.04 else 1): if late.size() < 16: late.append([Weather.clock + e[1] / AIR, g * 0.42 * minf(e[0], 1.0) * way / (way + e[1]), way + e[1], 0.55, e[2]])

## one piece at the ear: way decides what of its high notes is left
func _play(g: float, way: float, clear: float, a: float, gain: float) -> void:
	if dying > 0.0: return
	var bright := exp(-way / 2200.0) * clear; var dull := exp(-way / 9000.0); side += (clampf(a, -1.0, 1.0) * 0.42 - side) * 0.4; pan.pan = side
	if rng.randf() < bright * 2.2: _shot("clap_", g * 1.1, rng.randf_range(0.82, 1.14), gain)
	else: _shot("peal_", g * dull * 1.2, rng.randf_range(0.76, 1.16), gain)
	if way > 900.0 and rng.randf() < 0.55: _shot("roll_", g * 0.95, rng.randf_range(0.78, 1.18), gain)
	if tracing: trace.append([Weather.clock, "part", way, linear_to_db(g)])

func _shot(f: String, g: float, pitch: float, gain: float) -> void:
	if g < 0.004: return
	var t: Array = takes[f]; var bag: Array = t[2]
	if bag.is_empty():
		bag.assign(range(t[0].size()))
		for a in range(bag.size() - 1, 0, -1): var b := rng.randi_range(0, a); var s: int = bag[a]; bag[a] = bag[b]; bag[b] = s
		if bag.back() == t[3]: bag.reverse()
	var pick: int = bag.pop_back(); t[3] = pick; ids.append(player.shot(t[0][pick], g * gain * t[1][pick], pitch))
	if ids.size() > 40: ids = ids.slice(16)
