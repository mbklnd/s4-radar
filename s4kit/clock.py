# SPDX-License-Identifier: GPL-3.0-only

"""Measure quarter-note WAVE on Beat with a saved integer BPM fallback."""

from .pd import Patch


def clock(patch, bpm):
    monitor = Patch("project-clock")
    playing = monitor.obj("change 0", monitor.obj("!= 0", monitor.obj(
        "route playing", monitor.obj("list trim", monitor.obj("r _playhead")))))
    monitor.send("playing", playing)

    manual = monitor.obj(f"f {bpm}")
    show_manual = monitor.obj("spigot 1", manual)
    tempo = monitor.send("tempo", show_manual)
    received = monitor.obj("t f f", monitor.receive("BPM"))
    monitor.wire((received, 1), manual, 1)
    monitor.wire(received, show_manual)
    monitor.wire(monitor.obj("loadbang"), manual)

    beat = monitor.obj("> 49", monitor.receive("Beat"))
    edge = monitor.obj("sel 1", monitor.obj("change 0", beat))
    live = monitor.obj("spigot 0", edge, playing)
    order = monitor.obj("t b b b b", live)
    interval = monitor.obj("timer")
    measured = monitor.obj("spigot 0", interval)
    monitor.wire((order, 3), interval, 1)
    monitor.wire((order, 2), interval)
    monitor.wire(monitor.msg(1, (order, 1)), measured, 1)

    short = monitor.obj("moses 205", measured)
    valid = monitor.obj("moses 2526", (short, 1))
    lock = monitor.obj("t f b", monitor.expr("min(284,max(24,floor(60000/$f1+0.5)))", valid))
    monitor.wire(monitor.msg(0, (lock, 1)), show_manual, 1)
    monitor.wire(lock, tempo)

    timeout = monitor.obj("delay 2650", order)
    monitor.wire(monitor.msg("stop", monitor.obj("sel 0", playing)), timeout)
    reset = monitor.obj("t b b b", timeout)
    monitor.wire(monitor.obj("t b", playing), reset)
    monitor.wire(monitor.msg(0, (reset, 2)), measured, 1)
    monitor.wire(monitor.msg(1, (reset, 1)), show_manual, 1)
    monitor.wire(reset, manual)
    patch.insert(monitor)
