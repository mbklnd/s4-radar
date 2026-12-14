// SPDX-License-Identifier: GPL-3.0-only
// A cross-section through six migrating ridges. Near contours occlude
// distant ones. Fine secondary ridges catch the light on their flanks.
uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1, param2, param3, param4, param5, param6, param7, param8;
uniform float param9, param10, param11, param12, param13, param14, param15, param16;
in vec2 uv;
out vec4 color;

const float tau = 6.28318530718;
float crest(float x, float scale) {
    float q = x * scale;
    return 1. / (1. + q*q);
}

void main() {
    float px = 1. / max(1., resolution.y);
    vec2 p = (uv - .5) * vec2(resolution.x * px, 1.);
    float level = sqrt(clamp(energy * 2.5, 0., 1.));
    float pulse = sqrt(clamp(amplitude, 0., 1.));
    float rot = param3 * .01;
    float fall = clamp(pow(param5 / 85., 2.), 0., 1.);
    float glass = param6 * .01;
    float mist = param7 * .01;
    float width = .83 + .002 * param14;
    float scale = .91 + .005 * param9;
    float t = time * .57 + .96 * sin(.24*time) * (param13 * .01);
    float index = param2 + param1 * .038;
    float haze = fract(52.982 * fract(dot(floor(uv * resolution), vec2(.06711, .005837))));
    float ink = .009;
    float atmosphere = 0.;
    float angle = .024 + .019 * sin(.25 * t + rot * 5.);
    float perspective = p.x * angle;
    int contours = int(clamp(resolution.y / 9.5, 13., 33.));
    for (int i = 0; i < contours; ++i) {
        float z = float(i) / float(contours - 1);
        float travel = z * (2.2 + .012 * param4) + t * .35;
        float x = (p.x / width + .30 * (z - .5)) / (.90 + .2 * z);
        float edge = 1. - smoothstep(1.06, 1.28, abs(x));
        float ridge = 0.;
        float slope = .013 * sin(6. * x + travel * 3.5);
        // Only the three nearest peaks can shape this part of the line.
        float first = clamp(floor((x + .91) / .366 + .5) - 1., 0., 3.);
        for (int k = 0; k < 3; ++k) {
            float f = first + float(k);
            float pos = -.91 + .366 * f + .083 * sin(travel * 1.2 + f * 2.3 + rot * tau);
            float shade = .52 + .48 * cos(2.7 * f + index + 2.9 * travel - tau * rot);
            float tilt = .53 + .47 * cos(pos * 2.5 + rot * 3.6 - 1.3);
            float back = 1. - .37 * z;
            float height = (.065 + .18 * shade + .14 * tilt + .078 * level) * back;
            float bend = .012 * sin(x * 25. + 9. * z + f + t);
            float d = x - pos + bend;
            float peak = crest(d, (6.4 + 6.5 * glass - 2.7 * fall) * scale);
            float scarp = crest(d + .074, 15.) * .22 * shade;
            float locality = 1. - smoothstep(.409, .548, abs(x + .91 - .366 * f));
            float heightAtX = height * (peak + scarp) * locality;
            ridge = max(ridge, heightAtX) + .10 * min(ridge, heightAtX);
        }
        float detail = sin(34. * x + travel * 4. + .5 * sin(53. * x - 2. * travel))
                     + .48 * sin(67. * x - 3. * travel) + .24 * cos(121. * x + 9. * travel);
        float ground = .013 - .438 * z + perspective;
        float face = ground + slope + edge * (ridge * (.72 + .24 * pulse + (.036 + glass * .054) * detail));
        float d = p.y - face;
        float normal = clamp(length(vec2(dFdx(d),dFdy(d))) / px, 1., 6.);
        float dist = abs(d) / normal;
        float frost = .54 + .31 * cos(.98 * index + 9. * x - 6. * z - .45 * t);
        float light = (.48 + .14 * param15 / 80. + .32 * z) * (.73 + .41 * frost + .25 * pulse);
        float line = 1. - smoothstep(.19 * px, 1.27 * px, dist);
        float dim = .015 + (.018 + .042 * mist) * crest(d, 41.);
        float cover = 1. - smoothstep(-.6 * px, .8 * px, d / normal);
        ink = mix(ink, dim, cover * edge);
        ink = max(ink, light * line * edge);
        atmosphere = max(atmosphere, (.018 + .051 * mist) * crest(d, 38.) * edge);
    }
    float value = min(.99, ink + atmosphere + .013 * haze);
    color = vec4(vec3(value), 1.);
}
