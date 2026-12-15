# SPDX-License-Identifier: GPL-3.0-only
"""Knob panel for plug-ins that must sound right when picked fresh on the S-4.

The S-4 does not send a knob's declared default. A plug-in picked from the
browser gets every knob at its minimum, and one restored after a restart gets 0
(measured in oneslywriter/s4tools, device/user-plugins, "Starting values").
A project that stores the values sends them as stored.

So for the first WINDOW ms after load, a knob value that arrives at its minimum
or at 0 is taken to mean "not set" and the declared default is kept. Any other
value applies at once. After the window every value passes through, so turning
a knob to its minimum by hand works as usual.

Consequences to design for:
  * a stored value exactly at the minimum (or 0) comes back as the default, so
    give a knob a default equal to its minimum wherever the minimum is a setting
    someone would save on purpose;
  * buttons arrive as 0 when not set, so state 0 must be the default state.
"""
from s4kit.pd import Patch

WINDOW = 250


def register(patch, params, actions):
    panel = Patch("panel")
    load = panel.obj("loadbang")
    live = panel.obj(r"s \$0-live", panel.msg(1, panel.obj(f"delay {WINDOW}", load)))
    for controls, channel in ((params, "_torso_param"), (actions, "_torso_action")):
        if not controls:
            continue
        declare = panel.obj("s " + channel)
        for control in controls:
            label = control.label
            fields = (f"list {label} {key} {' '.join(map(str, values))}"
                      for key, values in control.fields())
            panel.wire(panel.msg(r" \, ".join(fields), load), declare)
            lo, hi, step, default = control.lo, control.hi, control.step, control.default
            snapped = f"min({hi},max({lo},{lo}+{step}*floor(($f1-{lo})/{step}+0.5)))"
            if channel == "_torso_param":
                pair = panel.obj("unpack f f", panel.obj(f"r {label}_values"))
                routes = ((pair, label), ((pair, 1), label + "-right"))
                # $f2 is 0 inside the starting window and 1 after it.
                formula = f"if(($f2==0)&&(($f1<={lo})||($f1==0)),{default},{snapped})"
            else:
                assert default == 0, f"{label}: a button's default must be its first state."
                routes = ((panel.obj(f"r {label}"), label),)
                formula = snapped
            initial = panel.msg(default, load)
            for incoming, dest in routes:
                value = panel.expr(formula, incoming)
                if channel == "_torso_param":
                    panel.wire(panel.obj(r"r \$0-live"), value, 1)
                panel.wire(initial, value)
                panel.send(dest, value)
    del live
    patch.insert(panel)
