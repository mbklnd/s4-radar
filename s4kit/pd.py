# SPDX-License-Identifier: GPL-3.0-only

"""Write small, editable vanilla Pd canvases from Python."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Control:
    label: str
    index: int
    default: float
    lo: float = 0
    hi: float = 0
    step: float = 1
    unit: str = ""
    states: tuple = ()

    def fields(self):
        yield "index", (self.index,)
        if self.states:
            yield "states", self.states
        else:
            yield "min", (self.lo,)
            yield "max", (self.hi,)
            yield "step", (self.step,)
            if self.unit:
                yield "unit", (self.unit,)
        yield "default", (self.default,)

    def accepts(self, value):
        return type(value) in (int, float) and self.lo <= value <= self.hi


class Patch:
    """Use a node ID or (node, outlet) as a source. None skips an inlet."""

    def __init__(self, name=None):
        self.name = name
        header = f"{name} 0" if name else "12"
        self.lines = [f"#N canvas 24 36 1220 830 {header};"]
        self.cords = []
        self.count = 0

    def node(self, kind, content, *inputs):
        node = self.count
        self.count += 1
        x = 24 + node // 15 * 240
        y = 28 + node % 15 * 48
        self.lines.append(f"#X {kind} {x} {y} {content};")
        for inlet, source in enumerate(inputs):
            if source is not None:
                self.wire(source, node, inlet)
        return node

    def obj(self, content, *inputs):
        return self.node("obj", content, *inputs)

    def msg(self, content, source=None):
        return self.node("msg", str(content), source)

    def expr(self, formula, *inputs, signal=False):
        formula = formula.replace("$", r"\$").replace(",", r"\,")
        return self.obj(("expr~ " if signal else "expr ") + formula, *inputs)

    def insert(self, canvas, *inputs):
        self.lines.extend(canvas.render().splitlines())
        return self.node("restore", f"pd {canvas.name}", *inputs)

    def wire(self, source, dest, inlet=0):
        node, outlet = source if isinstance(source, tuple) else (source, 0)
        self.cords.append(f"#X connect {node} {outlet} {dest} {inlet};")

    def receive(self, label):
        return self.obj(r"r \$0-" + label)

    def send(self, label, *sources):
        dest = self.obj(r"s \$0-" + label)
        for source in sources:
            self.wire(source, dest)
        return dest

    def ramp(self, value, ms=15):
        return self.obj("line~", self.obj(f"pack f {ms}", value))

    def render(self):
        return "\n".join([*self.lines, *self.cords]) + "\n"


def register(patch, params, actions):
    """Emit declarations and private, stepped DSP values for both knob sides."""
    panel = Patch("panel")
    load = panel.obj("loadbang")
    for controls, channel in ((params, "_torso_param"), (actions, "_torso_action")):
        if not controls:
            continue
        declare = panel.obj("s " + channel)
        for control in controls:
            label = control.label
            fields = (f"list {label} {key} {' '.join(map(str, values))}"
                      for key, values in control.fields())
            panel.wire(panel.msg(r" \, ".join(fields), load), declare)
            if channel == "_torso_param":
                pair = panel.obj("unpack f f", panel.obj(f"r {label}_values"))
                routes = ((pair, label), ((pair, 1), label + "-right"))
            else:
                routes = ((panel.obj(f"r {label}"), label),)
            initial = panel.msg(control.default, load)
            for incoming, dest in routes:
                # Round to the public step relative to its minimum.
                clamp = panel.expr(
                    f"min({control.hi},max({control.lo},"
                    f"{control.lo}+{control.step}*floor(($f1-{control.lo})/{control.step}+0.5)))",
                    incoming,
                )
                panel.wire(initial, clamp)
                panel.send(dest, clamp)
    patch.insert(panel)
