# SPDX-License-Identifier: GPL-3.0-only
"""KNOT. Wound phase pairs, four independent envelopes and an eight-bar player."""
from performance import clock, calibrated, cutoff
from s4kit.pd import Patch

# Lilt is written in sixteenths. A low note opens each bar, then the
# treble enters early or late against it. Pitches are semitones from Root.
# The third beat in bar 8 resolves the tune, leaving room for the echo.
LILT = (
    ((0, -12), (3, 7), (5, 10), (7, 12), (11, 19), (14, 15)),
    ((0, -7),  (3, 12), (6, 10), (9, 5), (12, 7)),
    ((0, -2),  (3, 7), (5, 10), (7, 12), (10, 14), (13, 17), (15, 14)),
    ((0, -9),  (4, 12), (7, 7), (10, 3)),
    ((0, -4),  (3, 10), (5, 12), (7, 15), (11, 22), (14, 19)),
    ((0, -7),  (2, 17), (5, 15), (7, 12), (10, 10), (13, 5)),
    ((0, -5),  (3, 7), (5, 10), (7, 14), (9, 19), (12, 17), (14, 14)),
    ((0, -12), (3, 7), (6, 15), (8, 12)),
)

# The three variations take their bass from Lilt and pick from these
# open upper voicings. Every pitch fits the player's minor scale map.
VOICINGS = (
    (0, 3, 7, 12, 15, 19), (0, 5, 10, 12, 17, 22),
    (2, 5, 7, 10, 14, 17), (0, 3, 7, 12, 15, 19),
    (0, 3, 8, 10, 15, 22), (0, 5, 8, 12, 17, 20),
    (2, 5, 7, 12, 14, 19), (0, 3, 7, 12, 15, 19),
)


def phrase(figure, bar):
    lead = LILT[bar]
    bass = lead[0][1]
    v = VOICINGS[bar]
    if figure == 0:
        return lead
    if figure == 1:  # Chase. Offset the second answer by one step every other bar.
        late = bar % 2
        return ((0, bass), (2, v[2]), (5, v[4]), (6, v[3]),
                (9 + late, bass + 12), (11 + late, v[1]), (14, v[3]))
    if figure == 2:  # Glass. Two rising rolls, then a distant reply.
        return ((0, bass), (1, v[1]), (2, v[3]), (6, v[2]),
                (7, v[4]), (8, v[5]), (13, v[3]))
    # Motor. Short octave kicks, with a turnaround every second bar.
    return ((0, bass), (3, bass + 12), (6, bass), (8, v[0]),
            (11, bass), (13, bass + 12), (15, v[1] if bar % 2 else v[2]))


def sequence_tables():
    pitches, accents, thresholds = [], [], []
    for figure in range(4):
        for bar, voicing in enumerate(VOICINGS):
            line = phrase(figure, bar)
            # Density introduces the main beats first, then the pickup
            # and the quieter answers. The complete hook is in at 50.
            events = {step: (note, velocity, density) for (step, note), velocity, density in zip(
                line, (105, 85, 71, 98, 89, 69, 74), (0, 22, 42, 12, 32, 38, 48))}
            for step in range(16):
                fill = voicing[(step * 5 + bar + figure) % len(voicing)]
                weight = 54 + (step * 23 + bar * 11 + figure * 7) % 47
                note, velocity, threshold = events.get(step, (fill, 54 + (step + bar) % 12, weight))
                if bar == 7 and step > (8 if figure == 0 else 13):
                    threshold = 101
                pitches.append(note)
                accents.append(velocity)
                thresholds.append(threshold)
    return pitches, accents, thresholds


def table(p, name, data, index):
    key = r"\$0-" + name
    p.obj(f"array define -k {key} {len(data)}")
    for start in range(0, len(data), 48):
        row = " ".join(map(str, data[start:start + 48]))
        p.lines.append(f"#A {start} {row};")
    return p.obj("tabread " + key, index)


def player(main):
    p = Patch("player")
    playing = p.receive("playing")
    run = p.expr("$f1 && $f2", playing)
    mode = p.obj("t b f", p.receive("Mode"))
    p.wire((mode, 1), run, 1)
    p.wire(mode, run)
    change = p.obj("change 0", run)
    start = p.obj("t f f b", change)
    p.send("run", (start, 1))
    p.send("silence", (start, 2))

    # Manual playing and transposition share the same MIDI input.
    midi = p.obj("notein")
    pair = p.obj("pack f f", midi, (midi, 1))
    p.send("notes", p.obj("spigot 1", pair, p.obj("== 0", p.receive("run"))))
    key = p.obj("spigot", midi, p.obj("> 0", (midi, 1)))
    tonic = p.obj("spigot", key, p.receive("run"))
    p.send("tonic", p.receive("Root"), tonic)

    duration = p.receive("sixteenth-ms")
    ticks = p.obj("spigot", p.receive("tick"), p.receive("run"))
    index = p.obj("mod 128", ticks)
    p.send("step", index)
    # Reverse each bar around its downbeat, keeping the chord progression intact.
    slot = p.expr("128*$f2+if($f3,int($f1/16)*16+(16-int($f1)%16)%16,$f1)",
                  index, p.receive("Figure"), p.receive("Reverse"))
    order = p.obj("t f f f f", slot)
    notes, accents, thresholds = sequence_tables()
    threshold = table(p, "weight", thresholds, (order, 3))
    gate = p.expr("$f1<=$f2", threshold, p.receive("Density"))
    velocity = table(p, "accent", accents, (order, 2))
    # Sustain Lilt's final resolution for its two-beat rest. Other accents
    # keep the same articulation when the performer changes Figure.
    length = p.expr("$f2*$f3*.01*if($f1==120,6,if(int($f1)%16==0,3,if(int($f1)%16==7,2,1.2)))",
                    (order, 1), duration, p.receive("scaled-Gate"))
    raw = table(p, "pitch", notes, order)
    # Map scale degrees, retaining the original register and rhythm.
    degree = p.expr("(int($f1)+36)%12", raw)
    pitch = p.expr("$f1+if($f3==1,$f2==8,if($f3==2,($f2==3)||($f2==8)||($f2==10),"
                   "if($f3==3,($f2==2)-($f2==8),0)))", raw, degree, p.receive("Scale"))
    note = p.expr("min(96,max(23,$f1+$f2))", p.obj("spigot", pitch, gate), p.receive("tonic"))
    play = p.obj("makenote 96 140", note, velocity, length)
    p.wire(p.msg("stop", p.receive("silence")), play)
    p.send("notes", p.obj("pack f f", play, (play, 1)))
    main.insert(p)


def percent(p, label, ms=22):
    return p.ramp(p.obj("* .01", p.receive(label)), ms)


def voice(index):
    p = Patch(f"orbit-{index}")
    event = p.obj("unpack f f", p.obj("inlet"))
    velocity = p.obj("sel 0", (event, 1))
    attack = p.expr("sqrt($f1/127)", (velocity, 1))
    pitch = p.obj("spigot", event, p.obj("> 0", (event, 1)))
    p.send(f"voice{index}", pitch)
    hz = p.ramp(p.obj("mtof", p.obj("clip 18 106", pitch)), 3)
    fundamental = p.obj("*~", hz, p.ramp(p.obj("+ 1", p.receive("Lift")), 40))
    # Wind a second phase around the first. The two radii deform each
    # other before projection, so moving Twist also changes the Fold spectrum.
    ratio = p.expr("if($f1<1,1,if($f1<2,2,if($f1<3,3,if($f1<4,1.5,if($f1<5,1.41421356,5.013)))))",
                   p.receive("Path"))
    track = p.obj("phasor~", fundamental)
    winding = p.obj("phasor~", p.obj("*~", fundamental, p.ramp(ratio, 18)))
    orbit = percent(p, "Orbit")
    rate = p.expr(f"{.037 + .011 * index}+.000037*$f1*$f1", p.receive("Orbit"))
    drift = p.obj("osc~", rate)
    p.wire(p.msg(index * .213, p.obj("loadbang")), drift, 1)
    turn = p.obj("*~", orbit, drift)
    rim = p.obj("cos~", p.expr("2*$v1+.18*$v2", track, turn, signal=True))
    bent = p.obj("cos~", p.expr("$v1+.34*$v2*$v3+.24*$v4", winding, rim,
                                percent(p, "Twist"), turn, signal=True))

    pluck = percent(p, "Pluck")
    impulse = p.obj("vline~", p.msg(r"stop \, 1 3 \, 0 195 3", attack))
    depth = p.expr(".43*$v1+.31*$v2*$v3", percent(p, "Fold"), pluck, impulse, signal=True)
    primary = p.obj("cos~", track)
    folded = p.obj("cos~", p.expr("$v1+$v2*$v3", track, bent, depth, signal=True))
    counter = p.obj("cos~", p.expr("$v1-$v2*$v3+.17*$v4", track, bent, depth, turn, signal=True))
    bass = p.obj("osc~", p.obj("*~ .5", fundamental))
    body = p.expr("(.51*$v1+.21*$v2+.28*$v3)*(1-.36*$v5)+.58*$v4*$v5",
                  folded, counter, primary, bass, percent(p, "Sub"), signal=True)
    # Velocity, attack and release are independent on every allocated note.
    strike = p.obj("t f f", attack)
    sustain = p.expr("$f1*(1-.0096*$f2)", (strike, 1), p.receive("Pluck"))
    pack = p.obj("pack f f f f", strike, p.receive("scaled-Rise"), sustain,
                 p.expr("55+.38*$f1", p.receive("scaled-Tail")))
    env = p.obj("vline~", p.msg(r"stop \, \$1 \$2 \, \$3 \$4 \$2", pack))
    off = p.obj("f 500", velocity, p.receive("scaled-Tail"))
    p.wire(p.msg(r"stop \, 0 \$1", off), env)
    p.wire(p.msg(r"stop \, 0 28", p.receive("silence")), env)
    p.obj("outlet~", p.obj("*~", body, env))
    return p


def audio(p):
    calibrated(p, __file__)
    clock(p)
    player(p)
    inputs = p.obj("unpack f f", p.receive("notes"))
    allocator = p.obj("poly 4 1", inputs, (inputs, 1))
    p.wire(p.msg("clear", p.receive("silence")), allocator)
    chord = p.obj("pack f f f", allocator, (allocator, 1), (allocator, 2))
    slots = p.obj("route 1 2 3 4", chord)
    voices = [p.insert(voice(i), (slots, i)) for i in range(4)]
    center = p.expr(".33*($v1+$v2+$v3+$v4)", *voices, signal=True)
    pan = p.expr(".235*($v1-$v2-.48*$v3+.48*$v4)*$v5", *voices, percent(p, "Spread"), signal=True)
    tone = cutoff(p)
    halo = p.ramp(p.receive("Halo"), 80)
    taps = [p.obj(r"delread~ \$0-airL 173"), p.obj(r"delread~ \$0-airR 239")]
    outputs = []
    for i, channel in enumerate("LR"):
        source = p.obj("hip~ 23", p.obj("lop~ 6500", p.obj("-~" if i else "+~", center, pan), tone))
        memory = p.obj("lop~ 3200", p.obj("hip~ 160", taps[1 - i]))
        write = p.expr("tanh($v1+.57*$v2)*$v3", source, memory, halo, signal=True)
        p.obj(r"delwrite~ \$0-air" + channel + " 300", write)
        outputs.append(p.expr(".86*tanh(1.42*($v1+.44*$v2*$v3))", source, taps[i], halo, signal=True))
    p.obj("dac~ 1 2", *outputs)
