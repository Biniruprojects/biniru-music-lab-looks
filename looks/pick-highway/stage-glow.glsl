// Pick Highway - stage glow
// Bright parts spill a soft light around them, like lamps in haze.
// Copyright (c) 2026 Biniru Projects - MIT licence

vec3 brightPart(vec2 uv) {
  vec3 c = scene(clamp(uv, 0.001, 0.999));
  float l = max(c.r, max(c.g, c.b));
  return c * smoothstep(0.55, 1.0, l);
}

vec3 post(vec2 uv, vec3 col) {
  vec2 unit = vec2(min(u_res.x, u_res.y)) / u_res;
  vec3 glow = vec3(0.0);
  // 16 points on a sunflower spiral.
  for (int i = 0; i < 16; i++) {
    float n = float(i) + 0.5;
    float a = n * 2.399963;
    float r = 0.020 * sqrt(n / 16.0);
    glow += brightPart(uv + vec2(cos(a), sin(a)) * r * unit);
  }
  glow /= 16.0;

  vec3 lit = col + glow * (0.45 + 0.35 * u_kick) * (1.0 - 0.5 * col);
  vec2 e = uv - 0.5;
  lit *= 1.0 - 0.55 * dot(e, e);
  return clamp(mix(col, lit, u_amount), 0.0, 1.0);
}
