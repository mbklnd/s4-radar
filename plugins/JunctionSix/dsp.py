# SPDX-License-Identifier: GPL-3.0-only
"""JunctionSix. Compile the kit coefficients once, outside the S4."""

from math import cos, sin, pi
from s4kit.pd import Patch

NAMES = ("Kick", "Snare", "Closed", "Open", "Rim", "Metal")
NOTES = (36, 38, 42, 46, 37, 51)
POCKET = (4, 2, 7, 2, 3, 1)
ROTATION = (0, 4, 2, 6, 3, 11)


def register(parent, params, actions):
    """Only Decay needs both channels. Skip duplicate control frames."""
    p = Patch("panel")
    boot = p.obj("loadbang")
    defaults = {}
    for controls, output in ((params, "_torso_param"), (actions, "_torso_action")):
        decl = p.obj("s " + output)
        for ctl in controls:
            label = ctl.label
            fields = (f"list {label} {key} {' '.join(map(str, values))}" for key, values in ctl.fields())
            p.wire(p.msg(r" \, ".join(fields), boot), decl)
            if ctl.default not in defaults:
                defaults[ctl.default] = p.msg(ctl.default, boot)
            if output == "_torso_action":
                value = p.obj("r " + label)
            else:
                pair = p.obj("unpack f f", p.obj(f"r {label}_values"))
                if label == "Decay":
                    # A common movement changes the sound. The stereo difference
                    # determines phase. At either rail one side may be clipped.
                    diff = p.obj("-", pair, (pair, 1))
                    p.send("phase-diff", p.obj("change", diff))
                    # At +/-2 the clipped pairs [0,2] and [98,100] are
                    # the two extreme knob positions. Mono pairs use the mean.
                    value = p.expr(
                        "if($f1+$f2<=2,0,if($f1+$f2>=198,100,2*int(($f1+$f2)/4+.5)))", pair, (pair, 1)
                    )
                else:
                    value = p.expr(f"min({ctl.hi},max(0,int($f1+.5)))", p.obj("change -1", pair))
            changed = p.obj("change -1", value)
            p.wire(defaults[ctl.default], changed)
            p.send(label, changed)
    parent.insert(p)


def transport(parent):
    """Play gives step zero. A stereo 1/8 square changes sign every 1/16."""
    p = Patch("transport")
    play = p.obj("change 0", p.obj("!= 0", p.obj("route playing", p.obj("list trim", p.obj("r _playhead")))))
    p.send("playing", play)
    run = p.obj("t f f", play)
    edge = p.obj("sel 1 0", run)
    start = p.obj("t b b", edge)
    reset = p.msg(0, (edge, 1))
    # Preserve Play on a fresh picker with no modulator assigned. Its first
    # tick is synchronous. A real phase takes over for the rest of this run.
    local = p.obj("metro 125", (start, 1))
    p.wire(reset, local)
    raw = p.receive("phase-diff")
    sample = p.obj("f 0", start, raw)
    live = p.obj("spigot", raw, (run, 1))
    p.wire(sample, live)
    # Ignore equal channels between transitions. Sending a mono control
    # movement, however large, cannot advance or reset the sequencer.
    state = p.expr("if($f1>.35,1,if($f1<-.35,0,-1))", live)
    flip = p.obj("change -1", (p.obj("moses 0", state), 1))
    p.wire(p.msg("set -1", (edge, 1)), flip)
    pulse = p.obj("t b b", flip)
    p.wire(p.msg(0, (pulse, 1)), local)
    # Suppress the coincident phase at Play, even if the host sends it late.
    tick = p.obj("spigot 1", local)
    p.wire(pulse, tick)
    p.wire(p.msg(0, tick), tick, 1)
    ready = p.msg(1, p.obj("delay 40", tick))
    p.wire(ready, tick, 1)
    p.wire(p.msg(1, (edge, 1)), tick, 1)
    order = p.obj("t b b b b", tick)
    elapsed = p.obj("timer")
    p.wire((order, 3), elapsed, 1)
    p.wire((order, 2), elapsed)
    measured = p.obj("spigot 0", elapsed)
    p.wire(p.msg(1, (order, 1)), measured, 1)
    p.wire(reset, measured, 1)
    interval = p.obj("moses 660", (p.obj("moses 45", measured), 1))
    initial = p.msg(125, p.obj("loadbang"))
    p.wire((edge, 1), initial)
    p.send("sixteenth-ms", initial, interval)
    pos = p.obj("f 0", order, reset)
    p.wire(p.obj("mod 4000000", p.obj("+ 1", pos)), pos, 1)
    p.send("tick", pos)
    parent.insert(p)


def performance(p):
    # Both states on the first USER button trigger a single queued fill.
    # A request is consumed just once, on the next quarter boundary.
    midi = p.obj("notein")
    keys = p.obj("route " + " ".join(map(str, (*NOTES, 60))), p.obj("pack f f", midi, (midi, 1)))
    for i in range(6):
        p.send(f"hit-{i}", (p.obj("moses 1", (keys, i)), 1))
    button = p.obj("change 0", p.receive("Fill"))
    # Allow initial action values to settle before accepting a stopped tap.
    ready = p.msg(1, p.obj("delay 250", p.obj("loadbang")))
    tap = p.obj("spigot 1", p.obj("spigot 0", button, ready), p.obj("== 0", p.receive("playing")))
    p.send("hit-0", p.msg(94, tap))
    ask = p.obj("t b", button)
    p.wire((p.obj("moses 1", (keys, 6)), 1), ask)
    request = p.msg(1, p.obj("spigot", ask, p.receive("playing")))
    stop = p.msg(0, p.obj("sel 0", p.receive("playing")))
    tick = p.obj("t f f", p.receive("tick"))
    down = p.obj("t b b", p.obj("sel 0", p.obj("mod 4", (tick, 1))))
    pending = p.obj("f 0", (down, 1), request)
    p.wire(p.msg(0, down), pending, 1)
    p.wire(stop, pending, 1)
    p.send("armed", pending, stop)
    # Compute swing once. Keep the grid events unswung and cancel every
    # queued drum on Stop.
    events = p.obj("t f f f", tick)
    p.send(
        "swing-ms",
        p.expr("(int($f1)%2)*$f2*.112*$f3", (events, 2), p.receive("Swing"), p.receive("sixteenth-ms")),
    )
    p.send("quarter-step", p.obj("mod 4", (events, 1)))
    p.send("step", events)
    p.send("flush", p.msg("clear", stop))


def lane(number, name):
    p = Patch(name.lower() + "-cycle")
    pair = p.receive(("Drums", "Hats", "Perc")[number // 2])
    # The first 16 choices link the pair. The remaining two groups shorten
    # one voice at a time against a 16-step partner.
    solo = "31-$f1" if number % 2 else "16"
    first = "16" if number % 2 else "46-$f1"
    length = p.expr(f"if($f1<16,16-$f1,if($f1<31,{solo},{first}))", pair)
    # On fresh picks the S4 may send zero to every knob. Auto is
    # represented by zero. An explicitly saved Off/zero rotation is 1.
    hits = p.expr(f"if($f1==0,{POCKET[number]},$f1-1)", p.receive(name))
    shift = p.expr(f"if($f1==0,{ROTATION[number]},$f1-1)", p.receive(name + "Rot"))
    phase = p.expr("(int($f1)+16*int($f2)-int($f3))%int($f2)", p.receive("step"), length, shift)
    fill = ("$f1==0", "$f1>=1", "$f1!=2", "$f1==2", "$f1==1", "$f1==3")[number]
    accent = p.expr(
        f"if($f2 && ({fill}),{(110, 107, 78, 74, 86, 80)[number]},0)",
        p.receive("quarter-step"),
        p.receive("armed"),
    )
    vel = p.expr(
        "if($f2<=0,0,max($f4,if((int($f1)*int(min($f2,$f3)))%int($f3)<min($f2,$f3),"
        "if($f1==0,118,if(int($f1)%4==0,103,83)),0)))",
        phase,
        hits,
        length,
        accent,
    )
    audible = (p.obj("moses 1", vel), 1)
    p.send(f"grid-{number}", audible)
    queue = p.obj("pipe 0", audible, p.receive("swing-ms"))
    p.wire(p.receive("flush"), queue)
    p.send(f"hit-{number}", p.obj("spigot", queue, p.obj("> 0", hits)))
    return p


# Per voice, four values per kit parameter in Velvet, Voltage, Chrome, Dust order.
# Semitones, time percent, tone, level and pan.
KITS = (
    ((0, -5, 3, -2), (95, 162, 69, 111), (28, 32, 73, 19), (100, 110, 95, 97), (0, 0, 0, 0)),
    ((-2, 0, 3, -5), (84, 68, 64, 118), (43, 71, 56, 20), (97, 92, 90, 92), (-9, 0, -8, -12)),
    ((0, 1, -2, -4), (66, 49, 61, 88), (43, 49, 70, 22), (71, 69, 76, 62), (27, 17, 36, 24)),
    ((0, -2, 1, -4), (91, 71, 127, 114), (47, 46, 80, 29), (66, 71, 72, 64), (-29, -20, -43, -28)),
    ((-2, 3, 2, -3), (74, 56, 121, 81), (31, 52, 67, 25), (76, 75, 82, 75), (-37, -27, -47, -29)),
    ((-4, -5, 7, -6), (103, 81, 139, 98), (28, 40, 79, 16), (73, 77, 78, 79), (38, 31, 52, 39)),
)
GAIN = (0.86, 0.77, 0.55, 0.56, 0.58, 0.58)


def kit_data(i):
    # One short message per kit replaces 32 tables and their control graphs.
    out = []
    for (tune, time, tone, level, pan), scale in zip(KITS, GAIN):
        angle = (pan[i] + 100) * pi / 400
        gain = scale * level[i] * 0.01
        out.extend((2 ** (tune[i] / 12), time[i] * 0.01, tone[i], gain * cos(angle), gain * sin(angle)))
    out.extend(((12, 86, 32, 21)[i], (3600, 4300, 6600, 2500)[i]))
    return " ".join(f"{v:.9g}" for v in out)


def choose(p, selector, rows):
    switch = p.obj("sel 0 1 2 3", selector)
    data = p.obj("unpack" + " f" * len(rows[0].split()))
    for i, row in enumerate(rows):
        p.wire(p.msg(row, (switch, i)), data)
    return data


def envelope(p, velocity, attack, length, factor=None, square=True):
    packet = p.obj(f"pack f {length}", velocity, p.obj(f"* {length}", factor) if factor is not None else None)
    line = p.obj("vline~", p.msg(rf"\$1 {attack} \, 0 \$2 {attack}", packet))
    return p.obj("*~", line, line) if square else line


def voices(parent):
    p = Patch("voices")
    data = choose(p, p.receive("Kit"), [kit_data(i) for i in range(4)])
    sound = choose(p, p.receive("Sound"), ["56 35 15", "62 68 16", "74 42 36", "35 29 60"])
    color = p.obj("t b f", sound)
    factor = p.obj("t b f", p.expr("pow(2,($f1-50)/40)", p.receive("Decay")))
    pitch, time, tone, pan, hits, vel = [], [], [], [], [], []
    for i in range(6):
        # Unpack sends the highest outlet first. Recompute each voice once
        # its pitch arrives, so its new time and color are already in place.
        offset = 5 * i
        last = p.obj("t b b f", (data, offset))
        pitch.append((last, 2))
        duration = p.obj("f", (last, 1), (data, offset + 1))
        p.wire(factor, duration)
        time.append(p.obj("* 1", duration, (factor, 1)))
        tint = p.obj("f", last, (data, offset + 2))
        p.wire(color, tint)
        tone.append(p.expr("min(1,max(0,($f1+.8*($f2-50))*.01))", tint, (color, 1)))
        pan.append([p.ramp((data, offset + j), 15) for j in (3, 4)])
        hits.append(p.receive(f"hit-{i}"))
        power = 0.72 if i in (2, 3) else 0.74
        vel.append(p.expr(f"pow(min(1,$f1/127),{power})", hits[i]))

    def sig(expr, *args):
        return p.expr(expr, *args, signal=True)

    def freq(i, hz):
        return p.obj(f"* {hz}", pitch[i])

    def drum(i, attack, ms):
        return envelope(p, vel[i], attack, ms, time[i])

    noise = p.obj("noise~")
    # Kick, with separate pitch drop, body and fixed beater transient.
    drop = drum(0, 0.35, 68)
    fundamental = sig("max(25,$f2*(1+$v1*(1.85+2.1*$f3)))", drop, freq(0, 51), tone[0])
    kick = sig(
        "1.06*$v1*$v2+.28*$v1*$v3*$f5+$v4*(.16+.27*$f5)*$v6",
        drum(0, 0.63, 315),
        p.obj("osc~", fundamental),
        p.obj("osc~", p.obj("*~ 2", fundamental)),
        envelope(p, vel[0], 0.38, 12),
        tone[0],
        p.obj("bp~ 1860 2.7", noise),
    )
    # Snare and staggered clap.
    skin = sig(".64*$v1+.37*$v2", p.obj("osc~", freq(1, 166)), p.obj("osc~", freq(1, 273)))
    wire = p.obj("hip~ 920", noise, p.expr("520+1600*$f1", tone[1]))
    clap = p.expr("pow(min(1,$f1/127),.75)*$f2*.009", hits[1], (data, 30))
    flam = p.obj(
        "vline~", p.msg(r"\$1 .55 \, 0 5.5 .55 \, \$1 1 8 \, 0 5 9 \, \$1 1 15.5 \, 0 57 16.5", clap)
    )
    snare = sig(
        "$v1*$v2*(.80-.34*$f8)+$v3*($v4*.69+$v5*(.40+.48*$f8))+.63*$v6*$v7+.92*$v9*$v10",
        drum(1, 0.6, 124),
        skin,
        drum(1, 0.42, 242),
        wire,
        p.obj("bp~ 2780 1.6", wire),
        envelope(p, vel[1], 0.33, 15),
        p.obj("bp~ 1360 2.65", noise),
        tone[1],
        flam,
        p.obj("bp~ 1960 1.75", noise),
    )
    # Shared inharmonic source and closed-hat choke.
    pairs = [
        p.obj("*~", p.obj(f"osc~ {a}"), p.obj(f"osc~ {b}"))
        for a, b in ((6881, 3571), (7467, 4261), (9563, 3967))
    ]
    metal = p.obj("hip~ 5300", p.obj("*~ .31", p.obj("+~", p.obj("+~", *pairs[:2]), pairs[2])))
    source = sig(".92*$v1+.49*$v2", metal, p.obj("hip~ 6600", noise))
    hats = []
    for i, attack, ms, hz in ((2, 0.6, 113, 5750), (3, 1.05, 614, 4550)):
        amp = envelope(p, vel[i], attack, ms, time[i], square=False)
        if i == 3:
            p.wire(p.msg(r"stop \, 0 5", p.obj("t b", hits[2])), amp)
        center = p.obj("clip 1800 10800", p.expr(f"{hz}*(.72+.4*$f1)*$f2", tone[i], pitch[i]))
        hats.append(
            sig(
                "$v1*$v1*(.65*$v2+(.52+.54*$f4)*$v3)",
                amp,
                source,
                p.obj("bp~ 6850 1.45", source, center),
                tone[i],
            )
        )
    # Rim and FM metal.
    rim = sig(
        "$v1*((.60-.29*$f5)*$v2+(.41+.24*$f5)*$v3)+$v4*(.17+1.32*$f5)*$v6",
        drum(4, 0.48, 159),
        p.obj("osc~", freq(4, 473)),
        p.obj("osc~", freq(4, 818)),
        envelope(p, vel[4], 0.26, 15),
        tone[4],
        p.obj("bp~ 2900 6", noise),
    )
    note = freq(5, 187)
    fm = sig(
        "max(26,$f2+$v1*$v3*(217+932*$f4))", p.obj("osc~", freq(5, 401.7)), note, drum(5, 0.55, 254), tone[5]
    )
    bell = sig(
        "$v1*(.54*$v2+(.22+.42*$f4)*$v3+.19*$v7)+.74*$v5*$v6",
        drum(5, 1.2, 552),
        p.obj("osc~", fm),
        p.obj("osc~", freq(5, 687.1)),
        tone[5],
        envelope(p, vel[5], 0.4, 18),
        p.obj("bp~ 3280 4", noise),
        p.obj("osc~", note),
    )
    # Stereo bus and early reflections. Use Pd's implicit summing at
    # the high-pass input and share all control ramps across channels.
    cutoff = p.expr("900+11900*pow($f1*.01,1.35)", sound)
    punch = p.ramp(p.obj("* .01", (sound, 1)), 22)
    shade = p.ramp(p.expr(".83*(1-$f1*.01)", sound), 18)
    room = p.ramp(p.obj("* .011", (sound, 2)), 32)
    dry, wet = [], []
    names = [r"\$0-chamber-left", r"\$0-chamber-right"]
    for side in range(2):
        bus = p.obj("hip~ 21")
        for voice, gains in zip((kick, snare, *hats, rim, bell), pan):
            p.wire(p.obj("*~", voice, gains[side]), bus)
        mixed = sig("$v1+($v2-$v1)*$v3", bus, p.obj("lop~ 3800", bus, cutoff), shade)
        drive = sig(
            "1.19*$v1+$v2*(.79*tanh((1.4+2.3*$v2)*($v1+.18*$v3))-.68*$v1)",
            mixed,
            punch,
            p.obj("hip~ 530", mixed),
        )
        dry.append(drive)
        early = p.obj("lop~ 4300", p.obj("hip~ 245", p.obj("hip~ 245", drive)), (data, 31))
        p.obj(f"delwrite~ {names[side]} 160", early)
    for side, times in enumerate(((11, 31, 57, 117), (17, 43, 73, 137))):
        taps = [p.obj(f"delread~ {names[(side + j) % 2]} {ms}") for j, ms in enumerate(times)]
        reflections = sig(".44*$v1+.38*$v2+.31*$v3+.17*$v4", *taps)
        wet.append(sig(".94*tanh($v1+$v2*$v3)", dry[side], reflections, room))
    p.obj("dac~ 1 2", *wet)
    parent.insert(p)


def audio(p):
    transport(p)
    performance(p)
    for i, name in enumerate(NAMES):
        p.insert(lane(i, name))
    voices(p)
