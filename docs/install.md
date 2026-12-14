# Install, swap and roll back

The S4 reads the unpacked device folders over its normal USB Mass Storage interface. A ready-to-install release contains `PLUGINS/<stem>.torsoplugin` and, when supplied, `PROJECTS/<name>.s4project`. Start with the `stage` folder created by the build or extract the ZIP into a dedicated temporary folder. Verify it before copying. [Torso USB Mass Storage instructions](https://docs.torsoelectronics.com/s4/system-management/usb-mass-storage-mode/)

## Practice on a directory

The transfer utility runs a read-only preview unless you use `--apply` or `--restore`. These commands use a new fixture folder. The backup contains the original bytes and records newly added paths.

~~~sh
mkdir -p build/test-disk/PROJECTS build/test-disk/SAMPLES
python3 tools/transfer.py build/test-disk --fixture --stage build/demo/stage --enable
python3 tools/transfer.py build/test-disk --fixture --stage build/demo/stage --enable \
  --apply build/test-rollback.zip
python3 tools/transfer.py build/test-disk --fixture --restore build/test-rollback.zip
~~~

## Install on the S4

**Does your older JunctionSix have a Clock knob?** Back up the original plug-in and projects together. Install the matching new JUNCTION GRID or [translate your own scenes](projects.md#older-drum-scenes). An existing project can sound different if only the plug-in changes.

1. Save your active project on the instrument. Connect a USB data cable and enter **CONFIG → SYSTEM → USB MASS STORAGE → YES**.
2. Locate the mounted S4 volume. On macOS run `diskutil list external physical` and inspect the mount. Its root contains the instrument’s `PROJECTS` and `SAMPLES`. The macOS tool checks the FAT volume and prints its UUID during preview.
3. On first use, the experimental USER picker needs the empty root marker **`__torso_experimental_mode__`**. The name has two underscores on each side and no extension. Use `--enable` on the preview and apply commands to set it up. Omit that flag for an ordinary update. [s4tools installation instructions](https://github.com/oneslywriter/s4tools/blob/36c076fccbc59dc6df4e5dccbdbd5523718930af/plugins/README.md#installing)
4. Preview all changes. Confirm every `ADD` and `REPLACE` path, then apply with the exact UUID and a fresh **off-device** backup ZIP. Save that backup and verify the changes before ejecting. An interrupted operation can be restored from the verified backup.
5. Eject the volume, exit USB Disk Mode and power-cycle the S4. Reopen the new project and run the [hardware checks](testing.md#hardware-pass).

### macOS transfer

Use the observed mount rather than assuming its name. Set the exact volume UUID from the preview. Pick a fresh ZIP file on the Mac for the rollback archive.

~~~sh
S4_VOLUME="/Volumes/S-4"
diskutil info "$S4_VOLUME"
python3 tools/transfer.py "$S4_VOLUME" --stage build/demo/stage

S4_UUID="paste-the-verified-volume-UUID"
S4_BACKUP="$HOME/s4-before-junction-grid.zip"
python3 tools/transfer.py "$S4_VOLUME" --uuid "$S4_UUID" --stage build/demo/stage \
  --apply "$S4_BACKUP" && diskutil eject "$S4_VOLUME"
~~~

For a graphics-only update, stage just the matching `PLUGINS/<stem>.torsoplugin/<stem>.glsl` in a dedicated tree and preview that tree. The transfer helper checks the audio and metadata already present on the device. A complete project needs all its USER bundles and sample files. When replacing a named project that contains existing edits, preserve the previous folder and compare it against the incoming version first.

### Manual copy

Use a host that can mount the S4 disk.

1. Back up each affected existing bundle, project folder and marker to your computer. Record which folders you are about to add.
2. Copy the plug-in folders into the volume’s `PLUGINS`. Create that top-level folder if missing. Then copy the project folder into `PROJECTS`. Keep the project’s audio and other assets inside its project directory.
3. Create the empty marker at the disk root if you are enabling the experimental loader. Confirm the copied files and eject using the host’s normal eject function.
4. For a manual rollback, copy back the saved folders and remove only the additions you recorded. Eject before exiting Disk Mode or restarting.

## Use the panel

- **Pick a USER plug-in.** Select the track. Hold **CTRL** and press the desired device slot button, for example **MATERIAL** or **COLOR**. Keep holding CTRL and press the same button until USER is highlighted, then release CTRL. Pick the plug-in in the browser.
- **Swap an already-selected USER plug-in.** On that USER page press **CLEAR + triangle**, then choose the replacement. Simply leaving and returning to USER can recall the previous choice.
- **Select a parameter page.** Tap the currently selected device button again. Use **CLEAR + turning an encoder** to restore that control’s declared default.
- **Test the starter.** Open **JUNCTION GRID** and press Play. On track 1, change the Kick count and press **Fill**. On track 2, try **Fold** in MATERIAL, then **Hold** on square and **Bypass** on triangle in COLOR. Recall a different scene to compare. Stop transport and send notes on MIDI channel 2 to play KNOT. [Community picker guide](https://github.com/oneslywriter/s4tools/blob/36c076fccbc59dc6df4e5dccbdbd5523718930af/plugins/README.md#swapping-and-resetting) · [Torso device navigation](https://docs.torsoelectronics.com/s4/devices/device-overview/device-slots-and-navigation/)

## Restore with the macOS tool

Mount the same volume and verify the current UUID. Restore using the exact backup ZIP printed by the successful apply. This operation restores previous bytes and removes paths created by that apply. A later edit at an affected path stops restoration so you can keep or reconcile that version.

~~~sh
python3 tools/transfer.py "$S4_VOLUME" --uuid "$S4_UUID" --restore "$S4_BACKUP" &&
  diskutil eject "$S4_VOLUME"
~~~

Treat a plug-in rename or library clean-up as a project migration. Resolve and update every affected USER path while the old bundle and backups are available. Reopen every affected set to check that change on the instrument.

## Disable USER mode

If you can enter USB Mass Storage mode, remove the root file `__torso_experimental_mode__`, eject and restart. The S4 will start with experimental USER mode off. Restore replaced projects or bundles separately from the backup for that transfer. If USB Mass Storage is unavailable, follow Torso’s recovery guidance. [s4tools removal instructions](https://github.com/oneslywriter/s4tools/blob/36c076fccbc59dc6df4e5dccbdbd5523718930af/plugins/README.md#turning-it-off-and-removing-them) · [Torso Recovery Mode](https://docs.torsoelectronics.com/s4/system-management/recovery-mode/)
