# SPDX-License-Identifier: GPL-3.0-only
"""Clock routing and musical knob scales shared by the library devices."""
import json
from pathlib import Path
from s4kit.pd import Patch


def calibrated(parent, source):
    # The S4 stores the choice index. The same list of visible labels supplies
    # the DSP lookup, so e.g. a displayed 136ms really means 136 milliseconds.
    p = Patch("knob-curves")
    for control in json.loads(Path(source).with_name("device.json").read_bytes())["params"]:
        name = control["label"]
        if name not in ("Rise", "Tail", "Gate", "Cutoff", "Fall", "Swell", "Cascade"):
            continue
        values = [int(s.rstrip("msHz%")) for s in control["states"]]
        key = r"\$0-scale-" + name
        p.obj(f"array define -k {key} {len(values)}")
        p.lines.append("#A 0 " + " ".join(map(str, values)) + ";")
        p.send("scaled-" + name, p.obj("tabread " + key, p.receive(name)))
    parent.insert(p)


def cutoff(p):
    # Keep the whole sweep under lop~'s unity coefficient at 48 kHz.
    return p.obj("line 0 2", p.obj("pack f 18", p.receive("scaled-Cutoff")))


def clock(parent):
    """One rising quarter-note WAVE edge triggers exactly four grid positions."""
    p = Patch("project-clock")
    play = p.obj("change 0", p.obj("!= 0", p.obj("route playing", p.obj("list trim", p.obj("r _playhead")))))
    p.send("playing", play)
    # A high clock at Play counts as an edge. Duplicate play or clock frames
    # have no effect. Stop cancels the three remaining subdivisions.
    edge = p.obj("change 0", p.obj("> 49", p.receive("Clock")))
    run = p.obj("t f f", play)
    high = p.obj("f 0", p.obj("t b", run), edge)
    pulse = p.obj("spigot 0", p.obj("sel 1", high), (run, 1))
    p.wire(p.obj("sel 1", edge), pulse)
    stop = p.obj("sel 0", play)
    # The first quarter uses the supplied project's 120 BPM subdivision.
    # Subsequent intervals are measured directly, including fractional tempo.
    order = p.obj("t b b b b", pulse)
    elapsed = p.obj("timer")
    p.wire((order, 3), elapsed, 1)
    p.wire((order, 2), elapsed)
    measured = p.obj("spigot 0", elapsed)
    p.wire(p.msg(1, (order, 1)), measured, 1)
    p.wire(p.msg(0, stop), measured, 1)
    valid = p.obj("moses 2530", (p.obj("moses 203", measured), 1))
    interval = p.obj("* .25", valid)
    p.send("sixteenth-ms", interval, p.msg(125, p.obj("loadbang")))
    p.send("tempo", p.expr("15000/max(1,$f1)", p.receive("sixteenth-ms")))
    beat = p.obj("f 0", order)
    p.wire(p.obj("mod 1000000", p.obj("+ 1", beat)), beat, 1)
    p.wire(p.msg(0, stop), beat, 1)
    begin = p.obj("t b f", p.obj("* 4", beat))
    position = p.obj("f 0", None, (begin, 1))
    timer = p.obj("metro 125", p.msg(1, begin), p.receive("sixteenth-ms"))
    p.wire(timer, position)
    p.wire(p.msg(0, stop), timer)
    p.wire(p.obj("+ 1", position), position, 1)
    p.wire(p.msg(0, p.obj("sel 3", p.obj("mod 4", position))), timer)
    p.send("tick", position)
    parent.insert(p)
