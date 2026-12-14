# S4 USER Plug-in Starter

[![Torso S4 with KNOT’s monochrome ribbon display](docs/images/s4-knot.webp)](https://alibros.github.io/s4-switchyard/playtest.html?plugin=KNOT-Orbit3)

*KNOT on the Torso S4, shown as a [screen mockup](docs/images/hero.md).*

Build your own instruments, effects and four-track projects for the Torso S4. A **USER plug-in** is a custom device you load into a track slot. You can change the sound, knobs, buttons and animated screen by editing the source yourself or working with a coding agent.

[Play the examples](https://alibros.github.io/s4-switchyard/) · [Build the kit](#quick-start) · [Make a plug-in](#make-a-plug-in) · [Install and undo](docs/install.md) · [Share a release](#share-a-release)

## Three playable examples

| [KNOT](plugins/KNOT-Orbit3) | [JunctionSix](plugins/JunctionSix) | [RIME](plugins/RIME-Harp2) |
| --- | --- | --- |
| [![KNOT’s ribbon of phase traces](docs/images/knot-screen.png)](https://alibros.github.io/s4-switchyard/playtest.html?plugin=KNOT-Orbit3) | [![JunctionSix’s six rhythm lanes](docs/images/junction-screen.png)](https://alibros.github.io/s4-switchyard/playtest.html?plugin=JunctionSix) | [![RIME’s six resonating strings](docs/images/rime-screen.png)](https://alibros.github.io/s4-switchyard/playtest.html?plugin=RIME-Harp2) |
| **Synth · MATERIAL** | **Drums · MATERIAL** | **Effect · COLOR or SPACE** |
| Play four voices over MIDI or start *Lilt*, an eight-bar melody. Turn **Fold** to brighten each note. | Press Play for six Euclidean drums. Rotate a rhythm, shape the tails with **Decay** or tap **Fill**. | Turn stereo audio into a tuned harp. Press **Hold** to sustain a chord and retune it while it rings. |
| [Play KNOT](https://alibros.github.io/s4-switchyard/playtest.html?plugin=KNOT-Orbit3) | [Play JunctionSix](https://alibros.github.io/s4-switchyard/playtest.html?plugin=JunctionSix) | [Play RIME](https://alibros.github.io/s4-switchyard/playtest.html?plugin=RIME-Harp2) |

[**JUNCTION GRID**](https://alibros.github.io/s4-switchyard/#project) brings the three examples together in eight scenes at 120 BPM. JunctionSix plays track 1 and KNOT runs through RIME on track 2. Tracks 3 and 4 are free for your sounds. [Edit the project recipe](<projects/JUNCTION GRID.json>)

**Updating JunctionSix?** The faster build replaces Clock with Decay and adds Auto to the hit and rotation controls. Back up the old bundle and projects before replacing them. The new project includes tempo sync. [Moving existing patterns to this version](plugins/JunctionSix#updating-an-older-junctionsix)

## How it works

**The stock S4 OS already contains an experimental USER loader.** In USB Mass Storage mode, copy the plug-in to the user drive and create the empty mode marker once. After a restart, the marker enables USER in the slot menu. When you pick a bundle, the S4 runs its Pure Data patch and uses the accompanying GLSL file for the picture. Installation is a file copy on the stock firmware followed by a restart. [s4tools USER format](https://github.com/oneslywriter/s4tools/blob/36c076fccbc59dc6df4e5dccbdbd5523718930af/device/user-plugins/README.md) · [Torso USB Mass Storage guide](https://docs.torsoelectronics.com/s4/system-management/usb-mass-storage-mode/)

~~~text
S4 USB drive/
├── __torso_experimental_mode__
├── PLUGINS/
│   ├── JunctionSix.torsoplugin/
│   ├── RIME-Harp2.torsoplugin/
│   └── KNOT-Orbit3.torsoplugin/
│       ├── KNOT-Orbit3.pd      audio patch
│       ├── KNOT-Orbit3.glsl    optional screen shader
│       └── metadata.json      device name and audio entry point
└── PROJECTS/
    └── JUNCTION GRID.s4project/
        └── project.json        optional performance project
~~~

The loader expects one `.torsoplugin` folder per device under `PLUGINS`. The patch and shader match the folder’s base name and case, and `metadata.json` names the patch to open. A project is optional. Add one to save which slots use your plug-in and how its controls are set across scenes. [Authoring format](docs/authoring.md#source-and-device-files)

## Support and safety

**Does Torso support it?** The USER loader is present in S4 OS **2.2.0**, as documented and tested by s4tools. Torso documents USB Mass Storage and firmware updates. USER plug-in authoring is a community-documented experimental feature, with no published support or compatibility promise in the S4 guide or 2.2.0 release notes. A future OS can change the loader. [s4tools hardware findings](https://github.com/oneslywriter/s4tools/blob/36c076fccbc59dc6df4e5dccbdbd5523718930af/plugins/README.md) · [Torso changelog](https://docs.torsoelectronics.com/s4/changelog/)

**Can it break my S4?** These builds have passed desktop checks. The new JunctionSix engine loaded faster in an S4 test. Project sync still needs testing on hardware. The install writes ordinary user files, with no firmware flash step. The risks to plan for are loud or glitchy audio, a project that stalls or crashes, and files overwritten during transfer. Back up your projects, try a known build at low volume and eject the drive before restarting. Experimental mode carries no guarantee of recovery.

**How do I undo it?** If USB Mass Storage is available, remove the root marker and restart to turn USER mode off. Restore any files you replaced from your backup. If the S4 will not start normally or expose the drive, use Torso’s recovery guidance. [Disable USER and roll back](docs/install.md#disable-user-mode) · [Torso Recovery Mode](https://docs.torsoelectronics.com/s4/system-management/recovery-mode/)

Thanks to [oneslywriter](https://github.com/oneslywriter/s4tools) for documenting the USER workflow and sharing the [v14 schema](THIRD_PARTY_NOTICES.md).

## Quick start

Try the [browser players](https://alibros.github.io/s4-switchyard/) without hardware. To build the same releases, clone this repository or choose **Code → Download ZIP** on GitHub and unzip it. Open a terminal in the folder containing `AGENTS.md`. The build runs offline with **Python 3.10+** and targets S4 OS **2.2.0** and **v14** projects.

~~~sh
python3 -m s4kit build
python3 -m s4kit verify build/demo/release.zip
~~~

Expect **3 Pd bundles and 1 v14 project**. The ZIP contains KNOT, JunctionSix, RIME and JUNCTION GRID. The unpacked files are in `build/demo/stage/`. Use a fresh output directory for another build, for example `python3 -m s4kit build --out build/demo-2`.

To build just the drum machine, use its exact folder name.

~~~sh
python3 -m s4kit build --plugin JunctionSix --out build/drums
python3 -m s4kit verify build/drums/release.zip
~~~

## Make a plug-in

### With a coding agent

Open the repository in your agent and adapt this brief.

> Read `AGENTS.md` and `docs/authoring.md`. Start a new instrument called DUSK from KNOT. Keep the MIDI keyboard and project clock. Write a sparse two-bar bass figure and add a darker attack that responds to velocity. Draw a monochrome screen that reacts to the notes. Leave the supplied examples intact and give me a listening example, a screen preview and a verified ZIP.

For a performance, describe the four tracks, the scenes and the controls you want to play. [Agent instructions](AGENTS.md) · [More prompt examples](docs/agent-prompts.md) · [Four-track project guide](docs/projects.md)

### From the terminal

Choose the example closest to your idea. Each command makes an independent copy in `plugins/`.

| Starting point | Command |
| --- | --- |
| KNOT synth | `python3 -m s4kit new instrument DUSK --creator "Your name"` |
| JunctionSix drums | `python3 -m s4kit new drums SIDING --creator "Your name"` |
| RIME stereo effect | `python3 -m s4kit new effect DRIFT --creator "Your name"` |

For example, after creating DUSK, edit `plugins/DUSK/device.json` for the controls, `dsp.py` for the notes and sound, and `picture.glsl` for the display. JunctionSix generates the drum voices and kit settings in `dsp.py`. The [authoring guide](docs/authoring.md) explains the panel, clock, raw Pure Data option and file format.

~~~sh
python3 -m s4kit build --plugin DUSK --out build/dusk-1
python3 -m s4kit verify build/dusk-1/stage/PLUGINS/DUSK.torsoplugin
~~~

Choose the unpacked folder in [Check your own build](https://alibros.github.io/s4-switchyard/#your-plugin) or follow the [manual USB guide](docs/install.md). Keep existing device folders for projects that still reference them.

## Test and install

| Desktop task | Extra requirements | Guide |
| --- | --- | --- |
| Full v14 project validation | The pinned `jsonschema` test dependency | [Schema checks](docs/testing.md#set-up-full-desktop-testing) |
| Audio audition and MIDI tests | A multi-instance `libpd` and a WAV player. The bootstrap needs a C compiler and Make. | [Audio test setup](docs/testing.md#set-up-full-desktop-testing) |
| Render a screen preview | macOS and Xcode Command Line Tools for the included OpenGL 3.2 renderer | [Screen previews](docs/testing.md#screen-previews) |

Use these steps to play the demo on your S4.

1. Connect a USB data cable and enter USB Mass Storage mode. Follow the installation guide to enable the experimental USER loader and copy the files in `build/demo/stage/`. It covers the macOS transfer helper, manual copy and rollback. [USB transfer and backup](docs/install.md)
2. Eject and restart the S4. Open **JUNCTION GRID** and press **Play**. Try the rotations on track 1 or the **Figure** control on track 2. Change the project tempo to move both parts together.
3. On track 2, open COLOR. Try RIME’s **Hold** on square, retune **Chord**, then release Hold. Compare the input with **Bypass** on triangle. Recall another scene to restore its saved settings. [Hardware checks](docs/testing.md#hardware-pass)

## Share a release

Use a clean Git checkout of the exact commit you’re sharing.

~~~sh
python3 -m s4kit build --out build/share
python3 -m s4kit verify build/share/release.zip
git archive --format=zip --prefix=s4-plugin-starter/ --output=build/share/source.zip HEAD
~~~

Share `release.zip` and `source.zip` together. The source ZIP contains the editable patches, shaders, project recipes, build scripts and notices needed to rebuild that version.

[Submit a plug-in to S4 Switchyard](https://alibros.github.io/s4-switchyard/submit.html). Include the intended slot, the S4 OS version you tested and what to try first. [Contribution checklist](CONTRIBUTING.md)

### License

Copyright © 2026 S-4 USER Plug-in Starter contributors. The starter’s original code, documentation and examples are licensed under **GNU GPL version 3 only** (`GPL-3.0-only`). The bundled s4tools project schema is MIT-licensed. [GPLv3 license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

You can modify the examples privately. If you distribute a plug-in derived from GPL-covered code, use GPLv3, keep the notices, identify your changes and make the matching editable source available to recipients. You can charge for a release under the same terms. Independently authored plug-ins can use a license suited to the code and assets they include. [GPLv3 terms, sections 2 and 4–6](LICENSE)
