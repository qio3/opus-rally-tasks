shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://game/stage/land_rock.gdshaderinc"
uniform float flip = 1.0;
uniform sampler2D land_a : filter_linear, repeat_disable;          // what lies on the land behind the rock (mix_a, mix_b of land_hill): the turf on top carries the same
uniform sampler2D land_b : filter_linear, repeat_disable;
uniform vec4 land_rect;
uniform float woods = 0.0;         // share of the face that is overgrown, seen from afar
uniform float metres = 0.5;        // from column to column
uniform float into = 1.0;          // the rock lies on this side of its face, along the outward direction
uniform float bank[48];            // the bank of layers that a layer belongs to: one pattern of cracks for each
varying vec3 wpos;
varying vec3 nrm;
varying vec3 tng;
varying vec2 cell;                 // column, row
varying vec3 uvl;                  // metres along, metres up, spare
varying float open_;
vec3 at_(vec2 c, out vec2 vl) {
	vec2 q = (c + 0.5) / size; vec4 g = textureLod(geo, q, 0.0) * span + lo; vec4 l = textureLod(line, vec2(q.x, 0.5), 0.0); vl = g.zw; return vec3(l.x + l.z * g.x, g.y, l.y + l.w * g.x);
}
void vertex() {
	vec2 c = clamp(place.xy + UV * place.zw, vec2(0.0), size - 1.0); vec2 st = max(UV2 * place.zw, vec2(1.0)); vec2 vl; vec2 w0; vec3 p = at_(c, vl);
	vec2 c0 = max(c - st * vec2(1.0, 0.0), vec2(0.0)); vec2 c1 = min(c + st * vec2(1.0, 0.0), size - 1.0); vec3 ds = at_(c1, w0) - at_(c0, w0);
	vec3 dv = at_(min(c + vec2(0.0, st.y), size - 1.0), w0) - at_(max(c - vec2(0.0, st.y), vec2(0.0)), w0); if (dot(dv, dv) < 1e-5) dv = vec3(0.0, 1.0, 0.0);
	vec3 n = normalize(cross(ds, dv)) * flip; tng = normalize(ds); nrm = n;
	float k = min(floor(c.y / ROWS + 1e-3), layers - 1.0); float u = textureLod(along, vec2((c.x + 0.5) / size.x, (k + 0.5) / layers), 0.0).r; vec2 uv = vec2(u, vl.x); Look l = rock_look(uv, bank[int(k)]); float lod = max(log2(st.y * 0.16 / 0.02), 0.0);
	float ha = textureLod(rock_hgt, l.a, lod).r - 0.5; float hb = textureLod(rock_hgt, l.b, lod).r - 0.5; float w = rock_share(l.w, ha, hb); float amp = textureLod(attr, (c + 0.5) / size, 0.0).a;
	p += n * mix(hb * DEEP[int(l.b.z)], ha * DEEP[int(l.a.z)], w) * amp; p.xz += textureLod(line, vec2((c.x + 0.5) / size.x, 0.5), 0.0).zw * into * COLOR.r * 0.35; p.y += COLOR.g * 0.12;          // the rim that closes gaps between neighbours goes into the rock
	wpos = p; cell = c; uvl = vec3(u, vl.x, vl.y); VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz; NORMAL = n;
}
void fragment() {
	vec3 vv = CAMERA_POSITION_WORLD - wpos; float dist = length(vv); vec3 v = vv / dist; vec3 n0 = normalize(nrm); vec3 t = normalize(tng - n0 * dot(tng, n0)); vec3 b = cross(n0, t) * flip;
	float k = min(floor(cell.y / ROWS + 1e-3), layers - 1.0); // place in the pattern: every bank of layers has its own metres along the rock and starts at height 0, so on the step between two layers nothing may be interpolated
	vec2 uv = vec2(textureLod(along, vec2((cell.x + 0.5) / size.x, (k + 0.5) / layers), 0.0).r, uvl.y); float r_ = cell.y - k * ROWS; if (r_ > ROWS - 1.0) { float x = (cell.x + 0.5) / size.x; float y = k * ROWS + ROWS - 0.5; vec3 a = textureLod(geo, vec2(x, y / size.y), 0.0).xyz; vec3 b2 = textureLod(geo, vec2(x, (y + 1.0) / size.y), 0.0).xyz; uv.y = a.z * span.z + lo.z + (r_ - ROWS + 1.0) * length((b2.xy - a.xy) * span.xy); }
	// faces that look along the road (the sides of blocks and breaks) take their pattern from the side, or it would be drawn out over them
	vec4 ln = textureLod(line, vec2((cell.x + 0.5) / size.x, 0.5), 0.0); float depth = dot(wpos.xz - ln.xy, ln.zw); vec2 dd = vec2(dFdx(depth), dFdy(depth)); float sl = (textureLod(geo, vec2((cell.x + 1.0) / size.x, (cell.y + 0.5) / size.y), 0.0).x - textureLod(geo, vec2(cell.x / size.x, (cell.y + 0.5) / size.y), 0.0).x) * span.x / metres; vec2 dx = dFdx(uv); vec2 dy = dFdy(uv);
	if (abs(sl) > 1.15) { uv.x = depth + 3.7 * k + floor(cell.x * metres / 5.0) * 2.3; dx.x = dd.x; dy.x = dd.y; }
	Look l = rock_look(uv, bank[int(k)]); float fp = max(dist, 0.5) * 0.004; dx = clamp(dx, vec2(-fp * 6.0), vec2(fp * 6.0)); dy = clamp(dy, vec2(-fp * 6.0), vec2(fp * 6.0)); float sa = TILE[int(l.a.z)]; float sb = TILE[int(l.b.z)];
	vec2 ma = vec2(l.ma, -1.0) / sa; vec2 mb = vec2(l.mb, -1.0) / sb;
	float ha = textureGrad(rock_hgt, l.a, dx * ma, dy * ma).r - 0.5; float hb = textureGrad(rock_hgt, l.b, dx * mb, dy * mb).r - 0.5; float w = rock_share(l.w, ha, hb);
	vec3 col = mix(textureGrad(rock_col, l.b, dx * mb, dy * mb).rgb, textureGrad(rock_col, l.a, dx * ma, dy * ma).rgb, w);
	vec3 na = textureGrad(rock_nrm, l.a, dx * ma, dy * ma).rgb; vec3 nb = textureGrad(rock_nrm, l.b, dx * mb, dy * mb).rgb; na.xy = na.xy * 2.0 - 1.0; nb.xy = nb.xy * 2.0 - 1.0; na.x *= l.ma; nb.x *= l.mb; vec3 nm = mix(nb, na, w); float h = mix(hb, ha, w);
	vec4 at = textureLod(attr, (cell + 0.5) / size, 0.0); float cav = nm.z; vec2 g2 = nm.xy; float close = smoothstep(16.0, 4.0, dist); if (close > 0.0) { vec3 dt = textureGrad(rock_det, uv / 1.3, dx / 1.3, dy / 1.3).rgb; g2 += (dt.xy - 0.5) * 1.5 * close; col *= mix(1.0, 0.35 + 1.3 * dt.b, close * 0.8); } vec3 n = normalize(t * g2.x + b * g2.y + n0 * sqrt(max(1.0 - dot(g2, g2), 0.08)));
	// large patches: warmer, darker, paler rock. What the water has run over for years is black, in bands that hang down from the ledges
	float n1 = ln_n(texture(noise_map, uv * vec2(0.035, 0.06) + bank[int(k)] * 0.13).a); float n2 = ln_n(texture(noise_map, uv * vec2(0.10, 0.22) + 0.37).b); float band = ln_n(texture(noise_map, vec2(uv.x * 0.055 + 0.3, wpos.y * 0.009)).b) * 0.6 + ln_n(texture(noise_map, vec2(uv.x * 0.16 + 0.8, wpos.y * 0.016)).b) * 0.4; float black = smoothstep(0.46, 0.66, band + at.g * 0.10);
	col *= 0.80 * mix(0.66, 1.28, n1) * mix(0.84, 1.14, ln_hash(vec2(bank[int(k)], 3.0))) * mix(1.22, 0.40, black); col = mix(col, col * vec3(1.20, 0.98, 0.74), smoothstep(0.55, 0.85, n2) * 0.45); float far = smoothstep(25.0, 130.0, dist); cav = mix(cav, 0.86, far * 0.55);
	// the border between two layers is an open crack: dark, uneven, now and then healed
	float fr_ = fract((cell.y + 0.5) / ROWS) * ROWS; float edge = min(fr_, ROWS - fr_); float gap = smoothstep(1.3, 0.2, edge + (ln_n(texture(noise_map, uv * vec2(0.7, 0.7)).r) - 0.5) * 2.2) * smoothstep(0.35, 0.6, ln_n(texture(noise_map, vec2(uv.x * 0.09, k * 0.37)).b) + 0.12); cav *= 1.0 - 0.55 * gap;
	// water: runs down in streaks
	float s1 = ln_n(texture(noise_map, vec2(uv.x * 0.33, wpos.y * 0.030) + 0.11).b); float s2 = ln_n(texture(noise_map, vec2(uv.x * 1.10, wpos.y * 0.055) + 0.53).r); float wet = smoothstep(0.62, 0.92, at.g * 0.85 + s1 * 0.42 + s2 * 0.20 - 0.10 + black * 0.12); float damp = 0.55 + 0.45 * wet;
	col *= mix(vec3(0.95), vec3(0.34, 0.36, 0.38), damp);
	// moss and turf
	float up = n.y * 0.65 + n0.y * 0.35; vec2 gp = vec2(wpos.x, -wpos.z); bool flat_ = n0.y > 0.55; vec2 gq = flat_ ? gp : uv; vec2 g_x = flat_ ? dFdx(gp) : dx; vec2 g_y = flat_ ? dFdy(gp) : dy; vec4 gr = textureGrad(soil, vec3(gq * 0.42, 0.0), g_x * 0.42, g_y * 0.42); vec4 fl = textureGrad(soil, vec3(gq * 0.30, 1.0), g_x * 0.30, g_y * 0.30); float m0 = ln_n(texture(noise_map, uv * 0.11 + 0.71).a); float m1 = ln_n(texture(noise_map, uv * 0.9).b);
	float moss = smoothstep(0.50, 0.80, up * 0.75 + at.b * 0.35 + (m0 - 0.5) * 0.9 + (m1 - 0.5) * 0.45 - h * 0.9 - (1.0 - cav) * 0.15 - 0.10); vec3 mc = mix(vec3(0.020, 0.030, 0.007), vec3(0.055, 0.066, 0.014), clamp(gr.a * 1.3 - 0.2 + (m1 - 0.5), 0.0, 1.0));
	float turf = smoothstep(0.35, 0.65, at.r * (cell.y > size.y - 17.0 ? 1.0 : 0.35 + 0.95 * m0) + (m1 - 0.5) * 0.7 - h * 0.8); vec3 tc = mix(fl.rgb * 0.75, vec3(max(gr.r, gr.g)) * 0.24 + gr.rgb * 0.20, smoothstep(0.35, 0.65, m0)); float mt = max(moss, turf); vec3 cover = mix(mc, tc, turf); float ch = mix(0.55 + 0.9 * gr.a, 0.55 + 0.9 * mix(fl.a, gr.a, m0), turf);
	if (turf > 0.02 && flat_) { vec2 lq = (wpos.xz - land_rect.xy + 0.5) / land_rect.zw; vec4 la = textureLod(land_a, lq, 0.0); vec4 lb = textureLod(land_b, lq, 0.0); Ground f = g_hill(gp, g_x, g_y, vec4(la.rgb, 0.0), vec4(lb.rgb, 0.0), dist, ln_n(texture(noise_map, gp * 1.7 / 16.0).b), ln_n(texture(noise_map, gp * 0.22 / 8.0).a), ln_n(texture(noise_map, gp * 0.012).a)); cover = mix(cover, f.col, turf); ch = mix(ch, f.occ, turf); }
	if (mt > 0.02 && dist > 30.0) { float lump = ln_n(texture(noise_map, uv / 6.5).b) * 0.45 + ln_n(texture(noise_map, uv / 21.0 + 0.6).r) * 0.55; float k3 = ln_n(texture(noise_map, uv / 60.0 + 0.2).a); cover *= mix(vec3(1.0), mix(vec3(1.05, 0.90, 0.70), vec3(0.70, 0.95, 0.72), smoothstep(0.38, 0.62, k3)) * (0.18 + 1.75 * smoothstep(0.26, 0.72, lump)), smoothstep(30.0, 80.0, dist)); }          // from afar: tufts and small bushes, no even colour
	col = mix(col, cover, mt); float occ = mix(mix(cav * cav, 1.0, 0.12), ch, mt); vec3 nn = normalize(mix(n, n0, mt * 0.6));
	vec3 light = land_diffuse(uvl.z, n0, nn); vec3 o = col * (light * occ + vec3(0.050, 0.058, 0.045) * (0.4 + uvl.z));
	// the film of water mirrors the sky
	float rough = mix(mix(0.50, 0.20, wet), 0.80, mt); vec3 r = reflect(-v, normalize(mix(n, n0, wet * 0.18))); float nv = clamp(dot(n, v), 0.0, 1.0); float fr = 0.028 + 0.972 * pow(1.0 - nv, 5.0) * (1.0 - rough) * (1.0 - rough); float seen = clamp(uvl.z * 1.7, 0.0, 1.0) * occ;
	o += land_mirror(r, 0.24, 0.12 + rough * 0.5, seen) * fr * mix(0.42, 1.0, wet) * (1.0 - 0.8 * mt) * 0.56;
	if (woods > 0.0) {                                             // trees and bushes that cling to the face, only from across the valley
		vec2 fq = vec2(cell.x * metres, wpos.y); float m = smoothstep(0.42, 0.62, ln_n(texture(noise_map, fq * vec2(0.0042, 0.0060) + 0.23).a) * 0.75 + ln_n(texture(noise_map, fq * vec2(0.017, 0.022) + 0.61).b) * 0.45 + woods - 0.60 - h * 0.25 + (n0.y - 0.3) * 0.35) * smoothstep(60.0, 110.0, dist);
		if (m > 0.0) { vec2 q = uv; vec3 gh = textureGrad(ground_col, vec3(uv / 11.0, float(G_HILL)), dx / 11.0, dy / 11.0).rgb; float c1 = clamp(gh.g / 0.060 * 0.5, 0.0, 1.0); float c2 = ln_n(textureGrad(noise_map, uv / 27.0 + 0.4, dx / 27.0, dy / 27.0).r); float c3 = ln_n(texture(noise_map, fq / 90.0 + 0.7).a); float k2 = c1 * 0.5 + c2 * 0.5; vec3 w = mix(vec3(0.034, 0.042, 0.018), mix(vec3(0.060, 0.046, 0.024), vec3(0.030, 0.034, 0.018), smoothstep(0.55, 0.40, c3)), smoothstep(0.35, 0.65, c3)); m *= smoothstep(0.34, 0.50, k2 + (m - 0.5) * 0.5 + (n0.y - 0.2) * 0.30); o = mix(o, w * SKY_UP * uvl.z * mix(0.22, 1.45, smoothstep(0.26, 0.68, k2)), m); }
	}
	ALBEDO = land_fog(o, wpos, CAMERA_POSITION_WORLD, 0.95, land_back(-v)); ROUGHNESS = 0.8;
}
