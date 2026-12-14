# Contribute an S4 plug-in

Start with a playable effect or instrument and keep its editable source, shader and release together. [Authoring guide](docs/authoring.md)

## Test the exact files

1. Build to a fresh output directory, then run `python3 -m s4kit verify` with the path to the `.torsoplugin` folder you’ll share. The starter’s release ZIP and its unpacked `stage/PLUGINS/` folders are both valid inputs.
2. Audition the audio and render the actual shipped shader. For a new effect, try its Dry and Bypass controls. For an instrument, test note-off and transport. [Desktop checks](docs/testing.md)
3. When you have an S4 available, try the first load and a second open. Record the OS version, the slot and any slow load, silence or stuck note you observed. [Hardware checks](docs/testing.md#hardware-pass)

## Make a reviewable release

- Give the plug-in a stable name, author, intended slot, and a short description of what it does.
- Include a ZIP with the exact `PLUGINS/<name>.torsoplugin/` folder and a link to the matching source revision, including how to build it and the license notices.
- State which S4 OS you tested and note whether the check was on the instrument or on the desktop.
- Include a short audio or screen example when it helps someone understand the plug-in.

[Submit a plug-in for review](https://alibros.github.io/s4-switchyard/submit.html). Use the release recipe in the README for work based on the starter examples. Contributions to the starter itself can include a small reproduction and the test result in the pull request. [Release and license instructions](README.md#share-a-release)
