class_name DriverRig
extends RefCounted
## Light rig of the driver's arms (tools/car/hand_rig.py is the reference): solves shoulder, elbow, forearm and wrist for the pose a movement asks for and for the pose the sleeve was baked in;
## the difference moves its points in skin.gdshader. Hand, wrist and elbow go to the gloves (glove.gd). Movements and arm table come from docs/HANDS.md (assets/car/hands.json).
## All in film axes (x right, y forward, z up); the left arm is worked out as a right one and mirrored.

const UA := 0.285
const FA := 0.270
const RIM := 0.159
const STAND := 0.031
const CX := -0.37
const CH := 23                             ## channels of a movement: 15 finger hinges (how far they open against the grip, 0 .. -1), back tilt, finger tilt, along / outwards / to the driver (mm), elbow plane, shoulder forward / up (mm)
const CLOSE := Vector2(66.0, 78.0)         ## the hands towards each other over the top (degrees up the rim, both together): from here on they lie more along the rim, with the thumb closer to it, out of each other's way
enum { HOLD, SLIDE, FEED, FLY, TO_LEVER, AT_LEVER, FROM_LEVER }

var palm := Vector3.ZERO
var shoulder := Vector3.ZERO
var e1 := Vector3.ZERO
var e2 := Vector3.ZERO
var ez := Vector3.ZERO
var centre := Vector3.ZERO
var base := PackedFloat32Array()           ## 6 numbers every 5 degrees from u = -85: what the meshes were baked with
var arm := PackedFloat32Array()            ## the same for the driver of the study
var seat := PackedVector2Array()           ## where the rim lies in the hand of the game, for the same places: nearer to the wrist, off the palm (mm)
var moves := {}
var samples := 41
var clock := 73.0                          ## place of a hand at home, degrees from 12 o'clock

var want := PackedFloat32Array()
var shown: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array()]
var err: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array()]
var last := PackedInt32Array([0, 0])
var push := Vector2.ZERO                   ## up, sideways, in g
var give := PackedVector2Array([Vector2.ZERO, Vector2.ZERO])
var give_v := PackedVector2Array([Vector2.ZERO, Vector2.ZERO])
var hand_b: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]                              ## the hands as right hands: frame (to the knuckles, to the thumb, out of the back), wrist, elbow
var hand_w := PackedVector3Array([Vector3.ZERO, Vector3.ZERO])
var hand_e := PackedVector3Array([Vector3.ZERO, Vector3.ZERO])
var hand_s := PackedVector3Array([Vector3.ZERO, Vector3.ZERO])                          ## shoulder
var moved := PackedVector3Array([Vector3.ZERO, Vector3.ZERO])                            ## elbow against the one the sleeve was baked with
# solution of the arm
var sh := Vector3.ZERO
var el := Vector3.ZERO
var wr := Vector3.ZERO
var hb := Basis.IDENTITY

func _init(path: String) -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	palm = Vector3(d.palm[0], d.palm[1], d.palm[2]); shoulder = Vector3(d.shoulder[0], d.shoulder[1], d.shoulder[2]); centre = Vector3(d.wheel_c[0], d.wheel_c[1], d.wheel_c[2]); var w: Array = d.wheel
	e1 = Vector3(w[0][0], w[1][0], w[2][0]); e2 = Vector3(w[0][1], w[1][1], w[2][1]); ez = Vector3(w[0][2], w[1][2], w[2][2])
	for r: Array in d.base: base.append_array(PackedFloat32Array(r))
	for r: Array in d.arm: arm.append_array(PackedFloat32Array(r))
	for r: Array in d.seat: seat.append(Vector2(r[0], r[1]))
	samples = int(d.samples); clock = d.clock
	for k: String in d.moves:
		var v := PackedFloat32Array()
		for r: Array in d.moves[k].v: v.append_array(PackedFloat32Array(r))
		moves[k] = v
	want.resize(CH)
	for i in 2: shown[i].resize(CH); err[i].resize(CH)

## how far the hinges of the fingers stay closed in every movement, 15 shares for each of its samples (glove.json)
func fingers(close: Dictionary) -> void:
	for k: String in moves:
		var v: PackedFloat32Array = moves[k]
		for r in samples: for c in 15: v[r * CH + c] = close[k][r][c]
		moves[k] = v

## the arms give a little on bumps and in bends: a soft spring for each, elbow and wrist follow it while the palm stays on the rim. acc: acceleration of the car, m/s2
func sway(acc: Vector3, delta: float) -> void:
	var left := minf(delta, 0.1); var up := clampf(acc.y / 9.81, -1.6, 1.6); var side := clampf(acc.x / 9.81, -1.3, 1.3)
	while left > 0.0:
		var h := minf(left, 0.004); left -= h; push += (Vector2(up, side) - push) * minf(h * 45.0, 1.0)
		for i in 2: var w := 32.0 + 5.0 * i; give_v[i] += ((push - give[i]) * w * w - give_v[i] * w * 0.95) * h; give[i] += give_v[i] * h

func reset() -> void:
	push = Vector2.ZERO
	for i in 2: give[i] = Vector2.ZERO; give_v[i] = Vector2.ZERO
	for i in 2: err[i].fill(0.0); shown[i].fill(0.0); last[i] = -1

func _add(move: String, phase: float, weight: float) -> void:
	var v: PackedFloat32Array = moves[move]; var x := clampf(phase, 0.0, 1.0) * (samples - 1.0001); var i := int(x); var t := x - i; var a := i * CH; var b := a + CH
	for c in CH: want[c] += weight * lerpf(v[a + c], v[b + c], t)

var aside := PackedFloat32Array([0.0, 0.0])  ## by how much each hand does so, degrees
func _turn(i: int, u: float, close: float) -> float: aside[i] = (0.23 * clampf(u - 75.0, 0.0, 46.0) + 0.25 * clampf(-45.0 - u, 0.0, 36.0)) * close; return aside[i]

## channels of hand i for its state; joins between movements are taken over smoothly, never jumped
func _want(i: int, state: int, phase: float, effort: float, seed_: float, finger: float, delta: float, along: float) -> void:
	want.fill(0.0); var calm := 1.0; var bump := sin(PI * clampf(phase, 0.0, 1.0))
	match state:
		SLIDE: _add("slide", phase, 1.0); calm = 1.0 - 0.8 * bump
		FEED: _add("feed", phase, 1.0); calm = 1.0 - 0.8 * bump
		FLY: _add("fly", phase, 1.0); calm = 1.0 - bump; want[19] *= 0.85 + 0.3 * seed_
		TO_LEVER, AT_LEVER, FROM_LEVER: calm = 0.0
	_add("hold", 0.40 + 0.6 * effort, calm); _add("pull", effort, calm * 0.8); want[15] += 1.2 * finger; want[16] -= 1.2 * finger; want[12] -= 0.10 * finger; want[13] -= 0.10 * finger; want[14] -= 0.10 * finger; want[20] += 1.5 * finger; want[3] -= 0.07 * finger; want[4] -= 0.04 * finger; want[6] -= 0.03 * finger      # the hand goes a little with the finger at the paddle, the middle finger most
	if state >= SLIDE and state <= FLY: want[20] += (seed_ - 0.5) * 4.0 * bump; want[15] += (fposmod(seed_ * 7.13, 1.0) - 0.5) * 3.0 * bump
	var y := give[i].x; var x := give[i].y * (1.0 if i == 1 else -1.0); want[15] += 1.1 * y; want[16] -= 0.7 * y; want[20] += 2.6 * y + 2.0 * x; want[21] -= 2.0 * y; want[22] -= 3.5 * y - 1.5 * x
	want[16] += along; var s := shown[i]; var e := err[i]
	if last[i] != state:
		if last[i] >= 0: for c in CH: e[c] = s[c] - want[c]
		last[i] = state
	var k := exp(-delta / 0.035)
	for c in CH: e[c] *= k; s[c] = want[c] + e[c]
	shown[i] = s; err[i] = e

func _solve(h: float, table: PackedFloat32Array, ch: PackedFloat32Array, use: bool) -> void:
	var x := clampf((-h + 85.0) / 5.0, 0.0, table.size() / 6.0 - 1.001); var i := int(x) * 6; var t := x - int(x)
	var b := deg_to_rad(lerpf(table[i], table[i + 6], t) + (ch[15] if use else 0.0)); var g := deg_to_rad(lerpf(table[i + 1], table[i + 7], t) + (ch[16] if use else 0.0)); var sw := deg_to_rad(lerpf(table[i + 2], table[i + 8], t) + (ch[20] if use else 0.0))
	var p := deg_to_rad(clock + h); var er := e1 * sin(p) + e2 * cos(p); var up := e2 * sin(p) - e1 * cos(p); var n := er * cos(b) + ez * sin(b); var d := (er * sin(b) - ez * cos(b)) * cos(g) + up * sin(g); hb = Basis(d, n.cross(d), n)
	var q := centre + er * RIM; sh = shoulder + Vector3(-lerpf(table[i + 3], table[i + 9], t), lerpf(table[i + 4], table[i + 10], t), lerpf(table[i + 5], table[i + 11], t)) * 0.001
	var at := palm; var off := STAND
	if use:                                                                # the way off the rim turns with the palm: always out of the grip, wherever the hand sits
		var o := deg_to_rad(lerpf(table[i], table[i + 6], t) - 15.0); q += ((er * cos(o) + ez * sin(o)) * ch[18] - up * ch[17] + (ez * cos(o) - er * sin(o)) * ch[19]) * 0.001; sh += Vector3(0.0, ch[21], ch[22]) * 0.001
		var s := seat[int(x)].lerp(seat[int(x) + 1], t) * 0.001; at -= Vector3(cos(g), -sin(g), 0.0) * s.x; off += s.y
	wr = q + n * off - hb * at; var v := wr - sh; var l := v.length(); var e := v / l; var l2 := minf(l, (UA + FA) * 0.999); var a := (UA * UA - FA * FA + l2 * l2) / (2.0 * l2); var k := sqrt(maxf(UA * UA - a * a, 1e-9)); var dn := Vector3(0.35, 0.0, -1.0)
	el = sh + e * a + (dn - e * dn.dot(e)).normalized().rotated(e, sw) * k; wr = sh + e * l2 if l > l2 else wr

static func _frame(x: Vector3, y: Vector3) -> Basis: x = x.normalized(); y = (y - x * x.dot(y)).normalized(); return Basis(x, y, x.cross(y))

## hand i (0 left, 1 right) at hand_angle h; film: the mesh as it was baked
func pose(i: int, h: float, state: int, phase: float, effort: float, seed_: float, finger: float, delta: float, film: bool, close := 0.0) -> void:
	var a := -h if i == 0 else h
	if film:                                                               # hand and shoulder of the film; the arm turns about the line between them until the wrist is straight, as in the game
		shown[i].fill(0.0); err[i].fill(0.0); last[i] = -1; _solve(a, base, shown[i], false); var l0 := el; var x := clampf((-a + 85.0) / 5.0, 0.0, arm.size() / 6.0 - 1.001); var k := int(x) * 6; var t := x - int(x); el = sh + Basis((wr - sh).normalized(), deg_to_rad(lerpf(arm[k + 2], arm[k + 8], t) - lerpf(base[k + 2], base[k + 8], t))) * (el - sh); moved[i] = el - l0
	else: _want(i, state, phase, effort, seed_, finger, delta, _turn(i, -a, close * (1.0 - 0.6 * finger))); _solve(a, arm, shown[i], true); moved[i] = Vector3.ZERO
	hand_b[i] = hb; hand_w[i] = wr; hand_e[i] = el; hand_s[i] = sh
