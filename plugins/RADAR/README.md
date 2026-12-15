# RADAR · Wavetable

A four-voice dual wavetable synth for the Torso S4 **MATERIAL** slot, with live wavetable capture.

**Per voice:** oscillator B (TuneB, DTune) can phase-modulate oscillator A (PM). Each reads a wavetable, cubic along the cycle and crossfaded between frames, then Mix blends them. One shared Anim shape moves the two positions by separate, bipolar depths, so A can scan up while B scans down. With Anim Off nothing moves by itself, so the S4 modulators can drive PosA, PosB and Mix. The voices sum to stereo through a resonant 2-pole low-pass.

## Panel

| Knob | Page 1 · Play | Page 2 · Tables |
| --- | --- | --- |
| 1 | PosA (scan table A) | TableA |
| 2 | PosB (scan table B) | TableB |
| 3 | Mix (A to B) | Anim (13 shapes, below) |
| 4 | TuneB (±24 semitones) | Cycle (50 ms to 16 s) |
| 5 | DTune (B up to +50 cents) | DepthA (−100 to 100: how far and which way Anim moves PosA) |
| 6 | PM (B bends A's phase) | DepthB (the same for PosB) |
| 7 | Cutoff | Attack |
| 8 | Reso | Release |

| Button | Action | States |
| --- | --- | --- |
| △ | Capture | Ready, Grab |
| □ | Target | Pos, PosMix (Mix also follows Anim, by DepthB) |
| ⬡ | Phase | Free, Reset (oscillators start from zero on each note) |
| ○ | Retrig | Note (looping shapes restart on each note), Free |

**Anim shapes:** Off. One-shots that run once per note over Cycle: ExpDown, RampDown, TriOnce, RampUp, ExpUp. Loops: LoopDown, LoopTri, LoopSquare, LoopUp, and TableB, which uses one cycle of table B as the shape. Random glides between random values and Hold steps between them.

## Tables

Eighteen tables plus Capture. Every table is stored at three band-limited sizes (harmonics to 64, 28 and 14), and each voice picks the size that fits its pitch, so high notes do not alias.

- **From formulas** (`tables.py`, 16 frames): SawSq, Formant, Pulse, Organ, Bell, Harm, Fold, Digital.
- **From WaveEdit Online** (CC0): Reso, Vowel, Light (32 frames); Acid, Tidal, Shaper, FM (64 frames).
- **Built from Adventure Kid Waveforms** (CC0, 13 single cycles each, dark to bright, given common phases so they morph cleanly): Strings, Choir, Pipes.

`make_tables.py` rebuilds `wavedata.json` and the table constants in `picture.glsl` from the two libraries. It needs numpy; the normal build does not.

## Capture

Set Capture to Grab while a pitched sound plays into the track input, and back to Ready to stop. RADAR records for as long as Grab is on, from a quarter of a second up to six seconds (it stops itself at six). It then slices 64 pitch-aligned single cycles, evenly spaced across the recording, into the Capture table. Choose Capture on TableA or TableB and scan it with PosA or PosB: position 0 is the start of the recording and 100 the end.

The pitch is tracked cycle by cycle, so vibrato and slow pitch changes are fine. A frame counts when its last two periods agree within 6 percent, between 35 Hz and 1.2 kHz. If fewer than three quarters of the frames find a pitch (noise, silence, drums, chords), the previous table stays. The captured table lives in memory: it is lost when the project reloads.

## Screen

Three scopes. One cycle of a wavetable is a closed loop, so every waveform is drawn around a circle, clockwise from twelve o'clock.

- **Left and right:** tables A and B as discs, position 0 at the hub and 100 at the rim. The bright ring is the frame being read. The screen cannot read table data, so every table is drawn from nine keyframes (one per groove) of its first eight harmonics, written into the shader as constants: close for dark, smooth tables, softer than the real thing for bright ones.
- **Centre:** the sounding waveform, A bent by PM and blended with B, with faint ghosts of A and B alone. A sweep redraws it with afterglow, one turn per Anim cycle (four seconds a turn when Anim is Off), so a detuned or non-integer B shows as a figure that changes from turn to turn.
- **Between the scopes:** four dots each side show Mix.

The screen rebuilds the Anim shape from time and the Cycle knob, so its phase can differ from the audio. It cannot read captured audio and shows a smooth stand-in for the Capture table.

Cost: see "Screen cost" below.

## Checks

Desktop, libpd 0.56: all nineteen tables at three positions, every Anim shape with every table at control extremes, depth direction, pitch at each band-limit size, aliasing against the previous build (energy off the harmonics for SawSq at C6 fell from −44 dB to −66 dB, Digital from −26 dB to −68 dB), capture of a vowel and a pluck, rejection of noise. The patch is 1.2 MB because the tables are stored in it. A fresh pick with every knob at its minimum, values swapped in from another plug-in, and a 24-second storm of unrounded and out-of-range knob values ran clean under AddressSanitizer on Pd 0.56-0 in 128-frame blocks, as the S-4 runs it.

On an S4 (OS 2.2.0, 15 December 2026): it loads, plays from MIDI and the screen runs smoothly. Still open: live capture, because the S4 feeds a MATERIAL slot silence.

GPL-3.0-only. Built from the KNOT template by Impossible Knot.

## Starting values on the S-4

The S-4 does not send a knob's default. A plug-in picked from the browser gets every knob at its minimum (0 after a restart), so RADAR treats a value that arrives at its minimum or at 0 in the first quarter second as "not set" and keeps its own default. The screen still shows the knob at its minimum until you turn it. CLEAR + turning a knob sets it to the declared default. A project that stores every knob avoids all of this. Two consequences: a knob saved exactly at its minimum comes back at its default (save one step above), and button state 0 is always the default.

## Screen cost

The first RADAR screen made the S-4's interface crawl. Its GPU driver (Mesa V3D on a Raspberry Pi CM4) copies a function into every place that calls it and has about 64 registers. The old `wave()` held every table as code and was called from 16 places: the V3D compiler needed minutes for it and spilled registers to memory.

Now the tables are two constant arrays (`make_screen.py` writes them) and one loop reads them. Figures from Mesa 25.2.8's V3D compiler, run on a PC through Mesa's `drm-shim` with `V3D_DEBUG=shaderdb`:

| Screen | Instructions | Threads | Spills | Compile on the PC |
|---|---|---|---|---|
| GRIT | 408 | 4 | 0 | 0.06 s |
| RUNG | 602 | 2 | 0 | 0.07 s |
| RADAR | 880 | 2 | 0 | 0.13 s |

Counting loop passes, a RADAR pixel runs about 2,000 instructions (2,700 with Anim on TableB), against roughly 3,400 for RUNG and 5,000 for GRIT, both of which run smoothly on the S-4. Keep any change at zero spills.
