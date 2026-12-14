// The panel canvas declares controls through list messages wired to
// _torso_param and _torso_action.
export function readPanel(patch) {
  const lines = patch.split(/\r?\n/);
  const start = lines.findIndex(line => /^#N canvas .* (panel|Play-and-Lanes) 0;$/.test(line));
  if (start < 0) throw new Error("This patch has no supported USER control panel.");
  const name = lines[start].split(" ").at(-2);
  const end = lines.findIndex((line, index) => index > start && line.startsWith("#X restore ")
    && line.endsWith(" pd " + name + ";"));
  if (end < 0) throw new Error("This patch has no supported USER control panel.");
  const panel = lines.slice(start + 1, end);
  const elements = panel.filter(line => /^#X (obj|msg|text|floatatom|symbolatom|listbox) /.test(line));
  const groups = { param: new Map(), action: new Map() };
  for (const line of panel) {
    const wire = /^#X connect (\d+) \d+ (\d+) \d+;$/.exec(line);
    if (!wire) continue;
    const destination = /^#X obj \S+ \S+ s _torso_(param|action);$/.exec(elements[Number(wire[2])]);
    if (!destination) continue;
    const declaration = /^#X msg \S+ \S+ (list .+);$/.exec(elements[Number(wire[1])]);
    if (!declaration) continue;
    const group = groups[destination[1]];
    for (const clause of declaration[1].split("\\,")) {
      const part = /^list ([A-Za-z0-9_-]+) (index|min|max|step|unit|states|default) (.+)$/.exec(clause.trim());
      if (!part) continue;
      const [, label, key, value] = part;
      if (!group.has(label)) group.set(label, { label });
      group.get(label)[key] = key === "states" ? value.split(/\s+/) : key === "unit" ? value : Number(value);
    }
  }
  const parameters = sortControls(groups.param, 16);
  const actions = sortControls(groups.action, 8);
  if (!parameters.length && !actions.length) throw new Error("The patch declares no USER controls.");
  return { parameters, actions };
}

function sortControls(group, positions) {
  const indices = new Set();
  const controls = Array.from(group.values(), control => {
    if (control.states) {
      control.min = 0;
      control.max = control.states.length - 1;
      control.step = 1;
    }
    const { index, min, max, step, label } = control;
    if (!Number.isInteger(index) || index < 0 || index >= positions || indices.has(index)
        || !Number.isFinite(min) || !Number.isFinite(max) || max < min || !(step > 0)
        || !Number.isFinite(control.default)) throw new Error("Invalid USER declaration for " + label + ".");
    indices.add(index);
    return control;
  });
  return controls.sort((a, b) => a.index - b.index);
}

export function quantize(control, value) {
  const { min, max, step } = control;
  return Math.min(max, Math.max(min, min + step * Math.round((value - min) / step)));
}
