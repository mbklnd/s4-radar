# SPDX-License-Identifier: GPL-3.0-only
"""RADAR. Four-voice dual wavetable synth with live wavetable capture.

Each voice: oscillator B (tuned and detuned against A) can phase-modulate A.
Both read a 16-frame wavetable with cubic interpolation along the cycle and a
linear crossfade between frames. Position (and optionally Mix) is animated by a
shared one-shot envelope or looping shape. Voices sum to stereo through a
resonant 2-pole low-pass.

Factory tables are closed-form functions of (phase, position) in tables.py so
that the screen shader can draw the same frames the oscillators play.

Capture records the track input for as long as Grab is held, up to six seconds,
tracks the pitch from low-passed zero crossings and slices 64 pitch-aligned
single cycles into the Capture table. With no steady pitch the old table stays.
"""
import importlib.util
import json
from pathlib import Path

from s4kit.pd import Patch

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("radar_tables", HERE / "tables.py")
tables = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tables)

FRAMES, SIZE = tables.FRAMES, tables.SIZE
STRIDE = SIZE + 3          # each frame carries one guard point before and two after
CAPTURE = len(tables.NAMES)
CAP_FRAMES = 64            # the Capture table is longer than the factory tables
SECONDS = 6
RECORD = 48000 * SECONDS
LEAD = 3000                # samples before the first read point: two periods at 35 Hz


def calibrated(parent, names):
    """Store each choice knob's visible value list so a shown 220ms is really 220ms."""
    p = Patch("knob-curves")
    for control in json.loads((HERE / "device.json").read_bytes())["params"]:
        name = control["label"]
        if name not in names:
            continue
        values = [int(s.rstrip("msHz")) for s in control["states"]]
        key = r"\$0-scale-" + name
        p.obj(f"array define -k {key} {len(values)}")
        p.lines.append("#A 0 " + " ".join(map(str, values)) + ";")
        p.send("scaled-" + name, p.obj("tabread " + key, p.receive(name)))
    parent.insert(p)


def short(value):
    text = ("%.4f" % value).rstrip("0").rstrip(".")
    if text in ("-0", ""):
        return "0"
    return text.replace("0.", ".", 1) if text.startswith(("0.", "-0.")) else text


def wavetables(parent):
    """One array per table: FRAMES cycles of SIZE points, each with guard points."""
    p = Patch("wavetables")
    for index in range(CAPTURE):
        data = []
        for frame in range(FRAMES):
            cycle = tables.cycle(index, frame / (FRAMES - 1))
            data += [cycle[-1], *cycle, cycle[0], cycle[1]]
        p.obj(rf"array define -k \$0-wt{index} {len(data)}")
        text = [short(v) for v in data]
        for start in range(0, len(text), 64):
            p.lines.append(f"#A {start} " + " ".join(text[start:start + 64]) + ";")
    # The Capture table starts as sines so it plays before the first grab.
    p.obj(rf"array define \$0-wt{CAPTURE} {CAP_FRAMES * STRIDE}")
    point = counter(p)
    p.wire(p.obj("until", p.msg(CAP_FRAMES * STRIDE, p.obj("loadbang"))), point)
    cell = p.obj("t f f", point)
    p.obj(rf"tabwrite \$0-wt{CAPTURE}",
          p.expr(f".9*sin(6.283185*((int($f1)%{STRIDE})-1)/{SIZE})", cell), (cell, 1))
    parent.insert(p)


def percent(p, label, ms=20):
    return p.ramp(p.obj("* .01", p.receive(label)), ms)


def counter(p):
    """A float that emits its value and then advances when banged. Inlet 1 sets it."""
    store = p.obj("f 0")
    step = p.obj("+ 1", store)
    p.wire(step, store, 1)
    return store


def fexpr(p, formulas, *inputs):
    text = " ; ".join(formulas).replace("$", r"\$").replace(",", r"\,").replace(";", r"\;")
    return p.obj("fexpr~ " + text, *inputs)


def capture(main):
    """Record up to six seconds, then slice CAP_FRAMES pitch-aligned cycles.

    While recording, three signals go to arrays: the raw input, the position of
    the latest upward zero crossing of a low-passed copy (fractional samples), and
    the distance between the last two crossings. Slicing then needs only table
    lookups: a frame is good when its last two periods agree within 6 percent.
    """
    p = Patch("capture")
    for name in ("rec", "cross", "per", "lev"):
        p.obj(rf"array define \$0-{name} {RECORD + 8}")
    p.obj(rf"array define \$0-starts {CAP_FRAMES}")
    p.obj(rf"array define \$0-periods {CAP_FRAMES}")
    load = p.obj("loadbang")
    rate = p.obj("samplerate~", load)
    power = p.obj("switch~")                 # the analysis only runs while recording
    p.wire(p.msg(0, load), power)

    source = p.obj("adc~ 1 2")
    mono = p.expr(".5*($v1+$v2)", source, (source, 1), signal=True)
    # Four poles at 150 Hz leave the fundamental in charge of the zero crossings
    # even when a formant or a bright pluck puts more energy in the harmonics.
    smooth = mono
    for _ in range(4):
        smooth = p.obj("lop~ 150", smooth)
    smooth = p.obj("hip~ 25", smooth)
    level = fexpr(p, ["max(abs($x1),.9995*$y1[-1])"], smooth)
    loudness = fexpr(p, ["max(abs($x1),.9995*$y1[-1])"], mono)
    index = p.obj("line~")
    # y1 armed after a dip below a quarter of the level, y2 unused, y3 crossing, y4 period.
    hit = "($y1[-1]>0)&&($x1>=0)"
    where = "($x3-$x1/max(.000001,$x1-$x1[-1]))"
    track = fexpr(p, ["if($x1<(-.25*$x2),1,if($x1>=0,0,$y1[-1]))",
                      f"if({hit},{where},$y2[-1])",
                      f"if({hit},{where}-$y2[-1],$y3[-1])"], smooth, level, index)
    writers = [p.obj(r"tabwrite~ \$0-rec", mono), p.obj(r"tabwrite~ \$0-cross", (track, 1)),
               p.obj(r"tabwrite~ \$0-per", (track, 2)), p.obj(r"tabwrite~ \$0-lev", loudness)]

    # Grab starts, Ready (or 6 s) stops.
    press = p.obj("sel 1 0", p.obj("change 0", p.receive("Capture")))
    start = p.obj("t b b b b b", press)      # o4 power, o3 index, o2 record, o1 clock, o0 arm
    p.wire(p.msg(1, (start, 4)), power)
    whole = p.obj("f", (start, 3), p.expr(f"$f1*{SECONDS}", rate))
    p.wire(p.msg(rf"0 \, \$1 {SECONDS * 1000}", whole), index)
    for writer in writers:
        p.wire((start, 2), writer)
    clock = p.obj("timer")
    p.wire((start, 1), clock)
    gate = p.obj("spigot 0")
    timeout = p.obj(f"delay {SECONDS * 1000 - 10}", (start, 0))
    p.wire(p.msg(1, (start, 0)), gate, 1)
    p.wire((press, 1), gate)
    p.wire(timeout, gate)
    stop = p.obj("t b b b b", gate)          # o3 disarm, o2 stop recording, o1 power off, o0 measure
    p.wire(p.msg(0, (stop, 3)), gate, 1)
    p.wire(p.msg("stop", (stop, 3)), timeout)
    halt = p.msg("stop", (stop, 2))
    for writer in writers:
        p.wire(halt, writer)
    p.wire(p.msg(0, (stop, 1)), power)
    p.wire(stop, clock, 1)
    length = p.expr(f"min({RECORD},int($f1*$f2*.001))-128", clock, rate)
    enough = p.obj(f"moses {4 * LEAD}", length)
    failed = p.obj("s _radar_capture", p.msg(0, enough))

    # Pass 1: one read point per frame, evenly spaced. o2 reset, o1 loop, o0 verdict.
    judge = p.obj("t b b b f", (enough, 1))
    frame = counter(p)
    p.wire(p.msg(0, (judge, 2)), frame, 1)
    loop = p.obj("until", p.msg(CAP_FRAMES, (judge, 1)))
    p.wire(loop, frame)
    each = p.obj("t f f", frame)             # o1 table index, o0 compute
    spot = p.expr(f"int({LEAD}+$f1*($f2-{LEAD}-1)/{CAP_FRAMES - 1})", each, (judge, 3))
    read = p.obj("t f f", spot)              # o1 latest period, o0 latest crossing
    latest = p.obj(r"tabread \$0-per", (read, 1))
    crossing = p.obj("t f f f", p.obj(r"tabread \$0-cross", read))
    before = p.obj(r"tabread \$0-per", p.expr("int($f1-1)", (crossing, 2)))
    good = p.expr(f"($f2>40)&&($f2<{LEAD // 2 - 100})&&(abs($f2-$f3)<.06*$f2)&&($f1>$f2+$f3)",
                  crossing, latest, before)
    begins = p.expr("$f1-$f2", (crossing, 1), latest)
    verdict = p.obj("t f f f", good)         # o2 count, o1 period, o0 start
    tally = p.obj("+ 0", (verdict, 2))
    p.wire(tally, tally, 1)
    p.wire(p.msg(0, (judge, 2)), tally, 1)
    # A bad frame repeats the previous good one. -1 marks "none yet".
    keep_start = p.expr("if($f1,$f2,$f3)", verdict, begins)
    keep_period = p.expr("if($f1,$f2,$f3)", (verdict, 1), latest)
    for keep, table in ((keep_start, "starts"), (keep_period, "periods")):
        p.wire(keep, keep, 2)
        p.wire(p.msg(-1, (judge, 2)), keep, 2)
        write = p.obj(rf"tabwrite \$0-{table}", keep)
        p.wire((each, 1), write, 1)
    total = p.obj("f 0", judge, tally)
    steady = p.obj(f"moses {CAP_FRAMES * 3 // 4}", total)
    p.wire(p.msg(0, steady), failed)

    # Pass 2: fill one frame per 1.5 ms so the audio never waits on the slicing.
    go = p.obj("t b b", (steady, 1))
    filling = counter(p)
    p.wire(p.msg(0, (go, 1)), filling, 1)
    p.wire(go, filling)
    this = p.obj("t f f f", filling)         # o2 look up the cycle, o1 fill it, o0 next
    # Leading bad frames borrow the last frame, which always holds a good cycle.
    pick = p.obj("t f f", (this, 2))
    chosen = p.obj("t f f", p.expr(f"if($f1<0,{CAP_FRAMES - 1},$f2)",
                                   p.obj(r"tabread \$0-starts", pick), (pick, 1)))
    cycle_period = p.obj(r"tabread \$0-periods", (chosen, 1))
    cycle_start = p.obj("t f f", p.obj(r"tabread \$0-starts", chosen))
    # Each frame is levelled by the input level where it was cut, so a decaying
    # note still gives a table that is even from end to end.
    lift = p.expr("1/max(.01,$f1)", p.obj(r"tabread \$0-lev", p.expr("$f1+$f2", (cycle_start, 1), cycle_period)))
    fill = p.obj("t b b f", (this, 1))       # o2 frame, o1 reset, o0 run
    point = counter(p)
    p.wire(p.msg(0, (fill, 1)), point, 1)
    points = p.obj("until", p.msg(STRIDE, fill))
    p.wire(points, point)
    cell = p.obj("t f f", point)
    target = p.obj(rf"tabwrite \$0-wt{CAPTURE}")
    p.wire(p.expr(f"$f1+$f2*{STRIDE}", (cell, 1), (fill, 2)), target, 1)
    sample = p.expr(f"$f2+((int($f1)-1+{SIZE})%{SIZE})*$f3/{SIZE}", cell, cycle_start, cycle_period)
    p.wire(p.obj("*", p.obj(r"tabread4 \$0-rec", sample), lift), target)
    more = p.obj("sel 1 0", p.expr(f"$f1<{CAP_FRAMES - 1}", this))
    p.wire(p.obj("delay 1.5", more), filling)
    done = p.obj("t b b", (more, 1))
    p.send(f"wt{CAPTURE}", p.msg("normalize .9", (done, 1)))
    p.wire(p.msg(1, done), failed)
    main.insert(p)


def animation(p):
    """Shared modulator: Off is still, Env falls 1..0 once per note, the loops swing -.5...5."""
    cycle = p.receive("scaled-Cycle")
    shape = p.receive("Anim")
    loop = p.obj("phasor~", p.expr("1000/max(1,$f1)", cycle))
    # A note restarts the cycle when Retrig is Note. Env always restarts.
    retrig = p.obj("f 1", p.receive("struck"), p.receive("Retrig"))
    restart = p.obj("sel 1", p.expr("$f1||($f2==1)", retrig, shape))
    p.wire(p.msg(0, restart), loop, 1)
    fall = p.obj("vline~", p.msg(r"stop \, 1 2 \, 0 \$1 2", p.obj("f 1000", restart, cycle)))
    random = p.obj("lop~ 30", p.obj("samphold~", p.obj("noise~"), loop))
    mode = p.obj("sig~", shape)
    # Off, Env, Tri, Ramp, Square, Random. Off leaves the positions to the knobs.
    return p.expr("if($v1<.5,0,if($v1<1.5,$v2,if($v1<2.5,abs(2*$v3-1)-.5,if($v1<3.5,$v3-.5,"
                  "if($v1<4.5,($v3<.5)-.5,.7*$v4)))))", mode, fall, loop, random, signal=True)


def frame_bus(p, name, position, last):
    """Turn a 0..1 position into two frame base indices and a crossfade.
    last is the table's final frame number as a signal: 15, or 63 for Capture."""
    scaled = p.expr("min($v2,max(0,$v1*$v2))", position, last, signal=True)
    low = p.expr("floor($v1)", scaled, signal=True)
    p.obj(rf"s~ \$0-{name}-lo", p.expr(f"$v1*{STRIDE}+1", low, signal=True))
    p.obj(rf"s~ \$0-{name}-hi", p.expr(f"min($v2,$v1+1)*{STRIDE}+1", low, last, signal=True))
    p.obj(rf"s~ \$0-{name}-x", p.obj("-~", scaled, low))


def reader(p, name, phase):
    """Read the current pair of frames at one phase and crossfade them."""
    spot = p.obj(f"*~ {SIZE}", phase)
    pair = []
    for edge in ("lo", "hi"):
        read = p.obj(r"tabread4~ \$0-wt0", p.obj("+~", spot, p.obj(rf"r~ \$0-{name}-{edge}")))
        p.wire(p.receive("table" + name), read)
        pair.append(read)
    return p.expr("$v1+($v2-$v1)*$v3", *pair, p.obj(rf"r~ \$0-{name}-x"), signal=True)


def voice(index):
    p = Patch(f"voice-{index}")
    event = p.obj("unpack f f", p.obj("inlet"))
    velocity = p.obj("sel 0", (event, 1))
    strike = p.obj("t f b b", p.expr("sqrt($f1/127)", (velocity, 1)))
    hz = p.ramp(p.obj("mtof", p.obj("clip 12 115", p.obj("spigot", event, p.obj("> 0", (event, 1))))), 3)

    a = p.obj("phasor~", hz)
    b = p.obj("phasor~", p.obj("*~", hz, p.obj(r"r~ \$0-ratio")))
    # Phase Reset starts both cycles from zero on every note.
    zero = p.msg(0, p.obj("spigot", (strike, 1), p.receive("Phase")))
    p.wire(zero, a, 1)
    p.wire(zero, b, 1)
    p.wire(p.msg(.13 * index, p.obj("loadbang")), b, 1)
    p.send("struck", (strike, 2))

    wave_b = reader(p, "B", b)
    bent = p.obj("wrap~", p.expr("$v1+.5*$v2*$v3", a, wave_b, p.obj(r"r~ \$0-pm"), signal=True))
    wave_a = reader(p, "A", bent)
    blend = p.expr("$v1+($v2-$v1)*$v3", wave_a, wave_b, p.obj(r"r~ \$0-mix"), signal=True)

    env = p.obj("vline~", p.msg(r"stop \, \$1 \$2", p.obj("pack f f", strike, p.receive("scaled-Attack"))))
    p.wire(p.msg(r"stop \, 0 \$1", p.obj("f 300", velocity, p.receive("scaled-Release"))), env)
    p.obj("outlet~", p.obj("*~", blend, p.obj("*~", env, env)))
    return p


def section(p, radians, damping, turning):
    """One resonant 2-pole low-pass: poles at exp(-w/2Q), angle w*sqrt(1-1/4Q^2)."""
    radius = p.expr("exp(-$v1*$v2)", radians, damping, signal=True)
    angle = p.obj("*~", radians, turning)
    real = p.expr("$v1*cos($v2)", radius, angle, signal=True)
    imaginary = p.expr("$v1*sin($v2)", radius, angle, signal=True)
    makeup = p.expr("((1-$v1)*(1-$v1)+$v2*$v2)/max(.000001,$v2)", real, imaginary, signal=True)
    return real, imaginary, makeup


def audio(p):
    calibrated(p, ("Cutoff", "Cycle", "Attack", "Release"))
    wavetables(p)
    capture(p)

    # Shared buses: positions, mix, phase modulation and the B ratio.
    move = p.obj("*~", animation(p), percent(p, "Depth"))
    for name in "AB":
        last = p.obj(f"sig~ {FRAMES - 1}", p.expr(
            f"if($f1=={CAPTURE},{CAP_FRAMES - 1},{FRAMES - 1})", p.receive("Table" + name)))
        frame_bus(p, name, p.obj("+~", percent(p, "Pos" + name), move), last)
    mixed = p.expr("min(1,max(0,$v1+$v2*$v3))", percent(p, "Mix"), move,
                   p.ramp(p.receive("Target"), 20), signal=True)
    p.obj(r"s~ \$0-mix", mixed)
    p.obj(r"s~ \$0-pm", percent(p, "PM"))
    tune = p.obj("t b f", p.receive("DTune"))
    ratio = p.expr("pow(2,($f1+.005*$f2)/12)", p.receive("TuneB"), (tune, 1))
    p.wire(p.obj("f", tune, p.receive("TuneB")), ratio)
    p.obj(r"s~ \$0-ratio", p.ramp(ratio, 20))
    for name in "AB":
        choose = p.obj(r"makefilename \$0-wt%d", p.receive("Table" + name))
        p.send("table" + name, p.msg(r"set \$1", choose))

    # Four voices, oldest stolen first.
    midi = p.obj("notein")
    allocator = p.obj("poly 4 1", midi, (midi, 1))
    slots = p.obj("route 1 2 3 4", p.obj("pack f f f", allocator, (allocator, 1), (allocator, 2)))
    voices = [p.insert(voice(i), (slots, i)) for i in range(4)]
    center = p.expr(".3*($v1+$v2+$v3+$v4)", *voices, signal=True)
    pan = p.expr(".22*($v1-$v2-.5*$v3+.5*$v4)*$v5", *voices, percent(p, "Spread"), signal=True)

    inverse = p.obj("expr 6.28319/$f1", p.obj("samplerate~", p.obj("loadbang")))
    cutoff = p.obj("line~", p.obj("pack f 25", p.receive("scaled-Cutoff")))
    radians = p.expr("min(2.6,$v1*$f2)", cutoff, inverse, signal=True)
    quality = p.obj("t f f f", p.expr(".6+$f1*.12", p.receive("Reso")))
    real, imaginary, makeup = section(
        p, radians, p.ramp(p.expr("1/(2*$f1)", (quality, 2)), 25),
        p.ramp(p.expr("sqrt(1-1/(4*$f1*$f1))", (quality, 1)), 25))
    trim = p.ramp(p.expr("1/(1+.05*$f1)", quality), 25)

    outputs = []
    for sign in ("+~", "-~"):
        pole = p.obj("cpole~", p.obj(sign, center, pan), None, real, imaginary)
        shaped = p.expr("$v1*$v2*$v3", (pole, 1), makeup, trim, signal=True)
        outputs.append(p.expr(".9*tanh($v1)", p.obj("hip~ 18", shaped), signal=True))
    p.obj("dac~ 1 2", *outputs)
