# RADAR · Wavetable

A four-voice dual wavetable synth for the Torso S4 **MATERIAL** slot, with live wavetable capture.

**Per voice:** oscillator B (TuneB, DTune) can phase-modulate oscillator A (PM). Each reads a 16-frame wavetable, cubic along the cycle and crossfaded between frames, then Mix blends them. A shared Anim shape moves the positions (and Mix when Target is PosMix). With Anim Off nothing moves by itself, so the S4 modulators can drive PosA, PosB and Mix. The voices sum to stereo through a resonant 2-pole low-pass.

## Panel

| Knob | Page 1 · Play | Page 2 · Tables |
| --- | --- | --- |
| 1 | PosA (scan table A) | TableA (SawSq, Formant, Pulse, Organ, Bell, Harm, Fold, Digital, Capture) |
| 2 | PosB (scan table B) | TableB |
| 3 | Mix (A to B) | Anim (Off, Env, Tri, Ramp, Square, Random) |
| 4 | TuneB (±24 semitones) | Cycle (50 ms to 16 s) |
| 5 | DTune (B up to +50 cents) | Depth (how far Anim moves the positions) |
| 6 | PM (B bends A's phase) | Attack |
| 7 | Cutoff | Release |
| 8 | Reso | Spread |

| Button | Action | States |
| --- | --- | --- |
| △ | Capture | Ready, Grab |
| □ | Target | Pos, PosMix |
| ⬡ | Phase | Free, Reset (oscillators start from zero on each note) |
| ○ | Retrig | Free, Note (Anim restarts on each note; Env always does) |

## Capture

Set Capture to Grab while a pitched sound plays into the track input, and back to Ready to stop. RADAR records for as long as Grab is on, from a quarter of a second up to six seconds (it stops itself at six). It then slices 64 pitch-aligned single cycles, evenly spaced across the recording, into the Capture table. Choose Capture on TableA or TableB and scan it with PosA or PosB: position 0 is the start of the recording and 100 the end.

The pitch is tracked cycle by cycle, so vibrato and slow pitch changes are fine. A frame counts when its last two periods agree within 6 percent, between 35 Hz and 1.2 kHz. If fewer than three quarters of the frames find a pitch (noise, silence, drums, chords), the previous table stays. The captured table lives in memory: it is lost when the project reloads.

## Screen

Three scopes. One cycle of a wavetable is a closed loop, so every waveform is drawn around a circle, clockwise from twelve o'clock.

- **Left and right:** tables A and B as discs. Each groove is a real frame, drawn from the same formulas the oscillators use (`tables.py` and `picture.glsl`), with position 0 at the hub and 100 at the rim. The bright ring is the frame being read.
- **Centre:** the sounding waveform, A bent by PM and blended with B, with faint ghosts of A and B alone. A sweep redraws it with afterglow, one turn per Anim cycle (four seconds a turn when Anim is Off), so a detuned or non-integer B shows as a figure that changes from turn to turn.
- **Between the scopes:** four dots each side show Mix.

The screen rebuilds the Anim shape from time and the Cycle knob, so its phase can differ from the audio. It cannot read captured audio and shows a smooth stand-in for the Capture table.

Cost: at most 3 wave evaluations per pixel on the discs and 9 in the centre. In a software renderer at 960 x 315 it takes about 0.07x the frame time of the stock KNOT screen.

## Checks

Desktop, libpd 0.56: all nine tables as chords, all knob extremes in every Anim shape, capture of a gliding, morphing tone at 0.5, 2.5 and 5.5 seconds (start and end spectra reproduced, nothing between the harmonics), the six-second auto-stop, rejection of noise, silence and grabs under a quarter second. Not yet tested on S4 hardware, including whether a USER instrument receives track input.

GPL-3.0-only. Built from the KNOT template by Impossible Knot.
