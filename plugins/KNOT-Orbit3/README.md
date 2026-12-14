# KNOT · Orbit III

A four-voice instrument for MATERIAL. Start with a sustained chord. Turn **Twist** slowly, change **Path** to Silver and increase **Orbit**. For a low percussive line, choose Double, raise **Pluck** and **Sub**, and shorten **Tail**.

## Voice

- **Path** sets the second phase speed relative to the first. Circle, Double and Triple use 1, 2 and 3. Fifth uses 1.5. Silver uses √2. Chime uses 5.013, just off a harmonic.
- **Fold** sets how hard the second path bends the first. **Twist** bends the second path in turn. The two readings of the first path bend in opposite directions. **Orbit** moves each pair at a slightly different rate.
- **Pluck** brightens the attack and lowers the sustained level. **Rise** and **Tail** set the attack and release in milliseconds. Long attacks work best with a generous gate.
- **Spread** fans the four voices across the stereo field. **Halo** adds filtered echoes that cross between the channels.

## Player

In **Keys**, play MIDI notes. For **Auto**, start the transport. Each figure runs for eight bars. The second half answers the first with a higher melody and a different ending. Pressing a MIDI key sets a new tonic until you change it again. Stop the transport to play freely.

- **Root** sets the tonic as a MIDI number. **Figure** chooses a contour. Lilt alternates a bass note with a syncopated upper melody. Chase answers on the offbeats, Glass rolls through chords and Motor repeats a short bass riff.
- **Density** fills the gaps between downbeats. **Gate** scales note lengths. **Reverse** reads each bar backwards around its downbeat. **Lift** moves up one octave.
- **Cutoff** opens a low-pass filter over 150–7400 Hz in 80 musical steps. **Sub** blends a sine an octave below each note.
- **Scale** chooses minor, Dorian, major or minor pentatonic for the player. Manual notes remain chromatic.

The moving lines visualize phase relationships and respond to the controls and output level. Their shape follows the synthesis settings.

## Follow the project

The JUNCTION GRID project includes the clock routing. With a separate install, select a spare track WAVE. Use a synced 1/4 square at full amount, with phase, offset, skew, fold and spread at zero. Set **Clock** on the second MATERIAL page to zero and map WAVE at full positive unipolar depth. Save the mapping in each scene. In KNOT choose Auto for pattern playback. Repeat this mapping only for other KNOT tracks. JunctionSix has its own stereo mapping on Decay.

Each rising edge starts one quarter. The three subdivisions of the first quarter use the supplied project’s initial 120 BPM until a second edge supplies a measured interval. The sequence waits for further edges, so it stops advancing if the mapping is missing. Keyboard notes still work in Keys mode. The browser models the project WAVE at 120 BPM.

## Saved values

The browser and the S4 use the same choice lists. A time or frequency displayed with ms or Hz is stored as a zero-based index into that list. The numeric percentage for Dry, where present, is already in the range 0–100.
