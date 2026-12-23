// Paper Dahlia - background
// Rings of folded paper petals, stacked like a cut-paper flower.
// The dark heart in the middle is kept calm for the lyrics.
// Copyright (c) 2026 Biniru Projects - MIT licence

#define RINGS 8
#define TAU 6.2831853

// Smooth value noise on a fixed position (never on time).
float paperNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = lv_hash(i);
  float b = lv_hash(i + vec2(1.0, 0.0));
  float c = lv_hash(i + vec2(0.0, 1.0));
  float d = lv_hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Oval polar coordinates: x = angle, y = radius (1 = edge of the heart).
// The angle is corrected so that petals keep the same width all round the oval.
vec2 ovalPolar(vec2 p, vec2 heart) {
  vec2 q = p / heart;
  float a = atan(q.y, q.x);
  float k = 0.25 * (heart.x - heart.y) / (heart.x + heart.y);
  return vec2(a - 2.0 * k * sin(2.0 * a), length(q));
}

// One ring of petals.
// x = distance outside the paper edge (negative = on the paper)
// y = place across the petal, -1..1
// z = number of the petal
vec3 petalRing(vec2 pol, float ring, float count, float spin, float base, float len) {
  float s = (pol.x + spin) / TAU * count + 0.5 * mod(ring, 2.0);
  float id = mod(floor(s), count);
  float x = fract(s) * 2.0 - 1.0;
  float ax = abs(x);
  float body = pow(max(1.0 - pow(ax, 2.4), 0.0), 0.62);
  float tip = 0.22 * pow(1.0 - ax, 2.0);
  float own = 0.88 + 0.24 * lv_hash(vec2(id + 3.0, ring * 7.0 + 1.0));
  return vec3(pol.y - base - len * own * (body + tip), x, id);
}

vec3 background(vec2 uv) {
  float shortSide = min(u_res.x, u_res.y);
  vec2 p = (uv - 0.5) * u_res / shortSide;
  vec2 halfSize = 0.5 * u_res / shortSide;

  // The heart is wide enough for the words in every picture shape.
  vec2 heart = halfSize * vec2(0.66, 0.50);
  vec2 pol = ovalPolar(p, heart);

  // The lamp hangs top left, so the shadows fall down and to the right.
  vec2 polShadow = ovalPolar(p - vec2(0.010, -0.016), heart);

  float bass = clamp(u_bass, 0.0, 1.0);
  float high = clamp(u_high, 0.0, 1.0);
  float open = 1.0 + 0.10 * u_chorus + 0.05 * bass;

  // 1 where the words sit, 0 outside: edges and light stay quiet there.
  vec2 zone = abs(p) / halfSize;
  float words = (1.0 - smoothstep(0.58, 0.80, zone.x)) * (1.0 - smoothstep(0.28, 0.50, zone.y));

  // More paper behind the flower, so no dark gaps show in the corners.
  vec3 col = mix(u_pal[1], u_pal[3], 0.5) * 0.85;

  // From the outer ring (lowest sheet) to the inner ring (top sheet).
  for (int i = RINGS - 1; i >= 0; i--) {
    float ring = float(i);
    float depth = ring / float(RINGS - 1);
    float count = 16.0 + 2.0 * ring;
    float turn = mod(ring, 2.0) < 0.5 ? 1.0 : -1.0;
    float spin = turn * (0.05 * u_travel + 0.012 * u_time) / (1.0 + 0.25 * ring);
    spin += ring * ring * 0.37;  // so the rings never start in neat rows
    float base = 0.80 + (0.10 * ring + 0.012 * ring * ring) * open;
    float len = (0.20 + 0.030 * ring + 0.004 * ring * ring) * open;

    vec3 petal = petalRing(pol, ring, count, spin, base, len);
    vec3 above = petalRing(polShadow, ring, count, spin, base, len);

    // Soft shadow on the sheets below.
    float shade = exp(-max(above.x, 0.0) * 15.0);
    col *= 1.0 - 0.62 * shade;

    // Paper colour: dark heart, copper middle, amber outside.
    vec3 paper = mix(u_pal[0], u_pal[1], smoothstep(0.0, 0.45, depth));
    paper = mix(paper, u_pal[3], 0.78 * smoothstep(0.35, 1.0, depth));
    float tone = lv_hash(vec2(petal.z + 11.0, ring * 5.0 + 2.0));
    paper *= 0.86 + 0.28 * tone;

    // The fold: one half of each petal catches the lamp, the other does not.
    float foldWidth = 0.05 + fwidth(petal.y);
    float foldSide = smoothstep(-foldWidth, foldWidth, petal.y);
    float facing = cos(pol.x + 0.9);
    paper *= 1.0 + 0.17 * facing * (foldSide * 2.0 - 1.0);

    // Petals are darker at the foot and lighter at the tip.
    float along = clamp(1.0 + petal.x / (len * 1.3), 0.0, 1.0);
    paper *= 0.55 + 0.55 * along;

    // Light travels outward, ring by ring, and jumps up on the kick.
    float wave = 0.5 + 0.5 * cos(ring * 0.9 - u_travel * 1.6);
    float light = 0.72 + 0.26 * wave * wave + 0.16 * bass + 0.14 * u_chorus;
    light += 0.32 * u_kick * (1.0 - 0.6 * depth) + 0.12 * depth;
    paper *= light;

    // A thin gilded edge that shines with the high sounds.
    float px = fwidth(petal.x);
    float rim = 1.0 - smoothstep(0.004, 0.012 + px, abs(petal.x + 0.006));
    paper += u_pal[3] * rim * (0.10 + 0.40 * high + 0.18 * u_kick) * (1.0 - 0.85 * words);

    float sheet = 1.0 - smoothstep(-px, px, petal.x);
    col = mix(col, paper, sheet);
  }

  // The heart: a dark, quiet sheet with only a faint warm glow.
  vec3 heartCol = u_pal[0] * (0.52 + 0.10 * bass);
  float heartMask = 1.0 - smoothstep(0.70, 1.02, pol.y);
  col = mix(col, heartCol, heartMask);

  col *= 1.0 - 0.45 * words * (1.0 - heartMask);

  // Paper fibres: fixed to the picture, so they never flicker.
  vec2 px1080 = uv * u_res / shortSide * 1080.0;
  float fibre = paperNoise(px1080 * vec2(0.045, 0.22));
  fibre += paperNoise(px1080.yx * vec2(0.06, 0.25) + 40.0);
  col *= 0.95 + 0.05 * fibre;

  // Corners fall away softly.
  vec2 e = p / halfSize;
  col *= 1.0 - 0.28 * smoothstep(0.7, 2.0, dot(e, e));

  return clamp(col, 0.0, 1.0);
}
