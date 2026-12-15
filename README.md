# RADAR for Torso S4

**[▶ Play RADAR in your browser](https://mbklnd.github.io/s4-radar/)** · [Download for the S4](https://mbklnd.github.io/s4-radar/packs/RADAR.zip) · [Plug-in guide](plugins/RADAR)

> **Status: ready.** Tested on an S4 (OS 2.2.0) on 15 December 2026: it loads, plays from MIDI and the screen runs smoothly. One thing is still open: live capture has not been confirmed on the hardware, because the S4 feeds a MATERIAL slot silence.

RADAR is a four-voice dual wavetable synth USER plug-in for the Torso S4. Scan and blend two wavetables, let one bend the other with phase modulation, and animate the scan with an envelope or a looping shape. It has eighteen band-limited tables, from formulas and from public-domain libraries (pads, vowels, strings, organ, FM), and it can capture its own: record up to six seconds of any pitched sound from the track input and RADAR slices it into a 64-frame wavetable.

The screen shows both tables as stacks of their real frames with the playhead moving through them, and between them the waveform that is actually sounding.

The browser player runs the exact Pd patch and GLSL screen that ship to the S4. It can capture from three built-in sounds or your microphone.

## Install on the S4

RADAR uses the experimental USER loader in S4 OS 2.2.0. Back up your S4 and test at low volume first.

1. Put the S4 in USB Mass Storage mode.
2. Create an empty file named `__torso_experimental_mode__` at the root of the drive if you have not already.
3. Unzip [RADAR.zip](https://mbklnd.github.io/s4-radar/packs/RADAR.zip) and copy `PLUGINS/RADAR.torsoplugin` into `PLUGINS` on the drive.
4. Eject, restart, and choose **USER → RADAR** in a MATERIAL slot. Play it on the MIDI channel that matches the track number.

A fresh pick plays RADAR's defaults, although the S4 shows every knob at its minimum until you turn it. CLEAR + turning a knob sets it to its default. [More on starting values](plugins/RADAR#starting-values-on-the-s-4)

Full install and rollback steps: [docs/install.md](docs/install.md).

## Repository

- `plugins/RADAR/` · RADAR source: panel, DSP generator, wavetable data and its builder, screen shader, presets
- `startup.py` · the knob panel that handles the S4's starting values
- `s4kit/`, `tools/`, `tests/`, `docs/` · the S4 USER plug-in starter kit ([original README](STARTER.md))
- `gh-pages` branch · the browser player

Build: `python3 -m s4kit build --plugin RADAR --out build/radar`

## Credits and license

GPL-3.0-only. Built on the [S4 plug-in starter](https://github.com/alibros/s4-plugin-starter) and the [S4 Switchyard](https://github.com/alibros/s4-switchyard) browser player by Impossible Knot. Browser runtime: libpd WebAssembly (BSD). USER format documented by [s4tools](https://github.com/oneslywriter/s4tools). RADAR is an independent community plug-in, not made or supported by Torso Electronics.
