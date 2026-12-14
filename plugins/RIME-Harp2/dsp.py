# SPDX-License-Identifier: GPL-3.0-only
"""RIME. A six-band envelope memory drives a bank of tuned, staggered strings."""
from s4kit.pd import Patch
from performance import calibrated, cutoff

# Bass, low mids, body, presence, attack and air. The higher bands get
# more sensitivity so even a soft hi-hat can play the top string.
BANDS = ((77, 4.6), (191, 6.2), (465, 7.5), (1130, 9.5), (2820, 12), (6900, 16))
CHORDS = (
    (-12, 0, 7, 12, 19, 24),
    (-12, 0, 7, 10, 15, 26),
    (-12, 0, 7, 11, 16, 26),
    (-12, -7, -2, 3, 8, 13),
    (-12, 0, 2, 7, 14, 19),
    (-12, 0, 2, 3, 7, 10),
    (-12, 0, 12, 24, 36, 48),
)


def pct(p, name, ms=25):
    return p.ramp(p.obj("* .01", p.receive(name)), ms)


def analysis(index):
    p = Patch(f"listen-{index}")
    center, sensitivity = BANDS[index]
    band = p.expr(f"min(14100,{center}*pow(2,($f1-50)/50))", p.receive("Listen"))
    adc = p.obj("adc~ 1 2")
    levels = []
    for channel in range(2):
        filtered = p.obj(f"bp~ {center} 1.65", (adc, channel), band)
        levels.append(p.obj("dbtorms", p.obj("env~ 512 256", filtered)))
    # Track the louder side without phase cancellation. One channel can
    # arrive a control block earlier than the other.
    frame = p.expr(f"min(1.25,max(0,{sensitivity}*max($f1,$f2)-.000037*$f3*$f3))",
                   *levels, p.receive("Floor"))
    pair = p.obj("t f f", frame)
    floor = p.expr(".937*$f2+.063*$f1")
    p.wire(floor, floor, 1)
    p.wire(pair, floor)
    detail = p.expr("min(1.1,$f1*(1-.009*$f3)+max(0,$f1-$f2)*.016*$f3)",
                    (pair, 1), floor, p.receive("Edge"))
    # -40 dB in Fall ms. Latch the six independent envelopes on Hold.
    decay = p.expr("exp(-4605.17*256/(max(8000,$f2)*max(28,$f1)))", p.receive("scaled-Fall"))
    rate = p.obj("samplerate~", p.obj("loadbang"))
    p.wire(rate, decay, 1)
    p.wire(p.obj("t b", rate), decay)
    energy = p.expr("max($f1,$f2*$f3)", detail, None, decay)
    p.wire(energy, energy, 1)
    live = p.obj("spigot 1", energy, p.obj("== 0", p.receive("Hold")))
    p.obj(r"array set \$0-ice", live, p.msg(index, p.obj("loadbang")))
    return p


def envelope(p, index):
    # Continuous circular interpolation between neighboring analysis bins.
    # Changes to Rotate or Invert also work on a frozen spectrum.
    position = p.expr(f"fmod(if($f3,{5-index},{index})+.05*$f2,6)",
                      p.receive("scan"), p.receive("Rotate"), p.receive("Invert"))
    order = p.obj("t f f f", position)
    left = p.obj(r"tabread \$0-ice", order)
    right = p.obj(r"tabread \$0-ice", p.expr("(int($f1)+1)%6", (order, 1)))
    mix = p.expr("$f1+($f2-$f1)*($f3-int($f3))", left, right, (order, 2))
    signal = p.ramp(mix, 6)
    smooth = p.obj("lop~ 50", signal, p.expr("350/max(1,$f1)", p.receive("scaled-Swell")))
    if index == 0:
        return smooth
    line = r"\$0-stage" + str(index)
    p.obj(f"delwrite~ {line} 920", smooth)
    delay = p.ramp(p.expr(f"2+{index}*$f1", p.receive("scaled-Cascade")), 45)
    return p.obj("vd~ " + line, delay)


def string(index):
    p = Patch(f"string-{index}")
    strength = envelope(p, index)
    root = p.receive("fundamental")
    degree = p.obj(r"tabread \$0-intervals", p.expr(f"6*$f1+{index}", p.receive("Chord")))
    # Either the key, chord or octave can change while a sound is held.
    pitch = p.expr("min(102,$f1+$f2+12*$f3)", root)
    for inlet, control in ((1, degree), (2, p.receive("Lift"))):
        ordered = p.obj("t b f", control)
        p.wire((ordered, 1), pitch, inlet)
        p.wire(ordered, pitch)
    hz = p.ramp(p.obj("mtof", pitch), 32)
    drift = p.obj("osc~ " + str((.079, .107, .117, .147, .169, .199)[index]))
    drift_depth = pct(p, "Drift")
    frequency = p.expr("$v1*(1+.007*$v2*$v3)", hz, drift, drift_depth, signal=True)
    phase = p.obj("phasor~", frequency)
    # A growing, slightly stretched partial and a counter-moving octave
    # cross the main string at different speeds on each of the six courses.
    glass = pct(p, "Glass")
    partial = p.obj("osc~", p.obj("*~ " + str((2.003, 3.011, 2.996, 4.018, 3.986, 5.009)[index]), frequency))
    bow = p.obj("cos~", p.expr("$v1+$v2*$v3*(.048+.16*$v4)", phase, partial, glass, strength, signal=True))
    octave = p.obj("cos~", p.expr("2*$v1+.21*$v2*$v3", phase, drift, drift_depth, signal=True))
    tone = p.expr("($v1*(1-.44*$v4)+$v4*(.31*$v2+.39*$v3))*$v5",
                  bow, octave, partial, glass, strength, signal=True)
    p.obj("outlet~", tone)
    return p


def audio(p):
    calibrated(p, __file__)
    p.obj(r"array define \$0-ice 6")
    p.obj(r"array define -k \$0-intervals 42")
    p.lines.append("#A 0 " + " ".join(str(interval) for chord in CHORDS for interval in chord) + ";")
    for index in range(6):
        p.insert(analysis(index))
    # Sample envelopes at control rate. The six strings read from one shared frame.
    scan = p.obj("metro 6", p.msg(1, p.obj("loadbang")))
    p.send("scan", p.msg(0, scan))
    midi = p.obj("notein")
    key = p.obj("spigot", midi, p.obj("> 0", (midi, 1)))
    p.send("fundamental", p.receive("Root"), p.obj("clip 24 84", key))
    strings = [p.insert(string(i)) for i in range(6)]
    mid = p.expr("($v1+$v2+.95*$v3+.92*$v4+.85*$v5+.82*$v6)*.32", *strings, signal=True)
    side = p.expr("(-.12*$v1+.50*$v2-.76*$v3+.91*$v4+.71*$v5-.94*$v6)*.30*$v7",
                  *strings, pct(p, "Width"), signal=True)
    gain = p.ramp(p.expr(".0014*$f1+.000157*$f1*$f1", p.receive("Gain")))
    fog = pct(p, "Mist", 70)
    wet_enable = p.ramp(p.obj("== 0", p.receive("Bypass")), 14)
    tone = cutoff(p)
    inputs = p.obj("adc~ 1 2")
    # Orthogonal crossfeed, filtered and bounded inside the feedback path.
    taps = [p.obj(r"delread~ \$0-hazeL 107"), p.obj(r"delread~ \$0-hazeR 151")]
    outputs = []
    for i, channel in enumerate("LR"):
        image = p.obj("-~" if i else "+~", mid, side)
        diffused = p.obj("lop~ 3800", p.obj("hip~ 129", p.obj("-~" if i else "+~", *taps)))
        write = p.expr("tanh(.91*$v1+(.19+.44*$v3)*$v2)", image, diffused, fog, signal=True)
        p.obj(r"delwrite~ \$0-haze" + channel + " 206", write)
        blend = p.expr("($v1+.80*$v2*$v3)*$v4", image, taps[i], fog, gain, signal=True)
        wet = p.expr(".89*tanh($v1)", p.obj("lop~ 5800", blend, tone), signal=True)
        dry = pct(p, "Dry" if i == 0 else "Dry-right")
        amount = p.expr("(1-$v1)*$v2", dry, wet_enable, signal=True)
        outputs.append(p.expr("if($v3<=0,$v1,$v1+($v2-$v1)*$v3)", (inputs, i), wet, amount, signal=True))
    p.obj("dac~ 1 2", *outputs)
