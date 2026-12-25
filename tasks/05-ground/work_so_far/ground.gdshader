shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// Soil beside the road and the far sheet (env.py terrain_material): verge grass, forest floor, gravel at the rim, white lay-by with puddles, bare earth.
#include "res://game/core/film_fog.gdshaderinc"
#include "res://game/core/car_volume.gdshaderinc"
#include "res://game/world/canopy.gdshaderinc"
#include "res://game/world/horizon.gdshaderinc"
uniform sampler2DArray soil : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float sheen = 1.0;
uniform float under_grass = 0.0;     // 1 when the plants are there: the soil lies in the shade of the grass
uniform float canopy_amount = 1.0;   // 0 = bare stage under the open sky (tests)
uniform sampler2D verge_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D layby_map : filter_linear_mipmap, repeat_disable;
uniform sampler2D ggx_map : filter_linear, repeat_disable;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
#include "res://game/world/rain_rings.gdshaderinc"
varying vec3 wpos;
varying vec3 wnrm;
varying vec4 att;              // openness, bare, lay-by, metres outside the tarmac / 25
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wnrm = NORMAL; att = COLOR; }
vec3 hs(vec3 c, float s, float v) { float m = max(c.r, max(c.g, c.b)); return (vec3(m) - (vec3(m) - c) * s) * v; }
float ns0(float v) { return v * 0.5 + 0.25; }
float ns(float v) { return v * 0.72 + 0.14; }
void fragment() {
	if (in_car(wpos)) discard;
	vec3 vv = CAMERA_POSITION_WORLD - wpos; float dist = length(vv); vec3 v = vv / dist; vec2 p = vec2(wpos.x, -wpos.z); float e = UV2.x; float open = att.x; float lay = att.z;
	float big = ns(texture(noise_map, p * 0.22 / 8.0).a); vec4 m4 = texture(noise_map, p * 1.7 / 16.0); float mid = ns(m4.b);
	vec4 grass = texture(soil, vec3(p * 0.42, 0.0)); vec4 flo = texture(soil, vec3(p * 0.30, 1.0)); vec4 gra = texture(soil, vec3(p * 0.50, 2.0));
	float wood = smoothstep(3.2, 8.5, e + (mid - 0.5) * 5.0) * mix(1.0, 0.25, smoothstep(0.55, 0.95, open)); vec3 c = mix(hs(grass.rgb, 0.62, 0.55), hs(flo.rgb, 0.75, 0.85), wood);
	c *= mix(vec3(1.0), vec3(0.55, 0.52, 0.42), smoothstep(0.45, 0.70, big)) * mix(1.25, 1.0, min(weather.z, 1.0));          // dry soil is lighter
	float wet = 0.0; float pool = 0.0;
	if (att.y > 0.02) {
		float a = ns(texture(noise_map, p * 1.3 / 8.0 + 0.3).a); float b = ns(texture(noise_map, p * 1.9 / 8.0 + 0.7).a); vec3 ea = mix(hs(flo.rgb, 0.85, 1.25), hs(gra.rgb, 0.55, 0.42) * vec3(1.0, 0.92, 0.76), smoothstep(0.40, 0.58, a)); ea = mix(ea, hs(gra.rgb, 0.15, 0.75), smoothstep(0.60, 0.68, b)); c = mix(c, ea, smoothstep(0.30, 0.55, att.y + mid - 0.5));
	}
	float gv = max(smoothstep(0.20, -0.04, e + (mid - 0.5) * 0.55), lay); vec3 gc = hs(gra.rgb, 0.30, 0.56) * vec3(0.90, 1.0, 0.94);
	if (lay > 0.01) { float w = ns0(texture(layby_map, vec2((UV.x - 150.0) / 34.0, (UV.y + 14.0) / 14.0)).r); gc = mix(gc, mix(hs(gra.rgb, 0.12, 2.5), hs(gra.rgb, 0.40, 1.08), smoothstep(0.44, 0.60, w)), lay); wet = lay * smoothstep(0.50, 0.62, w + (weather.z - 1.0) * 0.12); }
	float far = rain_far(dist - 1.5);
	if (lay > 0.5 && rain_amount > 0.0) {                          // the lowest places of the lay-by hold water, single stones look out of the edge
		float w2 = ns0(textureLod(layby_map, vec2((UV.x - 150.0) / 34.0, (UV.y + 14.0) / 14.0), 1.6 + 0.06 * dist).r); pool = smoothstep(0.578, 0.612, w2 + (weather_cloud.w - 1.0) * (weather_cloud.w < 1.0 ? 0.10 : 0.020) - (gra.a - 0.5) * 0.030) * smoothstep(0.5, 0.9, lay); gc = mix(gc, mix(gc * mix(0.36, 0.50, far), mix(vec3(0.062, 0.058, 0.047), vec3(0.160, 0.153, 0.131), far), 0.35 + 0.5 * smoothstep(0.60, 0.66, w2)), pool);
	}
	c = mix(c, gc, gv);
	// relief of the soil: hollows between stones and tufts are darker
	float h = mix(mix(grass.a, flo.a, wood), gra.a, gv); float near = smoothstep(30.0, 4.0, dist); float own = mix(mix(1.0, 0.62 + 0.76 * h, near), 1.0, pool);
	vec4 cl = canopy_light_far(UV.x, UV.y, dist); float occ = mix(1.0, canopy_or_open(mix(cl.x, cl.y, under_grass), UV.y, open), canopy_amount); vec3 n = normalize(wnrm);
	// wet soil and matted grass carry a broad pale sheen of the sky at flat angles
	float nv = clamp(dot(n, v), 0.03, 1.0); vec3 R = reflect(-v, n); R = normalize(vec3(R.x, max(R.y, 0.0), R.z)); vec2 g = textureLod(ggx_map, vec2(sqrt(nv), 0.72), 0.0).rg; float refl = (0.028 * g.x + g.y * 0.85) * sheen * mix(0.35, 1.0, min(weather.z, 1.1));
	vec3 env = mix(film_sky_colour(R) * SKY_MIRROR, verge_env(R, UV.x, 4.0) * clamp(occ / max(canopy_light_lod(UV.x, 0.0, 2.0).x, 0.15), 0.0, 1.0), canopy_amount);
	vec3 o = c * film_ambient(n, occ * own, open) * (1.0 - refl) + env * refl * mix(1.0, own, 0.5);
	// further away the soil takes over the look of its grass, bracken and heather from above: gaps between the plants stay green instead of showing pale earth
	float cover = under_grass * smoothstep(5.0, 24.0, dist) * smoothstep(15.8, 13.5, abs(UV.y)) * (1.0 - lay);
	if (cover > 0.0) { vec3 vg = texture(verge_map, vec2((UV.x + 40.0) / 954.0, (UV.y + 16.0) / 32.0)).rgb / 3.0; o = mix(o, vg * SKY_UP * canopy_or_open(cl.x, UV.y, open), cover); }
	if (wet > 0.01) { float fr = 0.02 + 0.98 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0); o = mix(o, horizon_reflect(R, UV.x, SKY_MIRROR, 0.25), wet * fr * 0.55 * (1.0 - pool)); }
	vec2 jx = dFdx(wpos.xz); vec2 jy = dFdy(wpos.xz);
	if (pool > 0.01) {                                             // puddles of the lay-by: level mirrors with the rings of the rain
		vec2 hd = normalize(v.xz); float se = clamp(v.y, 0.02, 1.0); RainSpot q = rain_water(wpos.xz, hd, se, sqrt(1.0 - se * se), jx, jy, pool, 1.0); vec2 torn = wake_n > 0 ? rain_wake(wpos.xz) : vec2(0.0);
		if (torn.x > 0.01) { vec3 c2 = rain_chop(wpos.xz, jx, jy, torn.x); q.slope = q.slope * (1.0 - torn.x) + c2.xy; q.var += 0.02 * torn.x * torn.x; q.lit += c2.z * 0.5; }
		vec3 nw = normalize(vec3(-q.slope.x, 1.0, -q.slope.y)); vec3 Rw = reflect(-v, nw); Rw = normalize(vec3(Rw.x, max(Rw.y, 0.012), Rw.z)); float fr = 0.02 + 0.98 * pow(1.0 - clamp(dot(nw, v), 0.0, 1.0), 5.0);
		float grp = clamp(log(max(sqrt(2.0 * q.var + 0.006 * far), 0.0101) / 0.010) / 0.9555, 0.0, 3.0);
		vec3 mir = mix(verge_env(Rw, UV.x, floor(grp)), verge_env(Rw, UV.x, floor(grp) + 1.0), fract(grp)); o = mix(o, mir, pool * fr * (1.0 - 0.6 * torn.y)); o = rain_white(o, SKY_UP * occ, clamp(q.lit, 0.0, 1.0) * pool, q.dip * pool, q.even * pool);
	}
	float gone = smoothstep(105.0, 175.0, e), now = air_share(); vec3 seen = vec3(0.0); if (now < 1.0) { vec4 hz = film_haze(dist, open); hz.a = max(hz.a, gone); seen = mix(o, hz.rgb, hz.a); }
	if (now > 0.0) { vec4 a = air_to(wpos); seen = mix(seen, mix(o * a.a + a.rgb, a.rgb / max(1.0 - a.a, 0.05), gone), now); }          // the end of the sheet goes over into the fog in front of it
	ALBEDO = seen; ROUGHNESS = 0.8;
}
