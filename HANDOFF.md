# V1 development handoff

## Start here

The current priority is a visible **Abyss** entry in HiBy's main menu and a reliable way back without rebooting. The installed trial is a diagnostic. It does not have the toggle. Do not reinstall it to open Abyss.

On the test V1, HiBy is working with background ADB and the first exFAT card. The one-shot trial already ran. On later boots its persistent marker causes the original HiBy wrapper to start directly. The original bootloader and SD update flow remain in use.

## What happened on hardware

1. A HiBy-only development update installed through HiBy over USB. Its unique build ID matched on reconnect. Both the updater and the normal home screen responded.
2. The first boot of the next trial opened Abyss. The SD Radio tap reached the missing-playlists state. The card was still unmounted. A tap on Music handed off after touch release. The launcher logged a verified display restore and exit code 0.
3. The fish then stayed on screen across 20 consecutive captures. HiBy was running and the card mounted, but the kernel reported an order-11 allocation failure in sahd_open and a failure to allocate HGL memory. The module requests 6 MiB, which requires an 8 MiB contiguous block with this allocator. This is a strong lead for the freeze. Touch release alone did not resolve it.
4. Saved diagnostics and performed a normal reboot. The marker skipped Abyss. The same image booted HiBy without the allocation failure. Verified home visually, navigated to the SD updater, cancelled and returned home. The new watcher checks kernel evidence and the home frame as well as processes and mount state.
5. The Rust loopback experiment passed QEMU checks for four stations, retuning, EOF, mute and preserving existing station lists. A time-limited muted version ran from RAM and created radio.txt only if absent. Music > List > Playlists > Custom radio changed from “No music found” to a Wi-Fi error. Offline playback through this route remains blocked. The listener is not installed at boot.

## Next development steps

* Preserve HiBy's early initialization. Keep the unmodified HiBy launch order as the control. Do not run two independent panel or DAC owners. Killing HiBy invokes a reboot in its vendor wrapper.
* Inspect usr/resource/layout/theme1/launcher/hiby_launcher_apps.view and the matching litegui/theme1/launcher assets. The layout has repeated JSON keys. Avoid a conventional parse and serialize cycle. Establish how a tile event reaches the launcher before changing the layout. Preserve all six existing functions and test scrolling, back, power, USB and Bluetooth.
* A real switch needs an explicit transfer of display and input ownership. Keep HiBy's audio service initialized. First prove reversible entry and exit with no sound. Do not open the raw PCM while HiBy is running. An earlier hardware test disconnected during a direct PCM attempt.
* SD radio needs offline playback, next/previous tuning stations, both volume holds, per-station progress, end-of-song advancement and four representative sample stations. The current launcher is a muted preview. The local server prototype supports only 44.1 kHz stereo. It cannot provide audible playback without a compatible client. Do not claim Bluetooth, 200 hardware volume levels or higher analog gain from the preview.
* Keep the sample library until the OS is stable. Preserve the user’s other files. Update the public repository with source and findings only. Keep captures, firmware, private music, host access controls and hardware identifiers out of git.

## Verification

Run the build and update checks in [BUILD.md](BUILD.md). Use a new work directory per image. Keep the working HiBy-only build available. With W pointing to a completed MIPS build, run the following from the repository root.

```sh
bash radio/cross.sh --locked
python3 radio/test_home.py
python3 radio/test.py
python3 radio/test_local.py
clang -Wall -Werror radio/test_panel.c -o "$W/test_panel" && "$W/test_panel"
rustc --edition 2021 radio/test_idle.rs -o "$W/test_idle" && "$W/test_idle"
```

Check the actual display after reboot. Verify input by entering and leaving a known menu. ADB or a running player process alone is insufficient. Stop on unknown screens. Never repeat an updater OK after disconnect.
