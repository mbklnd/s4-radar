# Build a four-track performance

Use the [JUNCTION GRID recipe](<../projects/JUNCTION GRID.json>) as an editable starting point. Each scene describes four tracks. You can leave a track blank with `{}`. Build from a recipe name, without the `.json` suffix.

~~~sh
python3 -m s4kit build --project "JUNCTION GRID" --out build/junction-grid-1
python3 -m s4kit verify build/junction-grid-1/release.zip
~~~

The build includes the native `PROJECTS/JUNCTION GRID.s4project/project.json` and every USER bundle it selects. The starter project generator creates sample-free v14 projects with instruments in MATERIAL and stereo inserts in COLOR and SPACE. It makes tracks 1–4 listen on MIDI channels 1–4 respectively. [Pinned v14 project schema](../reference/s4project.schema.json)

## Play the demo

Open **JUNCTION GRID** and press Play. Track 1 runs JunctionSix. Track 2 runs KNOT in Auto through RIME. Each track has its own WAVE mapping. Try turning **Decay** on the last drum encoder to shorten or extend the hits. Scene 1 starts with *Lilt*. Try **KickRot** on the second page of JunctionSix or **Fold** on KNOT’s first page. Move **Dry** on RIME to shift between the synth and the tuned strings. Tracks 3 and 4 are available for additional layers.

To change one section, edit the relevant scene in [JUNCTION GRID.json](<../projects/JUNCTION GRID.json>). Each object in the scene array is a track. Omitted controls use the defaults from the corresponding `device.json`. For a new arrangement, copy the recipe under a fresh name and pass that name to `--project`.

## Recipe

Save a new JSON file under `projects/`. The filename stem becomes the project name. Use the [demo](<../projects/JUNCTION GRID.json>) for the complete eight scenes. Here is a minimal four-track template with one live MIDI part and one effect.

~~~json
{
  "tempo": 108,
  "level_db": [-10, -8, -13, -15],
  "pan": [-0.24, 0, 0.24, 0.1],
  "scenes": [
    [
      {
        "material": {
          "device": "KNOT-Orbit3",
          "params": {"Root": 60, "Fold": 40},
          "actions": {"Mode": 0}
        },
        "color": {"device": "RIME-Harp2", "params": {"Glass": 54, "Dry": 25}}
      },
      {},
      {},
      {}
    ]
  ]
}
~~~

- `tempo` is the project’s starting BPM. `level_db` and `pan` are the four mixer levels and pans. Pan spans -1 through +1.
- `device` is the source stem under `plugins/`. `params` takes numbers in the unit you declared. `actions` uses numeric state indices. All omitted controls start from their declared defaults. State lists are zero-based.
- Use `"stereo_sync": true` on JunctionSix or a copy of its drum template. For KNOT, set `"clock": true` and `"actions": {"Mode": 1}` for Auto. The live MIDI example above keeps KNOT in Keys mode.
- To retune the saved synth and effect together, give KNOT and RIME the same `Root` number. When automating a choice control such as Cutoff, save its zero-based choice index, even when the label on screen is a frequency.
- Treat each scene as a complete snapshot. For a tighter performance, write a listening goal for each scene, such as a bass dropout, lead answer or contrasting sustained layer. Give the arrangement a purposeful handoff, including when jumping directly to a later scene.

## Clock route

Both instrument tracks use modulator four, source ID `"3"`. Start with a straight square WAVE at full amount and zero phase, offset, skew, fold and curve. Save the route in every scene. [Torso WAVE reference](https://docs.torsoelectronics.com/s4/modulation/modulator-reference/wave/)

| Setting | JunctionSix on track 1 | KNOT on track 2 |
| --- | --- | --- |
| Recipe | `"stereo_sync": true` | `"clock": true` |
| Rate and spread | 1/8, rate 8, spread +0.5 | 1/4, rate 7, spread 0 |
| MATERIAL knob 16 | Decay, normally 50 | Clock, leave at 0 |
| Mapping depth | +2% bipolar | Full positive unipolar |
| `modulator_mappings.material.user.param16["3"]` | `{"value":0.02,"mode":0}` | `{"value":1,"mode":1}` |

JunctionSix treats each switch in stereo polarity as a sixteenth. Moving both channels together changes duration. Play starts immediately at 120 BPM in a fresh, unmapped slot. KNOT waits for pulses in Auto and measures the interval between successive rising edges. Its first quarter assumes 120 BPM. Stop resets both. The stereo mapping is experimental. Check sync with the S4 metronome, including while sweeping Decay.

### Older drum scenes

Back up the old bundle and projects first. For an older JunctionSix recipe that used Clock, change the drum entry to `"stereo_sync": true` and remove `"clock"`. Remove the saved Clock value and set Decay to 50. Increment explicit hit and rotation indices by one for the new Auto choices. Omitted controls still play Pocket. The three lengths and all actions retain their original indices. For hardware saves, see [the upgrade guide](../plugins/JunctionSix#updating-an-older-junctionsix).

## Edit a project with its own assets or native devices

Start with a copy of the complete working `.s4project` folder and keep its previous version as a backup. Preserve its `version`, global slots, timing settings, modulator and macro routes, unknown fields and project-owned sample audio. The recipe builder is intended for authoring small sample-free projects from scratch. Use data edits against a copy and the v14 schema for an existing project.

| Location | Meaning |
| --- | --- |
| `data.scenes["0"].tracks` | First scene. Each scene holds four independent track snapshots. |
| `tracks[i][slot].selected` | The selected slot device. The starter uses `3` for MATERIAL USER, `1` for COLOR or SPACE USER. Other slots have their own enums. |
| `tracks[i][slot].user` | One bundle path, sixteen `{value, mode}` parameter records, eight `{value}` action records, and `array_data`. Keep explicit values that match the device’s public interface. |
| `data.global_slots.track_mappings[i]` | Global performance destinations for the track. Macro source IDs are zero-based. A destination names the slot, device, and one-based `paramN`. Preserve occupied routes. |
| `data.settings.midi_settings` | Track MIDI input channels. |

Look up native sample paths and device choices in the actual save. Verify that all referenced project assets and USER stems will be available after transfer. Check Keep Params and Keep Sample on native scenes when a recall differs from the saved settings. Use a physical test to check sample resolution and routing. [Schema](../reference/s4project.schema.json) · [Torso device navigation](https://docs.torsoelectronics.com/s4/devices/device-overview/device-slots-and-navigation/)

## Performance check

Start on scene one and listen to the phrase boundary, then recall scene two directly. Listen after Stop → Play, after a substantial tempo change, and after a save/reopen. Play MIDI on the intended channel while stopped. For a project with multiple instances of the same plug-in, exercise them in parallel and verify that changing one does not change the others. Render a short listening example and run the physical checks before relying on the set live. [Desktop and hardware checks](testing.md)
