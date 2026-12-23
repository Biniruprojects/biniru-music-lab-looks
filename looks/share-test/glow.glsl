// Share Test - a soft glow that breathes with the bass
// Copyright (c) 2026 Biniru Projects - MIT licence

vec3 background(vec2 uv) {
  vec2 e = uv - 0.5;
  float d = length(e * vec2(u_res.x / u_res.y, 1.0));
  float glow = exp(-d * (3.2 - 1.2 * u_bass));
  return mix(u_pal[0], u_pal[1], uv.y) + u_pal[3] * glow * 0.35;
}
