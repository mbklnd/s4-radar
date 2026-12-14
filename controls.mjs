// Only the browser appends this quarter-note WAVE. The instrument receives
// identical Clock_values pairs from the mapped modulator in JUNCTION GRID.
export function withQuarterWave(patch) {
  return patch.trimEnd() + `
#N canvas 0 0 480 460 browser-quarter 0;
#X obj 10 10 r _playhead;
#X obj 10 50 list trim;
#X obj 10 90 route playing;
#X obj 10 130 change 0;
#X obj 10 170 metro 500;
#X obj 10 210 t b b;
#X msg 10 290 100 100;
#X obj 140 250 delay 250;
#X msg 140 290 0 0;
#X obj 10 330 s Clock_values;
#X obj 240 170 sel 0;
#X msg 240 210 stop;
#X connect 0 0 1 0;
#X connect 1 0 2 0;
#X connect 2 0 3 0;
#X connect 3 0 4 0;
#X connect 3 0 10 0;
#X connect 4 0 5 0;
#X connect 5 1 7 0;
#X connect 5 0 6 0;
#X connect 6 0 9 0;
#X connect 7 0 8 0;
#X connect 8 0 9 0;
#X connect 10 0 11 0;
#X connect 11 0 7 0;
#X connect 10 0 8 0;
#X restore 15 15 pd browser-quarter;
`;
}

export const pageTips = {
  radar: ["Positions, mix, tuning and phase modulation, then the filter. Hover or focus a control to see what it does.",
    "Choose the two wavetables, the Anim shape, how far it moves each position, and the envelope."],
  knot: ["Hold a chord and move Fold or Twist. Hover or focus a control to see what it does.",
    "Root, Figure, Scale, Density and Gate shape the automatic pattern. Cutoff and Sub also work on held notes."],
  junction: ["Auto plays the Pocket rhythm. Choose Off to mute one drum or x1–x16 to set its hits per cycle.",
    "Rotate a rhythm in sixteenths. Use Decay to shorten the whole kit or let it ring out."],
  rime: ["Each 20% of Rotate shifts the input by one string. Cascade spreads out the six attacks.",
    "Listen, Floor and Edge shape the live analysis. Switch off Hold to hear those changes."],
};

const tips = {
  Clock: "The browser sends quarter notes. On the S4, leave this at zero and use a synced WAVE mapping.",
  Path: "Sets the frequency ratio between the two oscillators. Silver adds inharmonic overtones.",
  Twist: "Bends the second oscillator. Raise Fold to make the effect stronger.",
  Fold: "Increases phase modulation, adding harmonics to the note.",
  Orbit: "Moves the oscillators against each other at a slightly different rate in each voice.",
  Pluck: "Adds a bright attack and lowers the sustained part of the note.",
  Rise: "Sets the attack time. Use a longer Gate or hold a key for slower swells.",
  Tail: "Sets how long a note rings after release.",
  Spread: "Pans the four voices apart. Hold several notes to hear the stereo image.",
  Figure: "Lilt plays a syncopated melody. Chase trades offbeats, Glass rolls through chords and Motor plays bass.",
  Density: "Adds notes between the anchor beats in Auto mode.",
  Gate: "Scales note durations. More than 100% allows notes to overlap.",
  Cutoff: "Turn up to hear more high frequencies. The scale follows musical intervals.",
  Sub: "Blends in a sine wave one octave below the note.",
  Scale: "Changes the pitch set for the automatic pattern. Manual notes stay chromatic.",
  Mode: "Switches between playing the keys and running the automatic pattern.",
  Lift: "Raises all voices one octave.",
  Reverse: "Reads each bar backwards around its downbeat in Auto mode.",
  Halo: "Adds filtered echoes that cross between left and right.",
  Drums: "Cycle lengths for kick / snare. 16 / 15 keeps the kick straight while the snare moves.",
  Hats: "Cycle lengths for closed / open hats. Try 7 / 16 with three closed hits.",
  Perc: "Cycle lengths for rim / metal. Both can loop together or either can run against 16 steps.",
  Decay: "Shorten the drum tails towards 0 or let them ring towards 100. The original kit lengths are at 50.",
  Fill: "Tap for a kick while stopped. While playing, queue a fill for the next beat. Muted lanes stay silent.",
  Kit: "Changes the tuning, envelopes, balance and tone of all six drums.",
  Swing: "Delays alternate sixteenths. Try it with a busy hat pattern.",
  Sound: "Changes the mix of drive, brightness and room across the whole kit.",
  Chord: "Selects the intervals of the six strings, even while frozen.",
  Rotate: "Slides the six input bands between strings. Each 20% moves one place.",
  Cascade: "Sets the time between adjacent strings. The last string arrives five intervals later.",
  Fall: "How long a detected hit takes to fade by 40 dB.",
  Glass: "Adds stretched overtones and a bright attack to each string.",
  Mist: "Feeds the harp into two short, cross-coupled delays.",
  Dry: "0% gives the harp alone. 100% passes the original stereo input.",
  Listen: "Shifts the six listening bands from one octave down to one octave up.",
  Floor: "Raises the threshold below which quiet input stops exciting the strings.",
  Edge: "Favors sudden attacks over sustained sounds.",
  Swell: "Softens the onset of each string.",
  Drift: "Makes the pitches move independently around their tuning.",
  Width: "Moves the strings from the center out into stereo.",
  Gain: "Sets the processed level before soft limiting. Dry sound stays unchanged.",
  Bypass: "Fades to the original loop for comparison.",
  Hold: "Freezes the six levels. Press during a hit and change Root or Chord.",
  Invert: "Reverses which input frequencies play high and low notes.",
};

const radarTips = {
  PosA: "Scans wavetable A from its first frame to its last.",
  PosB: "Scans wavetable B.",
  Mix: "Blends oscillator A into oscillator B.",
  TuneB: "Tunes oscillator B against A, two octaves either way.",
  DTune: "Raises B by up to 50 cents for slow beating.",
  PM: "Oscillator B bends the phase of oscillator A. Watch the centre trace fold.",
  Cutoff: "Low-pass filter over all four voices.",
  Reso: "Filter resonance.",
  TableA: "Wavetable for oscillator A. Reso to FM are WaveEdit tables, Strings, Choir and Pipes come from sampled instruments, and Capture is the table you recorded.",
  TableB: "Wavetable for oscillator B.",
  Anim: "Off keeps the positions where the knobs are, ready for the S4 modulators. The first five shapes run once per note, the Loop shapes repeat, TableB uses table B itself as the shape, Random glides and Hold steps.",
  Cycle: "Length of one pass of the Anim shape.",
  DepthA: "How far Anim moves PosA. Negative values move it the other way.",
  DepthB: "How far Anim moves PosB. Try the opposite sign to DepthA.",
  Attack: "Fade-in time of each note.",
  Release: "Fade-out time after a key is released.",
  Capture: "Grab records the input, Ready stops and slices it. Up to six seconds.",
  Target: "Pos animates the positions. PosMix animates Mix as well, by DepthB.",
  Phase: "Reset starts both oscillators from zero on every note.",
  Retrig: "Note restarts looping shapes on every key. Free lets them run.",
};

export function explainControl(device, name) {
  if (device === "radar") return radarTips[name];
  if (name === "Root") return device === "knot" ? "Tonic of the auto pattern, as a MIDI note number." : "Retunes the six strings to this MIDI root.";
  if (name.endsWith("Rot")) return "Auto uses the Pocket rotation. R0 starts unshifted. Each step rotates the rhythm to the right.";
  if (device === "junction" && !tips[name]) return "Auto uses the Pocket rhythm. Off rests the lane. Choose x1–x16 for evenly spaced hits up to the cycle length.";
  return tips[name];
}
