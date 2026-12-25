shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// Land of the long stage beyond the strips, from height maps: hillsides, gorge, river flat, far mountains. rect = world x, z of the first texel, cell; UV2.x = 1 at the skirts between tiles of different fineness.
#include "res://game/stage/land_soil.gdshaderinc"
#include "res://game/core/car_volume.gdshaderinc"
uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D sink : filter_linear, repeat_disable;            // how far the land gives way behind the rock sheets, 5 cm steps
uniform sampler2D kinds : filter_linear, repeat_disable;           // r = cover by the strips beside the road (metres * 16 + 128)
uniform sampler2D mix_a : filter_linear, repeat_disable;           // earth, scree, moss, rock
uniform sampler2D mix_b : filter_linear, repeat_disable;           // pebbles, wood, wet, light
uniform sampler2D tint_map : filter_linear, repeat_disable;        // what grows here in patches: heather, bracken, straw grass, rushes, turf (tools/stage/land_relief.py: cover), as a factor / 2
uniform sampler2DArray rock_col : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray rock_nrm : filter_linear_mipmap_anisotropic, repeat_enable;
#include "res://game/stage/land_far.gdshaderinc"
uniform vec3 rect;
uniform bool far_sheet = false;
uniform vec4 inner;
uniform vec4 joint;
uniform float appear = 1.0;
uniform bool only_far = false;
varying vec3 wpos;
vec2 uv_of(vec2 p) { return ((p - rect.xy) / rect.z + 0.5) / vec2(textureSize(heights, 0)); }
float h_of(vec2 p) { vec2 q = uv_of(p); return textureLod(heights, q, 0.0).r - (far_sheet ? 0.0 : textureLod(sink, q, 0.0).r * 12.75) + far_lift(p); }
void vertex() { vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; p.y = h_of(p.xz) - UV2.x * (far_sheet ? 6.0 : 2.5); if (!far_sheet) p.y -= 0.06 * smoothstep(134.0, 126.0, textureLod(kinds, uv_of(p.xz), 0.0).r * 255.0); wpos = p; VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz; NORMAL = vec3(0.0, 1.0, 0.0); }
void fragment() {
	if (!far_sheet && in_car(wpos)) discard;                               // a car that tumbles down the gorge
	vec2 j = wpos.xz - joint.xy; if (dot(j, joint.zw) < 0.0 && abs(j.x * joint.w - j.y * joint.z) < 110.0) discard;
	float away = smoothstep(180.0, 260.0, length(j)); if (only_far && away < 1.0) discard;
	float c = min(rect.z, 2.0); vec2 g2 = vec2(h_of(wpos.xz + vec2(c, 0.0)) - h_of(wpos.xz - vec2(c, 0.0)), h_of(wpos.xz + vec2(0.0, c)) - h_of(wpos.xz - vec2(0.0, c))) / (2.0 * c); vec3 n0 = normalize(vec3(-g2.x, 1.0, -g2.y)); float st = length(g2);
	vec3 vv = CAMERA_POSITION_WORLD - wpos; float dist = length(vv); vec3 v = vv / dist; vec4 a; vec4 b; vec3 grows = vec3(1.0);
	if (far_sheet) { if (wpos.x > inner.x && wpos.x < inner.z && wpos.z > inner.y && wpos.z < inner.w) discard; a = vec4(0.0, 0.0, 0.3, smoothstep(1.45, 2.1, st)); b = vec4(0.0, 1.0, 0.3, 0.70); }
	else { vec2 q = uv_of(wpos.xz); if (textureLod(kinds, q, 0.0).r * 255.0 < 119.0) discard; a = textureLod(mix_a, q, 0.0); b = textureLod(mix_b, q, 0.0); grows = mix(vec3(1.0), textureLod(tint_map, q, 0.0).rgb * 2.0, (1.0 - a.r) * (1.0 - a.g) * (1.0 - b.r)); }
	vec2 p = vec2(wpos.x, -wpos.z); vec2 dx = dFdx(p); vec2 dy = dFdy(p); float big = ln_n(texture(noise_map, p * 0.22 / 8.0).a); float mid = ln_n(texture(noise_map, p * 1.7 / 16.0).b); float huge = ln_n(texture(noise_map, p * 0.012 / 8.0 * 8.0).a); float lit = b.a * 1.3;
	float seen = far_rect.w * smoothstep(70.0, 135.0, dist); vec3 o = vec3(0.0);          // from 135 m on only the picture of the whole slope counts (land_far.gdshaderinc)
	if (seen < 1.0) {
	// clumps lighter and darker where no single plants are drawn any more
	Ground g = g_hill(p, dx, dy, a, b, dist, mid, big, huge); g.col *= grows * mix(1.0, 0.95 + 1.35 * mid, smoothstep(12.0, 60.0, dist) * (1.0 - a.r) * (1.0 - a.g) * (1.0 - b.r) * (far_sheet ? 0.0 : 1.0)); vec3 t = normalize(vec3(1.0, g2.x, 0.0)); vec3 bt = normalize(vec3(0.0, -g2.y, -1.0));
	// bare rock on steep places, laid on from the side
	bool ax = abs(g2.x) > abs(g2.y); vec2 q2 = vec2(ax ? wpos.z : wpos.x, wpos.y * 0.8 + 0.6 * (ax ? wpos.x * sign(g2.x) : wpos.z * sign(g2.y))); vec2 qx = dFdx(q2); vec2 qy = dFdy(q2); if (length(qx) + length(qy) > 0.9 * dist) { qx = vec2(0.0); qy = vec2(0.0); }
	if (a.a > 0.02) { vec3 rc = textureGrad(rock_col, vec3(q2.x / 12.7, -q2.y / 12.7, 2.0), qx / 12.7, qy / 12.7).rgb; vec3 rn = textureGrad(rock_nrm, vec3(q2.x / 12.7, -q2.y / 12.7, 2.0), qx / 12.7, qy / 12.7).rgb; float m = smoothstep(0.42, 0.62, a.a * 1.3 - 0.2 + (big - 0.5) * 0.9 + (mid - 0.5) * 0.5 + (rn.b - 0.7) * 0.5); g.col = mix(g.col, rc * 0.24, m); g.occ = mix(g.occ, rn.b * rn.b, m); g.slope = mix(g.slope, vec2(0.0, rn.y * 2.0 - 1.0), m); g.gloss = mix(g.gloss, 0.22, m); b.g *= 1.0 - 0.75 * m; }
	float near = smoothstep(120.0, 12.0, dist); o = g_shade(g, lit, n0, t, bt, v, 0.8, near, b.b * 0.7 * (1.0 - 0.65 * b.r));
	}
	if (seen > 0.0) o = mix(o, far_ground(wpos, n0, v, dist), seen);
	vec3 back = land_sky(-v);
	ALBEDO = land_fog(o, wpos, CAMERA_POSITION_WORLD, 0.95, back); ROUGHNESS = 0.9; if (appear < 1.0) ALBEDO = mix(land_behind(-v), ALBEDO, mix(1.0, appear, away));          // they come out of it while the car drives the last metres of the film's piece (StageBase.follow)
}
