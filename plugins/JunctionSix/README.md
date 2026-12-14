# JunctionSix · Six Euclidean drums on one track

Open [the browser player](https://alibros.github.io/s4-switchyard/playtest.html?plugin=JunctionSix) or load **JUNCTION GRID** on the S4. Press Play to hear Pocket. For a quick sound check with transport stopped, tap **Fill** to hear the kick.

This update loads faster on the S4 we tried. The audio patch builds the four kits from precomputed settings, and the screen draws compact letters and numbers. The drum sounds and patterns are the same at **Decay 50**.

## Play the kit

| Control | What it does |
| --- | --- |
| Kick, Snare, Closed, Open, Rim, Metal | Set each lane to **Auto** for the Pocket pattern, **Off** for silence or **x1–x16** for evenly spaced hits. Counts stop at the cycle length. MIDI still plays muted lanes. |
| Drums, Hats, Perc | Set the lengths of the kick/snare, closed/open hat and rim/metal pairs. Try 7–16 on Hats to let the closed hat move against a straight open hat. |
| Six rotations | On page 2, choose **Auto** or **R0–R15**. Each step moves the rhythm and its accent one sixteenth to the right. Rotations wrap at the lane length. |
| Decay | Page 2, last encoder. Shorten the kit towards 0 or let it ring towards 100. The normal length is 50. New hits pick up the setting. The short attacks and closed-hat choke stay intact. |
| Fill | Tap while playing to decorate the next quarter once. Tap while stopped for a kick. |
| Kit, Swing, Sound | Choose Velvet, Voltage, Chrome or Dust. Swing delays alternate sixteenths. Sound changes the punch, tone and room. |

Auto uses hit counts **4, 2, 7, 2, 3, 1** and rotations **0, 4, 2, 6, 3, 11** in lane order. On a newly picked slot the S4 can initialise every knob at its minimum. Set Decay to 50 for the original tails.

The S4 grid shows each full cycle, its hits over steps and its rotation. The top left envelope follows Decay. The moving playheads are a browser overlay. The hardware screen has no moving cursor.

**MIDI** uses notes 36, 38, 42, 46, 37 and 51 in lane order. Note 60 requests a fill during playback. The demo assigns the drum track to channel 1.

## Project tempo

**JUNCTION GRID** and **JUNCTION PATTERNS** include the mapping below. With no mapping, pressing Play starts JunctionSix at 120 BPM. The USER transport gives the instrument Play and Stop without a tempo number.

To follow the tempo in another project, choose a spare WAVE on the drum track. Set a straight **1/8 square** at full amount, **spread +0.5** and zero phase, offset, skew, fold and curve. Map it to **Decay** at **+2% bipolar** depth and save it in every scene. Use the second MATERIAL page. Leave other stereo modulation off Decay.

The mean of the two channels sets the drum tails. When the channels swap order the sequence advances a sixteenth. After receiving that signal, the sequencer waits for further changes until Stop. This stereo mapping is experimental. Check it against the metronome at two different project tempos. [Torso WAVE reference](https://docs.torsoelectronics.com/s4/modulation/modulator-reference/wave/)

## Save browser patterns

Choose a scene. Drag any row horizontally to rotate it. Edits stay in that tab. **Reset scene** restores the selected pattern. **Export my drum patterns** downloads JUNCTION PATTERNS with all eight scenes, Decay per scene, the drum plug-in on track 1 and three free tracks. The current scene opens first. Fill requests and chaining are temporary.

## Updating an older JunctionSix

The folder name is unchanged. If your old copy has **Clock** on page 2, back up its bundle and all projects that use it before replacing anything. For the demo use the new project and plug-in together. Replacing the plug-in alone changes the meaning of old saved values.

For your own patterns, copy each project first. Recreate the old hit counts and rotations by name. Zero hits becomes Off and zero rotation becomes R0. If editing the stored numbers, add one to the six hit and six rotation indices. Keep the three lengths and button values. Remove the old full-depth Clock route, set Decay to 50 and use the stereo mapping above. To go back, restore both the old plug-in and its matching projects.
