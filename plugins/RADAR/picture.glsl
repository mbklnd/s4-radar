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
    if (table < 18) {
        // Imported tables: thirteen keyframes of twelve harmonics, blended like frames.
        float hs[12]; float hc[12];
        for (int k = 0; k < 12; ++k) { hs[k] = 0.; hc[k] = 0.; }
        float q = p * 12.;
        vec4 h0 = max(vec4(0.), 1. - abs(q - vec4(0., 1., 2., 3.)));
        vec4 h1 = max(vec4(0.), 1. - abs(q - vec4(4., 5., 6., 7.)));
        vec4 h2 = max(vec4(0.), 1. - abs(q - vec4(8., 9., 10., 11.)));
        float h3 = max(0., 1. - abs(q - 12.));
        // BEGIN GENERATED TABLES
        if (table == 8) {
            hs[0] = dot(h0, vec4(-.79, -.43, -.08, .03)) + dot(h1, vec4(0., -.01, 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[1] = dot(h0, vec4(.23, .55, .58, .27)) + dot(h1, vec4(.01, -.03, .01, .01)) + dot(h2, vec4(-.01, 0., 0., 0.)) + h3 * 0.;
            hs[2] = dot(h0, vec4(.04, -.04, -.33, -.58)) + dot(h1, vec4(-.47, -.14, .03, .01)) + dot(h2, vec4(-.01, 0., .01, 0.)) + h3 * 0.;
            hs[3] = dot(h0, vec4(.01, -.01, -.03, .13)) + dot(h1, vec4(.45, .58, .34, .05)) + dot(h2, vec4(-.04, 0., .01, -.01)) + h3 * 0.;
            hs[4] = dot(h0, vec4(.01, 0., -.01, .03)) + dot(h1, vec4(0., -.25, -.53, -.52)) + dot(h2, vec4(-.21, .01, .02, -.01)) + h3 * 0.;
            hs[5] = dot(h0, vec4(0., 0., -.01, .01)) + dot(h1, vec4(0., -.04, .07, .37)) + dot(h2, vec4(.57, .41, .10, -.04)) + h3 * 0.;
            hs[6] = dot(h0, vec4(0., 0., 0., .01)) + dot(h1, vec4(0., -.02, .02, .02)) + dot(h2, vec4(-.18, -.48, -.55, -.29)) + h3 * -.01;
            hs[7] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., -.01, .01, .01)) + dot(h2, vec4(-.03, .03, .30, .55)) + h3 * .48;
            hs[8] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.01, .01, .04, -.11)) + h3 * -.43;
            hs[9] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.01, 0., .01, -.03)) + h3 * -.01;
            hs[10] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., .01, -.01)) + h3 * 0.;
            hs[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., -.01)) + h3 * 0.;
        }
        if (table == 9) {
            hs[0] = dot(h0, vec4(.29, .26, .31, .26)) + dot(h1, vec4(.26, .25, .25, .24)) + dot(h2, vec4(.24, .24, .24, .24)) + h3 * .23;
            hs[1] = dot(h0, vec4(.12, .57, .49, .19)) + dot(h1, vec4(.23, .18, .18, .16)) + dot(h2, vec4(.15, .15, .15, .15)) + h3 * .14;
            hs[2] = dot(h0, vec4(.03, -.28, -.39, .22)) + dot(h1, vec4(.55, .14, .19, .13)) + dot(h2, vec4(.12, .11, .11, .11)) + h3 * .10;
            hs[3] = dot(h0, vec4(-.03, -.05, 0., -.07)) + dot(h1, vec4(-.44, .23, .38, .15)) + dot(h2, vec4(.10, .10, .09, .09)) + h3 * .08;
            hs[4] = dot(h0, vec4(-.10, -.03, -.03, 0.)) + dot(h1, vec4(-.04, -.11, -.37, .54)) + dot(h2, vec4(.11, .09, .09, .08)) + h3 * .07;
            hs[5] = dot(h0, vec4(-.03, -.07, -.05, -.04)) + dot(h1, vec4(.03, -.04, -.02, -.42)) + dot(h2, vec4(.48, .10, .09, .08)) + h3 * .06;
            hs[6] = dot(h0, vec4(0., -.01, -.04, -.08)) + dot(h1, vec4(-.03, .02, -.01, -.08)) + dot(h2, vec4(-.30, .43, .11, .09)) + h3 * .06;
            hs[7] = dot(h0, vec4(0., 0., -.01, -.04)) + dot(h1, vec4(-.07, -.03, 0., -.03)) + dot(h2, vec4(-.09, -.27, .49, .14)) + h3 * .07;
            hs[8] = dot(h0, vec4(.02, 0., .01, -.05)) + dot(h1, vec4(-.03, -.07, -.01, -.01)) + dot(h2, vec4(-.04, -.08, -.37, .38)) + h3 * .07;
            hs[9] = dot(h0, vec4(.01, .01, -.01, .03)) + dot(h1, vec4(-.07, -.03, -.02, .04)) + dot(h2, vec4(-.02, -.04, -.09, -.41)) + h3 * .07;
            hs[10] = dot(h0, vec4(0., .01, .01, -.01)) + dot(h1, vec4(.04, -.03, -.02, -.01)) + dot(h2, vec4(-.01, -.02, -.04, -.05)) + h3 * .30;
            hs[11] = dot(h0, vec4(0., 0., .01, 0.)) + dot(h1, vec4(0., -.05, -.03, -.06)) + dot(h2, vec4(0., -.01, -.02, -.03)) + h3 * -.19;
            hc[0] = dot(h0, vec4(-.03, -.15, -.13, -.09)) + dot(h1, vec4(-.13, -.11, -.12, -.12)) + dot(h2, vec4(-.12, -.11, -.12, -.11)) + h3 * -.11;
            hc[1] = dot(h0, vec4(-.78, -.47, .01, .02)) + dot(h1, vec4(-.07, -.01, -.03, -.04)) + dot(h2, vec4(-.03, -.03, -.03, -.03)) + h3 * -.03;
            hc[2] = dot(h0, vec4(.05, .05, -.41, -.72)) + dot(h1, vec4(-.09, .03, -.01, -.03)) + dot(h2, vec4(-.02, -.01, -.02, -.01)) + h3 * -.01;
            hc[3] = dot(h0, vec4(0., -.08, -.04, .10)) + dot(h1, vec4(-.22, -.69, .07, -.05)) + dot(h2, vec4(-.01, -.01, -.01, -.01)) + h3 * -.01;
            hc[4] = dot(h0, vec4(-.02, -.06, -.06, .02)) + dot(h1, vec4(-.06, .10, -.49, -.22)) + dot(h2, vec4(-.04, -.01, -.01, -.01)) + h3 * 0.;
            hc[5] = dot(h0, vec4(.08, 0., -.07, -.02)) + dot(h1, vec4(-.02, .02, -.03, -.08)) + dot(h2, vec4(-.47, -.02, -.01, -.01)) + h3 * 0.;
            hc[6] = dot(h0, vec4(0., .08, -.02, -.04)) + dot(h1, vec4(-.03, .01, 0., -.04)) + dot(h2, vec4(.08, -.50, -.04, -.01)) + h3 * 0.;
            hc[7] = dot(h0, vec4(.02, -.01, .08, -.02)) + dot(h1, vec4(-.04, -.03, .01, -.02)) + dot(h2, vec4(0., .08, -.33, -.01)) + h3 * 0.;
            hc[8] = dot(h0, vec4(.01, .02, -.01, .07)) + dot(h1, vec4(-.01, -.05, -.06, -.02)) + dot(h2, vec4(0., 0., -.02, .02)) + h3 * .01;
            hc[9] = dot(h0, vec4(-.01, .01, .01, 0.)) + dot(h1, vec4(.01, -.01, -.06, -.04)) + dot(h2, vec4(0., 0., -.02, -.40)) + h3 * .01;
            hc[10] = dot(h0, vec4(0., 0., .02, 0.)) + dot(h1, vec4(.05, -.01, 0., -.03)) + dot(h2, vec4(0., 0., -.01, -.03)) + h3 * -.63;
            hc[11] = dot(h0, vec4(0., -.01, 0., .02)) + dot(h1, vec4(-.01, .06, 0., -.01)) + dot(h2, vec4(-.07, 0., 0., -.01)) + h3 * .12;
        }
        if (table == 10) {
            hs[0] = dot(h0, vec4(.09, .08, .01, .03)) + dot(h1, vec4(.03, .01, 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[1] = dot(h0, vec4(.04, .06, 0., .01)) + dot(h1, vec4(.02, 0., 0., -.01)) + dot(h2, vec4(-.01, .01, 0., .01)) + h3 * 0.;
            hs[2] = dot(h0, vec4(.03, .03, 0., .01)) + dot(h1, vec4(.01, 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[3] = dot(h0, vec4(.02, .03, 0., .01)) + dot(h1, vec4(.02, 0., -.01, .01)) + dot(h2, vec4(-.01, .01, .01, 0.)) + h3 * 0.;
            hs[4] = dot(h0, vec4(.02, .02, 0., .01)) + dot(h1, vec4(.01, 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[5] = dot(h0, vec4(.01, .02, -.01, .01)) + dot(h1, vec4(.01, .02, -.01, 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[6] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[7] = dot(h0, vec4(.01, .01, -.01, 0.)) + dot(h1, vec4(0., 0., .01, -.01)) + dot(h2, vec4(0., .01, -.01, -.01)) + h3 * 0.;
            hs[8] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[9] = dot(h0, vec4(.01, .01, -.01, 0.)) + dot(h1, vec4(0., 0., .01, -.01)) + dot(h2, vec4(0., 0., -.01, -.01)) + h3 * 0.;
            hs[10] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., 0., 0.)) + h3 * 0.;
            hs[11] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., .02, -.01, .01)) + dot(h2, vec4(.01, -.01, 0., 0.)) + h3 * 0.;
            hc[0] = dot(h0, vec4(.38, .33, .17, .19)) + dot(h1, vec4(.07, 0., 0., .09)) + dot(h2, vec4(.18, .12, -.02, -.09)) + h3 * -.01;
            hc[2] = dot(h0, vec4(.02, .04, .12, .16)) + dot(h1, vec4(.11, .01, .03, .11)) + dot(h2, vec4(-.06, .04, .09, .01)) + h3 * .01;
            hc[4] = dot(h0, vec4(.02, .04, .11, .10)) + dot(h1, vec4(.14, .19, .02, -.13)) + dot(h2, vec4(-.10, -.14, 0., .07)) + h3 * .13;
            hc[6] = dot(h0, vec4(.01, .04, .09, .05)) + dot(h1, vec4(.09, .30, .41, .33)) + dot(h2, vec4(.21, .27, .43, .35)) + h3 * .37;
            hc[8] = dot(h0, vec4(.02, .04, .06, .01)) + dot(h1, vec4(0., .02, -.01, -.11)) + dot(h2, vec4(-.07, -.11, 0., 0.)) + h3 * 0.;
            hc[10] = dot(h0, vec4(.01, .04, .03, -.03)) + dot(h1, vec4(-.07, -.28, -.35, -.19)) + dot(h2, vec4(-.21, -.28, -.44, -.35)) + h3 * -.37;
        }
        if (table == 11) {
            hs[0] = dot(h0, vec4(0., -.01, 0., 0.)) + dot(h1, vec4(0., 0., -.01, -.01)) + dot(h2, vec4(-.25, -.55, -.42, -.16)) + h3 * -.12;
            hs[1] = dot(h0, vec4(-1.00, -.89, -.55, -.19)) + dot(h1, vec4(-.10, -.43, -.68, -.62)) + dot(h2, vec4(-.32, -.05, -.05, -.03)) + h3 * -.02;
            hs[2] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., -.01, -.01)) + dot(h2, vec4(-.07, -.10, -.28, -.42)) + h3 * -.17;
            hs[3] = dot(h0, vec4(.06, .06, 0., 0.)) + dot(h1, vec4(0., 0., 0., .01)) + dot(h2, vec4(.08, .06, .13, .35)) + h3 * .43;
            hs[4] = dot(h0, vec4(.01, .02, .04, .19)) + dot(h1, vec4(.37, .20, .01, .07)) + dot(h2, vec4(.16, .20, .17, .04)) + h3 * .01;
            hs[5] = dot(h0, vec4(-.13, -.07, 0., 0.)) + dot(h1, vec4(0., .02, .08, .13)) + dot(h2, vec4(.09, .03, .11, .18)) + h3 * .13;
            hs[6] = dot(h0, vec4(.03, .03, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.04, -.12, -.05, -.08)) + h3 * -.13;
            hs[7] = dot(h0, vec4(.11, .17, .14, .03)) + dot(h1, vec4(.01, 0., .01, .03)) + dot(h2, vec4(.04, .01, .01, .03)) + h3 * .02;
            hs[8] = dot(h0, vec4(-.01, -.01, -.02, -.09)) + dot(h1, vec4(-.19, -.10, -.01, -.05)) + dot(h2, vec4(-.05, -.01, -.01, -.01)) + h3 * -.08;
            hs[9] = dot(h0, vec4(0., .01, .01, .08)) + dot(h1, vec4(.16, .09, .01, .04)) + dot(h2, vec4(.02, .03, .03, .02)) + h3 * .01;
            hs[10] = dot(h0, vec4(.05, .09, .09, .02)) + dot(h1, vec4(.01, 0., .02, 0.)) + dot(h2, vec4(0., .03, .02, .03)) + h3 * .03;
            hs[11] = dot(h0, vec4(.08, .13, .06, .05)) + dot(h1, vec4(.12, .07, .01, .02)) + dot(h2, vec4(.02, .01, .02, .03)) + h3 * .04;
            hc[0] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.01, -.03, -.02, -.01)) + h3 * -.02;
            hc[1] = dot(h0, vec4(-.10, -.09, -.05, -.02)) + dot(h1, vec4(-.01, -.04, -.07, -.06)) + dot(h2, vec4(-.03, -.01, 0., 0.)) + h3 * -.01;
            hc[2] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.01, -.02, -.04, -.06)) + h3 * -.04;
            hc[3] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(.02, .01, .03, .07)) + h3 * .07;
            hc[4] = dot(h0, vec4(0., .01, .01, .05)) + dot(h1, vec4(.09, .05, 0., .02)) + dot(h2, vec4(.04, .05, .04, .01)) + h3 * -.01;
            hc[5] = dot(h0, vec4(-.04, -.02, 0., 0.)) + dot(h1, vec4(0., .01, .03, .04)) + dot(h2, vec4(.03, .01, .03, .05)) + h3 * .03;
            hc[6] = dot(h0, vec4(.01, .01, 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(-.01, -.04, -.02, -.03)) + h3 * -.06;
            hc[7] = dot(h0, vec4(.05, .07, .06, .01)) + dot(h1, vec4(0., 0., 0., .01)) + dot(h2, vec4(.01, 0., 0., .01)) + h3 * -.01;
            hc[8] = dot(h0, vec4(0., 0., -.01, -.04)) + dot(h1, vec4(-.09, -.05, -.01, -.03)) + dot(h2, vec4(-.02, -.01, -.01, 0.)) + h3 * -.05;
            hc[9] = dot(h0, vec4(0., 0., .01, .05)) + dot(h1, vec4(.09, .05, .01, .02)) + dot(h2, vec4(.01, .01, .01, .01)) + h3 * -.01;
            hc[10] = dot(h0, vec4(.03, .05, .05, .01)) + dot(h1, vec4(0., 0., .01, 0.)) + dot(h2, vec4(0., .02, .01, .02)) + h3 * 0.;
            hc[11] = dot(h0, vec4(.06, .09, .04, .03)) + dot(h1, vec4(.08, .05, .01, .01)) + dot(h2, vec4(.01, .01, .01, .02)) + h3 * .02;
        }
        if (table == 12) {
            hs[0] = dot(h0, vec4(.05, -.06, .37, .73)) + dot(h1, vec4(.71, .64, .49, .76)) + dot(h2, vec4(.85, .44, .02, -.01)) + h3 * -.01;
            hs[1] = dot(h0, vec4(.01, .22, .04, -.03)) + dot(h1, vec4(-.20, -.29, -.25, -.31)) + dot(h2, vec4(-.06, .62, .51, .02)) + h3 * 0.;
            hs[2] = dot(h0, vec4(0., .21, .06, -.08)) + dot(h1, vec4(.02, .16, .16, .17)) + dot(h2, vec4(-.05, -.33, .49, .24)) + h3 * 0.;
            hs[3] = dot(h0, vec4(-.01, -.01, -.07, .01)) + dot(h1, vec4(.04, -.09, -.12, -.13)) + dot(h2, vec4(.04, .16, -.35, .59)) + h3 * .01;
            hs[4] = dot(h0, vec4(-.01, -.01, 0., .02)) + dot(h1, vec4(-.03, .04, .10, .09)) + dot(h2, vec4(-.05, -.11, .16, -.08)) + h3 * .13;
            hs[5] = dot(h0, vec4(-.01, .02, 0., -.01)) + dot(h1, vec4(.01, -.01, -.08, -.08)) + dot(h2, vec4(.04, .06, -.11, -.19)) + h3 * .37;
            hs[6] = dot(h0, vec4(-.01, -.02, .02, -.01)) + dot(h1, vec4(.01, 0., .07, .06)) + dot(h2, vec4(-.05, -.05, .04, .17)) + h3 * .12;
            hs[7] = dot(h0, vec4(0., -.02, 0., 0.)) + dot(h1, vec4(-.01, .01, -.06, -.05)) + dot(h2, vec4(.04, .03, -.03, -.17)) + h3 * -.31;
            hs[8] = dot(h0, vec4(.01, 0., 0., .01)) + dot(h1, vec4(.01, -.01, .05, .04)) + dot(h2, vec4(-.04, -.03, 0., .11)) + h3 * .13;
            hs[9] = dot(h0, vec4(.02, 0., 0., -.01)) + dot(h1, vec4(0., .01, -.05, -.04)) + dot(h2, vec4(.03, .02, -.01, -.10)) + h3 * -.04;
            hs[10] = dot(h0, vec4(.03, 0., 0., 0.)) + dot(h1, vec4(-.01, -.01, .04, .03)) + dot(h2, vec4(-.03, -.02, -.01, .06)) + h3 * -.06;
            hs[11] = dot(h0, vec4(.04, 0., 0., 0.)) + dot(h1, vec4(0., .01, -.04, -.03)) + dot(h2, vec4(.03, .01, 0., -.05)) + h3 * .07;
            hc[0] = dot(h0, vec4(-.01, .18, .39, .02)) + dot(h1, vec4(.01, -.01, -.01, -.04)) + dot(h2, vec4(-.12, -.09, -.05, -.03)) + h3 * -.01;
            hc[1] = dot(h0, vec4(-.01, .18, -.31, 0.)) + dot(h1, vec4(0., 0., -.01, .01)) + dot(h2, vec4(.02, -.13, -.15, -.03)) + h3 * -.03;
            hc[2] = dot(h0, vec4(0., -.12, -.04, 0.)) + dot(h1, vec4(0., 0., 0., -.01)) + dot(h2, vec4(-.02, .06, -.18, -.17)) + h3 * -.02;
            hc[3] = dot(h0, vec4(.01, -.13, -.02, 0.)) + dot(h1, vec4(0., 0., -.01, 0.)) + dot(h2, vec4(.01, -.04, .11, -.29)) + h3 * -.06;
            hc[4] = dot(h0, vec4(.02, -.02, 0., 0.)) + dot(h1, vec4(0., 0., .01, 0.)) + dot(h2, vec4(-.01, .03, -.07, -.01)) + h3 * -.18;
            hc[5] = dot(h0, vec4(.03, -.04, .01, 0.)) + dot(h1, vec4(0., 0., -.01, 0.)) + dot(h2, vec4(.01, -.02, .05, .10)) + h3 * -.39;
            hc[6] = dot(h0, vec4(.03, -.04, -.01, 0.)) + dot(h1, vec4(0., 0., .01, 0.)) + dot(h2, vec4(-.01, .02, -.03, -.10)) + h3 * -.14;
            hc[7] = dot(h0, vec4(.04, 0., 0., 0.)) + dot(h1, vec4(0., 0., -.01, 0.)) + dot(h2, vec4(.01, -.02, .03, .10)) + h3 * .23;
            hc[8] = dot(h0, vec4(.04, .01, -.02, 0.)) + dot(h1, vec4(0., 0., .01, 0.)) + dot(h2, vec4(-.01, .02, -.02, -.08)) + h3 * -.09;
            hc[9] = dot(h0, vec4(.04, 0., 0., 0.)) + dot(h1, vec4(0., 0., -.01, 0.)) + dot(h2, vec4(.01, -.01, .02, .07)) + h3 * .01;
            hc[10] = dot(h0, vec4(.04, 0., 0., 0.)) + dot(h1, vec4(0., 0., .01, 0.)) + dot(h2, vec4(-.01, .01, -.01, -.05)) + h3 * .07;
            hc[11] = dot(h0, vec4(.03, 0., 0., 0.)) + dot(h1, vec4(0., 0., -.01, 0.)) + dot(h2, vec4(.01, -.01, .02, .05)) + h3 * -.08;
        }
        if (table == 13) {
            hs[0] = dot(h0, vec4(.07, .20, .19, .11)) + dot(h1, vec4(.38, .29, -.05, -.20)) + dot(h2, vec4(0., -.10, -.29, -.23)) + h3 * -.08;
            hs[1] = dot(h0, vec4(.22, .45, .44, .12)) + dot(h1, vec4(.20, -.05, .20, .26)) + dot(h2, vec4(.20, 0., .07, -.09)) + h3 * -.06;
            hs[2] = dot(h0, vec4(.14, .31, .34, -.23)) + dot(h1, vec4(0., .02, .22, -.32)) + dot(h2, vec4(-.05, -.16, -.13, -.09)) + h3 * -.06;
            hs[3] = dot(h0, vec4(-.21, -.24, -.25, -.02)) + dot(h1, vec4(.02, -.02, -.03, -.13)) + dot(h2, vec4(.57, .05, .02, -.08)) + h3 * -.06;
            hs[4] = dot(h0, vec4(.31, .35, .35, .06)) + dot(h1, vec4(.01, 0., .01, -.05)) + dot(h2, vec4(.17, -.52, .02, -.07)) + h3 * -.05;
            hs[5] = dot(h0, vec4(-.21, -.20, -.16, .05)) + dot(h1, vec4(0., .01, .01, -.14)) + dot(h2, vec4(.05, 0., .04, -.06)) + h3 * -.04;
            hs[6] = dot(h0, vec4(0., -.01, -.03, -.02)) + dot(h1, vec4(0., 0., -.01, -.17)) + dot(h2, vec4(.01, -.04, .03, -.05)) + h3 * -.02;
            hs[7] = dot(h0, vec4(.02, .03, .02, -.01)) + dot(h1, vec4(0., 0., 0., .07)) + dot(h2, vec4(-.02, 0., -.04, -.04)) + h3 * -.01;
            hs[8] = dot(h0, vec4(.01, .02, .02, -.01)) + dot(h1, vec4(0., 0., 0., .17)) + dot(h2, vec4(0., 0., -.11, -.02)) + h3 * 0.;
            hs[9] = dot(h0, vec4(-.01, 0., .01, -.01)) + dot(h1, vec4(0., 0., 0., .02)) + dot(h2, vec4(-.05, 0., -.11, -.01)) + h3 * .01;
            hs[10] = dot(h0, vec4(-.02, -.02, -.01, .01)) + dot(h1, vec4(0., 0., 0., .01)) + dot(h2, vec4(.06, -.01, -.03, 0.)) + h3 * .01;
            hs[11] = dot(h0, vec4(-.01, -.01, -.02, 0.)) + dot(h1, vec4(0., 0., 0., .05)) + dot(h2, vec4(.23, .01, .02, 0.)) + h3 * .01;
            hc[0] = dot(h0, vec4(.15, .01, .02, .34)) + dot(h1, vec4(.63, .59, .21, -.18)) + dot(h2, vec4(-.15, 0., -.37, .24)) + h3 * .39;
            hc[1] = dot(h0, vec4(-.06, -.10, -.10, .25)) + dot(h1, vec4(-.09, -.21, .27, -.01)) + dot(h2, vec4(.02, 0., -.11, .11)) + h3 * .10;
            hc[2] = dot(h0, vec4(-.02, .10, .08, -.20)) + dot(h1, vec4(0., .05, -.12, -.24)) + dot(h2, vec4(.04, -.02, .02, .08)) + h3 * .05;
            hc[3] = dot(h0, vec4(.07, .20, .24, .29)) + dot(h1, vec4(.02, .01, -.09, .12)) + dot(h2, vec4(.21, -.44, -.01, .06)) + h3 * .01;
            hc[4] = dot(h0, vec4(-.14, -.12, -.13, -.04)) + dot(h1, vec4(0., -.01, 0., .04)) + dot(h2, vec4(-.31, -.07, .01, .03)) + h3 * -.01;
            hc[5] = dot(h0, vec4(-.08, -.06, -.06, -.01)) + dot(h1, vec4(.01, 0., -.02, 0.)) + dot(h2, vec4(-.01, .01, .03, .02)) + h3 * -.03;
            hc[6] = dot(h0, vec4(.03, .04, .02, -.03)) + dot(h1, vec4(0., 0., 0., -.19)) + dot(h2, vec4(0., -.01, .08, 0.)) + h3 * -.03;
            hc[7] = dot(h0, vec4(.03, .05, .05, -.02)) + dot(h1, vec4(0., 0., 0., -.25)) + dot(h2, vec4(0., -.02, .12, 0.)) + h3 * -.03;
            hc[8] = dot(h0, vec4(-.03, -.02, 0., .01)) + dot(h1, vec4(0., 0., 0., -.02)) + dot(h2, vec4(-.02, 0., .07, -.01)) + h3 * -.03;
            hc[9] = dot(h0, vec4(-.03, -.03, -.03, .01)) + dot(h1, vec4(0., 0., 0., .06)) + dot(h2, vec4(-.01, 0., -.03, -.01)) + h3 * -.02;
            hc[10] = dot(h0, vec4(0., 0., -.01, .01)) + dot(h1, vec4(0., 0., 0., -.02)) + dot(h2, vec4(-.15, -.01, -.07, 0.)) + h3 * -.01;
            hc[11] = dot(h0, vec4(.01, .01, .01, .01)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(.11, -.03, -.03, 0.)) + h3 * 0.;
        }
        if (table == 14) {
            hs[0] = dot(h0, vec4(-.17, -.13, -.46, .16)) + dot(h1, vec4(.29, .63, .72, .70)) + dot(h2, vec4(.86, .75, .64, .82)) + h3 * .83;
            hs[1] = dot(h0, vec4(.04, .04, 0., -.25)) + dot(h1, vec4(-.23, 0., -.02, -.03)) + dot(h2, vec4(0., 0., .02, 0.)) + h3 * -.05;
            hs[2] = dot(h0, vec4(.40, .38, .51, .13)) + dot(h1, vec4(.03, 0., .01, -.01)) + dot(h2, vec4(0., .01, .02, 0.)) + h3 * -.02;
            hs[3] = dot(h0, vec4(-.04, -.06, 0., .25)) + dot(h1, vec4(.23, -.13, -.08, .01)) + dot(h2, vec4(0., .05, .03, 0.)) + h3 * -.03;
            hs[4] = dot(h0, vec4(-.08, -.09, .04, .06)) + dot(h1, vec4(.05, 0., .02, .02)) + dot(h2, vec4(0., -.01, -.01, 0.)) + h3 * -.13;
            hs[5] = dot(h0, vec4(.05, -.02, 0., 0.)) + dot(h1, vec4(-.02, .14, .03, -.08)) + dot(h2, vec4(0., .06, .01, 0.)) + h3 * .01;
            hs[6] = dot(h0, vec4(.07, .01, -.06, -.06)) + dot(h1, vec4(-.06, 0., -.01, 0.)) + dot(h2, vec4(0., .01, -.04, 0.)) + h3 * -.05;
            hs[7] = dot(h0, vec4(.06, -.01, 0., .01)) + dot(h1, vec4(.05, 0., .08, .08)) + dot(h2, vec4(0., -.01, 0., 0.)) + h3 * 0.;
            hs[8] = dot(h0, vec4(.04, -.01, 0., -.01)) + dot(h1, vec4(-.02, .03, .01, -.03)) + dot(h2, vec4(0., -.02, -.03, 0.)) + h3 * .02;
            hs[9] = dot(h0, vec4(.02, .01, 0., -.01)) + dot(h1, vec4(0., -.01, 0., -.01)) + dot(h2, vec4(-.03, -.02, -.01, 0.)) + h3 * -.01;
            hs[10] = dot(h0, vec4(-.01, .03, 0., -.02)) + dot(h1, vec4(0., -.03, 0., -.01)) + dot(h2, vec4(0., -.01, -.02, 0.)) + h3 * .03;
            hs[11] = dot(h0, vec4(-.03, -.05, 0., 0.)) + dot(h1, vec4(-.03, 0., -.02, .04)) + dot(h2, vec4(.03, .02, -.03, 0.)) + h3 * .02;
            hc[0] = dot(h0, vec4(-.08, -.04, .42, .54)) + dot(h1, vec4(.47, .43, .41, .32)) + dot(h2, vec4(.24, .17, 0., 0.)) + h3 * .01;
            hc[1] = dot(h0, vec4(.03, .01, 0., -.16)) + dot(h1, vec4(-.17, 0., .01, .01)) + dot(h2, vec4(-.01, 0., 0., 0.)) + h3 * .01;
            hc[2] = dot(h0, vec4(-.01, -.01, -.24, -.06)) + dot(h1, vec4(.04, 0., -.01, -.02)) + dot(h2, vec4(0., .01, 0., 0.)) + h3 * .01;
            hc[3] = dot(h0, vec4(-.14, -.16, 0., -.16)) + dot(h1, vec4(-.17, -.20, -.11, 0.)) + dot(h2, vec4(0., -.02, 0., 0.)) + h3 * 0.;
            hc[4] = dot(h0, vec4(.06, 0., -.20, -.12)) + dot(h1, vec4(-.05, 0., 0., -.01)) + dot(h2, vec4(0., -.07, 0., 0.)) + h3 * 0.;
            hc[5] = dot(h0, vec4(.06, .02, 0., 0.)) + dot(h1, vec4(-.02, -.20, -.19, -.17)) + dot(h2, vec4(0., .01, .01, 0.)) + h3 * -.01;
            hc[6] = dot(h0, vec4(.01, -.02, .02, -.05)) + dot(h1, vec4(-.11, 0., -.03, 0.)) + dot(h2, vec4(0., -.02, .01, 0.)) + h3 * -.01;
            hc[7] = dot(h0, vec4(-.02, 0., 0., .01)) + dot(h1, vec4(.02, 0., -.07, -.16)) + dot(h2, vec4(0., -.01, 0., 0.)) + h3 * -.01;
            hc[8] = dot(h0, vec4(-.04, -.01, .01, 0.)) + dot(h1, vec4(.02, -.02, -.01, -.03)) + dot(h2, vec4(0., .01, 0., 0.)) + h3 * -.01;
            hc[9] = dot(h0, vec4(-.06, -.02, 0., .01)) + dot(h1, vec4(-.01, 0., 0., .01)) + dot(h2, vec4(-.12, -.08, 0., 0.)) + h3 * 0.;
            hc[10] = dot(h0, vec4(-.06, .02, 0., -.02)) + dot(h1, vec4(.02, -.02, 0., .01)) + dot(h2, vec4(-.01, 0., -.01, 0.)) + h3 * -.01;
            hc[11] = dot(h0, vec4(-.04, 0., 0., 0.)) + dot(h1, vec4(.02, 0., .01, .04)) + dot(h2, vec4(-.12, -.08, 0., 0.)) + h3 * 0.;
        }
        if (table == 15) {
            hs[0] = dot(h0, vec4(.81, .18, .69, .25)) + dot(h1, vec4(.29, .24, .25, .15)) + dot(h2, vec4(.24, .12, .10, .14)) + h3 * .07;
            hs[1] = dot(h0, vec4(.23, .72, .03, .39)) + dot(h1, vec4(.37, .04, .17, .26)) + dot(h2, vec4(.13, .24, .28, .21)) + h3 * .28;
            hs[2] = dot(h0, vec4(.01, .04, .08, .07)) + dot(h1, vec4(.12, .06, .33, .27)) + dot(h2, vec4(.04, .26, .12, .01)) + h3 * .10;
            hs[3] = dot(h0, vec4(.03, .02, .24, .09)) + dot(h1, vec4(.05, .26, .04, .05)) + dot(h2, vec4(.21, .07, .03, .05)) + h3 * .15;
            hs[4] = dot(h0, vec4(0., .02, 0., .02)) + dot(h1, vec4(.02, .05, .05, .04)) + dot(h2, vec4(.05, .01, .08, .15)) + h3 * .03;
            hs[5] = dot(h0, vec4(0., 0., 0., .01)) + dot(h1, vec4(.01, .01, 0., 0.)) + dot(h2, vec4(0., 0., .01, .02)) + h3 * .01;
            hs[6] = dot(h0, vec4(0., 0., -.01, -.01)) + dot(h1, vec4(-.01, -.03, -.02, -.02)) + dot(h2, vec4(-.02, -.02, -.02, 0.)) + h3 * -.03;
            hs[7] = dot(h0, vec4(0., 0., -.01, -.05)) + dot(h1, vec4(-.04, -.05, -.04, -.02)) + dot(h2, vec4(-.07, -.02, -.01, -.04)) + h3 * -.06;
            hs[8] = dot(h0, vec4(0., 0., 0., -.05)) + dot(h1, vec4(-.03, -.05, -.02, -.03)) + dot(h2, vec4(-.08, -.06, -.02, -.08)) + h3 * -.06;
            hs[9] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(-.01, -.01, 0., -.01)) + dot(h2, vec4(-.01, -.01, -.01, -.01)) + h3 * -.01;
            hs[10] = dot(h0, vec4(0., 0., 0., .01)) + dot(h1, vec4(.01, 0., .01, .02)) + dot(h2, vec4(.02, .04, .08, 0.)) + h3 * .02;
            hs[11] = dot(h0, vec4(0., 0., 0., .02)) + dot(h1, vec4(.01, .01, .01, .03)) + dot(h2, vec4(.02, .02, .06, .07)) + h3 * .01;
            hc[1] = dot(h0, vec4(-.02, -.07, 0., -.04)) + dot(h1, vec4(-.04, 0., -.02, -.03)) + dot(h2, vec4(-.01, -.02, -.03, -.02)) + h3 * -.03;
            hc[2] = dot(h0, vec4(0., -.01, -.02, -.02)) + dot(h1, vec4(-.04, -.02, -.10, -.08)) + dot(h2, vec4(-.01, -.08, -.04, 0.)) + h3 * -.03;
            hc[3] = dot(h0, vec4(-.02, -.01, -.16, -.06)) + dot(h1, vec4(-.03, -.18, -.03, -.04)) + dot(h2, vec4(-.14, -.05, -.02, -.04)) + h3 * -.10;
            hc[4] = dot(h0, vec4(0., -.03, 0., -.02)) + dot(h1, vec4(-.03, -.07, -.08, -.06)) + dot(h2, vec4(-.08, -.02, -.12, -.23)) + h3 * -.05;
            hc[5] = dot(h0, vec4(0., 0., -.01, -.06)) + dot(h1, vec4(-.05, -.10, -.02, -.02)) + dot(h2, vec4(-.02, -.02, -.06, -.17)) + h3 * -.07;
            hc[6] = dot(h0, vec4(0., 0., -.01, -.02)) + dot(h1, vec4(-.03, -.05, -.04, -.04)) + dot(h2, vec4(-.04, -.04, -.05, -.01)) + h3 * -.05;
            hc[7] = dot(h0, vec4(0., 0., 0., -.02)) + dot(h1, vec4(-.02, -.02, -.02, -.01)) + dot(h2, vec4(-.03, -.01, 0., -.02)) + h3 * -.02;
            hc[8] = dot(h0, vec4(0., 0., 0., .02)) + dot(h1, vec4(.01, .02, .01, .01)) + dot(h2, vec4(.03, .02, .01, .03)) + h3 * .02;
            hc[9] = dot(h0, vec4(0., 0., 0., .01)) + dot(h1, vec4(.02, .02, 0., .02)) + dot(h2, vec4(.04, .04, .02, .05)) + h3 * .02;
            hc[10] = dot(h0, vec4(0., 0., 0., .01)) + dot(h1, vec4(.02, 0., .01, .02)) + dot(h2, vec4(.03, .04, .10, .01)) + h3 * .03;
            hc[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., -.01)) + dot(h2, vec4(0., 0., -.01, -.01)) + h3 * 0.;
        }
        if (table == 16) {
            hs[0] = dot(h0, vec4(.99, .37, .19, .19)) + dot(h1, vec4(.28, .37, .26, .07)) + dot(h2, vec4(.22, .12, .09, .14)) + h3 * .14;
            hs[1] = dot(h0, vec4(0., .56, .29, .17)) + dot(h1, vec4(.55, .38, .29, .12)) + dot(h2, vec4(.22, .18, .15, .20)) + h3 * .21;
            hs[2] = dot(h0, vec4(.19, .06, .15, .10)) + dot(h1, vec4(.10, .10, .05, .08)) + dot(h2, vec4(.17, .12, .09, .10)) + h3 * .11;
            hs[3] = dot(h0, vec4(.01, .02, .05, .25)) + dot(h1, vec4(.03, .05, .27, .06)) + dot(h2, vec4(.24, .12, .07, .06)) + h3 * .07;
            hs[4] = dot(h0, vec4(.02, 0., .08, .09)) + dot(h1, vec4(.01, .06, .01, .04)) + dot(h2, vec4(.03, .15, .04, .03)) + h3 * .03;
            hs[5] = dot(h0, vec4(0., 0., .01, .01)) + dot(h1, vec4(0., 0., 0., .01)) + dot(h2, vec4(0., .01, .01, 0.)) + h3 * 0.;
            hs[6] = dot(h0, vec4(-.01, 0., -.02, -.01)) + dot(h1, vec4(-.01, -.01, -.02, -.02)) + dot(h2, vec4(-.01, -.01, -.02, -.01)) + h3 * -.02;
            hs[7] = dot(h0, vec4(0., -.01, -.02, -.01)) + dot(h1, vec4(-.01, -.01, -.01, -.08)) + dot(h2, vec4(-.01, -.01, -.06, -.04)) + h3 * -.03;
            hs[8] = dot(h0, vec4(-.01, -.01, -.01, -.01)) + dot(h1, vec4(-.02, 0., 0., -.16)) + dot(h2, vec4(0., -.01, -.08, -.05)) + h3 * -.05;
            hs[9] = dot(h0, vec4(0., 0., -.01, 0.)) + dot(h1, vec4(-.01, 0., 0., -.05)) + dot(h2, vec4(0., 0., -.04, -.02)) + h3 * -.03;
            hs[10] = dot(h0, vec4(0., 0., .02, 0.)) + dot(h1, vec4(0., 0., .01, .06)) + dot(h2, vec4(0., 0., .07, .07)) + h3 * .08;
            hs[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(.01, .01, .03, .06)) + dot(h2, vec4(0., 0., .08, .11)) + h3 * .07;
            hc[1] = dot(h0, vec4(0., -.06, -.03, -.02)) + dot(h1, vec4(-.05, -.04, -.03, -.01)) + dot(h2, vec4(-.02, -.02, -.01, -.02)) + h3 * -.02;
            hc[2] = dot(h0, vec4(-.06, -.02, -.05, -.03)) + dot(h1, vec4(-.03, -.03, -.02, -.02)) + dot(h2, vec4(-.05, -.04, -.03, -.03)) + h3 * -.03;
            hc[3] = dot(h0, vec4(-.01, -.01, -.03, -.17)) + dot(h1, vec4(-.02, -.03, -.18, -.04)) + dot(h2, vec4(-.16, -.08, -.05, -.04)) + h3 * -.04;
            hc[4] = dot(h0, vec4(-.03, -.01, -.12, -.14)) + dot(h1, vec4(-.01, -.09, -.01, -.05)) + dot(h2, vec4(-.05, -.23, -.06, -.05)) + h3 * -.04;
            hc[5] = dot(h0, vec4(0., 0., -.10, -.05)) + dot(h1, vec4(-.01, -.03, -.04, -.05)) + dot(h2, vec4(-.03, -.07, -.05, -.04)) + h3 * -.04;
            hc[6] = dot(h0, vec4(-.02, 0., -.03, -.01)) + dot(h1, vec4(-.02, -.02, -.03, -.04)) + dot(h2, vec4(-.01, -.02, -.04, -.02)) + h3 * -.03;
            hc[7] = dot(h0, vec4(0., 0., -.01, -.01)) + dot(h1, vec4(-.01, 0., 0., -.03)) + dot(h2, vec4(0., -.01, -.03, -.02)) + h3 * -.01;
            hc[8] = dot(h0, vec4(0., .01, 0., 0.)) + dot(h1, vec4(.01, 0., 0., .06)) + dot(h2, vec4(0., 0., .03, .02)) + h3 * .02;
            hc[9] = dot(h0, vec4(0., .01, .02, .01)) + dot(h1, vec4(.02, 0., 0., .18)) + dot(h2, vec4(0., .01, .12, .06)) + h3 * .09;
            hc[10] = dot(h0, vec4(0., 0., .02, 0.)) + dot(h1, vec4(0., 0., .02, .07)) + dot(h2, vec4(0., .01, .09, .09)) + h3 * .10;
            hc[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., -.01, -.01)) + dot(h2, vec4(0., 0., -.02, -.02)) + h3 * -.01;
        }
        if (table == 17) {
            hs[0] = dot(h0, vec4(.90, .88, .87, .35)) + dot(h1, vec4(.72, .31, .23, .48)) + dot(h2, vec4(.64, .16, .21, .14)) + h3 * .06;
            hs[1] = dot(h0, vec4(0., .08, .11, .35)) + dot(h1, vec4(.21, .39, .51, .28)) + dot(h2, vec4(0., .13, .15, .14)) + h3 * .18;
            hs[2] = dot(h0, vec4(0., .01, .18, .33)) + dot(h1, vec4(.08, .06, .07, .06)) + dot(h2, vec4(.07, .11, .23, .14)) + h3 * 0.;
            hs[3] = dot(h0, vec4(0., .05, .02, 0.)) + dot(h1, vec4(.10, .23, .11, .12)) + dot(h2, vec4(.16, .41, .06, .12)) + h3 * .06;
            hs[4] = dot(h0, vec4(0., 0., .01, 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., .01, 0.)) + h3 * 0.;
            hs[5] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., .01, .01)) + dot(h2, vec4(0., .01, .03, .01)) + h3 * .02;
            hs[7] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., -.04, -.07)) + dot(h2, vec4(-.19, -.01, -.01, -.13)) + h3 * -.09;
            hs[8] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., -.01, 0.)) + h3 * 0.;
            hs[9] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(-.01, 0., 0., -.01)) + dot(h2, vec4(0., 0., -.01, -.04)) + h3 * -.07;
            hs[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(.02, .01, .01, .02)) + dot(h2, vec4(0., .03, .01, 0.)) + h3 * .11;
            hc[1] = dot(h0, vec4(0., -.01, -.01, -.03)) + dot(h1, vec4(-.02, -.04, -.05, -.03)) + dot(h2, vec4(0., -.01, -.02, -.01)) + h3 * -.02;
            hc[2] = dot(h0, vec4(0., 0., -.05, -.10)) + dot(h1, vec4(-.02, -.02, -.02, -.02)) + dot(h2, vec4(-.02, -.03, -.07, -.04)) + h3 * 0.;
            hc[3] = dot(h0, vec4(0., -.03, -.01, 0.)) + dot(h1, vec4(-.07, -.15, -.07, -.08)) + dot(h2, vec4(-.11, -.28, -.04, -.08)) + h3 * -.04;
            hc[4] = dot(h0, vec4(0., -.01, -.02, 0.)) + dot(h1, vec4(-.01, 0., 0., 0.)) + dot(h2, vec4(0., 0., -.02, 0.)) + h3 * -.01;
            hc[5] = dot(h0, vec4(0., 0., -.01, 0.)) + dot(h1, vec4(-.05, -.03, -.06, -.09)) + dot(h2, vec4(-.04, -.07, -.28, -.14)) + h3 * -.21;
            hc[6] = dot(h0, vec4(0., 0., -.01, 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., 0., -.01, 0.)) + h3 * 0.;
            hc[7] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., -.02, -.03)) + dot(h2, vec4(-.08, 0., -.01, -.05)) + h3 * -.04;
            hc[9] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(.02, 0., .01, .02)) + dot(h2, vec4(0., 0., .03, .14)) + h3 * .25;
            hc[11] = dot(h0, vec4(0., 0., 0., 0.)) + dot(h1, vec4(0., 0., 0., 0.)) + dot(h2, vec4(0., -.01, 0., 0.)) + h3 * -.02;
        }
        // END GENERATED TABLES
        float c1 = cos(t), sa = 0., sb = s, ca = 1., cb = c1, y = 0.;
        for (int k = 0; k < 12; ++k) {
            y += hs[k] * sb + hc[k] * cb;
            float sn = 2. * c1 * sb - sa, cn = 2. * c1 * cb - ca;
            sa = sb; sb = sn; ca = cb; cb = cn;
        }
        return y;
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
    float level = sqrt(clamp(amplitude * 1.3, 0., 1.));
    float body = sqrt(clamp(energy * 3., 0., 1.));

    // The Anim shape, rebuilt from time. Cycle is a list of 80 steps, 50 ms to 16 s.
    // 0 Off, 1-5 one-shots (shown repeating while sound plays), 6-9 loops,
    // 10 table B as the shape, 11 Random, 12 Hold.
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
               : shape == 10 ? .55 * wave(tableB, phase, clamp(param2 * .01, 0., 1.))
               : shape == 11 ? 1.4 * mix(jump, hash(floor(time / seconds) + 1.) - .5, smoothstep(0., 1., phase)) * .5
               : jump;
    float headA = clamp(param1 * .01 + .01 * param13 * sway, 0., 1.);
    float headB = clamp(param2 * .01 + .01 * param14 * sway, 0., 1.);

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
