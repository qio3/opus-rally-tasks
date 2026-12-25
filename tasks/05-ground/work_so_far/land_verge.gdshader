shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// The ground beside the road of the long stage: strips of places (tools/stage/land_ground.py), exactly the heights the car drives on, with what lies there.
#include "res://game/stage/land_soil.gdshaderinc"
#include "res://game/core/car_volume.gdshaderinc"
#include "res://game/world/canopy.gdshaderinc"
uniform sampler2D geo : filter_linear, repeat_disable;             // o, y, v, light
uniform sampler2D mix_a : filter_linear, repeat_disable;           // earth, scree, moss, gravel
uniform sampler2D mix_b : filter_linear, repeat_disable;           // pebbles, clay, wet, bare
uniform sampler2D line : filter_linear, repeat_disable;            // row 0: foot x z, outward x z;  row 1: openness, shade of trees, stage metre
uniform sampler2D verge_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tint_map : filter_linear, repeat_disable;        // colours of what grows on the land grid (land_hill.gdshader)
uniform vec4 land_rect;
uniform vec2 size;
uniform vec4 lo;
uniform vec4 span;
uniform float flip = 1.0;
uniform float side = 1.0;
uniform vec2 ends;                 // the tarmac ends and comes back
instance uniform vec4 place;
varying vec3 wpos;
varying vec3 nrm;
varying vec3 tng;
varying vec4 att;                  // e, s, openness, shade of trees
varying vec3 uvl;                  // metres along, over the surface, light
varying vec2 cell;
vec3 at_(vec2 c, out vec2 vl, out float o) { vec2 q = (c + 0.5) / size; vec4 g = textureLod(geo, q, 0.0) * span + lo; vec4 l = textureLod(line, vec2(q.x, 0.25), 0.0); vl = g.zw; o = g.x; return vec3(l.x + l.z * g.x, g.y, l.y + l.w * g.x); }
void vertex() {
	vec2 c = clamp(place.xy + UV * place.zw, vec2(0.0), size - 1.0); vec2 vl; vec2 w0; float o; float o1; vec3 p = at_(c, vl, o); float st = 1.0;
	vec3 ds = at_(min(c + vec2(st, 0.0), size - 1.0), w0, o1) - at_(max(c - vec2(st, 0.0), vec2(0.0)), w0, o1); vec3 dv = at_(min(c + vec2(0.0, st), size - 1.0), w0, o1) - at_(max(c - vec2(0.0, st), vec2(0.0)), w0, o1); if (dot(dv, dv) < 1e-7) dv = vec3(0.0, 1.0, 0.0);
	nrm = normalize(cross(ds, dv)) * flip; tng = normalize(ds); vec4 l = textureLod(line, vec2((c.x + 0.5) / size.x, 0.75), 0.0); wpos = p; att = vec4(o, l.z, l.x, l.y); uvl = vec3(l.z, vl); cell = c; p.y -= 0.06 * smoothstep(-0.10, -0.28, o) * smoothstep(25.0, 60.0, distance(p, CAMERA_POSITION_WORLD)); VERTEX = p;          // under the road it gives way where that is drawn with few points
	 NORMAL = nrm;
}
void fragment() {
	if (in_car(wpos)) discard;
	vec3 vv = CAMERA_POSITION_WORLD - wpos; float dist = length(vv); vec3 v = vv / dist; vec3 n0 = normalize(nrm); vec3 t = normalize(tng - n0 * dot(tng, n0)); vec3 b = cross(n0, t) * flip; float e = att.x; float s = att.y; float open = att.z;
	vec2 p = vec2(wpos.x, -wpos.z); vec2 uv = vec2(uvl.x, uvl.y * side); vec2 dx = dFdx(uv); vec2 dy = dFdy(uv); vec2 q = (cell + 0.5) / size; vec4 a = textureLod(mix_a, q, 0.0); vec4 c = textureLod(mix_b, q, 0.0);
	float big = ln_n(texture(noise_map, p * 0.22 / 8.0).a); vec4 m4 = texture(noise_map, p * 1.7 / 16.0); float mid = ln_n(m4.b); float jag = ln_n(texture(noise_map, uv * 0.9 / 4.0).r); float slope = 1.0 - n0.y;
	bool up = slope + (mid - 0.5) * 0.25 > 0.35; vec2 pf = up ? uv : p; vec2 fx = up ? dx : dFdx(p); vec2 fy = up ? dy : dFdy(p); float g900 = smoothstep(904.0, 915.0, s);
	float rim = mix(smoothstep(0.20, -0.04, e + (mid - 0.5) * 0.55), a.a, g900); Ground g = g_film(pf, fx, fy, e, open, mid, big, rim);
	if (g900 > 0.0) {
		g_over(g, G_MOSS, (a.b * 0.85 - 0.12) * g900, uv, dx, dy, mid, 0.85, 0.05); g_over(g, G_EARTH, a.r * g900, uv, dx, dy, jag, 0.80, 0.30); g_over(g, G_SCREE, a.g * g900, uv, dx, dy, jag, mix(0.40, 0.66, mid), 0.35);
		float gr = smoothstep(ends.x - 4.0, ends.x + 3.0, s) * smoothstep(ends.y + 4.0, ends.y - 3.0, s); g.col *= 1.0 - 0.38 * gr * smoothstep(0.15, 0.6, a.a); g_over(g, G_LOOSE, a.a * gr * 0.9, uv, dx, dy, jag, 0.62, 0.35); g_over(g, G_STONES, a.a * gr * (0.5 + 0.6 * jag), uv, dx, dy, mid, 0.54, 0.35);          // the same stones as on the way, as dark
		
		g_over(g, G_PEBBLES, c.r, uv, dx, dy, jag, 0.41, 0.28); g_over(g, G_MUD, c.g, uv, dx, dy, jag, 1.30, 0.65);
	}
	float out_ = c.a * g900; if (out_ > 0.01) { Ground f = g_hill(pf, fx, fy, a, c, dist, mid, big, ln_n(texture(noise_map, p * 0.012).a)); f.col *= mix(vec3(1.0), textureLod(tint_map, (wpos.xz - land_rect.xy + 0.5) / land_rect.zw, 0.0).rgb * 2.0, (1.0 - a.r) * (1.0 - a.g) * (1.0 - c.r)); float m = smoothstep(0.30, 0.70, out_ + (f.h - g.h) * 0.4 + (mid - 0.5) * 0.3); g.col = mix(g.col, f.col, m); g.h = mix(g.h, f.h, m); g.slope = mix(g.slope, f.slope, m); g.occ = mix(g.occ, f.occ, m); g.gloss = mix(g.gloss, f.gloss, m); }
	float near = mix(smoothstep(34.0, 5.0, dist), smoothstep(120.0, 12.0, dist), out_); vec4 cl = canopy_light_far(min(s, 912.0), side * (e + 2.4), dist); float lit = mix(canopy_or_open(mix(cl.x, cl.y, 1.0), side * (e + 2.4), open), uvl.z * mix(1.0, 0.10 + 0.86 * open, att.w * (1.0 - out_)), smoothstep(897.0, 911.0, s));
	vec3 o = g_shade(g, lit, n0, t, b, v, open, near, c.b * g900 * mix(0.8, 0.7, out_) * (1.0 - 0.65 * clamp(c.r + a.a * smoothstep(ends.x - 4.0, ends.x + 3.0, s) * smoothstep(ends.y + 4.0, ends.y - 3.0, s), 0.0, 1.0)));          // stones hide the gleam that lies between them: a bar of pebbles seen flat is grey and not white
	// further away the look of its grass, bracken and heather from above, as before the joint
	float cover = smoothstep(5.0, 24.0, dist) * smoothstep(15.8, 13.5, e + 2.4) * (1.0 - max(max(a.r, a.g), max(c.r, c.g)) * g900) * (1.0 - smoothstep(0.35, 0.0, e) * 0.7) * (1.0 - 0.7 * smoothstep(915.0, 960.0, s)) * (1.0 - out_); if (cover > 0.0) { float f = 900.0 - abs(mod(max(s - 900.0, 0.0) + 240.0, 480.0) - 240.0); vec3 vg = texture(verge_map, vec2((f + 40.0) / 954.0, (side * (e + 2.4) + 16.0) / 32.0)).rgb / 3.0; o = mix(o, vg * SKY_UP * lit * mix(1.0, 0.72, smoothstep(0.2, 0.7, slope)), cover); }
	// the rolled edge of the shelf: from the next bend turf and rock that hang down in turn, no dark pipe along the road
	float roll = g900 * smoothstep(28.0, 65.0, dist) * smoothstep(0.35, 0.60, slope); if (roll > 0.0) { float tu = ln_n(texture(noise_map, vec2(uvl.x / 5.3, wpos.y * 0.11)).b) * 0.55 + ln_n(texture(noise_map, vec2(uvl.x / 17.0, 0.3 + wpos.y * 0.03)).r) * 0.45; o = mix(o, mix(vec3(0.046, 0.048, 0.047), vec3(0.060, 0.056, 0.025), smoothstep(0.40, 0.56, tu)) * SKY_UP * max(lit, 0.55) * (0.35 + 1.15 * smoothstep(0.30, 0.70, tu)), roll); }
	ALBEDO = land_fog(o, wpos, CAMERA_POSITION_WORLD, mix(open, 0.95, smoothstep(905.0, 980.0, s)), land_back(-v)); ROUGHNESS = 0.8;
}
