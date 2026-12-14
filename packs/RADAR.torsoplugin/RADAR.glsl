// SPDX-License-Identifier: GPL-3.0-only
// RADAR screen: three scopes. One cycle of a wavetable is a closed loop, so every
// waveform is drawn around a circle, clockwise from twelve o'clock.
//   Left and right: tables A and B as discs. Each groove is a real frame, position 0
//   at the hub and 100 at the rim. The bright ring is the frame being read.
//   Centre: the sounding waveform, A bent by PM and blended with B, redrawn by a
//   rotating sweep with afterglow. Faint ghosts show A and B alone.
//   The dots between the scopes show Mix.
// Cost: at most 3 wave() calls per pixel on the discs and 9 in the centre scope.
// wave() repeats plugins/RADAR/tables.py. Keep the two in step.
uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1, param2, param3, param4, param5, param6, param7, param8;
uniform float param9, param10, param11, param12, param13, param14, param15, param16;
in vec2 uv;
out vec4 color;

const float TAU = 6.28318530718;
const float RINGS = 9.;

float hash(float n) { return fract(sin(n * 91.345) * 47453.5); }

float wave(int table, float x, float p) {
    float t = TAU * x, s = sin(t);
    if (table == 0) {
        float saw = atan(.9 * s, 1. - .9 * cos(t)) / 1.1198;
        return mix(saw, tanh(4. * s) / .99933, p);
    }
    if (table == 1) return 1.2 * sin(t * (1. + 7. * p)) * (1. - x) * (1. - x);
    if (table == 2) return tanh(6. * (s - (2. * p - 1.) * .9));
    if (table == 3) {
        float q = 4. * p;
        return .62 * (.6 * s + max(0., 1. - abs(q)) * sin(2. * t) + max(0., 1. - abs(q - 1.)) * sin(3. * t)
            + max(0., 1. - abs(q - 2.)) * sin(4. * t) + max(0., 1. - abs(q - 3.)) * sin(6. * t)
            + max(0., 1. - abs(q - 4.)) * sin(8. * t));
    }
    if (table == 4) return sin(t + (.3 + 4. * p) * sin(3. * t));
    if (table == 5) {
        float h = 1. + 7. * p, n = floor(h);
        return .8 * (.5 * s + .7 * mix(sin(n * t), sin((n + 1.) * t), h - n));
    }
    if (table == 6) return sin(1.5708 * (1. + 6. * p) * s);
    if (table == 7) {
        // Steps are rounded slightly here so the trace stays one continuous line.
        float q = 8. - 6.5 * p, v = (s + .35 * p * sin(5. * t)) * q + .5;
        return clamp((floor(v) + smoothstep(.38, .62, fract(v)) - .5) / q, -1., 1.);
    }
    // Capture: the screen cannot read captured audio, so it shows a smooth stand-in.
    return .7 * s + .28 * (1. - p) * sin(2. * t + 5. * p) + .3 * p * sin(5. * t - 3. * p);
}

float stroke(float d, float width, float px) {
    return 1. - smoothstep(width * px, (width + 1.2) * px, abs(d));
}

// Sixty short ticks and twelve long ones just outside a scope.
float ticks(float r, float x, float radius, float px) {
    float depth = r - radius;
    if (depth < 0. || depth > .024) return 0.;
    float minor = abs(fract(x * 60. + .5) - .5) / 60. * TAU * r;
    float major = abs(fract(x * 12. + .5) - .5) / 12. * TAU * r;
    return max(.6 * stroke(major, .5, px), .32 * stroke(minor, .4, px) * step(depth, .009));
}

// A wavetable as a disc of grooves. d is the offset from the hub.
vec2 disc(int table, vec2 d, float head, float px, float lift) {
    float r = length(d);
    float x = fract(atan(d.x, d.y) / TAU);
    float ink = ticks(r, x, .385, px);
    const float hub = .07, rim = .335;
    float gap = (rim - hub) / (RINGS - 1.);
    float tall = .7 * gap;
    float k = (r - hub) / gap;
    // Only the nearest even and the nearest odd groove can reach this pixel.
    for (int j = 0; j < 2; ++j) {
        float i = 2. * floor((k - float(j)) * .5 + .5) + float(j);
        float inside = step(0., i) * step(i, RINGS - 1.);
        float p = clamp(i / (RINGS - 1.), 0., 1.);
        float dd = r - (hub + i * gap + wave(table, x, p) * tall);
        float slope = clamp(length(vec2(dFdx(dd), dFdy(dd))) / px, 1., 6.);
        float near = exp(-.8 * (p - head) * (p - head) * (RINGS - 1.) * (RINGS - 1.));
        ink = max(ink, inside * (.34 + .3 * near) * stroke(dd / slope, .55, px));
    }
    float dh = r - (hub + head * (rim - hub) + wave(table, x, head) * tall * (1. + lift));
    float slope = clamp(length(vec2(dFdx(dh), dFdy(dh))) / px, 1., 8.);
    ink = max(ink, stroke(dh / slope, 1.25, px));
    ink = max(ink, .5 * stroke(r, 1.2, px));
    return vec2(ink, .003 / (abs(dh) / slope + .006));
}

void main() {
    float aspect = resolution.x / resolution.y;
    float fit = min(1., aspect / 3.);
    float px = 1. / (resolution.y * fit);
    vec2 q = (uv - .5) * vec2(aspect, 1.) / fit;
    float side = aspect / (2. * fit) - .5;

    int tableA = int(param9 + .5), tableB = int(param10 + .5);
    float mixv = clamp(param3 * .01, 0., 1.);
    float ratio = exp2((param4 + .005 * param5) / 12.);
    float pm = clamp(param6 * .01, 0., 1.);
    float depth = clamp(param13 * .01, 0., 1.);
    float level = sqrt(clamp(amplitude * 1.3, 0., 1.));
    float body = sqrt(clamp(energy * 3., 0., 1.));

    // The Anim shape, rebuilt from time. Cycle is a list of 80 steps, 50 ms to 16 s.
    int shape = int(param11 + .5);
    float seconds = .05 * pow(320., param12 / 79.);
    float phase = fract(time / seconds);
    float sway = shape == 0 ? 0.
               : shape == 1 ? (1. - phase) * step(.02, body)
               : shape == 2 ? abs(2. * phase - 1.) - .5
               : shape == 3 ? phase - .5
               : shape == 4 ? step(phase, .5) - .5
               : 1.4 * (hash(floor(time / seconds)) - .5);
    float headA = clamp(param1 * .01 + depth * sway, 0., 1.);
    float headB = clamp(param2 * .01 + depth * sway, 0., 1.);

    float ink = 0., glow = 0., haze = 0.;
    if (q.x < -.5) {
        vec2 a = disc(tableA, q + vec2(side, 0.), headA, px, .25 * level);
        ink = a.x * (1. - .45 * mixv); glow = a.y * (1. - .6 * mixv);
    } else if (q.x > .5) {
        vec2 b = disc(tableB, q - vec2(side, 0.), headB, px, .25 * level);
        ink = b.x * (.55 + .45 * mixv); glow = b.y * (.4 + .6 * mixv);
    } else {
        float r = length(q);
        float x = fract(atan(q.x, q.y) / TAU);
        ink = max(ticks(r, x, .432, px), (.2 + .25 * level) * stroke(r - .43, .45, px));
        if (r < .43) {
            // One turn of the sweep per Anim cycle, held between 1.2 and 2.4 s when
            // the cycle is shorter; four seconds a turn when Anim is Off.
            float turn = shape == 0 ? 4. : seconds * exp2(max(0., ceil(log2(1.2 / seconds))));
            float turns = time / turn;
            float at = fract(turns);
            float age = fract(at - x);                    // 0 just behind the sweep
            // Each pixel was drawn when the sweep last passed it, so B keeps its true
            // phase from turn to turn and the join sits under the sweep line.
            float drawn = floor(turns) + x - step(at, x);
            float pxu = px / (TAU * max(r, .03));
            float lo = 2., hi = -2., b = 0.;
            for (int k = 0; k < 4; ++k) {
                float off = pxu * (float(k) / 3. - .5);
                float bk = wave(tableB, fract((drawn + off) * ratio), headB);
                float yk = mix(wave(tableA, fract(x + off + .5 * pm * bk), headA), bk, mixv);
                lo = min(lo, yk); hi = max(hi, yk);
                if (k == 1) b = bk;
            }
            float mid = .26, tall = .115 * (.8 + .25 * level);
            float dr = r - mid;
            float dist = max(max(lo * tall - dr, dr - hi * tall), 0.);
            float busy = smoothstep(3., 40., (hi - lo) * tall / px);
            float fresh = .42 + .58 * exp(-3.2 * age);
            ink = max(ink, fresh * stroke(dist, 1.1 + level * (1. - busy), px) * (1. - .45 * busy));
            glow = fresh * .003 / (dist + .006) * (.4 + body) * (1. - .7 * busy);
            // Ghosts of A and B alone, hidden when the trace is busy.
            float da = dr - wave(tableA, x, headA) * tall, db = dr - b * tall;
            float sa = clamp(length(vec2(dFdx(da), dFdy(da))) / px, 1., 12.);
            float sb = clamp(length(vec2(dFdx(db), dFdy(db))) / px, 1., 12.);
            float ghost = .26 * (1. - busy);
            ink = max(ink, ghost * (1. - mixv) * stroke(da / sa, .4, px));
            ink = max(ink, ghost * mixv * stroke(db / sb, .4, px) * step(.5, fract(x * 120.)));
            // Zero ring, sweep line, afterglow wedge and hub.
            ink = max(ink, .13 * stroke(dr, .35, px) * step(.55, fract(x * 72.)));
            float line = min(age, 1. - age) * TAU * r;
            ink = max(ink, (.4 + .3 * level) * stroke(line, .4, px) * step(.02, r));
            haze = .1 * exp(-9. * age) * smoothstep(.43, .2, r) * (.5 + body);
            ink = max(ink, stroke(r, 1.6, px));
        }
    }
    // Mix: four dots in each gap, lit toward the louder oscillator, pulsing inward.
    float along = (abs(q.x) - .49) / .03;
    float n = floor(along + .5);
    if (abs(q.y) < .02 && n >= 0. && n <= 3.) {
        float spot = length(vec2((along - n) * .03, q.y));
        float lit = q.x < 0. ? 1. - mixv : mixv;
        float pulse = .7 + .3 * sin(TAU * (time * 1.2 + n * .22));
        ink = max(ink, (.14 + .8 * lit * mix(1., pulse, body)) * (1. - smoothstep(1.2 * px, 2.4 * px, spot)));
    }

    float grain = fract(52.982 * fract(dot(floor(uv * resolution), vec2(.06711, .005837))));
    float value = .008 + .01 * grain + haze + ink * (.8 + .2 * level) + min(.25, glow * (.4 + .5 * body));
    color = vec4(vec3(min(value, 1.)), 1.);
}
