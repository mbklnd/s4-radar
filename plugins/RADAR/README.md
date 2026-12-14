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
| ○ | Retrig | Free, Note (looping shapes restart on each note) |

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

- **Left and right:** tables A and B as discs, position 0 at the hub and 100 at the rim. The bright ring is the frame being read. Formula tables are drawn from the same formulas the oscillators use. The screen cannot read table data, so the ten imported tables are drawn from thirteen keyframes of their first twelve harmonics, written into the shader as constants: close for dark, smooth tables, softer than the real thing for bright ones.
- **Centre:** the sounding waveform, A bent by PM and blended with B, with faint ghosts of A and B alone. A sweep redraws it with afterglow, one turn per Anim cycle (four seconds a turn when Anim is Off), so a detuned or non-integer B shows as a figure that changes from turn to turn.
- **Between the scopes:** four dots each side show Mix.

The screen rebuilds the Anim shape from time and the Cycle knob, so its phase can differ from the audio. It cannot read captured audio and shows a smooth stand-in for the Capture table.

Cost: at most 3 wave evaluations per pixel on the discs and 9 in the centre. In a software renderer at 960 x 315 it takes 0.17x to 0.31x the frame time of the stock KNOT screen, depending on the tables.

## Checks

Desktop, libpd 0.56: all nineteen tables at three positions, every Anim shape with every table at control extremes, depth direction, pitch at each band-limit size, aliasing against the previous build (energy off the harmonics for SawSq at C6 fell from −44 dB to −66 dB, Digital from −26 dB to −68 dB), capture of a vowel and a pluck, rejection of noise. The patch is 1.2 MB because the tables are stored in it. Not yet tested on S4 hardware, including load time and whether a USER instrument receives track input.

GPL-3.0-only. Built from the KNOT template by Impossible Knot.
