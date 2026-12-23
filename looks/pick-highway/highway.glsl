// Pick Highway - background
// A fretboard in perspective, with guitar picks racing to a strike line,
// on a stage with moving lamps, light walls and a crowd.
// Copyright (c) 2026 Biniru Projects - MIT licence

#define LANES 4.0
#define HORIZON 0.62
#define STRIKE 0.115

// Turns a colour round the colour wheel, so every lane gets its own colour.
vec3 turnHue(vec3 c, float a) {
  vec3 k = vec3(0.57735);
  float s = sin(a);
  float o = cos(a);
  return clamp(c * o + cross(k, c) * s + k * dot(k, c) * (1.0 - o), 0.0, 1.0);
}

vec3 laneColour(float lane) {
  return turnHue(u_pal[3], lane * 1.35);
}

// Is there a note in this lane, in this row of the board?
float hasNote(float lane, float row) {
  float first = floor(lv_hash(vec2(mod(row, 512.0), 17.0)) * LANES);
  float extra = step(0.80, lv_hash(vec2(lane * 9.0 + 4.0, mod(row, 512.0) + 60.0)));
  return max(1.0 - step(0.5, abs(first - lane)), extra);
}

// Distance to a rounded guitar pick with its tip towards the viewer.
float pickShape(vec2 p) {
  float width = 0.36 * smoothstep(-0.62, 0.22, p.y) + 0.03;
  float side = abs(p.x) - width;
  float top = p.y - 0.34 + 0.9 * p.x * p.x;
  float r = 0.10;
  vec2 d = vec2(side, top) + r;
  float tip = -0.50 - p.y;
  return max(length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - r, tip);
}

// Heads and raised arms, x and size in parts of the short side.
float crowdRow(vec2 p, float cell, float level, float seed, float beat) {
  float s = p.x / cell;
  float id = floor(s);
  float h = lv_hash(vec2(id, seed));
  float x = (fract(s) - 0.5) * cell;
  float jump = beat * cell * (0.10 + 0.25 * h);
  float y = p.y - level - cell * 0.35 * h - jump;
  float head = length(vec2(x, y)) - cell * 0.27;
  float body = y + cell * 0.30 + 1.5 * x * x / cell;  // round shoulders
  float arm = 1.0;
  if (h > 0.62) {
    float lean = (lv_hash(vec2(id, seed + 5.0)) - 0.5) * 0.35;
    float ax = x - cell * 0.32 - lean * y;
    arm = max(abs(ax) - cell * 0.07, abs(y - cell * 0.25) - cell * 0.60);
  }
  return min(min(head, body), arm);
}

vec3 background(vec2 uv) {
  float shortSide = min(u_res.x, u_res.y);
  vec2 size = u_res / shortSide;
  vec2 p = vec2((uv.x - 0.5) * size.x, uv.y * size.y);
  float bass = clamp(u_bass, 0.0, 1.0);
  float mids = clamp(u_mid, 0.0, 1.0);
  float high = clamp(u_high, 0.0, 1.0);

  // 1 where the words sit, 0 outside: everything stays quiet there.
  vec2 zone = abs(uv - 0.5) * 2.0;
  float words = (1.0 - smoothstep(0.62, 0.95, zone.x)) * (1.0 - smoothstep(0.26, 0.52, zone.y));

  // The hall: dark, with haze behind the crowd.
  float haze = exp(-pow((uv.y - 0.26) * 5.0, 2.0));
  vec3 col = mix(u_pal[1] * 0.35, u_pal[0], smoothstep(0.1, 0.8, uv.y));
  col += u_pal[1] * haze * (0.45 + 0.45 * bass);

  // Light walls left and right: square dots that show the music.
  float cell = 0.028;
  vec2 g = vec2(abs(p.x), p.y) / cell;
  vec2 gid = floor(g);
  vec2 gf = fract(g) - 0.5;
  float wallX = (gid.x + 0.5) * cell / (0.5 * size.x);
  float wallY = ((gid.y + 0.5) * cell / size.y - 0.30) / 0.42;
  float pick = lv_hash(vec2(gid.x, 3.0));
  float loud = pick < 0.34 ? bass : (pick < 0.67 ? mids : high);
  float level = 0.12 + 0.80 * loud * (0.6 + 0.4 * lv_hash(vec2(gid.x, 8.0)));
  float inWall = step(0.80, wallX) * step(0.0, wallY) * step(wallY, 1.0);
  float lit = 1.0 - smoothstep(level - 0.03, level + 0.03, wallY);
  float dotAA = fwidth(g.y);
  float led = 1.0 - smoothstep(0.30 - dotAA, 0.30 + dotAA, length(gf));
  vec3 ledCol = mix(u_pal[3], turnHue(u_pal[3], 1.6), clamp(wallY, 0.0, 1.0));
  col += ledCol * led * inWall * (0.05 + 0.55 * lit);

  // Moving lamps on the truss at the top.
  for (int i = 0; i < 6; i++) {
    float n = float(i);
    vec2 lamp = vec2((n - 2.5) / 5.0 * 0.86 * size.x, 0.965 * size.y);
    float swing = (n - 2.5) * 0.17 + 0.32 * sin(u_time * 0.45 + n * 1.9);
    vec2 dir = vec2(sin(swing), -cos(swing));
    vec2 d = p - lamp;
    float far = dot(d, dir);
    float side = abs(d.x * dir.y - d.y * dir.x);
    float wide = 0.012 + 0.15 * max(far, 0.0);
    float beam = exp(-pow(side / wide, 2.0) * 2.0) * smoothstep(0.0, 0.02, far) * exp(-far * 2.6);
    vec3 lampCol = mod(n, 2.0) < 0.5 ? u_pal[3] : turnHue(u_pal[3], 1.35);
    float power = 0.22 + 0.25 * u_chorus + 0.20 * mids + 0.45 * u_kick;
    col += lampCol * beam * power * (1.0 - 0.85 * words);
    col += mix(lampCol, vec3(1.0), 0.6) * (1.0 - smoothstep(0.010, 0.016, length(d))) * (0.5 + 0.5 * u_kick);
  }

  // The crowd, two rows deep.
  float px = 1.5 / shortSide;
  float beat = max(u_kick, 0.3 * bass);
  float back = crowdRow(p, 0.062, 0.235 * size.y, 2.0, beat);
  col = mix(col, u_pal[0] * 0.6 + u_pal[1] * 0.22, 1.0 - smoothstep(-px, px, back));
  float front = crowdRow(p + vec2(0.03, 0.0), 0.095, 0.135 * size.y, 9.0, beat);
  col = mix(col, u_pal[0] * 0.45, 1.0 - smoothstep(-px, px, front));

  // The board. t = 1 at the bottom of the picture, 0 at the horizon.
  float t = max((HORIZON - uv.y) / HORIZON, 0.02);
  float halfBoard = min(0.60, 0.46 * size.x);
  float bx = p.x / (halfBoard * t);
  float rows = 3.0 * sqrt(size.y);
  float ts = (HORIZON - STRIKE) / HORIZON;
  float roll = u_travel * 1.5;
  float z = rows / t;
  float zs = rows / ts;
  float s = z + roll;

  // How long one row is, measured in lanes, so picks keep their shape.
  float laneWide = 2.0 * halfBoard / LANES;
  float rowInLanes = HORIZON * size.y / rows / (laneWide * 0.62);

  float bxAA = 1.5 / (shortSide * halfBoard * t);
  float zAA = fwidth(z) * 1.2;
  float fade = 1.0 - smoothstep(0.27, 0.40, uv.y);
  float onBoard = (1.0 - smoothstep(1.0 - bxAA, 1.0 + bxAA, abs(bx))) * fade;

  float laneAt = (bx * 0.5 + 0.5) * LANES;
  float lane = clamp(floor(laneAt), 0.0, LANES - 1.0);
  float lx = laneAt - lane - 0.5;
  vec3 lc = laneColour(lane);

  vec3 board = u_pal[0] * 0.55 + u_pal[1] * 0.10;
  board *= 0.85 + 0.30 * mod(lane, 2.0);

  // Frets: metal bars that roll towards the viewer.
  float fret = abs(fract(s + 0.5) - 0.5);
  board += vec3(0.34, 0.35, 0.40) * (1.0 - smoothstep(0.018, 0.018 + zAA, fret)) * 0.7;

  // Strings, one in the middle of each lane; they shine with the sound.
  float stringAA = bxAA * LANES * 0.5;
  float string = 1.0 - smoothstep(0.012, 0.012 + stringAA, abs(lx));
  board += mix(vec3(0.5), lc, 0.6) * string * (0.35 + 0.5 * mids);

  // The hit: exact moment a note of this lane reaches the strike line.
  float since = zs + roll - 0.5;
  float hitRow = floor(since);
  float hit = hasNote(lane, hitRow) * exp(-fract(since) * 5.0);
  board += lc * hit * 0.38 * exp(-(z - zs) * 0.8) * step(zs, z);

  // Target rings on the strike line.
  vec2 target = vec2(lx, (z - zs) * rowInLanes);
  float ringD = abs(length(target) - 0.33);
  float ringAA = fwidth(target.y) + stringAA;
  float ringLine = 1.0 - smoothstep(0.035, 0.035 + ringAA, ringD);
  float inside = 1.0 - smoothstep(0.30, 0.33 + ringAA, length(target));
  board = mix(board, u_pal[0] * 0.3 + lc * (0.10 + 0.9 * hit), inside);
  board = mix(board, mix(lc, vec3(1.0), 0.25 + 0.6 * hit) * (0.65 + 0.35 * u_kick), ringLine);

  // The picks. Each sits in the middle of its row and stops at the line.
  float row = floor(s);
  float note = hasNote(lane, row);
  float alive = step(zs + roll, row + 0.5);
  float along = (fract(s) - 0.5) * rowInLanes;
  vec2 q = vec2(lx, along);
  float qAA = fwidth(z) * rowInLanes + stringAA;

  // Some notes are held: a glowing tail behind the pick.
  // It runs on to the middle of the next row, so look at both rows.
  float from = along > 0.0 ? row : row - 1.0;
  float held = step(0.66, lv_hash(vec2(mod(from, 512.0) + 9.0, lane + 30.0)));
  float tail = (1.0 - smoothstep(0.07, 0.07 + stringAA, abs(lx)));
  tail *= held * hasNote(lane, from) * step(zs, z);
  board = mix(board, lc * (0.75 + 0.25 * bass), tail * 0.85);

  float thick = pickShape(q + vec2(0.0, 0.10));
  float face = pickShape(q);
  float show = note * alive;
  board = mix(board, lc * 0.28, (1.0 - smoothstep(-qAA, qAA, thick)) * show);
  vec3 faceCol = lc * (0.72 + 0.35 * smoothstep(-0.4, 0.4, along));
  faceCol = mix(faceCol, vec3(1.0), 0.80 * smoothstep(-0.075 - qAA, -0.075, face));
  faceCol = mix(faceCol, vec3(1.0), 0.45 * (1.0 - smoothstep(0.06, 0.12, length(q - vec2(0.0, 0.08)))));
  board = mix(board, faceCol, (1.0 - smoothstep(-qAA, qAA, face)) * show);

  // Rails along both sides, brighter on the kick.
  float rail = smoothstep(0.965 - bxAA, 0.965, abs(bx));
  board = mix(board, mix(u_pal[3], vec3(1.0), 0.25) * (0.55 + 0.45 * u_kick), rail);
  col += u_pal[3] * exp(-max(abs(bx) - 1.0, 0.0) * 9.0) * fade * (0.10 + 0.35 * u_kick) * step(1.0, abs(bx));

  col = mix(col, board, onBoard);

  // Sparks of light above a target that is hit.
  float up = (p.y - STRIKE * size.y) / 0.13;
  float laneS = (p.x / (halfBoard * ts) * 0.5 + 0.5) * LANES;
  float laneN = clamp(floor(laneS), 0.0, LANES - 1.0);
  float burst = hasNote(laneN, hitRow) * exp(-fract(since) * 6.0);
  float flame = exp(-pow((laneS - laneN - 0.5) * 4.2, 2.0)) * exp(-max(up, 0.0) * 2.2) * smoothstep(-0.35, 0.0, up);
  col += mix(laneColour(laneN), vec3(1.0), 0.35) * flame * burst * 0.8;

  // Keep the words readable.
  col *= 1.0 - 0.55 * words;
  return clamp(col, 0.0, 1.0);
}
