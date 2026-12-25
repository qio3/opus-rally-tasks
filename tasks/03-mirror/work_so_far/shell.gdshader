shader_type spatial;
// Shell of a side mirror: satin black composite with scratches and dried mud (the picture Tripo made of it), the light and the mirror pictures of the bonnet; what the road throws at it lies on top
render_mode unshaded, cull_back, shadows_disabled;
#include "res://game/car/visual/front.gdshaderinc"
global uniform mat4 car_from_world;
uniform sampler2D skin : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D dirt : filter_linear_mipmap_anisotropic, repeat_enable;        // front_dirt.webp: r road dirt, g runs, b drops of mud
uniform sampler2D drops : filter_linear_mipmap_anisotropic, repeat_enable;       // front_drops.webp: xy normal, z where a bead is
uniform float beaded = 1.0;                                                      // drops of the rain on it
uniform float muddy = 0.0;                                                       // mud that the wheels threw at it, 0..1
varying vec3 at; varying vec3 face; varying vec3 own;
void vertex() { own = VERTEX; at = (car_from_world * MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; face = mat3(car_from_world) * (MODEL_NORMAL_MATRIX * NORMAL); }
void fragment() {
	vec3 n = normalize(face), v = normalize((car_from_world * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - at), a = abs(normalize(own - vec3(0.0, 0.0, -0.04))); vec2 q = a.y > max(a.x, a.z) ? own.xz : (a.z > a.x ? own.xy : own.zy); vec3 s = texture(skin, UV).rgb, m = texture(dirt, q * 2.1 + 0.3).rgb, b = texture(drops, q / 0.16).rgb;
	float up = smoothstep(-0.1, 0.6, n.y), wet = beaded * (0.35 + 0.65 * up), mud = clamp(0.30 * m.r + muddy * (0.25 + 1.5 * m.b + 0.5 * m.g), 0.0, 1.0); vec3 k = normalize(n + vec3(b.x * 2.0 - 1.0, 0.0, b.y * 2.0 - 1.0) * wet * 0.9 * (1.0 - mud)); float nv = clamp(dot(k, v), 0.03, 1.0), deep = smoothstep(-0.012, 0.002, own.z) + step(own.z, -0.012);
	vec3 r = reflect(-v, k); r.y = max(r.y, -0.3); float f = fresnel_of(nv, 0.040); vec3 c = mix(s * 0.42, vec3(0.085, 0.066, 0.046), mud * 0.85) * light_on(n) * (1.0 - f) + air_mirror(at, r, 2.6 - 1.6 * b.z * wet, false) * f * (0.45 + 0.55 * b.z * wet) * (1.0 - 0.8 * mud); ALBEDO = c * clamp(deep, 0.35, 1.0);
}
