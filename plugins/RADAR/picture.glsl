// SPDX-License-Identifier: GPL-3.0-only
// RADAR screen: three scopes. One cycle of a wavetable is a closed loop, so every
// waveform is drawn around a circle, clockwise from twelve o'clock.
//   Left and right: tables A and B as discs. Each of the nine grooves is a real
//   frame, position 0 at the hub and 100 at the rim. The bright ring is the frame
//   being read.
//   Centre: the sounding waveform, A bent by PM and blended with B, redrawn by a
//   rotating sweep with afterglow. Faint ghosts show A and B alone.
//   The dots between the scopes show Mix.
//
// Built for the S-4's GPU (Raspberry Pi CM4, Mesa V3D). Its compiler copies a
// function into every place that calls it and has few registers, so the tables
// are data, not code: two constant arrays hold nine keyframes of eight harmonics
// for every table, and one loop reads them. Each pass of that loop turns one
// angle into three readings of one table. Check any change with the V3D compiler
// before it ships: plugins/RADAR/README.md, "Screen cost".
uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1, param2, param3, param4, param5, param6, param7, param8;
uniform float param9, param10, param11, param12, param13, param14, param15, param16;
in vec2 uv;
out vec4 color;

const float TAU = 6.28318530718;
const float RINGS = 9.;

float hash(float n) { return fract(sin(n * 91.345) * 47453.5); }

float stroke(float d, float width, float px) {
    return 1. - smoothstep(width * px, (width + 1.2) * px, abs(d));
}

// Sixty short ticks and twelve long ones just outside a scope.
float ticks(float r, float x, float radius, float px) {
    float depth = r - radius;
    float minor = abs(fract(x * 60. + .5) - .5) / 60. * TAU * r;
    float major = abs(fract(x * 12. + .5) - .5) / 12. * TAU * r;
    float mark = max(.6 * stroke(major, .5, px), .32 * stroke(minor, .4, px) * step(depth, .009));
    return mark * step(0., depth) * step(depth, .024);
}

// BEGIN GENERATED TABLES
const int TABLES = 19, KEYS = 9;
const vec4 SINES[342] = vec4[](
    // SawSq
    vec4(.72,.31,.18,.11), vec4(.07,.05,.03,.02), vec4(.77,.28,.19,.10), vec4(.07,.04,.03,.01),
    vec4(.82,.24,.20,.08), vec4(.08,.03,.03,.01), vec4(.88,.20,.22,.07), vec4(.08,.03,.03,.01),
    vec4(.93,.16,.23,.06), vec4(.09,.02,.03,.01), vec4(.98,.12,.24,.04), vec4(.09,.02,.03,.01),
    vec4(1.02,.08,.26,.03), vec4(.09,.01,.03,0.), vec4(1.07,.04,.27,.01), vec4(.09,.01,.03,0.),
    vec4(1.10,0.,.28,0.), vec4(.10,0.,.03,0.),
    // Formant
    vec4(.63,.09,.02,.01), vec4(0.,0.,0.,0.), vec4(.10,.39,.04,.01), vec4(0.,0.,0.,0.),
    vec4(.02,.13,.30,.03), vec4(.01,0.,0.,0.), vec4(.01,.02,.16,.22), vec4(.02,.01,0.,0.),
    vec4(0.,.01,.02,.18), vec4(.16,.02,0.,0.), vec4(0.,0.,.01,.02), vec4(.19,.10,.01,0.),
    vec4(0.,0.,0.,.01), vec4(.02,.18,.06,.01), vec4(0.,0.,0.,0.), vec4(.01,.02,.16,.03),
    vec4(0.,0.,0.,0.), vec4(0.,.01,.03,.11),
    // Pulse
    vec4(.34,0.,-.17,0.), vec4(.03,0.,.01,0.), vec4(.55,0.,-.12,0.), vec4(-.06,0.,.01,0.),
    vec4(.76,0.,.04,0.), vec4(-.06,0.,-.03,0.), vec4(.95,0.,.21,0.), vec4(.05,0.,0.,0.),
    vec4(1.08,0.,.30,0.), vec4(.12,0.,.04,0.), vec4(.95,0.,.21,0.), vec4(.05,0.,0.,0.),
    vec4(.76,0.,.04,0.), vec4(-.06,0.,-.03,0.), vec4(.55,0.,-.12,0.), vec4(-.06,0.,.01,0.),
    vec4(.34,0.,-.17,0.), vec4(.03,0.,.01,0.),
    // Organ
    vec4(.37,.60,0.,0.), vec4(0.,0.,0.,0.), vec4(.41,.33,.31,0.), vec4(0.,0.,0.,0.),
    vec4(.41,.03,.57,.03), vec4(0.,0.,0.,0.), vec4(.43,0.,.33,.30), vec4(0.,0.,0.,0.),
    vec4(.40,0.,.04,.49), vec4(0.,.03,0.,0.), vec4(.47,0.,0.,.33), vec4(0.,.25,0.,0.),
    vec4(.38,0.,0.,.03), vec4(0.,.37,0.,.01), vec4(.46,0.,0.,0.), vec4(0.,.25,0.,.14),
    vec4(.34,0.,0.,0.), vec4(0.,0.,0.,.20),
    // Bell
    vec4(.87,.13,0.,.11), vec4(-.01,0.,.01,0.), vec4(.75,.32,0.,.28), vec4(-.05,0.,.04,0.),
    vec4(.55,.45,0.,.39), vec4(-.12,0.,.08,.01), vec4(.30,.50,0.,.44), vec4(-.21,0.,.14,.03),
    vec4(.05,.46,0.,.41), vec4(-.28,0.,.19,.06), vec4(-.16,.35,0.,.31), vec4(-.32,0.,.22,.09),
    vec4(-.30,.19,0.,.17), vec4(-.32,0.,.22,.11), vec4(-.36,.01,0.,.01), vec4(-.28,0.,.19,.13),
    vec4(-.32,-.15,0.,-.13), vec4(-.19,0.,.13,.14),
    // Harm
    vec4(.89,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(.49,.50,0.,0.), vec4(0.,0.,0.,0.),
    vec4(.46,.16,.45,0.), vec4(0.,0.,0.,0.), vec4(.47,0.,.23,.34), vec4(0.,0.,0.,0.),
    vec4(.44,0.,0.,.27), vec4(.23,0.,0.,0.), vec4(.42,0.,0.,0.), vec4(.27,.14,0.,0.),
    vec4(.41,0.,0.,0.), vec4(0.,.27,.08,0.), vec4(.40,0.,0.,0.), vec4(0.,0.,.25,.03),
    vec4(.37,0.,0.,0.), vec4(0.,0.,0.,.19),
    // Fold
    vec4(1.01,0.,.11,0.), vec4(0.,0.,0.,0.), vec4(.75,0.,.43,0.), vec4(.04,0.,0.,0.),
    vec4(-.06,0.,.69,0.), vec4(.17,0.,.01,0.), vec4(-.57,0.,.55,0.), vec4(.37,0.,.06,0.),
    vec4(-.36,0.,.05,0.), vec4(.49,0.,.15,0.), vec4(.21,0.,-.40,0.), vec4(.38,0.,.26,0.),
    vec4(.47,0.,-.39,0.), vec4(.05,0.,.31,0.), vec4(.16,0.,.02,0.), vec4(-.28,0.,.22,0.),
    vec4(-.31,0.,.37,0.), vec4(-.32,0.,.02,0.),
    // Digital
    vec4(.89,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(.89,0.,.01,0.), vec4(.02,0.,0.,0.),
    vec4(.87,0.,.02,0.), vec4(.05,0.,0.,0.), vec4(.85,0.,.02,0.), vec4(.07,0.,.01,0.),
    vec4(.86,0.,.05,0.), vec4(.09,0.,0.,0.), vec4(.81,0.,0.,0.), vec4(.12,0.,.03,0.),
    vec4(.84,0.,.07,0.), vec4(.14,0.,.01,0.), vec4(.78,0.,.04,0.), vec4(.19,0.,.03,0.),
    vec4(.84,0.,.12,0.), vec4(.15,0.,.01,0.),
    // Reso
    vec4(-.79,.22,.03,.01), vec4(0.,0.,0.,0.), vec4(-.23,.60,-.15,-.03), vec4(-.01,0.,0.,0.),
    vec4(.03,.26,-.53,.11), vec4(.02,.01,0.,0.), vec4(-.01,-.03,-.28,.47), vec4(-.07,-.02,-.01,0.),
    vec4(0.,.01,.02,.29), vec4(-.40,.05,.01,0.), vec4(0.,0.,-.01,-.02), vec4(-.28,.33,-.02,0.),
    vec4(0.,0.,0.,0.), vec4(.01,.27,-.25,.01), vec4(0.,0.,0.,0.), vec4(0.,0.,-.23,.16),
    vec4(0.,0.,0.,0.), vec4(0.,0.,-.01,.17),
    // Acid
    vec4(.29,.11,.02,-.03), vec4(-.08,-.02,0.,0.), vec4(.29,.58,-.36,-.01), vec4(-.02,-.05,-.04,.01),
    vec4(.26,.18,.20,-.06), vec4(0.,-.03,-.04,-.01), vec4(.26,.21,.29,-.22), vec4(-.01,-.01,0.,0.),
    vec4(.25,.17,.17,.32), vec4(-.28,-.01,0.,0.), vec4(.24,.16,.13,.13), vec4(.19,-.14,-.01,-.01),
    vec4(.24,.15,.10,.08), vec4(.07,.06,.22,-.10), vec4(.24,.14,.10,.08), vec4(.06,.06,.05,.05),
    vec4(.23,.14,.09,.07), vec4(.05,.04,.03,.02),
    // Vowel
    vec4(.08,.04,.03,.02), vec4(.01,.01,.01,0.), vec4(.04,.03,.01,.01), vec4(.01,0.,0.,0.),
    vec4(.03,.01,.01,.01), vec4(0.,0.,0.,0.), vec4(.02,.01,.01,.01), vec4(0.,0.,0.,-.01),
    vec4(0.,0.,0.,-.01), vec4(0.,0.,0.,0.), vec4(-.01,-.01,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,.01,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,.01), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Light
    vec4(0.,-.96,.01,.05), vec4(.01,-.08,.01,.04), vec4(-.01,-.75,0.,.02), vec4(.02,-.01,.01,.06),
    vec4(0.,-.18,0.,0.), vec4(.14,0.,0.,.01), vec4(0.,-.16,0.,0.), vec4(.26,0.,0.,0.),
    vec4(-.01,-.66,-.01,0.), vec4(.01,.05,0.,0.), vec4(-.05,-.50,-.02,.02), vec4(.10,.08,-.01,.02),
    vec4(-.55,-.05,-.10,.05), vec4(.15,.02,-.06,0.), vec4(-.27,-.03,-.42,.22), vec4(.05,.11,-.04,.01),
    vec4(-.12,-.02,-.16,.36), vec4(.01,.08,-.07,.01),
    // Tidal
    vec4(.05,.01,0.,-.01), vec4(-.01,-.01,0.,0.), vec4(.06,.35,-.05,.02), vec4(-.03,-.01,0.,0.),
    vec4(.72,-.03,-.08,.01), vec4(.02,-.01,-.01,0.), vec4(.67,-.25,.08,-.02), vec4(-.02,.02,-.01,0.),
    vec4(.49,-.24,.15,-.10), vec4(.07,-.05,.03,-.02), vec4(.84,-.23,.09,-.06), vec4(.03,-.02,.01,-.01),
    vec4(.44,.60,-.30,.14), vec4(-.09,.04,-.03,.01), vec4(0.,.13,.59,.08), vec4(-.21,.13,-.09,.04),
    vec4(-.01,0.,0.,.01), vec4(.10,.24,.06,-.11),
    // Shaper
    vec4(.07,.21,.13,-.18), vec4(.23,-.13,0.,.01), vec4(.19,.43,.30,-.20), vec4(.26,-.12,-.01,.01),
    vec4(.11,.12,-.21,-.02), vec4(.05,.03,-.01,0.), vec4(.33,-.03,0.,0.), vec4(0.,0.,0.,0.),
    vec4(-.05,.19,.20,-.02), vec4(0.,0.,0.,0.), vec4(-.07,.04,-.28,-.12), vec4(.06,.01,.01,.01),
    vec4(-.10,0.,-.14,.04), vec4(-.39,0.,-.02,0.), vec4(.04,0.,-.07,-.08), vec4(-.08,-.06,-.04,-.02),
    vec4(-.08,-.06,-.06,-.05), vec4(-.04,-.03,-.01,0.),
    // FM
    vec4(-.17,.04,.36,-.03), vec4(-.06,.03,.03,.02), vec4(-.42,0.,.46,-.01), vec4(.02,0.,-.03,0.),
    vec4(.16,-.24,.12,.21), vec4(.05,0.,-.03,0.), vec4(.55,-.13,0.,.04), vec4(.02,.06,-.01,0.),
    vec4(.71,-.02,.01,-.07), vec4(.01,.02,-.01,.03), vec4(.78,.06,-.01,.02), vec4(0.,-.02,.01,.01),
    vec4(.75,0.,.01,.04), vec4(-.01,.04,0.,0.), vec4(.70,.01,-.14,-.02), vec4(-.05,0.,0.,0.),
    vec4(.82,-.04,-.02,-.03), vec4(-.10,0.,-.03,0.),
    // Strings
    vec4(.80,.22,.01,.02), vec4(0.,0.,0.,0.), vec4(.43,.36,.06,.11), vec4(.01,0.,0.,0.),
    vec4(.25,.38,.06,.08), vec4(.01,0.,-.01,-.02), vec4(.26,.20,.08,.13), vec4(.02,0.,-.01,-.02),
    vec4(.25,.16,.30,.03), vec4(.04,0.,-.01,-.01), vec4(.20,.19,.14,.11), vec4(.03,0.,-.01,-.02),
    vec4(.12,.23,.24,.06), vec4(.01,0.,-.01,-.01), vec4(.12,.23,.06,.04), vec4(.09,.01,-.01,-.01),
    vec4(.06,.27,.09,.12), vec4(.03,0.,-.01,-.02),
    // Choir
    vec4(.98,0.,.18,.01), vec4(.02,0.,0.,0.), vec4(.27,.41,.10,.03), vec4(.03,0.,0.,0.),
    vec4(.19,.16,.09,.21), vec4(.07,0.,0.,0.), vec4(.32,.44,.09,.03), vec4(.03,0.,-.01,0.),
    vec4(.26,.27,.05,.23), vec4(.01,0.,-.01,0.), vec4(.15,.16,.11,.13), vec4(.03,0.,-.01,-.01),
    vec4(.12,.18,.11,.10), vec4(.12,0.,-.01,0.), vec4(.11,.16,.09,.06), vec4(.03,0.,-.01,-.02),
    vec4(.14,.20,.10,.06), vec4(.02,0.,-.01,-.01),
    // Pipes
    vec4(.89,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(.87,.09,.09,.03), vec4(.01,0.,0.,0.),
    vec4(.34,.33,.30,0.), vec4(0.,0.,0.,0.), vec4(.51,.29,.06,.14), vec4(0.,0.,0.,0.),
    vec4(.23,.49,.06,.09), vec4(0.,0.,0.,-.01), vec4(.56,.14,.06,.12), vec4(0.,0.,0.,-.05),
    vec4(.16,.13,.10,.35), vec4(0.,0.,0.,0.), vec4(.17,.14,.17,.08), vec4(0.,.01,0.,-.03),
    vec4(.06,.17,0.,.05), vec4(0.,.01,0.,-.03),
    // Capture (stand-in)
    vec4(.69,.27,0.,0.), vec4(0.,0.,0.,0.), vec4(.69,.19,0.,0.), vec4(.03,0.,0.,0.),
    vec4(.69,.06,0.,0.), vec4(.04,0.,0.,0.), vec4(.69,-.05,0.,0.), vec4(.04,0.,0.,0.),
    vec4(.69,-.11,0.,0.), vec4(.01,0.,0.,0.), vec4(.69,-.10,0.,0.), vec4(-.04,0.,0.,0.),
    vec4(.69,-.06,0.,0.), vec4(-.11,0.,0.,0.), vec4(.69,-.01,0.,0.), vec4(-.17,0.,0.,0.),
    vec4(.69,0.,0.,0.), vec4(-.22,0.,0.,0.)
);
const vec4 COSINES[342] = vec4[](
    // SawSq
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Formant
    vec4(.16,-.20,-.07,-.04), vec4(-.02,-.01,-.01,0.), vec4(.30,-.02,-.13,-.05), vec4(-.03,-.02,-.01,0.),
    vec4(.15,.24,-.08,-.10), vec4(-.04,-.02,-.01,-.01), vec4(.10,.13,.20,-.11), vec4(-.08,-.04,-.02,-.01),
    vec4(.08,.09,.12,.16), vec4(-.11,-.06,-.03,-.01), vec4(.06,.07,.08,.11), vec4(.12,-.11,-.04,-.02),
    vec4(.05,.05,.06,.07), vec4(.11,.07,-.09,-.03), vec4(.04,.05,.05,.05), vec4(.07,.10,.03,-.06),
    vec4(.04,.04,.04,.04), vec4(.05,.06,.09,0.),
    // Pulse
    vec4(0.,.27,0.,-.09), vec4(0.,0.,0.,.01), vec4(0.,.34,0.,.02), vec4(0.,-.04,0.,-.01),
    vec4(0.,.32,0.,.14), vec4(0.,.02,0.,-.01), vec4(0.,.20,0.,.13), vec4(0.,.07,0.,.02),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,-.20,0.,-.13), vec4(0.,-.07,0.,-.02),
    vec4(0.,-.32,0.,-.14), vec4(0.,-.02,0.,.01), vec4(0.,-.34,0.,-.02), vec4(0.,.04,0.,.01),
    vec4(0.,-.27,0.,.09), vec4(0.,0.,0.,-.01),
    // Organ
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Bell
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Harm
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Fold
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Digital
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Reso
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.),
    // Acid
    vec4(-.03,-.75,.05,0.), vec4(-.02,.05,0.,.01), vec4(-.16,-.20,-.12,-.06), vec4(-.03,-.02,.01,.01),
    vec4(-.09,.02,-.65,.08), vec4(.02,-.01,-.02,-.01), vec4(-.11,-.02,.09,-.51), vec4(0.,0.,-.03,-.02),
    vec4(-.11,-.03,-.01,.06), vec4(-.37,-.02,0.,0.), vec4(-.11,-.03,-.01,.01), vec4(.08,-.41,.01,0.),
    vec4(-.11,-.03,-.01,-.01), vec4(0.,-.01,-.26,.03), vec4(-.11,-.03,-.01,0.), vec4(0.,0.,.01,.03),
    vec4(-.11,-.03,-.01,-.01), vec4(0.,0.,0.,0.),
    // Vowel
    vec4(.37,0.,.01,0.), vec4(.01,0.,.01,0.), vec4(.19,0.,.06,0.), vec4(.05,0.,.03,0.),
    vec4(.19,0.,.15,0.), vec4(.08,0.,.03,0.), vec4(.02,0.,.07,0.), vec4(.18,0.,.11,0.),
    vec4(0.,0.,.03,0.), vec4(.02,0.,.21,0.), vec4(.13,0.,-.01,0.), vec4(-.07,0.,.15,0.),
    vec4(.12,0.,.04,0.), vec4(-.10,0.,.14,0.), vec4(-.05,0.,.02,0.), vec4(.04,0.,.21,0.),
    vec4(-.01,0.,.01,0.), vec4(.10,0.,.19,0.),
    // Light
    vec4(0.,-.09,0.,.01), vec4(0.,-.02,.01,.02), vec4(0.,-.07,0.,0.), vec4(.01,0.,0.,.03),
    vec4(0.,-.02,0.,0.), vec4(.04,0.,0.,0.), vec4(0.,-.02,0.,0.), vec4(.07,0.,0.,0.),
    vec4(0.,-.06,0.,0.), vec4(0.,.02,0.,0.), vec4(0.,-.05,0.,0.), vec4(.03,.03,0.,.01),
    vec4(-.03,0.,-.01,.01), vec4(.04,.01,-.02,0.), vec4(-.01,0.,-.06,.04), vec4(.01,.03,-.01,0.),
    vec4(-.02,-.01,-.03,.06), vec4(-.01,.02,-.03,0.),
    // Tidal
    vec4(-.01,0.,0.,.01), vec4(.01,.02,.02,.01), vec4(.33,-.10,-.13,-.02), vec4(-.04,.01,0.,0.),
    vec4(.02,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,-.01,0.,0.), vec4(0.,0.,0.,0.),
    vec4(-.01,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(-.08,.02,-.01,.01), vec4(-.01,.01,0.,0.),
    vec4(-.09,-.12,.05,-.03), vec4(.02,-.01,.01,-.01), vec4(-.01,-.09,-.22,-.07), vec4(.08,-.06,.04,-.02),
    vec4(-.01,-.02,-.02,-.05), vec4(-.14,-.25,-.07,.08),
    // Shaper
    vec4(.15,-.06,-.02,.06), vec4(-.11,-.05,.02,.01), vec4(.02,-.10,.08,.18), vec4(-.09,-.04,.01,.02),
    vec4(.34,.24,-.18,.24), vec4(-.03,0.,-.01,-.01), vec4(.63,-.20,.02,.02), vec4(-.01,0.,0.,0.),
    vec4(.21,.26,-.11,-.08), vec4(0.,-.01,0.,0.), vec4(-.02,.14,-.12,.34), vec4(.05,.01,.01,-.02),
    vec4(0.,0.,-.01,-.37), vec4(-.05,.01,0.,-.01), vec4(-.16,-.06,-.01,.02), vec4(.04,.05,.04,.03),
    vec4(.39,.10,.04,.01), vec4(-.01,-.02,-.02,-.01),
    // FM
    vec4(-.08,.03,-.01,-.12), vec4(.04,.04,0.,-.01), vec4(.36,0.,-.20,-.02), vec4(-.13,0.,0.,0.),
    vec4(.53,-.15,-.05,-.13), vec4(-.09,0.,-.03,0.), vec4(.49,-.08,0.,-.18), vec4(-.03,-.09,-.01,0.),
    vec4(.40,.01,-.01,-.09), vec4(0.,-.12,-.01,-.03), vec4(.30,-.03,0.,0.), vec4(-.01,-.06,0.,-.04),
    vec4(.16,0.,.01,-.02), vec4(-.05,.01,-.01,0.), vec4(0.,0.,0.,.01), vec4(0.,0.,0.,0.),
    vec4(.01,.01,.01,0.), vec4(0.,-.01,0.,0.),
    // Strings
    vec4(0.,-.02,0.,-.01), vec4(0.,0.,0.,0.), vec4(0.,-.04,-.02,-.07), vec4(-.01,0.,0.,0.),
    vec4(0.,-.04,-.02,-.05), vec4(-.02,-.04,-.01,-.01), vec4(0.,-.02,-.03,-.09), vec4(-.04,-.05,-.02,-.01),
    vec4(0.,-.02,-.09,-.02), vec4(-.06,-.01,-.02,-.01), vec4(0.,-.02,-.04,-.07), vec4(-.05,-.01,-.02,-.01),
    vec4(0.,-.02,-.07,-.04), vec4(-.01,-.02,-.02,0.), vec4(0.,-.02,-.02,-.02), vec4(-.13,-.07,-.01,0.),
    vec4(0.,-.03,-.03,-.08), vec4(-.04,-.04,-.02,-.01),
    // Choir
    vec4(0.,0.,-.05,-.01), vec4(-.03,0.,-.01,0.), vec4(0.,-.04,-.03,-.02), vec4(-.05,-.03,-.01,0.),
    vec4(0.,-.02,-.03,-.14), vec4(-.10,-.03,-.01,0.), vec4(0.,-.04,-.03,-.02), vec4(-.04,-.01,-.01,0.),
    vec4(0.,-.03,-.01,-.15), vec4(-.01,-.02,-.01,0.), vec4(0.,-.02,-.03,-.08), vec4(-.04,-.03,-.01,-.01),
    vec4(0.,-.02,-.03,-.07), vec4(-.17,-.04,-.01,0.), vec4(0.,-.02,-.03,-.04), vec4(-.04,-.03,-.02,-.01),
    vec4(0.,-.02,-.03,-.04), vec4(-.03,-.02,-.02,0.),
    // Pipes
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,-.01,-.03,-.02), vec4(-.01,0.,0.,0.),
    vec4(0.,-.03,-.09,0.), vec4(0.,0.,0.,0.), vec4(0.,-.03,-.02,-.09), vec4(0.,-.02,0.,0.),
    vec4(0.,-.05,-.02,-.06), vec4(0.,-.04,0.,-.01), vec4(0.,-.01,-.02,-.08), vec4(0.,-.04,0.,-.02),
    vec4(0.,-.01,-.03,-.23), vec4(0.,-.05,0.,0.), vec4(0.,-.01,-.05,-.05), vec4(-.01,-.14,0.,-.01),
    vec4(0.,-.02,0.,-.03), vec4(0.,-.13,0.,-.01),
    // Capture (stand-in)
    vec4(0.,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(0.,.14,0.,0.), vec4(-.01,0.,0.,0.),
    vec4(0.,.19,0.,0.), vec4(-.04,0.,0.,0.), vec4(0.,.16,0.,0.), vec4(-.08,0.,0.,0.),
    vec4(0.,.08,0.,0.), vec4(-.11,0.,0.,0.), vec4(0.,0.,0.,0.), vec4(-.13,0.,0.,0.),
    vec4(0.,-.04,0.,0.), vec4(-.13,0.,0.,0.), vec4(0.,-.03,0.,0.), vec4(-.10,0.,0.,0.),
    vec4(0.,0.,0.,0.), vec4(-.03,0.,0.,0.)
);
// END GENERATED TABLES

void main() {
    float aspect = resolution.x / resolution.y;
    float fit = min(1., aspect / 3.);
    float px = 1. / (resolution.y * fit);
    vec2 q = (uv - .5) * vec2(aspect, 1.) / fit;
    float side = aspect / (2. * fit) - .5;

    int tableA = int(param9 + .5), tableB = int(param10 + .5);
    float ratio = exp2((param4 + .005 * param5) / 12.);
    float pm = clamp(param6 * .01, 0., 1.);
    float body = sqrt(clamp(energy * 3., 0., 1.));

    // The Anim shape, rebuilt from time. Cycle is a list of 80 steps, 50 ms to 16 s.
    // 0 Off, 1-5 one-shots (shown repeating while sound plays), 6-9 loops,
    // 10 table B as the shape (filled in by the loop below), 11 Random, 12 Hold.
    int shape = int(param11 + .5);
    float seconds = .05 * pow(320., param12 / 79.);
    float phase = fract(time / seconds);
    float once = step(.02, body);
    float jump = hash(floor(time / seconds)) - .5;
    float sway = shape == 0 ? 0.
               : shape == 1 ? once * exp(-5. * phase)
               : shape == 2 ? once * (1. - phase)
               : shape == 3 ? once * (1. - abs(2. * phase - 1.))
               : shape == 4 ? once * phase
               : shape == 5 ? once * phase * phase * phase
               : shape == 6 ? .5 - phase
               : shape == 7 ? abs(2. * phase - 1.) - .5
               : shape == 8 ? step(phase, .5) - .5
               : shape == 9 ? phase - .5
               : shape == 11 ? .7 * mix(jump, hash(floor(time / seconds) + 1.) - .5, smoothstep(0., 1., phase))
               : shape == 12 ? jump : 0.;

    // Which scope this pixel is in (-1 left, 0 centre, 1 right), and where in it.
    float zone = step(.5, q.x) - step(q.x, -.5);
    vec2 d = q - vec2(zone * side, 0.);
    float r = length(d);
    float x = fract(atan(d.x, d.y) / TAU);

    // Centre: one turn of the sweep per Anim cycle, held between 1.2 and 2.4 s when
    // the cycle is shorter; four seconds a turn when Anim is Off. Each pixel was
    // drawn when the sweep last passed it, so B keeps its true phase from turn to
    // turn and the join sits under the sweep line.
    float turn = shape == 0 ? 4. : seconds * exp2(max(0., ceil(log2(1.2 / seconds))));
    float turns = time / turn;
    float sweep = fract(turns);
    float drawn = floor(turns) + x - step(sweep, x);
    float angleB = zone == 0. ? fract(drawn * ratio) : x;
    float angleA = x;

    // Pass 0 (only for shape 10): table B at the Anim phase. Pass 1: table B at
    // this pixel. Pass 2: table A at this pixel, bent by B in the centre scope.
    // Each pass keeps three readings: the two grooves nearest this pixel (discs
    // only) and the frame under the head.
    const float hub = .07, rim = .335;
    float gap = (rim - hub) / (RINGS - 1.);
    float groove = (r - hub) / gap;
    vec2 ring = 2. * floor((groove - vec2(0., 1.)) * .5 + .5) + vec2(0., 1.);   // even, odd
    float posA = clamp(param1 * .01, 0., 1.), posB = clamp(param2 * .01, 0., 1.);
    float headA = clamp(posA + .01 * param13 * sway, 0., 1.);
    float headB = clamp(posB + .01 * param14 * sway, 0., 1.);
    vec3 va = vec3(0.), vb = vec3(0.);
    for (int pass = shape == 10 ? 0 : 1; pass < 3; ++pass) {
        int base = 2 * KEYS * clamp(pass == 2 ? tableA : tableB, 0, TABLES - 1);
        float t = TAU * (pass == 0 ? phase : pass == 1 ? angleB : angleA);
        // Sines and cosines of harmonics 1 to 8, each from the two before it.
        float c = cos(t), e = 2. * c;
        vec4 sa, sb, ca, cb;
        sa.x = sin(t);               ca.x = c;
        sa.y = e * sa.x;             ca.y = e * c - 1.;
        sa.z = e * sa.y - sa.x;      ca.z = e * ca.y - c;
        sa.w = e * sa.z - sa.y;      ca.w = e * ca.z - ca.y;
        sb.x = e * sa.w - sa.z;      cb.x = e * ca.w - ca.z;
        sb.y = e * sb.x - sa.w;      cb.y = e * cb.x - ca.w;
        sb.z = e * sb.y - sb.x;      cb.z = e * cb.y - cb.x;
        sb.w = e * sb.z - sb.y;      cb.w = e * cb.z - cb.y;
        // Three places along the table, in keyframes: the two grooves and the head.
        vec3 spots = vec3(ring, float(KEYS - 1) * (pass == 0 ? posB : pass == 1 ? headB : headA));
        vec3 v = vec3(0.);
        for (int key = 0; key < KEYS; ++key) {
            int i = base + 2 * key;
            float y = dot(sa, SINES[i]) + dot(sb, SINES[i + 1]) + dot(ca, COSINES[i]) + dot(cb, COSINES[i + 1]);
            v += max(vec3(0.), 1. - abs(spots - float(key))) * y;
        }
        if (pass == 0) {
            sway = .55 * v.z;
            headA = clamp(posA + .01 * param13 * sway, 0., 1.);
            headB = clamp(posB + .01 * param14 * sway, 0., 1.);
        } else if (pass == 1) {
            vb = v;
            angleA = zone == 0. ? x + .5 * pm * v.z : x;
        } else {
            va = v;
        }
    }

    float mixv = clamp(param3 * .01, 0., 1.);
    float level = sqrt(clamp(amplitude * 1.3, 0., 1.));
    float age = fract(sweep - x);                     // 0 just behind the sweep
    float ink = 0., glow = 0., haze = 0.;
    if (zone != 0.) {
        // A wavetable as a disc of grooves.
        bool left = zone < 0.;
        vec3 v = left ? va : vb;
        float head = left ? headA : headB;
        float lift = .25 * level;
        ink = ticks(r, x, .385, px);
        float tall = .7 * gap;
        // Only the nearest even and the nearest odd groove can reach this pixel.
        for (int j = 0; j < 2; ++j) {
            float i = ring[j];
            float inside = step(0., i) * step(i, RINGS - 1.);
            float p = clamp(i / (RINGS - 1.), 0., 1.);
            float dd = r - (hub + i * gap + v[j] * tall);
            float slope = clamp(length(vec2(dFdx(dd), dFdy(dd))) / px, 1., 6.);
            float near = exp(-.8 * (p - head) * (p - head) * (RINGS - 1.) * (RINGS - 1.));
            ink = max(ink, inside * (.34 + .3 * near) * stroke(dd / slope, .55, px));
        }
        float dh = r - (hub + head * (rim - hub) + v.z * tall * (1. + lift));
        float slope = clamp(length(vec2(dFdx(dh), dFdy(dh))) / px, 1., 8.);
        ink = max(ink, stroke(dh / slope, 1.25, px));
        ink = max(ink, .5 * stroke(r, 1.2, px));
        float weight = left ? 1. - mixv : mixv;
        glow = .003 / (abs(dh) / slope + .006) * (.4 + .6 * weight);
        ink *= .55 + .45 * weight;
    } else {
        ink = max(ticks(r, x, .432, px), (.2 + .25 * level) * stroke(r - .43, .45, px));
        if (r < .43) {
            float a = va.z, b = vb.z;
            float y = mix(a, b, mixv);
            float mid = .26, tall = .115 * (.8 + .25 * level);
            float dr = r - mid;
            float dy = dr - y * tall, da = dr - a * tall, db = dr - b * tall;
            float sy = clamp(length(vec2(dFdx(dy), dFdy(dy))) / px, 1., 12.);
            float sa2 = clamp(length(vec2(dFdx(da), dFdy(da))) / px, 1., 12.);
            float sb2 = clamp(length(vec2(dFdx(db), dFdy(db))) / px, 1., 12.);
            float busy = smoothstep(5., 12., sy);
            float fresh = .42 + .58 * exp(-3.2 * age);
            ink = max(ink, fresh * stroke(dy / sy, 1.1 + level * (1. - busy), px) * (1. - .35 * busy));
            glow = fresh * .003 / (abs(dy) / sy + .006) * (.4 + body) * (1. - .7 * busy);
            // Ghosts of A and B alone, hidden when the trace is busy.
            float ghost = .26 * (1. - busy);
            ink = max(ink, ghost * (1. - mixv) * stroke(da / sa2, .4, px));
            ink = max(ink, ghost * mixv * stroke(db / sb2, .4, px) * step(.5, fract(x * 120.)));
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
    float spot = length(vec2((along - n) * .03, q.y));
    float lit = q.x < 0. ? 1. - mixv : mixv;
    float pulse = .7 + .3 * sin(TAU * (time * 1.2 + n * .22));
    float dot4 = (.14 + .8 * lit * mix(1., pulse, body)) * (1. - smoothstep(1.2 * px, 2.4 * px, spot));
    ink = max(ink, dot4 * step(0., n) * step(n, 3.) * step(abs(q.y), .02));

    float grain = fract(52.982 * fract(dot(floor(uv * resolution), vec2(.06711, .005837))));
    float value = .008 + .01 * grain + haze + ink * (.8 + .2 * level) + min(.25, glow * (.4 + .5 * body));
    color = vec4(vec3(min(value, 1.)), 1.);
}
