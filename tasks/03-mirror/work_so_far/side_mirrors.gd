class_name SideMirrors
extends Node3D
## The two mirrors on the front doors (docs/mirrors.md): shell, glass, and what the glass shows. For every mirror that is in the picture the engine draws the world behind the car once more, small, from the place where the mirror's image of the eye lies.
## CarVisual hangs it in; nothing runs while no mirror is in the picture.

const DIR := "res://assets/car/"
const ONLY := 1 << 19                      ## layer of what only a mirror shows: the sky behind everything, the flank of the car
const ASIDE := 1 << 1                      ## layer of what a mirror leaves out: the inside of the car, small things, the plants of the eye's own lists
const MID := Vector3(0.872, 1.004, -0.930) ## middle of the right glass, car space; the left one stands opposite
const AIM := Vector3(0.150, -0.050, 0.987) ## where the driver looks to in the middle of his glass: past the flank, a little down
const EYE := Vector3(-0.37, 1.135, -0.20)
const CURVE := 1.40                        ## m, radius of the convex glass
const PICTURE := Vector2(0.190, 0.112)     ## m, the piece of the glass plane that a picture covers
const BACK := 0.80                         ## share of the light that the glass gives back
const REACH := 3000.0

var glass: PackedVector2Array              ## outline of the glass, x to the outside
var rim: PackedVector2Array                ## the same with twice the corners, for the seal
var still: Array[PackedFloat32Array] = []  ## numbers of a glass that never change
var edge := PackedFloat32Array()
var air := PackedVector3Array()            ## light of the open air, see front.gd
var eyes: Array[MirrorEye] = [MirrorEye.new(), MirrorEye.new()]          ## left, right
var ports: Array[RID] = []
var cams: Array[RID] = []
var sizes: Array[Vector2i] = [Vector2i.ZERO, Vector2i.ZERO]
var comps: Array[Compositor] = []
var env := Environment.new()
var pass_: MirrorGlass
var wood: MirrorWood                       ## the plants behind the car
var fx: Node
var mats: Array[ShaderMaterial] = []       ## of shell and flank: they want light() and mirror pictures like the bonnet
var heads: Array[Node3D] = []
var state: CarState
var muddy := [0.0, 0.0]                    ## mud on the shells, 0..1
var owed := PackedFloat32Array([0, 0, 0, 0, 0, 0])          ## drops, lumps of mud and dirty spray that are due on the left and on the right glass
var told := Vector3(-1, -1, -1)
var usec := 0                              ## time of the scripts before the last picture
var rng := RandomNumberGenerator.new()
var quality := 2
var last_time := -1e9
var known := false
var wide := Vector2i.ZERO                  ## picture of the game for which the sizes were chosen
var shown := [false, false]
var soon := 0                              ## after a jump or another camera: so many pictures in which every mirror is drawn, until the world of the new place is all there
var drawn := [0, 0]                       ## pictures of each mirror so far
var since := [0.0, 0.0]                    ## s since the last one
const PAUSE := [0.0195, 0.055]             ## s between two pictures of a mirror at least: one alone is in the picture, both are. In between glass.glsl moves the last one along

func _init() -> void: name = "SideMirrors"

func _ready() -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "mirror.json")); for q: Array in info.glass: glass.append(Vector2(q[0], q[1]))
	var n := glass.size(); for i in n: rim.append(glass[i]); rim.append(glass[i].cubic_interpolate(glass[(i + 1) % n], glass[(i + n - 1) % n], glass[(i + 2) % n], 0.5))
	for i in 2:
		var f := frame(i); var o := PackedFloat32Array(); ScenePass._pv(o, f.origin, CURVE); ScenePass._pv(o, f.basis.x); ScenePass._pv(o, f.basis.y); ScenePass._pv(o, f.basis.z); still.append(o)
	for k in 64: var g := rim[k] if k < rim.size() else Vector2.ZERO; edge.append_array([g.x, g.y, float(rim.size()) if k == 0 else 0.0, 0.0])
	var scene: Node = (load(DIR + "mirror.glb") as PackedScene).instantiate(); var mesh: Mesh = (scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh; scene.free()
	var shell := ShaderMaterial.new(); shell.shader = load("res://game/mirror/shell.gdshader"); shell.set_shader_parameter(&"skin", load(DIR + "mirror_shell.webp")); shell.set_shader_parameter(&"dirt", load(DIR + "front_dirt.webp")); shell.set_shader_parameter(&"drops", load(DIR + "front_drops.webp"))
	var side := ShaderMaterial.new(); side.shader = load("res://game/mirror/flank.gdshader"); side.set_shader_parameter(&"dirt", load(DIR + "front_dirt.webp")); mats = [shell, shell.duplicate(), side]
	var black := StandardMaterial3D.new(); black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; black.albedo_color = Color.BLACK; black.cull_mode = BaseMaterial3D.CULL_DISABLED
	for m: Material in mats + [black]: m.render_priority = CarVisual.FIRST
	for i in 2:
		var h := Node3D.new(); h.name = ["Left", "Right"][i]; h.transform = frame(i); add_child(h); heads.append(h); _mesh(h, mesh, mats[i], ASIDE); _mesh(h, _sheet(1.0, 0.0), black, ASIDE); _mesh(h, _sheet(1.05, -0.004), black, ASIDE); _mesh(self, _flank(-1.0 if i == 0 else 1.0), side, ONLY)
	var dome: MeshInstance3D; var full := ArrayMesh.new(); var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, -1, 0), Vector3(-1, 3, 0), Vector3(3, -1, 0)]); full.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var sky := ShaderMaterial.new(); sky.shader = load("res://game/mirror/dome.gdshader"); sky.set_shader_parameter(&"sky_map", load("res://assets/world/sky.hdr")); sky.render_priority = 120; dome = _mesh(self, full, sky, ONLY); dome.custom_aabb = AABB(Vector3(-4000, -4000, -4000), Vector3(8000, 8000, 8000))
	env.background_mode = Environment.BG_COLOR; env.background_color = Color.BLACK; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.912, 1.0, 1.027); env.ambient_light_energy = 2.6; env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	for i in 2:
		var v := RenderingServer.viewport_create(); var c := RenderingServer.camera_create(); var k := Compositor.new(); k.compositor_effects = [eyes[i]]; comps.append(k); ports.append(v); cams.append(c)
		RenderingServer.viewport_set_scenario(v, get_world_3d().scenario); RenderingServer.viewport_attach_camera(v, c); RenderingServer.viewport_set_update_mode(v, RenderingServer.VIEWPORT_UPDATE_DISABLED); RenderingServer.viewport_set_disable_2d(v, true); RenderingServer.viewport_set_parent_viewport(v, get_viewport().get_viewport_rid())
		RenderingServer.camera_set_compositor(c, k.get_rid()); RenderingServer.camera_set_environment(c, env.get_rid()); RenderingServer.camera_set_cull_mask(c, 1 | ONLY)
	RenderingServer.frame_pre_draw.connect(_before_draw)

func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_before_draw)
	for r in ports + cams: RenderingServer.free_rid(r)
	if wood: wood.free_all()

func _mesh(under: Node3D, m: Mesh, mat: Material, layer: int) -> MeshInstance3D: var o := MeshInstance3D.new(); o.mesh = m; o.material_override = mat; o.layers = layer; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; under.add_child(o); return o

## place of a glass in the car: x to the outside, y up, z towards who looks into it. It is set for the driver on his side; the other one stands like it in a looking-glass (the co-driver's)
static func frame(i: int) -> Transform3D:
	var eye := EYE * Vector3(-1.0, 1.0, 1.0); var n := (AIM.normalized() + (eye - MID).normalized()).normalized(); var x := Vector3.UP.cross(n).normalized(); var t := Transform3D(Basis(x, n.cross(x), n), MID); if i == 1: return t
	var m := Vector3(-1.0, 1.0, 1.0); return Transform3D(Basis(t.basis.x * m, t.basis.y * m, t.basis.z * m), t.origin * m)

## the glass, and behind it, a little larger, the plate that holds it
func _sheet(k: float, z: float) -> ArrayMesh:
	var p := PackedVector3Array([Vector3(0.0, 0.0, z)]); var ix := PackedInt32Array(); var n := glass.size(); for q in glass: p.append(Vector3(q.x * k, q.y * k, z))
	for i in n: ix.append_array([0, 1 + i, 1 + (i + 1) % n])
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = p; a[Mesh.ARRAY_INDEX] = ix; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return m

## the side of the body behind the mirror, after the planes of car_hull.gdshaderinc: sill, door, belt, window, edge of the roof
func _flank(s: float) -> ArrayMesh:
	var row := [[0.17, 0.800], [0.26, 0.845], [0.42, 0.858], [0.62, 0.856], [0.80, 0.818], [0.885, 0.798], [0.900, 0.738], [1.120, 0.678], [1.350, 0.618], [1.425, 0.560], [1.440, 0.300]]; var p := PackedVector3Array(); var nn := PackedVector3Array(); var ix := PackedInt32Array(); var R := row.size(); var C := 27
	for j in C:
		var z := lerpf(-0.80, 1.74, j / (C - 1.0))
		for q: Array in row:
			var y: float = q[0]; var x: float = q[1]; var zz := minf(z, (1.737 - 0.814 * y) / 0.581) if y > 0.89 else z; x += 0.024 * exp(-pow((zz - 0.98) / 0.30, 2.0)) * smoothstep(0.80, 0.62, y) - 0.055 * pow(maxf(zz - 1.30, 0.0) / 0.44, 2.0); p.append(Vector3(s * x, y, zz))
	nn.resize(p.size())
	for j in C - 1: for i in R - 1: var a := j * R + i; ix.append_array([a, a + 1, a + R, a + 1, a + R + 1, a + R])
	for t in range(0, ix.size(), 3): var f := (p[ix[t + 1]] - p[ix[t]]).cross(p[ix[t + 2]] - p[ix[t]]); f *= signf(f.x * s + 1e-9); for k in 3: nn[ix[t + k]] += f
	for i in nn.size(): nn[i] = nn[i].normalized()
	var o := []; o.resize(Mesh.ARRAY_MAX); o[Mesh.ARRAY_VERTEX] = p; o[Mesh.ARRAY_NORMAL] = nn; o[Mesh.ARRAY_INDEX] = ix; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o); return m

func set_quality(level: int) -> void: quality = level; wide = Vector2i.ZERO; if wood: wood.set_quality(level)
func set_view(_first: bool) -> void: soon = 8; for e in eyes: e.cut = true
func apply_state(st: CarState, _delta: float) -> void:
	state = st; var dt := st.time - last_time; if dt < 0.0 or dt > 0.34: soon = 8; for e in eyes: e.cut = true
	last_time = st.time; air = mats[0].get_shader_parameter(&"air"); if dt < 0.0: muddy = [0.0, 0.0]
	if fx and dt > 0.0 and dt < 0.34 and st.film_frame < 0.0: _thrown(st, dt)
	var front: CarFront = (get_parent() as CarVisual).front; var v := Vector3(muddy[0], muddy[1], front.beaded)
	if v.distance_squared_to(told) > 1e-5: told = v; for i in 2: mats[i].set_shader_parameter(&"muddy", v[i]); mats[i].set_shader_parameter(&"beaded", v.z)
	else: return
	mats[2].set_shader_parameter(&"muddy", 0.35 + 0.5 * maxf(v.x, v.y))

## What the front wheels, which run just ahead of the mirrors, throw at them: water of pools and of the ford, mud and grass of the verge, dirty spray off a wet road. The glass looks backwards, so only what the eddy behind the shell draws in gets there; the shell takes the rest
func _thrown(st: CarState, dt: float) -> void:
	var v := st.xform.basis.transposed() * st.velocity; var go := maxf(-v.z, 0.0)
	for i in 2:
		var s := st.surface[i]; var rim := absf(st.wheel_omega[i]) * 0.32; var h := st.water_depth[i]; var soft := s == Track.SURF_GRASS or s == Track.SURF_EARTH; var water := maxf(clampf(h / 0.10, 0.0, 1.3) * smoothstep(3.0, 12.0, st.water_rush[i]), clampf((st.wade - 0.15) / 0.15, 0.0, 1.2) * smoothstep(4.0, 12.0, go)); var mud := 0.0
		if h < 0.012 and st.wheel_load[i] > 200.0 and rim > 1.5: mud = minf(2.4 * st.mud_shed[i], 1.7) + clampf((absf(v.x) - 0.9) / 4.2, 0.0, 1.4) if soft else st.mud_shed[i] * st.mud[i] * st.mud[i] * 0.8
		var spray := minf(Weather.wet, 1.3) * smoothstep(8.0, 30.0, go) * (1.6 if s >= Track.SURF_GRAVEL or soft else 0.7) * float(h < 0.012)
		muddy[i] = clampf(muddy[i] + (mud * 0.30 + spray * 0.002 - water * 0.9 - Weather.rain / 960.0) * dt, 0.0, 1.0); owed[i] += water * dt * 55.0; owed[2 + i] += mud * dt * 5.0; owed[4 + i] += spray * dt * 0.5
		for k in 3:
			while owed[k * 2 + i] > rng.randf_range(0.6, 1.4):
				owed[k * 2 + i] -= 1.0; var at := Vector2(rng.randf_range(-80.0, 80.0), -43.0 + 86.0 * pow(rng.randf(), 1.4)); var way := Vector2(rng.randfn(0.0, 1.5), rng.randfn(0.5, 1.5)); var r := rng.randf()
				match k:
					0: fx.dirt.on_mirror(i, at, Stain.WATER if st.mud[i] > 0.25 and r < 0.4 else Stain.CLEAR, 0.05 + 0.45 * pow(rng.randf(), 2.0), way)
					1: fx.dirt.on_mirror(i, at, Stain.GRASS if s == Track.SURF_GRASS and r < 0.12 else (Stain.EARTH if r < 0.65 else Stain.MUD), 0.02 + 0.40 * pow(rng.randf(), 2.5), way * 3.0)
					2: fx.dirt.on_mirror(i, at, Stain.WATER, 0.01 + 0.08 * pow(rng.randf(), 2.0), way)

## Once: who stands where. The inside of the car, its small things and the plants of the eye's own lists stay out of the mirrors, what only mirrors show stays out of the picture
func _layers(cam: Camera3D) -> void:
	cam.cull_mask &= ~ONLY
	if known: return
	known = true; fx = get_tree().root.find_child("Fx", true, false)
	for q: GeometryInstance3D in get_parent().find_children("*", "GeometryInstance3D", true, false): if q.layers == 1: q.layers = ASIDE
	for nm in ["Debris"]: var d := get_tree().root.find_child(nm, true, false); if d: for q: GeometryInstance3D in d.find_children("*", "GeometryInstance3D", true, false): if q.layers == 1: q.layers = ASIDE
	var flora := get_tree().root.find_child("Flora", true, false)
	if flora: for q: Dictionary in flora.draws: RenderingServer.instance_set_layer_mask(q.instance, ASIDE)
	if flora is Flora: wood = MirrorWood.new(flora); wood.set_quality(quality)
	if fx: pass_ = MirrorGlass.new(fx.scene, fx.rain); pass_.edge = edge; fx.insert(pass_, true)

## how many pixels a glass covers at most in the two views of the game: so large is its picture, chosen once for a size of the window
func _sizes(screen: Vector2) -> void:
	wide = Vector2i(screen); var share: float = [0.55, 0.9, 1.2][quality]
	for i in 2:
		var best := 0.0
		for v: Array in [[Transform3D(Basis.IDENTITY, EYE), 63.0], [Film.cabin_camera(Vector3.ZERO), Film.fov_v]]:
			var r := _on_screen(i, v[0], v[1], screen); if r.size.x > 0.0: best = maxf(best, r.size.x * PICTURE.x / 0.174)
		var s := Vector2i(clampi(ceili(best * share / 16.0) * 16, 64, 640), 0); s.y = ceili(s.x * PICTURE.y / PICTURE.x / 8.0) * 8; if best == 0.0: s = Vector2i(64, 40)
		if s == sizes[i]: continue
		RenderingServer.viewport_set_size(ports[i], s.x, s.y); if sizes[i] == Vector2i.ZERO: RenderingServer.viewport_set_active(ports[i], true)
		sizes[i] = s

## the piece of the picture that a glass covers, pixels; empty when it is not in it
func _on_screen(i: int, cam: Transform3D, fov: float, screen: Vector2) -> Rect2:
	var t := cam.affine_inverse() * frame(i); var k := screen.y * 0.5 / tan(deg_to_rad(fov) * 0.5); var lo := Vector2(1e9, 1e9); var hi := -lo
	for q: Vector2 in [Vector2(-0.088, -0.048), Vector2(0.088, -0.048), Vector2(0.088, 0.047), Vector2(-0.088, 0.047)]:
		var p := t * Vector3(q.x, q.y, 0.0); if p.z > -0.05: return Rect2()
		var s := screen * 0.5 + Vector2(p.x, -p.y) / -p.z * k; lo = lo.min(s); hi = hi.max(s)
	if hi.x < 0.0 or hi.y < 0.0 or lo.x > screen.x or lo.y > screen.y: return Rect2()
	return Rect2(lo, hi - lo)

func _before_draw() -> void:
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	if cam == null or state == null: return
	var t0 := Time.get_ticks_usec(); _layers(cam); var screen := get_viewport().get_visible_rect().size; if Vector2i(screen) != wide: _sizes(screen)
	var ask := []; var car := state.xform; var in_car := car.affine_inverse() * cam.global_transform
	var all := []
	for i in 2:
		var f := frame(i); var there := is_visible_in_tree() and fx != null and in_car.origin.distance_to(f.origin) < 4.0 and (in_car.origin - f.origin).dot(f.basis.z) > 0.05; var r := _on_screen(i, in_car, cam.fov, screen) if there else Rect2(); there = r.size.x > 0.0
		if not there: if shown[i]: shown[i] = false; eyes[i].cut = true; since[i] = 0.0
		if not there: continue
		shown[i] = true; since[i] += fx.scene.delta; all.append([i, f, r])
	var turn := -1; for q: Array in all: var i: int = q[0]; if since[i] >= PAUSE[all.size() - 1] and (turn < 0 or since[i] > since[turn]): turn = i
	for q: Array in all:                                              # one new picture of a mirror in a picture of the game at most
		var i: int = q[0]; var f: Transform3D = q[1]; var r: Rect2 = q[2]; if i == turn or soon > 0 or eyes[i].cut: _draw(i, f, in_car.origin, car)
		var p := Rect2i(Vector2i(r.position.max(Vector2.ZERO)) - Vector2i.ONE, Vector2i.ZERO); p.position = p.position.max(Vector2i.ZERO); p.end = Vector2i(r.end.min(screen).ceil()) + Vector2i.ONE; ask.append([i, eyes[i], _numbers(i, f, p), p.size])
	soon = maxi(soon - 1, 0); if pass_: pass_.asked = ask; fx.rain.mirror_on = ask.size() > 0
	if wood and ask.size() > 0: wood.update(car.origin, turn >= 0 or soon > 0)
	usec = Time.get_ticks_usec() - t0

## The picture of mirror i: a convex glass shows the eye behind itself, nearer and smaller (paraxial: 1 / behind = 1 / before + 2 / radius); from there the camera looks out through the glass
func _draw(i: int, f: Transform3D, eye: Vector3, car: Transform3D) -> void:
	var q := f.affine_inverse() * eye; var d := q.z; var b := d / (1.0 + 2.0 * d / CURVE); var at := Vector3(q.x * b / d, q.y * b / d, -b)
	var c := car * (f * Transform3D(Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1)), at)); c.basis = Basis(-(car.basis * f.basis.x) * (1.0 if i == 1 else -1.0), car.basis * f.basis.y, -(car.basis * f.basis.z)); var flip := 1.0 if i == 1 else -1.0
	var e := eyes[i]; drawn[i] += 1; var j: int = drawn[i] % 8 + 1; var px := Vector2.ONE; var piece := Vector2(PICTURE.y * sizes[i].x / sizes[i].y, PICTURE.y); px = piece / Vector2(sizes[i]); var off := Vector2(at.x * flip, -at.y); var sh := Vector2(fx.halton(j, 2) - 0.5, fx.halton(j, 3) - 0.5) * px if fx.scene.taa else Vector2.ZERO
	RenderingServer.camera_set_transform(cams[i], c); RenderingServer.camera_set_frustum(cams[i], PICTURE.y, off + sh, b, REACH); RenderingServer.viewport_set_update_mode(ports[i], RenderingServer.VIEWPORT_UPDATE_ONCE)
	var P := Projection(Vector4(2.0 * b / piece.x, 0, 0, 0), Vector4(0, 2.0 * b / piece.y, 0, 0), Vector4(2.0 * off.x / piece.x, 2.0 * off.y / piece.y, -1.0, -1.0), Vector4(0, 0, -2.0 * b, 0))
	e.cam = c; e.car = car; e.flat = P; e.shift = 2.0 * sh / piece; e.near = b; e.far = REACH; e.open = minf(fx.scene.exposure / maxf(since[i], 1e-4), 1.0) if fx.scene.blur else 0.0; since[i] = 0.0; clip[i] = P * Projection(c.affine_inverse() * car); lens[i] = P * Projection(c.affine_inverse())

var clip: Array[Projection] = [Projection.IDENTITY, Projection.IDENTITY]          ## clip space of the pictures from car space at that moment
var lens: Array[Projection] = [Projection.IDENTITY, Projection.IDENTITY]          ## the same from the world
func _numbers(i: int, f: Transform3D, p: Rect2i) -> PackedFloat32Array:
	var o := PackedFloat32Array(); ScenePass._pm(o, clip[i]); ScenePass._pm(o, lens[i] * Projection(state.xform)); o.append_array(still[i]); var l := Weather.light; var e := _light_on(f.basis.z)
	o.append_array([p.position.x, p.position.y, p.size.x, p.size.y, l.x, l.y, l.z, BACK, 1.0 if i else -1.0, 96.0 if i else -96.0, 0.0, 0.0, e.x, e.y, e.z, 0.0]); return o

## light of the open air on a face with this direction, as light_on() of front.gdshaderinc has it
func _light_on(n: Vector3) -> Vector3:
	if air.size() < 9: return Vector3.ONE
	return (air[0] + air[1] * n.y + air[2] * n.z + air[3] * n.x + air[4] * (n.x * n.y) + air[5] * (n.y * n.z) + air[6] * (3.0 * n.z * n.z - 1.0) + air[7] * (n.x * n.z) + air[8] * (n.x * n.x - n.y * n.y)).max(Vector3.ZERO)
