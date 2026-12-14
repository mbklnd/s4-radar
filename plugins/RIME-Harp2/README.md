# RIME · Spectral Harp

A stereo effect for COLOR or SPACE. Feed it a breakbeat, set **Dry** to zero and turn **Rotate**. The kick, snare and hats now play different strings. Press **Hold** on a loud hit and try changing the chord. Bring back some Dry to play the original beat over the sustained sound.

## Harp

Six overlapping bands follow the stronger side of the stereo input. At the center Listen setting they sit near 77, 191, 465, 1130, 2820 and 6900 Hz. Each envelope plays a separate synthesized voice. The patch remembers the levels, so you can change the tuning after a hit.

- **Root** sets the pitch by MIDI number. A MIDI note can also set the root. **Chord** chooses the six intervals. **Lift** raises the strings one octave.
- **Rotate** slides between assignments. Each 20% shift moves one band. **Invert** reverses the order. Both also work on a frozen spectrum.
- **Cascade** staggers successive envelopes by the displayed milliseconds. The last string arrives five increments after the first. **Fall** is the time for the detected level to drop by 40 dB.
- **Glass** increases the upper partials and phase modulation. **Mist** adds a pair of diffuse, crossfed delays. **Dry** blends in the input. **Bypass** switches smoothly to the original signal.
- **Hold** freezes the six levels. Capture a sound while audio is present. Releasing Hold returns to the live analysis. With Hold active on the instrument, the strings can keep sounding after the source stops.

## Detail

- **Listen** shifts the whole filter bank up or down by up to an octave. **Floor** rejects quiet signals. **Edge** favors sudden attacks over sustained tones. **Swell** rounds off those attacks.
- **Drift** detunes the strings against each other. **Width** separates their stereo positions. **Cutoff** opens the wet filter from 150 to 7400 Hz. **Gain** sets the wet level before soft limiting. At zero only the Dry contribution remains.

The six moving ridges respond to the control settings and overall audio level. The screen receives aggregate levels from the host, so it does not measure individual frequency bands.

## Saved values

The browser and the S4 use the same choice lists. A time or frequency displayed with ms or Hz is stored as a zero-based index into that list. The numeric percentage for Dry, where present, is already in the range 0–100.
