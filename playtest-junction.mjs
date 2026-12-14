import { patternZip, rotatedIndex, upgradePatterns } from "./patterns.mjs";
const voices = [
  ["Kick", "A", 36], ["Snare", "S", 38], ["Closed hat", "D", 42],
  ["Open hat", "F", 46], ["Rim", "G", 37], ["Metal", "H", 51],
];
const telemetry = ["step", "armed", ...voices.map((_, index) => "hit-" + index)];
const receiver = bus => "_junction_browser_" + bus;
const stepsPerBar = 16;
const stepsPerScene = 4 * stepsPerBar;

// Tap the patch's local buses without changing the clock, voices or mix.
export function withJunctionTelemetry(patch) {
  const lines = ["#N canvas 0 0 440 600 browser-monitor 0;"];
  for (const [index, bus] of telemetry.entries()) {
    const y = 30 + 44 * index;
    lines.push("#X obj 20 " + y + " r \\$0-" + bus + ";",
      "#X obj 210 " + y + " s " + receiver(bus) + ";");
  }
  for (const index of telemetry.keys()) {
    lines.push("#X connect " + 2 * index + " 0 " + (2 * index + 1) + " 0;");
  }
  lines.push("#X restore 20 20 pd browser-monitor;");
  return patch.trimEnd() + "\n" + lines.join("\n") + "\n";
}

export function mountJunction({ $, element, scenes, panel, change, audio, status, knobs, values, files }) {
  const performance = $("junction-performance");
  const editing = $("junction-editing");
  const cursors = voices.map((_, i) => {
    const cursor = element("span", "lane-cursor");
    cursor.style.top = (43 + 43 * i) / 3.15 + "%";
    $("junction-playhead").append(cursor);
    return cursor;
  });
  const playhead = $("junction-playhead");
  const position = $("junction-position");
  const chain = $("junction-chain");
  const padList = $("junction-pads");
  const actionList = $("action-controls");
  let host;
  let running = false;
  let sceneIndex = 0;
  let chainFromBar = 0;
  let currentStep = -1;
  let queued = false;

  $("playtest-layout").dataset.layout = "junction";
  $("junction-transport").prepend($("playtest-transport"));
  $("junction-transport").append($("playtest-volume"));
  performance.append(actionList);
  editing.append($("plugin-editing"));
  $("junction-scenes").hidden = false;
  performance.hidden = false;
  editing.hidden = false;
  $("reset-panel").textContent = "Reset scene";

  const storageKey = "s4-junction-euclid-patterns-v2";
  const patterns = structuredClone(scenes);
  const valid = (items, controls) => Array.isArray(items) && items.length === controls.length &&
    controls.every(c => Number.isInteger(items[c.index]) && items[c.index] >= c.min && items[c.index] <= c.max &&
      (items[c.index] - c.min) % c.step === 0);
  try {
    const saved = JSON.parse(sessionStorage.getItem(storageKey)) ??
      upgradePatterns(JSON.parse(sessionStorage.getItem("s4-junction-euclid-patterns-v1")));
    if (Array.isArray(saved) && saved.length === scenes.length && saved.every(row =>
      row && valid(row.values, panel.parameters) && valid(row.actions, panel.actions) &&
      row.actions[0] === 0)) {
      saved.forEach(({ values, actions }, i) => Object.assign(patterns[i], { values, actions }));
    }
  } catch { /* Session storage is optional. In-memory edits still work. */ }

  let loading = false;
  function showScene(index) {
    sceneIndex = index;
    const scene = patterns[index];
    loading = true;
    for (const control of panel.parameters) change(control, scene.values[control.index]);
    for (const control of panel.actions.slice(1)) change(control, scene.actions[control.index], true);
    loading = false;
    updateScene();
    updateCursors();
  }

  function updateScene() {
    if (loading) return;
    const current = patterns[sceneIndex];
    current.values = panel.parameters.map(c => values.get(c));
    current.actions = panel.actions.map(c => c.index === 0 ? 0 : values.get(c));
    try { sessionStorage.setItem(storageKey, JSON.stringify(patterns)); } catch { /* Tab memory only. */ }
    sceneButtons.forEach((button, index) => {
      const scene = patterns[index], original = scenes[index];
      const edited = scene.values.some((v, i) => v !== original.values[i])
        || scene.actions.some((v, i) => v !== original.actions[i]);
      button.setAttribute("aria-pressed", String(index === sceneIndex));
      button.querySelector(".junction-scene-hint").textContent = edited ? "Edited in this tab" : original.hint;
      if (index === sceneIndex) $("reset-panel").disabled = !edited;
    });
  }

  const download = $("export-patterns");
  download.addEventListener("click", async () => {
    download.disabled = true;
    const edits = structuredClone(patterns);
    const selected = sceneIndex;
    try {
      const response = await fetch("./assets/drum-project.json");
      if (!response.ok) throw Error("Could not load the S4 project template.");
      const archive = patternZip(await response.json(), files, edits, selected);
      const link = document.createElement("a");
      link.download = "JUNCTION-PATTERNS.zip";
      link.href = URL.createObjectURL(archive);
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      download.disabled = false;
    }
  });

  // Match the row centers and 42-pixel step pitch of the 960 × 315 shader.
  const screen = $("plugin-screen");
  let drag;
  screen.addEventListener("pointerdown", event => {
    if (event.button !== 0) return;
    const bounds = screen.getBoundingClientRect();
    const row = Math.floor(((event.clientY - bounds.top) * 315 / bounds.height - 42) / 43);
    if (row < 0 || row > 5) return;
    const control = panel.parameters[8 + row];
    drag = { control, row, start: event.clientX, initial: values.get(control), step: bounds.width * 42 / 960, id: event.pointerId };
    screen.setPointerCapture(event.pointerId);
  });
  screen.addEventListener("pointermove", event => {
    if (drag?.id !== event.pointerId) return;
    const movement = Math.round((event.clientX - drag.start) / drag.step);
    const next = rotatedIndex(drag.row, drag.initial, movement);
    if (next !== values.get(drag.control)) change(drag.control, next);
  });
  screen.addEventListener("lostpointercapture", () => { drag = null; });

  function restartChain() {
    chainFromBar = Math.ceil((currentStep + 1) / stepsPerBar) * stepsPerBar;
  }

  const sceneButtons = scenes.map(({ name, hint }, index) => {
    const button = element("button", "junction-scene");
    button.type = "button";
    button.append(element("span", "junction-scene-name", name), element("span", "junction-scene-hint", hint));
    button.addEventListener("click", () => {
      showScene(index);
      restartChain();
    });
    return button;
  });
  $("junction-scene-list").append(...sceneButtons);
  chain.addEventListener("change", restartChain);

  const pads = voices.map(([name, key, pitch]) => {
    const pad = element("button", "junction-pad");
    pad.type = "button";
    pad.setAttribute("aria-label", name);
    pad.setAttribute("aria-keyshortcuts", key);
    pad.append(element("span", "junction-pad-name", name), element("kbd", "", key));
    pad.addEventListener("click", () => strike(pitch));
    return pad;
  });
  padList.append(...pads);

  async function strike(pitch, velocity = 112) {
    try {
      const instrument = await audio();
      instrument.note(pitch, velocity);
      instrument.note(pitch, 0);
      if (!running) status.textContent = "";
    } catch (error) {
      status.textContent = error.message;
    }
  }

  window.addEventListener("keydown", event => {
    if (event.repeat || event.altKey || event.metaKey || event.ctrlKey
        || event.target.closest?.("input, select, textarea, [contenteditable]")) return;
    const voice = voices.find(([, key]) => event.code === "Key" + key);
    if (voice) {
      event.preventDefault();
      strike(voice[2]);
    }
  });

  const fill = actionList.querySelector(".panel-action");
  const state = fill.querySelector(".action-state");
  fill.removeAttribute("aria-pressed");
  function showFill(active, reset = false) {
    if (active || reset) queued = false;
    fill.disabled = queued;
    fill.dataset.active = String(active || queued);
    state.textContent = !running ? "Tap kick" : queued ? "Queued" : active ? "Playing" : "Next beat";
  }
  fill.addEventListener("click", () => {
    // On first audio activation the Pd patch ignores action changes for
    // 250 ms. A note previews the same kick at the stopped tap velocity.
    if (!running) return strike(36, 94);
    queued = true;
    showFill(false);
  });
  showFill(false);

  function updateCursors() {
    playhead.hidden = !running || currentStep < 0 || $("plugin-screen").hidden;
    cursors.forEach((cursor, i) => {
      const key = knobs[[6, 7, 14][Math.floor(i / 2)]];
      const length = key < 16 ? 16 - key : key < 31 ? (i % 2 ? 31 - key : 16) : (i % 2 ? 16 : 46 - key);
      cursor.style.left = (171 + currentStep % length * 42) / 9.6 + "%";
    });
  }

  function readStep(step) {
    if (!running || step < 0) return;
    if (step < currentStep) chainFromBar = 0;
    currentStep = step;
    const cell = step % stepsPerBar;
    const bar = Math.floor(step / stepsPerBar) % 4 + 1;
    position.textContent = "BAR " + bar + " · BEAT " + (Math.floor(cell / 4) + 1);
    updateCursors();
    if (chain.checked && step - chainFromBar >= stepsPerScene - 1) {
      // At the last step, prepare the next scene before the downbeat.
      showScene((sceneIndex + 1) % scenes.length);
      restartChain();
    }
  }

  function setPlaying(next) {
    running = next;
    currentStep = -1;
    chainFromBar = 0;
    playhead.hidden = true;
    position.textContent = "";
    showFill(false, true);
  }

  showScene(0);
  return {
    setPlaying, updateScene, updateCursors,
    reset() { patterns[sceneIndex] = structuredClone(scenes[sceneIndex]); showScene(sceneIndex); },
    connect(instrument) {
      host = instrument;
      host.watchFloat(receiver("step"), readStep);
      host.watchFloat(receiver("armed"), active => showFill(running && active > 0));
      pads.forEach((pad, index) => {
        let flash;
        host.watchFloat(receiver("hit-" + index), () => {
          pad.dataset.hit = "true";
          clearTimeout(flash);
          flash = setTimeout(() => { pad.dataset.hit = "false"; }, 95);
        });
      });
    },
  };
}
