shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix;
// Distant slopes (env.py hill_material): dark wood under a cool veil; foot and crest melt into the sky.
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform vec2 range_in = vec2(-1000.0, -999.0);
uniform vec2 range_out = vec2(255.0, 256.0);
#include "res://game/core/air.gdshaderinc"
global uniform vec2 film_hill;
global uniform float stage_s;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float tone = COLOR.r; float haze = COLOR.g; float al = COLOR.b; float low = COLOR.a; float along = wp.x * 0.83 - wp.z * 0.55; float drift = texture(noise_map, vec2(along * 0.0042, wp.y * 0.017) / 8.0).a * 0.8 + 0.10;
	vec3 wood = mix(vec3(0.0, 0.004, 0.005), vec3(0.105, 0.140, 0.130), tone); float hz = clamp(haze + (drift - 0.5) * 0.10, 0.0, 1.0); vec3 veil = mix(vec3(0.146, 0.216, 0.224), vec3(0.236, 0.334, 0.344), pow(low, 1.3));
	al *= clamp(1.0 - film_hill.y * low, 0.0, 1.0) * clamp(1.0 - film_hill.x * (drift * 0.7 + 0.65), 0.0, 1.0);
	al *= smoothstep(range_in.x, range_in.y, stage_s) * (1.0 - smoothstep(range_out.x, range_out.y, stage_s)); if (al < 0.002) discard;
	vec3 o = mix(wood, veil, hz) * weather_light; float now = air_share(); if (now > 0.0) { vec4 a = air_to(wp); o = mix(o, o * a.a + a.rgb, now); } ALBEDO = o; ALPHA = al;
}
