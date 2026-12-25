shader_type spatial;
// race boots: the foot turns about its heel with the pedal, the shaft goes with the shin (tables of tools/car/footwork.py), light of the fixed parts
render_mode unshaded, cull_back, shadows_disabled;
#include "car_common.gdshaderinc"
uniform sampler2D tex_a : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D tex_f : source_color, filter_linear_mipmap;
uniform sampler2D light : filter_nearest, repeat_disable;
uniform int rows = 61;
uniform vec3 air = vec3(0.0);          // a little light from the open cabin: without it the feet drown in the black of the footwell
uniform mat4 foot; uniform mat4 shin;
varying vec3 vd; varying vec3 vs;
void vertex() {
	ivec2 c = ivec2(UV2 + 0.5); int b = 2 + 2 * view_set; mat4 m = foot * (1.0 - COLOR.r) + shin * COLOR.r; VERTEX = (m * vec4(VERTEX, 1.0)).xyz; NORMAL = normalize(mat3(m) * NORMAL);
	vd = six(texelFetch(light, c, 0).rgb, texelFetch(light, c + ivec2(0, rows), 0).rgb); vs = six(texelFetch(light, c + ivec2(0, rows * b), 0).rgb, texelFetch(light, c + ivec2(0, rows * (b + 1)), 0).rgb); vec3 a = air * (0.6 + 0.4 * NORMAL.y); vd = max(vd, a); vs = max(vs, a);
}
void fragment() { ALBEDO = shade(texture(tex_a, UV), texture(tex_f, UV).rgb, 0.12, vd, vs, clamp(dot(normalize(NORMAL), VIEW), 0.02, 1.0)); }
