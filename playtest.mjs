import { currentStem } from "./catalog-links.mjs";
import { explainControl, pageTips, withQuarterWave } from "./controls.mjs";
import { fetchBundleFiles } from "./installer.mjs";
import { makeAudioHost } from "./playtest-audio.mjs";
import { quantize, readPanel } from "./playtest-panel.mjs";
import { createScreen } from "./playtest-screen.mjs";
import { mountJunction, withJunctionTelemetry } from "./playtest-junction.mjs";

const $ = id => document.getElementById(id);
const status = $("playtest-status");
const player = $("playtest-transport");
const volume = $("monitor-level");
const knobs = new Float32Array(16);
const shapes = ["△", "□", "⬡", "○"];
const values = new Map();
const painters = new Map();
let bundle, panel, engine, starting, junction;
let playing = false;
let playbackRequest = 0;
let effect = false;
let holdButton;
let updatePreset;
let currentDevice;
const actionNamed = name => panel.actions.find(control => control.label === name);

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function change(control, next, action = false) {
  if (!Number.isFinite(next)) next = values.get(control) ?? control.default;
  const value = quantize(control, next);
  values.set(control, value);
  painters.get(control)(value);
  if (action) engine?.action(control.label, value);
  else {
    knobs[control.index] = value;
    if (control.label !== "Clock") engine?.parameter(control.label, value);
  }
  updatePreset?.();
  junction?.updateScene();
  if (["Drums", "Hats", "Perc"].includes(control.label)) junction?.updateCursors();
}

function explain(node, control) {
  const help = explainControl(currentDevice, control.label);
  if (!help) return;
  node.title = help;
  const describe = () => { $("parameter-help").textContent = control.label + " · " + help; };
  node.addEventListener("focusin", describe);
  node.addEventListener("pointerenter", describe);
  node.addEventListener("input", describe);
}

function parameterControl(control) {
  const container = element("div", "parameter");
  const caption = { Drums: "Kick / snare", Hats: "Closed / open", Perc: "Rim / metal" }[control.label];
  const label = element("label", "parameter-label", caption ?? control.label.replace(/Rot$/, " rotation"));
  const id = "param-" + (control.index + 1);
  label.htmlFor = id;
  container.append(label);
  explain(container, control);
  if (control.label === "Clock") {
    label.removeAttribute("for");
    const link = element("a", "clock-link", "Sync guide");
    link.href = "https://github.com/mbklnd/s4-radar#sync-to-project-tempo";
    link.id = id;
    container.append(link);
    painters.set(control, () => {});
  } else if (control.states && /[0-9](ms|Hz|%)$/.test(control.states[0]) && control.states[0] !== "0%") {
    const display = element("output", "scaled-value");
    const range = element("input", "parameter-range");
    range.id = id;
    range.type = "range";
    range.min = 0;
    range.max = control.max;
    range.step = 1;
    range.addEventListener("input", () => change(control, range.valueAsNumber));
    painters.set(control, index => {
      display.value = control.states[index].replace(/(ms|Hz)$/, " $1");
      range.value = index;
      range.setAttribute("aria-valuetext", display.value);
    });
    container.append(display, range);
  } else if (control.states && control.states[0] !== "0%") {
    const select = element("select", "parameter-choices");
    select.id = id;
    if (["Drums", "Hats", "Perc"].includes(control.label)) {
      const pair = { Drums: ["Kick", "Snare"], Hats: ["Closed", "Open"], Perc: ["Rim", "Metal"] }[control.label];
      for (const [start, end, name] of [[0, 16, "Together"], [16, 31, pair[0] + " fixed at 16"], [31, 46, pair[1] + " fixed at 16"]]) {
        const group = element("optgroup");
        group.label = name;
        for (let i = start; i < end; i++) group.append(new Option(control.states[i].replace("-", " / "), i));
        select.append(group);
      }
    } else control.states.forEach((choice, index) => select.add(new Option(choice, index)));
    select.addEventListener("change", () => change(control, Number(select.value)));
    painters.set(control, value => { select.value = value; });
    container.append(select);
  } else {
    const number = element("input", "parameter-value");
    number.id = id;
    number.type = "number";
    number.inputMode = "numeric";
    const range = element("input", "parameter-range");
    range.type = "range";
    range.setAttribute("aria-label", control.label + " slider");
    for (const field of [range, number]) {
      field.min = control.min;
      field.max = control.max;
      field.step = control.step;
    }
    const unit = control.unit === "pct" || control.states?.[0] === "0%" ? "%" : control.unit;
    const readout = element("div", "parameter-readout");
    readout.append(number);
    if (unit) readout.append(element("span", "parameter-unit", unit));
    number.addEventListener("change", () => change(control, number.valueAsNumber));
    range.addEventListener("input", () => change(control, range.valueAsNumber));
    painters.set(control, value => {
      number.value = value;
      range.value = value;
      if (unit) range.setAttribute("aria-valuetext", value + " " + unit);
    });
    container.append(readout, range);
  }
  return container;
}

function actionControl(control) {
  const button = element("button", "panel-action");
  explain(button, control);
  button.type = "button";
  const shape = element("span", "action-shape", shapes[control.index % shapes.length]);
  shape.setAttribute("aria-hidden", "true");
  const label = element("span", "action-label", control.label);
  const state = element("span", "action-state");
  button.append(shape, label, state);
  if (control.label === "Hold") holdButton = button;
  button.addEventListener("click", () => {
    if (control.label === "Fill") {
      if (!playing) return;
      const next = 1 - values.get(control);
      values.set(control, next);
      engine?.action("Fill", next);
    } else if (control.label === "Mode") player.click();
    else change(control, (values.get(control) + 1) % (control.max + 1), true);
  });
  painters.set(control, value => {
    state.textContent = control.states[value];
    button.dataset.active = String(control.max === 1 && value !== 0);
    if (control.max === 1) button.setAttribute("aria-pressed", String(value === 1));
  });
  return button;
}

function controlPages(labels) {
  const grid = $("parameter-controls");
  const pageButtons = element("div", "control-pages");
  pageButtons.setAttribute("role", "group");
  pageButtons.setAttribute("aria-label", "Control page");
  const bar = $("plugin-editing").querySelector(".panel-bar");
  bar.querySelector("h2").classList.add("sr-only");
  bar.prepend(pageButtons);
  const pages = labels.map((label, page) => {
    const button = element("button", "button button-outline", label);
    button.type = "button";
    button.setAttribute("aria-controls", grid.id);
    button.addEventListener("click", () => showPage(page));
    return button;
  });
  function showPage(page) {
    $("parameter-help").textContent = pageTips[currentDevice][page];
    for (const [index, control] of Array.from(grid.children).entries()) {
      control.hidden = Math.floor(index / 8) !== page;
    }
    for (const [index, button] of pages.entries()) {
      button.setAttribute("aria-pressed", String(index === page));
    }
  }
  pageButtons.append(...pages);
  showPage(0);
}

function mountSounds(entry) {
  $("playtest-layout").dataset.layout = "audition";
  const bar = $("audition-bar");
  bar.prepend(player);
  bar.append($("playtest-volume"));
  bar.hidden = false;
  $("sounds").hidden = false;
  $("performance-tip").textContent = effect
    ? "Try Vault at 0% Dry. Swap the input loop to hear how each sound plays the same six strings."
    : currentDevice === "radar" ? "Try Drift and move Mix, Choir for a vowel sweep on each note, or Pipes, which stays still until you move PosA."
    : "Try Cirrus with a held chord. Turn Orbit up, then switch Path from Circle to Silver.";

  // Mode belongs to the transport. Keep Hold latched when revoicing a capture.
  const saved = panel.actions.filter(control => !["Mode", "Hold", "Bypass"].includes(control.label));
  const buttons = entry.presets.map(preset => {
    const button = element("button", "sound-preset");
    button.type = "button";
    button.append(element("strong", "", preset.name), element("span", "", preset.hint));
    button.addEventListener("click", () => {
      for (const control of panel.parameters) change(control, preset.values[control.index]);
      for (const control of saved) change(control, preset.actions[control.index], true);
      if (effect) change(actionNamed("Bypass"), 0, true);
    });
    return button;
  });
  $("presets").append(...buttons);
  updatePreset = () => {
    for (const [index, preset] of entry.presets.entries()) {
      const matches = panel.parameters.every(c => values.get(c) === preset.values[c.index])
        && saved.every(c => values.get(c) === preset.actions[c.index]);
      buttons[index].setAttribute("aria-pressed", String(matches));
    }
  };
}

function resetPanel() {
  for (const control of panel.parameters) change(control, control.default);
  for (const control of panel.actions) {
    const value = playing && control.label === "Mode" ? control.states.indexOf("Auto") : control.default;
    change(control, value, true);
  }
}

async function audio() {
  if (engine) {
    if (engine.context.state !== "running") await engine.context.resume();
    return engine;
  }
  if (starting) return starting;
  if (!window.AudioContext || !window.AudioWorkletNode) {
    throw new Error("Open this page in a current browser with Web Audio support, or listen to the project recording.");
  }
  const context = new AudioContext({ sampleRate: 48000, latencyHint: "interactive" });
  const enabled = context.resume();
  starting = (async () => {
    try {
      await enabled;
      engine = await makeAudioHost(context, bundle.name, bundle.source, error => {
        stopPlayback();
        status.textContent = error.message;
        $("player-recovery").hidden = false;
      });
      junction?.connect(engine);
      for (const control of panel.parameters) engine.parameter(control.label, values.get(control));
      for (const control of panel.actions) engine.action(control.label, values.get(control));
      engine.monitor(volume.valueAsNumber / 100);
      return engine;
    } catch (error) {
      await context.close().catch(() => {});
      throw error;
    } finally {
      starting = null;
    }
  })();
  return starting;
}

function renderTransport() {
  const item = effect ? "loop" : junction ? "scene" : currentDevice === "radar" ? "demo" : "pattern";
  player.textContent = (playing ? "Stop " : "Play ") + item;
  if (holdButton) holdButton.disabled = !playing;
  if (effect) {
    const selected = document.querySelector("[name=loop]:checked");
    $("audition-info").textContent = selected.nextElementSibling.firstChild.textContent.trim();
  }
}

function stopPlayback() {
  playing = false;
  playbackRequest++;
  if (effect) {
    engine?.stopLoop();
    if (holdButton) change(actionNamed("Hold"), 0, true);
  } else if (currentDevice === "radar") {
    stopDemo();
  } else {
    engine?.transport(false);
    const mode = actionNamed("Mode");
    if (mode) change(mode, mode.default, true);
  }
  junction?.setPlaying(false);
  renderTransport();
}

async function startPlayback() {
  const request = ++playbackRequest;
  status.textContent = effect ? "Loading the input loop…" : junction ? "Starting the scene…" : "Starting the pattern…";
  try {
    const host = await audio();
    if (effect) {
      const choice = document.querySelector("[name=loop]:checked");
      const clip = await host.loadClip(new URL("./assets/loops/" + choice.value + ".wav", import.meta.url));
      if (request !== playbackRequest) return;
      host.playLoop(clip);
    } else if (currentDevice === "radar") {
      if (request !== playbackRequest) return;
      startDemo(host);
    } else {
      if (request !== playbackRequest) return;
      const mode = actionNamed("Mode");
      if (mode) change(mode, mode.states.indexOf("Auto"), true);
      junction?.setPlaying(true);
      host.transport(true);
    }
    status.textContent = "";
    $("player-recovery").hidden = true;
  } catch (error) {
    if (request !== playbackRequest) return;
    stopPlayback();
    status.textContent = error.message;
    $("player-recovery").hidden = false;
  }
}

// RADAR has no built-in pattern, so the page plays four slow chords over MIDI.
const demoChords = [[45, 48, 52, 55], [41, 45, 48, 53], [43, 47, 50, 55], [40, 43, 48, 52]];
let demoTimer, demoHeld = [];

function stopDemo() {
  clearTimeout(demoTimer);
  for (const pitch of demoHeld) engine?.note(pitch, 0);
  demoHeld = [];
}

function startDemo(host, step = 0) {
  stopDemo();
  demoHeld = demoChords[step % demoChords.length];
  for (const pitch of demoHeld) host.note(pitch, 96);
  demoTimer = setTimeout(() => {
    for (const pitch of demoHeld) host.note(pitch, 0);
    demoHeld = [];
    demoTimer = setTimeout(() => startDemo(host, step + 1), 250);
  }, 2600);
}

let captureResult;

async function runCapture() {
  const button = $("capture-run");
  const note = $("capture-status");
  const choice = document.querySelector("[name=loop]:checked").value;
  const control = name => panel.parameters.find(item => item.label === name);
  button.disabled = true;
  try {
    const host = await audio();
    if (!captureResult) {
      captureResult = { settle: null };
      host.watchFloat("_radar_capture", value => captureResult.settle?.(value));
    }
    const result = new Promise(resolve => { captureResult.settle = resolve; });
    let source;
    if (choice === "mic") {
      note.textContent = "Waiting for the microphone…";
      source = await host.microphone(3);
      note.textContent = "Listening for 3 seconds. Hold one steady note.";
    } else {
      const clip = await host.loadClip(new URL("./assets/sources/" + choice + ".wav", import.meta.url));
      source = host.playOnce(clip, 0.93);
      note.textContent = "Listening…";
    }
    change(actionNamed("Capture"), 1, true);
    await source.done;
    change(actionNamed("Capture"), 0, true);
    const verdict = await Promise.race([result, new Promise(resolve => setTimeout(() => resolve(-1), 3000))]);
    if (verdict === 1) {
      change(control("TableA"), control("TableA").states.indexOf("Capture"));
      note.textContent = "Captured. Table A now plays it: move PosA from the start of the sound to the end, or set Anim to LoopTri and raise DepthA to scan it.";
    } else {
      note.textContent = "No steady pitch found, so the previous table stays. Try one held note.";
    }
  } catch (error) {
    change(actionNamed("Capture"), 0, true);
    note.textContent = error.name === "NotAllowedError" ? "The microphone was blocked. Allow it for this page or pick a built-in sound." : error.message;
  } finally {
    button.disabled = false;
  }
}

function piano(container) {
  const layout = [
    ["C4", "A", 60], ["C♯4", "W", 61], ["D4", "S", 62], ["D♯4", "E", 63],
    ["E4", "D", 64], ["F4", "F", 65], ["F♯4", "T", 66], ["G4", "G", 67],
    ["G♯4", "Y", 68], ["A4", "H", 69], ["A♯4", "U", 70], ["B4", "J", 71], ["C5", "K", 72],
  ];
  const drop = 0;
  if (drop) for (const key of layout) { key[0] = key[0].replace(/\d$/, n => String(n - 2)); key[2] -= drop; }
  const held = new Map();
  const sounding = new Map();
  const byKey = new Map();
  const byPitch = new Map();
  const isHeld = pitch => Array.from(held.values()).some(note => note.pitch === pitch);

  async function press(trigger, pitch) {
    if (held.has(trigger)) return;
    const alreadyDown = isHeld(pitch);
    const note = { pitch };
    held.set(trigger, note);
    byPitch.get(pitch).classList.add("sounding");
    if (alreadyDown) return;
    try {
      const host = await audio();
      if (playing) {
        const root = panel.parameters.find(control => control.label === "Root");
        if (root) change(root, pitch);
      } else {
        if (held.get(trigger) !== note && isHeld(pitch)) return;
        // A quick tap during audio startup still needs an audible note.
        // Retire it before a repeat can allocate a second voice on this key.
        if (sounding.has(pitch)) host.note(pitch, 0);
        sounding.set(pitch, note);
        host.note(pitch, 103);
        if (!isHeld(pitch)) setTimeout(() => {
          if (sounding.get(pitch) === note && !isHeld(pitch)) noteOff(pitch);
        }, 130);
      }
      if (!playing) status.textContent = "";
    } catch (error) {
      release(trigger);
      status.textContent = error.message;
      $("player-recovery").hidden = false;
    }
  }

  function noteOff(pitch) {
    if (sounding.delete(pitch)) engine?.note(pitch, 0);
  }

  function release(trigger) {
    const note = held.get(trigger);
    if (!note) return;
    held.delete(trigger);
    if (isHeld(note.pitch)) return;
    byPitch.get(note.pitch).classList.remove("sounding");
    noteOff(note.pitch);
  }

  let whiteKeys = 0;
  for (const [name, letter, pitch] of layout) {
    const sharp = name.includes("♯");
    const key = element("button", sharp ? "piano-key sharp" : "piano-key", name);
    key.style.gridColumn = (whiteKeys * 2 + (sharp ? 0 : 1)) + " / span 2";
    if (!sharp) whiteKeys++;
    key.type = "button";
    key.setAttribute("aria-label", name + ", keyboard " + letter);
    key.append(element("kbd", "", letter));
    key.addEventListener("pointerdown", event => {
      if (event.button !== 0) return;
      key.setPointerCapture(event.pointerId);
      press(event.pointerId, pitch);
    });
    for (const ending of ["pointerup", "pointercancel", "lostpointercapture"]) {
      key.addEventListener(ending, event => release(event.pointerId));
    }
    key.addEventListener("click", event => {
      if (event.detail !== 0) return;
      const trigger = Symbol();
      press(trigger, pitch);
      setTimeout(() => release(trigger), 160);
    });
    byKey.set("Key" + letter, pitch);
    byPitch.set(pitch, key);
    container.append(key);
  }
  window.addEventListener("keydown", event => {
    if (event.repeat || event.altKey || event.metaKey || event.ctrlKey
        || event.target.closest?.("input, select, textarea, [contenteditable]")) return;
    const pitch = byKey.get(event.code);
    if (pitch !== undefined) {
      event.preventDefault();
      press(event.code, pitch);
    }
  });
  window.addEventListener("keyup", event => release(event.code));
  window.addEventListener("blur", () => { for (const trigger of held.keys()) release(trigger); });
}

function showScreen(entry, shader) {
  const canvas = $("plugin-screen");
  const fallback = $("screen-fallback");
  fallback.src = "./" + entry.preview;
  try {
    if (!shader) return;
    const draw = createScreen(canvas, shader);
    const start = performance.now();
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let last = 0, peak = 0, rms = 0;
    const previous = new Float32Array(knobs.length).fill(-1);
    canvas.hidden = false;
    fallback.hidden = true;
    const render = time => {
      if (reduced.matches) {
        if (knobs.some((k, i) => k !== previous[i])) {
          previous.set(knobs);
          draw(2, 0, 0, knobs);
        }
      } else if (time - last >= 1000 / 30) {
        previous[0] = -1;
        const [hit, level] = engine?.levels() ?? [0, 0];
        const elapsed = time - last;
        peak = Math.max(hit, peak * Math.exp(-elapsed / 175));
        rms += (level - rms) * (1 - Math.exp(-elapsed / (level > rms ? 60 : 210)));
        draw((time - start) / 1000, peak, rms, knobs);
        last = time;
      }
      requestAnimationFrame(render);
    };
    requestAnimationFrame(render);
  } catch (error) {
    $("screen-status").textContent = "Live graphics are unavailable in this browser. The still shows the plug-in screen.";
    $("screen-status").hidden = false;
    console.warn(error.message);
  }
}

try {
  const response = await fetch("./catalog.json");
  if (!response.ok) throw new Error("Could not load the plug-in catalogue.");
  const playable = (await response.json()).plugins.filter(plugin => plugin.playtest);
  const url = new URL(location.href);
  const requested = url.searchParams.get("plugin");
  const wanted = currentStem(requested);
  if (wanted !== requested) {
    url.searchParams.set("plugin", wanted);
    history.replaceState(null, "", url);
  }
  const entry = wanted ? playable.find(plugin => plugin.stem === wanted) : playable[0];
  if (wanted && !entry) throw new Error("That plug-in is no longer in the library. Choose another one to play.");
  if (!entry) throw new Error("There are no playable plug-ins available right now.");
  const files = await fetchBundleFiles(entry);
  const decoder = new TextDecoder();
  const text = name => {
    const file = files.find(item => item.name === name);
    return file ? decoder.decode(file.bytes) : "";
  };
  const name = entry.stem + ".pd";
  bundle = { name, source: text(name) };
  panel = readPanel(bundle.source);
  currentDevice = entry.playtest;
  const scenes = currentDevice === "junction" ? entry.presets : null;
  if (entry.kind === "instrument") {
    // JunctionSix starts on Play at 120 BPM. Only KNOT needs a clock here.
    if (currentDevice === "knot") bundle.source = withQuarterWave(bundle.source);
    $("clock-guide").hidden = false;
    $("audition-info").textContent = currentDevice === "radar" ? "Demo chords" : "120 BPM";
  }
  $("device-zip").href = "./packs/" + encodeURIComponent(entry.stem) + ".zip";
  $("device-zip").textContent = "Get " + entry.title;
  $("source-zip").setAttribute("aria-label", "Download " + entry.title + " source and guide");
  $("source-zip").href = entry.source;
  if (scenes) bundle.source = withJunctionTelemetry(bundle.source);
  effect = entry.kind === "effect";
  $("plugin-title").textContent = entry.title;
  $("plugin-slot").textContent = "Browser player · " + entry.kind + " · " + entry.slot;
  $("plugin-description").textContent = entry.description;
  document.title = "Play " + entry.title + " · Torso S4 wavetable synth";
  const start = {
    knot: "Press Play pattern to hear Lilt. Turn Fold to brighten the notes or open Player to change the figure. Stop to play your own chords.",
    junction: "Press Play scene. Drag a row to rotate it, then open Rotation and turn Decay to change the length of the hits.",
    rime: "Press Play loop, then switch Bypass on and off to compare the original with the harp.",
    radar: "Press Play demo for slow chords, then move PosA, PosB and Mix and watch the scopes: the bright rings are the frames being read and the centre is the sound. Nothing moves by itself until you pick a preset or set Anim on the Tables page. Under Capture a wavetable, press Play and capture to turn a sound into Table A.",
  };
  $("first-move").textContent = start[currentDevice];
  $("first-move").hidden = !start[currentDevice];
  $("download-help").textContent = scenes
    ? "Choose Get JunctionSix for the drum machine alone. Export my drum patterns includes your eight edited scenes."
    : "This preview runs one plug-in at a time. The download includes the original device. Changes here stay in the browser.";
  $("download-help").hidden = false;
  for (const plugin of playable) {
    const link = element("a", "button button-outline", plugin.title);
    link.href = "./playtest.html?plugin=" + encodeURIComponent(plugin.stem);
    link.dataset.plugin = plugin.stem;
    if (plugin === entry) link.setAttribute("aria-current", "page");
    $("playtest-picker").append(link);
  }
  $("parameter-controls").append(...panel.parameters.map(parameterControl));
  $("action-controls").append(...panel.actions.map(actionControl));
  resetPanel();
  if (scenes) {
    junction = mountJunction({ $, element, scenes, panel, change, audio, status, knobs, values, files });
    $("junction-scenes").after(document.querySelector(".playtest-downloads"));
  } else if (entry.presets) {
    mountSounds(entry);
    updatePreset();
  }
  if (entry.pages) controlPages(entry.pages);
  showScreen(entry, text(entry.stem + ".glsl"));
  $("source-panel").hidden = !effect && currentDevice !== "radar";
  $("capture-run")?.addEventListener("click", runCapture);
  $("keys-panel").hidden = effect || Boolean(junction);
  if (!effect && !junction) piano($("virtual-keys"));
  renderTransport();
  $("playtest-layout").hidden = false;
  window.addEventListener("pagehide", () => {
    stopPlayback();
    engine?.context.suspend().catch(() => {});
  });
  status.textContent = "";
  player.addEventListener("click", () => {
    if (playing) { stopPlayback(); status.textContent = ""; }
    else { playing = true; renderTransport(); startPlayback(); }
  });
  $("reset-panel").addEventListener("click", () => {
    if (junction) junction.reset();
    else resetPanel();
  });
  volume.addEventListener("input", () => engine?.monitor(volume.valueAsNumber / 100));
  for (const input of document.querySelectorAll("[name=loop]")) {
    input.addEventListener("change", () => {
      if (!effect) return;
      renderTransport();
      if (playing) startPlayback();
    });
  }
} catch (error) {
  status.textContent = error.message;
  $("player-recovery").hidden = false;
}
