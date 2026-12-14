// SPDX-License-Identifier: GPL-3.0-only
// Each orbit is solved for the two points at this screen x. This keeps
// the strand continuous at both ends without a long curve search.
uniform vec2 resolution;
uniform float time, amplitude, energy;
uniform float param1, param2, param3, param4, param5, param6, param7, param8;
uniform float param9, param10, param11, param12, param13, param14, param15, param16;
in vec2 uv;
out vec4 color;

const float tau = 6.28318530718;

float light(float distance, float width) {
    float r = distance / width;
    return 1.0 / (1.0 + r * r);
}

void main() {
    float px = 1.0 / max(1.0, resolution.y);
    vec2 p = (uv - .5) * vec2(resolution.x * px, 1.0);
    float fold = clamp(.01 * param2, 0., 1.);
    float twist = clamp(.01 * param3, 0., 1.);
    float orbit = clamp(.01 * param4, 0., 1.);
    float spread = clamp(.01 * param8, 0., 1.);
    float attack = sqrt(clamp(amplitude * 1.1, 0., 1.));
    float body = sqrt(clamp(energy * 2.6, 0., 1.));
    float t = time * .36 + .94 * orbit * sin(time * .32);
    float path = floor(param1 + .5);
    float wind = path == 0. ? 1. : path == 1. ? 2. : path == 2. ? 3. :
                 path == 3. ? 2. : path == 4. ? 4. : 5.;
    float turn = .51 + .26 * path + .34 * sin(t * .91) + .29 * orbit;
    float phase = .3 * sin(t * .7) + fold * .95 + twist * .8 + .032 * (param9 - 50.);
    float slope = .058 * sin(t * .37 + 1.8) + .044 * (param10 - 1.5) + .017*(param15 - 1.5);
    p.y -= p.x * slope * .28;
    float grain = fract(52.982 * fract(dot(floor(uv * resolution), vec2(.06711, .005837))));
    float base = .009 + grain * .01;
    float fog = 0.;
    float ink = 0.;
    float radius = 1.09 + .13 * spread + .087 * body;
    float rise = .173 + .04 * (param13 / 80.) + .071 * fold + .029 * body;
    float aperture = .48 + .009 * param5 + .48 * twist;
    float thread = (.51 + .12 * attack + .18 * pow(clamp(param7/82.,0.,1.),3.)) * px;
    // Scale density for small displays and keep the outer loop dynamic.
    int strands = int(clamp(resolution.y / 13., 10., 24.));
    for (int i = 0; i < strands; ++i) {
        float u = float(i) / float(strands - 1);
        float f = u - .5;
        float width = radius + f * (.26 + .1 * spread);
        float x = p.x / width;
        float a = acos(clamp(x, -1., 1.));
        float blend = 1. - smoothstep(1., 1. + 2. * px, abs(x));
        float shape = aperture * f + .08 * sin(t + u * 4.);
        for (int j = 0; j < 2; ++j) {
            float h = j == 0 ? a : tau - a;
            float w = wind * h + turn + shape;
            float warp = .68 * sin(3. * h + phase + 1.63 * f + .55 * t);
            float bend = (.15 + .82 * twist + .21 * attack) * warp;
            float along = w + bend + .23 * sin(h - t * .33);
            float y = rise * sin(along)
                    + (.071 + .042 * fold) * sin(h - .52 * t + f * .6)
                    + (.02 + .076 * orbit) * f * cos(3. * h - t);
            float d = p.y - y;
            float normal = clamp(length(vec2(dFdx(d), dFdy(d))) / px, 1., 5.);
            float distance = abs(d) / normal;
            float z = .5 + .5 * cos(h - .9 * t + shape);
            float silvery = .18 + .65 * z + .14 * cos(6. * f - .82 * t);
            float threadLight = pow(.5 + .5 * cos(h - 2. * t + .6 * u), 18.);
            float outer = smoothstep(.34, .5, abs(f));
            float shade = clamp(silvery + outer * .27 + (.45 + .5 * attack) * threadLight, .13, 1.25);
            float trace = (1. - smoothstep(thread * .32, thread + .67 * px, distance)) * blend;
            ink = max(ink, trace * shade);
            fog += light(distance, .0047) * blend * shade * .043;
        }
    }
    float value = min(.995, base + ink * (.82 + .12 * attack) + min(.33, fog));
    color = vec4(vec3(value), 1.);
}
