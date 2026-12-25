class_name DriverGlove
extends RefCounted
## The two gloves: points, bones, finger angles and light (docs/gloves.md; made by tools/car/glove). DriverRig says where hand and forearm are and how far a movement opens the fingers,
## this turns it into bones: grip on the rim there, fingers that give way to the spokes, index finger at the paddle, fist round the lever. Everything is worked out as a right hand in film axes.

const DIR := "res://assets/car/"
var info := {}
var nodes: Array[MeshInstance3D] = []
var mats: Array[ShaderMaterial] = []
var joints := PackedVector3Array()
var hinges := PackedVector3Array()
var out := PackedVector3Array()
var along := PackedVector3Array()
var fists := PackedFloat32Array()          ## 25 angles (spread, twist, three hinges; index .. little, thumb) every 5 degrees up the rim from -85
var thumbs := PackedFloat32Array()         ## thirteen poses of the thumb from the rim to let go, for the same places
var lifted := 0.0
var spokes := PackedFloat32Array()         ## how they give way: place on the rim, turn of the wheel under the hand every 5 degrees from -180
var middle := PackedFloat32Array()         ## how the middle finger makes room for the blade that is pulled to the rim
var blades := PackedFloat32Array()         ## index finger: place, turn, on its way / on the blade / pulled
var lever_q := PackedFloat32Array()
var film_q := PackedFloat32Array()
var film_b := PackedFloat32Array()
var lever_f := PackedFloat32Array()        ## hand frame, wrist, elbow of the twenty poses at the lever
var film_f := PackedFloat32Array()
var light := {}
var blade_g: Array = []
var q := PackedFloat32Array()              ## the angles of the hand that is being worked out, degrees
var free := PackedFloat32Array()           ## the way of its thumb
var shut := PackedFloat32Array([1, 1, 1, 1, 1, 1])
var roll := Vector4.ZERO                 ## turn of the wheel since the last picture, clock; w: 1 = ScenePass wants to know the way of the gloves (car_way.gdshaderinc)
var turns: Array[PackedVector4Array] = [PackedVector4Array(), PackedVector4Array()]      ## a pair for each hand: a material keeps the array it was given, not a copy
var shifts: Array[PackedVector4Array] = [PackedVector4Array(), PackedVector4Array()]

func _init(shader: String) -> void:
	info = JSON.parse_string(FileAccess.get_file_as_string(DIR + "glove.json")); var raw := Pressed.bytes(DIR + "glove.bin"); var part := func(k: String) -> PackedByteArray: var a: Array = info.at[k]; return raw.slice(int(a[0]), int(a[0]) + int(a[1]))
	var floats := func(k: String) -> PackedFloat32Array: return (part.call(k) as PackedByteArray).to_float32_array()
	joints = _points(info.joints); hinges = _points(info.hinges); out = _points(info.out); along = _points(info.along); fists = floats.call("fists"); thumbs = floats.call("thumbs"); spokes = floats.call("spokes"); blades = floats.call("blades"); middle = floats.call("middle"); lever_q = floats.call("lever_q"); film_q = floats.call("film_q"); film_b = floats.call("film_b"); lever_f = floats.call("lever_f"); film_f = floats.call("film_f"); blade_g = info.blade_g
	for k in ["L_diff", "L_film", "L_eye", "R_diff", "R_film", "R_eye", "lever_diff", "lever_film", "lever_eye"]: light[k] = floats.call(k)
	q.resize(25); free.resize(65); for i in 2: turns[i].resize(17); shifts[i].resize(17)
	var flat := func(k: String, n: int) -> PackedVector3Array:
		var f: PackedFloat32Array = floats.call(k); var v := PackedVector3Array(); v.resize(n)
		for i in n: v[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
		return v
	var n := int(info.points); var uf: PackedFloat32Array = floats.call("uv"); var uv := PackedVector2Array(); uv.resize(n)
	for i in n: uv[i] = Vector2(uf[i * 2], uf[i * 2 + 1])
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = flat.call("pos", n); a[Mesh.ARRAY_NORMAL] = flat.call("nor", n); a[Mesh.ARRAY_TANGENT] = floats.call("tan"); a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_CUSTOM0] = part.call("bones"); a[Mesh.ARRAY_CUSTOM1] = part.call("weights"); a[Mesh.ARRAY_CUSTOM2] = part.call("extra")
	var form := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT)
	for i in 2:
		a[Mesh.ARRAY_INDEX] = (part.call("idx" if i == 0 else "idx_left") as PackedByteArray).to_int32_array(); var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, form); var s := ShaderMaterial.new(); s.shader = load(shader); s.set_shader_parameter(&"tex_a", load(DIR + "glove_a.webp")); s.set_shader_parameter(&"tex_n", load(DIR + "glove_n.webp")); s.set_shader_parameter(&"mark", load(DIR + "glove_mark.png")); s.set_shader_parameter(&"mirror", 1.0 if i == 0 else 0.0); mats.append(s)
		var d := MeshInstance3D.new(); d.name = ["GloveLeft", "GloveRight"][i]; d.mesh = m; d.material_override = s; d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; d.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; d.custom_aabb = AABB(Vector3(-0.9, 0.1, -1.4), Vector3(1.4, 1.2, 1.6)); nodes.append(d)

func _points(a: Array) -> PackedVector3Array:
	var v := PackedVector3Array(); v.resize(a.size() / 3)
	for i in v.size(): v[i] = Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2])
	return v

const PASS: Array[float] = [1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]      ## where the thumb has to get past the rim it needs all its room; high up it lies beside the index finger in front of the rim and is as near as it can be
## grip on the rim u degrees up its side, wheel turned on by g under the hand; close: 15 numbers, how far the hinges stay closed; aside: the hand makes room for the other one (DriverRig.CLOSE); over: the other thumb lies in the way on the inside of the rim, this one goes in front of it (over the top it is round the rim, out of the way); front: the thumb of a hand that turns the wheel fast (ahead())
func grip(u: float, g: float, close: PackedFloat32Array, aside: float, over := false, front := false) -> void:
	var x := clampf((u + 85.0) / 5.0, 0.0, 42.999); var i := int(x); var t := x - i; var a := i * 25; var y := fposmod(g + 180.0, 360.0) / 5.0; var j := int(y) % 72; var s := y - int(y); var j2 := (j + 1) % 72; var c := (i * 72 + j) * 25; var d := (i * 72 + j2) * 25
	for k in 65: free[k] = lerpf(thumbs[i * 65 + k], thumbs[i * 65 + 65 + k], t)
	for k in 13: var by := aside * PASS[k] * (1.0 if k < 7 or u < 0.0 else 0.0); free[k * 5] -= 0.60 * by; free[k * 5 + 1] += 0.30 * by; free[k * 5 + 2] += 0.69 * by      # its first metacarpal comes nearer to the fingers by as much as the hand turns along the rim
	for k in 20: q[k] = lerpf(fists[a + k], fists[a + 25 + k], t) + lerpf(lerpf(spokes[c + k], spokes[d + k], s), lerpf(spokes[c + 1800 + k], spokes[d + 1800 + k], s), t)
	q[2] -= 0.95 * aside; q[12] += 0.45 * aside; q[17] += 0.85 * aside       # the hand turned aside: index finger out of the rim, ring and little finger after it
	lifted = deg_to_rad(lerpf(lerpf(spokes[c + 20], spokes[d + 20], s), lerpf(spokes[c + 1820], spokes[d + 1820], s), t))
	if lifted < 0.6: lifted = 0.6 * smoothstep(0.27, 0.33, lifted)           # a resting thumb lies on the rim or on the front of the spoke, never on its way between them
	if front or (over and way[0] < 0.3): lifted = maxf(lifted, 0.625)
	_close(close, u)

func _close(close: PackedFloat32Array, u: float) -> void:
	var all := 0.0
	for f in 5:
		var m := 0.0
		for h in 3:
			var k := clampf(1.0 + close[f * 3 + h], 0.0, 1.0); m += k / 3.0
			if f < 4: q[f * 5 + 2 + h] *= k
		shut[f] = m; all += m * 0.2
	var let := clampf((1.0 - shut[4]) * 1.4, 0.0, 1.0)
	if u > HIGH: let = maxf(let, 0.625) if let > 0.2 else 0.0                  # over the top its way leads far out: it goes it or it does not, a share of it would be a thumb that stands off
	lifted = maxf(lifted, let); _thumb(lifted)
	shut[5] = clampf(all * 1.6 - 0.6, 0.0, 1.0)

## A driver who turns the wheel fast does not hook his thumb round the rim, a spoke would hit it: it comes to the front while the hand is still at the side, where it only rolls over the edge, and stays there until the hand is down again. So it swings out over the top only when a spoke
## comes slowly under a hand that rests there. i: hand, u: where it is
const HIGH := 40.0
const FAST := 250.0                        ## degrees a second up the rim
var forward: Array[bool] = [false, false]
var was := PackedFloat32Array([0.0, 0.0])
func ahead(i: int, u: float, delta: float) -> bool:
	if delta > 0.0:
		if (u - was[i]) / delta > FAST and u > -HIGH: forward[i] = true
		elif u < HIGH: forward[i] = false
		elif way[i] > 0.55: forward[i] = true
	was[i] = u; return forward[i]

## the thumb does not stretch, it lifts off on a way of thirteen poses that leads through nothing, out round the rim and back in front of it: 0 on the rim, 0.6 on the cover of a spoke that comes under it, 1 let go
var lift := 0.0
func _thumb(x: float) -> void:
	lift = clampf(x, 0.0, 1.0); var y := lift * 11.999; var i := int(y)
	for k in 5: q[20 + k] = lerpf(free[i * 5 + k], free[i * 5 + 5 + k], y - i)

## the index finger goes from where it is to the blade: over a pose stretched out beside it, then behind it. reach 0 .. 1, travel of the blade, blade of its own side or the other one.
## Where the wheel has turned the blade away from the finger it is not stretched after it, it only opens a little
func at_blade(u: float, g: float, reach: float, travel: float, vary: float) -> void:
	var off := maxf(-12.0 - g, g - 24.0) if g < 62.0 else maxf(100.0 - g, g - 136.0); var near := 1.0 - smoothstep(0.0, 16.0, off)
	for k in 3: q[2 + k] *= 1.0 - 0.3 * reach * (1.0 - near)
	reach *= near
	if reach <= 0.0: return
	var x := clampf((u - info.blade_u[0]) / 10.0, 0.0, info.blade_u[2] - 1.001); var i := int(x); var t := x - i; var row := clampf((g + 12.0) / 12.0, 0.0, 2.999) if g < 62.0 else 4.0 + clampf((g - 100.0) / 12.0, 0.0, 2.999); var j := int(row); var s := row - j; var a := (i * 8 + j) * 15; var b := a + 120
	for k in 5: _way(k, reach, vary * OTHERWISE[k] + lerpf(lerpf(blades[a + k], blades[a + 15 + k], s), lerpf(blades[b + k], blades[b + 15 + k], s), t), lerpf(lerpf(lerpf(blades[a + 5 + k], blades[a + 20 + k], s), lerpf(blades[b + 5 + k], blades[b + 20 + k], s), t), lerpf(lerpf(blades[a + 10 + k], blades[a + 25 + k], s), lerpf(blades[b + 10 + k], blades[b + 25 + k], s), t), travel))
	shut[0] *= 1.0 - reach; a = (i * 8 + j) * 5; b = a + 40
	for k in 5: q[5 + k] += reach * travel * lerpf(lerpf(middle[a + k], middle[a + 5 + k], s), lerpf(middle[b + k], middle[b + 5 + k], s), t)
const OTHERWISE: Array[float] = [5.0, 4.0, -4.0, 7.0, 4.0]                # degrees by which the way to the blade is another one every time
func _way(k: int, r: float, mid: float, end: float) -> void: var a := q[k]; q[k] = a * (1.0 - r) * (1.0 - r) + (2.0 * mid - 0.5 * (a + end)) * 2.0 * r * (1.0 - r) + end * r * r      # one bend through the three poses, no corner at the middle one

## pose of the film for the hand angle h (as a right hand)
func film(h: float, reach: float, travel: float) -> Array:
	var x := clampf((h + 70.0) / 10.0, 0.0, 13.999); var i := int(x); var t := x - i
	for k in 25: q[k] = lerpf(film_q[i * 25 + k], film_q[i * 25 + 25 + k], t)
	for k in 6: shut[k] = 1.0
	if reach > 0.0:
		var a := i * 15; var b := a + 15
		for k in 5: _way(k, reach, lerpf(film_b[a + k], film_b[b + k], t), lerpf(lerpf(film_b[a + 5 + k], film_b[b + 5 + k], t), lerpf(film_b[a + 10 + k], film_b[b + 10 + k], t), travel))
		shut[0] = 1.0 - reach
	return _between(film_f, i, i + 1, t)
func _frame(f: PackedFloat32Array, i: int) -> Array: var o := i * 15; return [Basis(Vector3(f[o], f[o + 1], f[o + 2]), Vector3(f[o + 3], f[o + 4], f[o + 5]), Vector3(f[o + 6], f[o + 7], f[o + 8])), Vector3(f[o + 9], f[o + 10], f[o + 11]), Vector3(f[o + 12], f[o + 13], f[o + 14])]
func _between(f: PackedFloat32Array, i: int, j: int, t: float) -> Array: var a := _frame(f, i); var b := _frame(f, j); return [Basis(Quaternion(a[0] as Basis).slerp(Quaternion(b[0] as Basis), t)), (a[1] as Vector3).lerp(b[1], t), (a[2] as Vector3).lerp(b[2], t)]

## the right hand between rim and lever: four poses and their weights (CarVisual._arm); away: 0 on the rim .. 1 at the lever; from: where it is on the rim [frame, wrist, elbow]; the angles of the grip on the rim are in q
const CLOSED: Array[float] = [0.62, 0.62, 0.62, 0.62, 0.62, 0.20, 0.20, 0.20, 0.20, 0.20, 0.14, 0.14, 0.14, 0.14, 0.14, 0.18, 0.62, 1.0, 1.0, 1.0]
func to_lever(keys: Vector4i, w: Vector4, from: Array, away: float) -> Array:
	var way := w.x + w.y + w.z + w.w; var r := Quaternion(from[0] as Basis); var p: Vector3 = from[1] * (1.0 - way); var e: Vector3 = from[2] * (1.0 - way); var c := Vector4(r.x, r.y, r.z, r.w) * (1.0 - way); var round_ := 0.0; var open := 1.0 - way
	for i in 4:
		if w[i] <= 0.0: continue
		var f := _frame(lever_f, keys[i]); var b := Quaternion(f[0] as Basis); var s := w[i] if b.dot(r) >= 0.0 else -w[i]; c += Vector4(b.x, b.y, b.z, b.w) * s; p += f[1] * w[i]; e += f[2] * w[i]; open += w[i] * (0.30 + 0.70 * CLOSED[keys[i]]); round_ += w[i] if keys[i] >= 15 else 0.0
	open = minf(open, 1.0 - 0.62 * smoothstep(0.0, 0.045, away) * (1.0 - round_))      # the fingers let go before the hand leaves, and close when it is there
	for k in 20: q[k] = lerpf(q[k], lever_q[k], round_) * (open if k % 5 > 1 else 1.0)
	for k in 65: free[k] = lerpf(free[k], lever_q[25 + k], round_)
	_thumb(maxf(lifted * (1.0 - round_), minf((1.0 - open) * 1.5, 1.0)))
	for k in 6: shut[k] *= clampf(open * 1.4 - 0.4, 0.0, 1.0)
	c = c.normalized(); return [Basis(Quaternion(c.x, c.y, c.z, c.w)), p, e]

func lever_wrist(k: int) -> Vector3: var o := k * 15 + 9; return Vector3(lever_f[o], lever_f[o + 1], lever_f[o + 2])

## no finger moves faster than a quick one can: where the table of the grips changes in one picture (a spoke or a blade that runs under the hand, the first pictures of the way to the lever) it takes two or three
var shown: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array()]
const QUICK := 1700.0                      ## degrees a second, all angles of a finger together
const LIFT := 7.0                          ## ways a second: the thumb goes its way, it does not cut across it through the rim
var way := PackedFloat32Array([0.0, 0.0])
func reset() -> void: shown[0].clear(); shown[1].clear(); forward = [false, false]; way.fill(0.0)
## near: the hands are close to each other, then one thumb waits until the other has gone its way round the rim
func calm(i: int, delta: float, film: bool, near := false) -> void:
	if film or shown[i].size() != 25 or delta <= 0.0: way[i] = 0.6 if film else lift; shown[i] = q.duplicate(); return
	if not (near and way[1 - i] > 0.08 and way[1 - i] < 0.55 and (way[i] <= 0.08 or way[i] >= 0.55)): way[i] = move_toward(way[i], lift, LIFT * delta)
	_thumb(way[i]); var s := shown[i]
	for f in 5:
		var far := 0.0; var o := f * 5
		for k in 5: far += (q[o + k] - s[o + k]) ** 2
		var part := minf(1.0, QUICK * delta / maxf(sqrt(far), 0.001))
		for k in 5: s[o + k] = lerpf(s[o + k], q[o + k], part); q[o + k] = s[o + k]
	shown[i] = s

static func _dual(t: Vector3, r: Quaternion) -> Vector4: var o := Quaternion(t.x, t.y, t.z, 0.0) * r; return Vector4(o.x, o.y, o.z, o.w) * 0.5
## bones of hand i from its frame (columns: to the knuckles, to the thumb, out of the back), wrist, elbow and the angles in q
func bones(i: int, h: Basis, wrist: Vector3, elbow: Vector3) -> void:
	var m := mats[i]; m.set_shader_parameter(&"rot0", turns[i].duplicate()); m.set_shader_parameter(&"dual0", shifts[i].duplicate())
	var rot := turns[i]; var dual := shifts[i]; var r := Quaternion(h.orthonormalized()); rot[1] = Vector4(r.x, r.y, r.z, r.w); dual[1] = _dual(wrist, r); var arm := (h.transposed() * (wrist - elbow)).normalized(); var bend := Quaternion(Vector3.RIGHT, arm) if arm.x > -0.99 else Quaternion.IDENTITY; bend = r * bend; rot[0] = Vector4(bend.x, bend.y, bend.z, bend.w); dual[0] = _dual(wrist, bend)
	for f in 5:
		var g := Quaternion.IDENTITY; var t := Vector3.ZERO
		for j in 3:
			var k := f * 3 + j; var l := Quaternion(hinges[k], deg_to_rad(q[f * 5 + 2 + j]))
			if j == 0: l = Quaternion(out[f], deg_to_rad(q[f * 5])) * l * Quaternion(along[f], deg_to_rad(q[f * 5 + 1]))
			var g2 := g * l; t += g * joints[k] - g2 * joints[k]; g = g2; var w := r * g; rot[2 + k] = Vector4(w.x, w.y, w.z, w.w); dual[2 + k] = _dual(wrist + r * t, w)
	m.set_shader_parameter(&"roll", roll); turns[i] = rot; shifts[i] = dual; m.set_shader_parameter(&"rot", rot); m.set_shader_parameter(&"dual", dual); m.set_shader_parameter(&"shut", Vector4(shut[0], shut[1], shut[2], shut[3])); m.set_shader_parameter(&"shut2", Vector2(shut[4], shut[5]))

## light round hand i at the hand angle a; sky: colours of the six pictures; share of the light at the lever
func shine(i: int, a: float, sky: PackedVector3Array, eyes: bool, lever: float) -> void:
	var s := "L_" if i == 0 else "R_"; mats[i].set_shader_parameter(&"diff_sh", _light(light[s + "diff"], info.angles, a, sky, light.lever_diff, lever)); mats[i].set_shader_parameter(&"spec_sh", _light(light[s + ("eye" if eyes else "film")], info.angles_spec, a, sky, light.lever_eye if eyes else light.lever_film, lever))
func _light(t: PackedFloat32Array, angles: Array, a: float, sky: PackedVector3Array, l: PackedFloat32Array, lever: float) -> PackedVector3Array:
	var i := 0
	while i < angles.size() - 2 and float(angles[i + 1]) < a: i += 1
	var x := clampf((a - float(angles[i])) / (float(angles[i + 1]) - float(angles[i])), 0.0, 1.0); var o := i * 54; var r := PackedVector3Array(); r.resize(9)
	for c in 9:
		var v := Vector3.ZERO
		for p in 6: var k := o + p * 9 + c; v += sky[p] * lerpf(lerpf(t[k], t[k + 54], x), l[p * 9 + c], lever)
		r[c] = v
	return r
