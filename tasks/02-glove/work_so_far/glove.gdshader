shader_type spatial;
// the driver's gloves (tools/car/glove, docs/gloves.md): five fingers on seventeen bones, dual quaternions, so that no joint collapses. Light: nine numbers for every direction, fitted to the light that was
// baked for the first gloves, for the place of the hand; shadows of the creases from a picture, of the closed fist from the points
render_mode unshaded, cull_back, shadows_disabled;
#include "car_common.gdshaderinc"
#include "car_way.gdshaderinc"
uniform sampler2D tex_a : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_n : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D mark : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 rot[17];                  // film axes, always a right hand
uniform vec4 dual[17];
uniform vec4 rot0[17]; uniform vec4 dual0[17];      // the same in the last picture
uniform float mirror = 0.0;            // 1 = the left hand
uniform vec3 diff_sh[9]; uniform vec3 spec_sh[9];
uniform vec4 shut; uniform vec2 shut2; // how far index, middle, ring, little finger, thumb, hand are closed
const float ROUGH = 0.88; const float F0 = 0.021; const float NAP = 0.30;
varying vec3 at; varying vec3 nn; varying vec3 tt; varying float side; varying float ao; varying vec3 rest; varying float back;
vec3 turned(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
vec3 lit(vec3 c[9], vec3 n) {
	return max(c[0] * 0.282095 + 0.488603 * (c[1] * n.y + c[2] * n.z + c[3] * n.x) + 1.092548 * (c[4] * n.x * n.y + c[5] * n.y * n.z + c[7] * n.x * n.z) + c[6] * 0.315392 * (3.0 * n.z * n.z - 1.0) + c[8] * 0.546274 * (n.x * n.x - n.y * n.y), c[0] * 0.282095 * 0.22);          // nine numbers swing below zero on the dark side: cloth there still gets what the cabin throws back
}
vec3 before(ivec4 b, vec4 w, vec3 v) {
	vec4 q0 = rot0[b.x]; vec4 q = vec4(0.0); vec4 d = vec4(0.0);
	for (int i = 0; i < 4; i++) { if (w[i] > 0.0) { float s = dot(rot0[b[i]], q0) < 0.0 ? -w[i] : w[i]; q += s * rot0[b[i]]; d += s * dual0[b[i]]; } }
	float l = 1.0 / length(q); q *= l; d *= l; return turned(q, v) + 2.0 * (q.w * d.xyz - d.w * q.xyz + cross(q.xyz, d.xyz));
}
void vertex() {
	bool lining = VERTEX.x < -0.045 && dot(NORMAL.yz, VERTEX.yz) < -0.010;          // inside of the cuff
	ivec4 b = ivec4(CUSTOM0 * 255.0 + 0.5); vec4 w = CUSTOM1; vec4 q0 = rot[b.x]; vec4 q = vec4(0.0); vec4 d = vec4(0.0);
	for (int i = 0; i < 4; i++) { if (w[i] > 0.0) { float s = dot(rot[b[i]], q0) < 0.0 ? -w[i] : w[i]; q += s * rot[b[i]]; d += s * dual[b[i]]; } }
	vec3 p0 = roll.w > 0.5 ? before(b, w, VERTEX) : vec3(0.0); float l = 1.0 / length(q); q *= l; d *= l; vec3 p = turned(q, VERTEX) + 2.0 * (q.w * d.xyz - d.w * q.xyz + cross(q.xyz, d.xyz)); vec3 n = turned(q, NORMAL); vec3 t = turned(q, TANGENT.xyz); rest = VERTEX; back = NORMAL.z; side = dot(cross(NORMAL, TANGENT.xyz), BINORMAL) < 0.0 ? -1.0 : 1.0;
	if (mirror > 0.5) { p.x = -0.74 - p.x; p0.x = -0.74 - p0.x; n.x = -n.x; t.x = -t.x; side = -side; }
	int f = int(CUSTOM2.g * 255.0 / 40.0 + 0.5); float c = f < 4 ? shut[f] : (f == 4 ? shut2.x : shut2.y); ao = mix(1.0, CUSTOM2.r, c) * (lining ? 0.42 : 1.0); at = p; nn = n; tt = t; VERTEX = vec3(p.x, p.z, -p.y); NORMAL = vec3(n.x, n.z, -n.y); v_way = vec4(0.0);
	if (roll.w > 0.5) { vec4 was = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(p0.x, p0.z, -p0.y, 1.0)); v_way = vec4(way_of(PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(with_wheel(VERTEX), 1.0)), was), way_of(PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)), was)); }
}
void fragment() {
	vec3 k = texture(tex_n, UV).rgb; vec2 e = (k.rg * 2.0 - 1.0) * 0.62; vec3 g = normalize(nn); vec3 t = normalize(tt - g * dot(g, tt)); vec3 n = normalize(t * e.x + cross(g, t) * side * e.y + g * sqrt(max(1.0 - dot(e, e), 0.04)));
	vec3 col = texture(tex_a, UV).rgb; float shadow = mix(ao, 1.0, 0.12) * mix(k.b, 1.0, 0.35);
	vec2 m = vec2((mirror > 0.5 ? rest.y : -rest.y) / 0.036 + 0.5, (-0.050 - rest.x) / 0.036); float ink = back > 0.25 && rest.z > 0.0 && m.x > 0.0 && m.x < 1.0 && m.y > 0.0 && m.y < 1.0 ? texture(mark, m).r : 0.0; float wear = smoothstep(0.10, 0.30, dot(col, vec3(0.333))); col = mix(col, vec3(0.62, 0.61, 0.57) * mix(0.55, 1.0, wear), ink * mix(0.45, 0.94, wear));
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz; eye = normalize(vec3(eye.x, -eye.z, eye.y) - at); ALBEDO = shade(vec4(col, ROUGH), vec3(F0), NAP, lit(diff_sh, n) * shadow, lit(spec_sh, n) * shadow, clamp(dot(n, eye), 0.02, 1.0));
	if (roll.w > 0.5) { ALBEDO = marked(ALBEDO, v_way * VIEWPORT_SIZE.xyxy, FRAGCOORD.xy); }
}
