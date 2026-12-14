// SPDX-License-Identifier: GPL-3.0-only
// RADAR screen. Left: wavetable A as a stack of its real frames, front = position 0.
// Right: wavetable B. A bright playhead ridge marks the frame being read and moves
// with the Anim shape. Centre: the waveform that is actually playing, with A bent
// by PM from B and the two blended by Mix; faint ghosts show A and B on their own.
// wave() repeats plugins/RADAR/tables.py. Keep the two in step.
uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1, param2, param3, param4, param5, param6, param7, param8;
uniform float param9, param10, param11, param12, param13, param14, param15, param16;
in vec2 uv;
out vec4 color;

const float TAU = 6.28318530718;
const int FRAMES = 12;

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

// Distance-based line with a width in pixels.
float stroke(float d, float width, float px) {
    return 1. - smoothstep(width * px, (width + 1.2) * px, abs(d));
}

// One wavetable drawn as an oblique stack of frames. u, v are 0..1 inside its panel.
vec2 stack(int table, float u, float v, float head, float px, float lift) {
    float ink = 0., glow = 0., horizon = -1.;
    float gap = 1. / float(FRAMES - 1);
    for (int i = 0; i < FRAMES; ++i) {
        float p = float(i) * gap;
        for (int pass = 0; pass < 2; ++pass) {
            // The playhead is drawn in order, between the frames either side of it.
            bool marker = pass == 1;
            if (marker && !(head >= p && head < p + gap)) continue;
            float z = marker ? head : p;
            float x = (u - .04 - .26 * z) / .68;
            if (x < 0. || x > 1.) continue;
            float base = .13 + .58 * z;
            float y = base + wave(table, x, z) * (.105 - .03 * z) * (marker ? 1. + lift : 1.);
            float d = v - y;
            float slope = clamp(length(vec2(dFdx(d), dFdy(d))) / px, 1., 20.);
            float show = step(horizon, v - 1.5 * px);
            if (marker) {
                ink = max(ink, show * stroke(d / slope, 1.5, px));
                glow += show * .0035 / (abs(d) / slope + .006);
            } else {
                float near = exp(-pow((p - head) / gap, 2.) * 1.2);
                ink = max(ink, show * (.3 + .35 * near) * stroke(d / slope, .6, px));
                horizon = max(horizon, y);
            }
        }
    }
    return vec2(ink, glow);
}

void main() {
    float px = 1. / resolution.y;
    float aspect = resolution.x * px;
    int tableA = int(param9 + .5), tableB = int(param10 + .5);
    float mixv = clamp(param3 * .01, 0., 1.);
    float ratio = exp2(param4 / 12.);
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
              : .7 * (hash(floor(time / seconds)) - .5) * 2.;
    float headA = clamp(param1 * .01 + depth * sway, 0., 1.);
    float headB = clamp(param2 * .01 + depth * sway, 0., 1.);

    float ink = 0., glow = 0.;
    float u = uv.x;
    if (u < .345) {
        vec2 a = stack(tableA, u / .345, uv.y, headA, px, .25 * level);
        ink = a.x * (1. - .45 * mixv); glow = a.y * (1. - .6 * mixv);
    } else if (u > .655) {
        vec2 b = stack(tableB, (u - .655) / .345, uv.y, headB, px, .25 * level);
        ink = b.x * (.55 + .45 * mixv); glow = b.y * (.4 + .6 * mixv);
    } else {
        // One cycle of the sounding waveform.
        float x = (u - .345) / .31;
        float fade = smoothstep(0., .06, x) * smoothstep(1., .94, x);
        float pxu = 1. / (resolution.x * .31);          // one pixel in cycle units
        float pb0 = time * (.05 + .004 * param5);
        // Six samples across the pixel give the trace's true vertical extent, so a
        // dense waveform draws as a solid ribbon instead of breaking into static.
        float lo = 2., hi = -2., b = 0., alone = 0.;
        for (int k = 0; k < 6; ++k) {
            float xs = x + pxu * (float(k) * .2 - .5);
            float bk = wave(tableB, fract(xs * ratio + pb0), headB);
            float yk = mix(wave(tableA, fract(xs + .5 * pm * bk), headA), bk, mixv);
            lo = min(lo, yk); hi = max(hi, yk);
            if (k == 2) { b = bk; alone = wave(tableA, fract(xs), headA); }
        }
        float scale = .17 + .07 * level;
        float dy = uv.y - .5;
        float tall = (hi - lo) * scale / px;            // ribbon height in pixels
        float dist = max(max(lo * scale - dy, dy - hi * scale), 0.);
        float busy = smoothstep(3., 40., tall);
        ink = stroke(dist, 1.1 + level * (1. - busy), px) * (1. - .5 * busy);
        glow = .003 / (dist + .006) * (.4 + body) * (1. - .7 * busy);
        // Ghosts: A and B alone, dimmer the less they contribute, hidden when busy.
        float da = dy - alone * scale, db = dy - b * scale;
        float sa = clamp(length(vec2(dFdx(da), dFdy(da))) / px, 1., 12.);
        float sb = clamp(length(vec2(dFdx(db), dFdy(db))) / px, 1., 12.);
        float ghost = .3 * (1. - busy);
        ink = max(ink, ghost * (1. - mixv) * stroke(da / sa, .5, px));
        ink = max(ink, ghost * mixv * stroke(db / sb, .5, px) * step(.5, fract(u * resolution.x / 6.)));
        // Zero line ticks.
        ink = max(ink, .12 * stroke(dy, .4, px) * step(.6, fract(u * resolution.x / 10.)));
        ink *= fade; glow *= fade;
    }

    float grain = fract(52.982 * fract(dot(floor(uv * resolution), vec2(.06711, .005837))));
    float value = .008 + .01 * grain + ink * (.8 + .2 * level) + min(.25, glow * (.4 + .5 * body));
    color = vec4(vec3(min(value, 1.)), 1.);
}
