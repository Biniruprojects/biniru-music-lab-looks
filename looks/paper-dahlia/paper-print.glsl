// Paper Dahlia - print finish
// Makes the picture and the letters look printed by hand on rough paper:
// slightly uneven edges and a fine grain, both fixed to the picture.
// Copyright (c) 2026 Biniru Projects - MIT licence

float printNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = lv_hash(i);
  float b = lv_hash(i + vec2(1.0, 0.0));
  float c = lv_hash(i + vec2(0.0, 1.0));
  float d = lv_hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

vec3 post(vec2 uv, vec3 col) {
  float unit = min(u_res.x, u_res.y) / 1080.0;
  vec2 p = uv * u_res / unit;

  // Uneven ink edges: read the picture up to about 1 pixel to the side.
  vec2 wobble = vec2(printNoise(p * 0.16), printNoise(p * 0.16 + 71.0)) - 0.5;
  vec3 ink = scene(uv + wobble * 2.2 * unit / u_res);

  // Paper grain: bright ink shows it most, dark paper hardly at all.
  float grain = 0.6 * printNoise(p * 0.45) + 0.4 * printNoise(p * 0.12 + 23.0);
  float bright = dot(ink, vec3(0.30, 0.59, 0.11));
  ink *= 1.0 + (grain - 0.5) * mix(0.10, 0.28, bright);

  // A warm, slightly soft white, like light through paper.
  ink = mix(ink, ink * vec3(1.03, 0.99, 0.93), 0.6);

  return clamp(mix(col, ink, u_amount), 0.0, 1.0);
}
