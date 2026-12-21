# Build a V1.2 update

This example adds a media-key handler without replacing the player, kernel or recovery. It runs locally on Linux. It never writes to the player. **Keep a working [USB recovery kit](RECOVERY.md) before testing any update.**

## Inputs

Use the extracted `v1.upt` from [TempoTec Variations V1 firmware V1.2](https://www.tempotec.net/pages/firmware-download), build 202603261850. The only accepted input has SHA-256

```text
9f929a92319a05a81bbd16cbf0fb8a886a9bb2def192f5a6786b6ea7032fa05d
```

The V1-A, other revisions and previously modified updates are unsupported. The input check prevents using the wrong layout or linking against an unknown runtime.

Use an unprivileged x86-64 Linux account with Bash, Python 3, curl, coreutils, bsdtar, xorriso, 7-Zip (`7z`), SquashFS tools with LZO, fakeroot, Clang with MIPS support, LLD, llvm-objcopy and qemu-mipsel. Allow about 1 GiB of working space per build. The build downloads two checksum-pinned Debian cross-development packages into a private work directory. It links against the firmware's own runtime libraries.

## Run

```bash
git clone https://github.com/kusti420/tempotec-v1.git
cd tempotec-v1
./build.sh /path/to/stock/v1.upt
```

The final line prints the path to `work/build.XXXXXXXX/output/v1.upt` and its SHA-256. Use that file only after a successful exit. Every invocation gets a separate directory. Keep `work/` private because it contains extracted vendor files.

To run just the button tests without firmware, use

```bash
mkdir -p work
clang -Wall -Werror -DTEST keys.c -o work/test-keys
./work/test-keys
```

## How to change the controls

- [keys.c](keys.c) owns each volume button's pending and fired states. A release before 600 ms produces one volume click. Crossing the threshold sends Next for Volume Up or Previous for Volume Down. Release after a skip does nothing. Repeats do not produce extra skips. To change the threshold, change `HOLD` and the independent expected boundary in the tests.
- The ADC keyboard supplies play/pause, volume and one track button. The other track button is on GPIO PC28 alongside the power key on PC31. The handler looks for the ADC capabilities, creates a virtual input device, then takes exclusive access to that ADC keyboard. It reads the GPIO device without taking exclusive access. PC28 now emits F13 (183), which the handler translates to Previous (165) on the virtual device. Power stays on PC31 and is never forwarded. If the handler cannot start, the ADC controls remain direct but the bottom button can lose its Previous action.
- [image.sh](image.sh) installs the handler and the S91 startup script before the S92 music player. Only the PC28 assignment changes in the keyboard scripts. If you change a physical key code, check both the driver and the capability matcher. A mismatch can leave the volume handler inactive.
- [verify.py](verify.py) compares paths, hashes, modes and ownership in both SquashFS images. Only the GPIO script, S11 display script and the player's startup PNG change among existing files. The verifier checks the new scripts, binaries and animation data.
- [package.py](package.py) rebuilds the ISO update. Each image is split into 512 KiB chunks. The first filename uses the whole image's MD5. Each later filename uses the previous chunk's MD5. The manifest contains each chunk's own MD5. The script preserves the stock kernel and OTA version, then reads the finished ISO back and checks the contents.

The test harness exercises 5,998 hold durations plus overlaps and key forwarding, both natively and under MIPS emulation. This checks event logic. Hardware scanning, wake behavior, audio and actual USB operation still require a physical player.

## Startup display

The [splash script](splash) uses the stock utility once to initialize the display. After the panel warmup, [v1-spin](spin.c) loads 29 centered 240 × 120 RGB888 frames from fish.rgb. It draws into the inactive framebuffer page and requests a synchronized page flip. Deadlines are measured from a monotonic start time at 24 fps. Late frames are skipped to avoid a burst of catch-up draws. Unsupported framebuffer layouts keep the static image.

[S90](handoff) allows up to 160 short polls for the turn to finish before asking the renderer to abort. This can delay startup by roughly 1.6 seconds. The stock player sequence repeats the same side-on fish PNG to prevent a speed change. Run `bash test-splash.sh` for script tests. The build runs the MIPS renderer with simulated framebuffer memory and reports the flip count and elapsed time. Only hardware can confirm panel timing.

## USB and Bluetooth investigation

V1.2 includes an ADB switch outside the USB mode list. The English resources contain a Dock label, but the test unit did not offer Dock in the menu.

**Privacy and storage.** The enable path can copy the internal media database to the card root as `usrlocal_media.db`, potentially overwriting an existing copy. Keep that file private. Use only a trusted PC. Host authorization and playback during ADB have not been verified. Eject storage before changing mode. Never mount the same card for writing on both sides.

1. With USB disconnected, open Settings → About. Scroll to the top. Tap ten times just to the right of the back arrow, below the status bar and above the logo. Aim about one-third of the way across and one-seventh down the screen (x=80, y=45 on the 240 × 320 display). The leftmost 60 pixels of that row can trigger Back.
2. Look for `Test mode turn on`. Connect the cable and check for USB ID `18d1:d002`. The message alone does not confirm ADB started.
3. Repeat the gesture to request `Test mode turn off` and return to storage. Verify the USB device on reconnect.

The V1.2 player binds `about_dev_tv_title` to the handler at 0x52d5c0. After ten taps it calls the switch at 0x481620. The stock `adbon` script stops storage and invokes `S440adb`. That script can decline to start if `/usr/data/disableadb` exists or configfs is still mounted. The stock `adboff` requests storage again. These builds leave those scripts unchanged.

Bluetooth resources distinguish volume adjustment, absolute volume and volume sync. These strings alone do not identify which behavior fails in receiver mode. This build leaves Bluetooth volume handling unchanged.

## Install and test

1. Back up the card and the previous update. Charge the V1 well before starting. The tested V1 firmware includes exFAT support. A 512 GB exFAT card was readable through the player's USB mass storage mode.
2. Copy the completed file to the card root as `v1.upt`. Safely unmount, reconnect, and compare the card file's SHA-256 with the build output. Eject before disconnecting.
3. On the V1, choose the local SD firmware update under Settings. Leave power and the card undisturbed until the update and reboot finish.
4. Start with low volume. Test single taps, long holds, both dedicated buttons, play/pause and power. Repeat with the screen off and with a Bluetooth source. Record the firmware version and exact gestures when reporting results.

If the player fails to start, follow the [recovery guide](RECOVERY.md). A successful build or an intact checksum cannot guarantee a successful boot.

## Wired volume

Stock V1.2 configures a headset warning at 34, a lock value of 50 and a default of 20. The configured lock value does not reveal whether the user has enabled the lock. [TempoTec's published guide](https://www.tempotec.net/blogs/reviews/a-great-mini-dap-the-most-detailed-tempotec-v1-dap-review-yet) describes opening About, tapping five times and turning off Volume lock in Developer mode. Lower the volume before changing gain or limits.

The default build preserves the warning. To opt out of the volume prompt, run `V1_NO_VOLUME_PROMPT=1 ./build.sh /path/to/stock/v1.upt`. This changes only `vol_warn_enable` in config.json. The verifier compares the packaged config with stock. The owner reported that the recommended-level popup appeared to be gone after installation. The player still showed 100 steps. Other warnings have not been tested. This option leaves the gain curves, default volume and volume lock unchanged.

[volume_model.py](volume_model.py) is an offline experiment for Python 3.10+. Pass the unpacked `usr/resource/ot_devices.json` as its argument. It checks 200 distinct hardware/software control pairs plus mute per gain profile. It preserves the original peak. This does not demonstrate 200 audible levels. The V1.2 player uses fixed-size gain records, so expanding the arrays in place is unsuitable. No build installs this model.

## Abyss Home development image

**Hold off on installing this version.** A V1 froze after the fish reappeared during a hardware test. The developer build uses HiBy directly.

This opt-in variant starts Abyss first at S92. The normal build remains unchanged. Install Rust 1.91.1 with the rust-src component in addition to the tools above. Run the following in the checkout.

```bash
V1_ABYSS_HOME=1 ./build.sh /path/to/stock/v1.upt
```

The boot script runs a single foreground launcher in the stock background startup slot. If the fish renderer still owns the screen, it skips Abyss. Otherwise, Play on Home or the Music player tile exits Abyss and starts the original HiBy wrapper. A touch selection now consumes the release event before normal handoff. This was tested with simulated touch input. The same handoff follows 30 seconds of inactivity or a launcher error. A 45-second process alarm bounds a hung userspace loop. HiBy stays in control until reboot. No live switching back is implemented.

SD Radio is a muted UI test. It reads playlists at selection time from the first card's usual mount point. Whether that mount exists before HiBy starts is unverified. Missing playlists leave the music player option available. Native audio, Bluetooth, power management and USB mode selection still require integration. HiBy can still show its USB screen after handoff.

**The one-shot development trial reproduced the freeze. See [hardware findings](HANDOFF.md).** This image is for development. Keep the recovery kit available. Image verification checks the packaged executable and startup script, the exact S92 change, stock wrapper preservation and OTA contents. For additional offline checks, set W to the absolute build directory and run:

```bash
export W=/absolute/path/to/work/build.XXXXXXXX
python3 radio/test_home.py
python3 radio/test.py
rustc --edition 2021 radio/test_idle.rs -o "$W/test_idle"
"$W/test_idle"
```

## Developer build

Use a trusted USB host only. The stock test session gave a root shell. Host authorization on a fresh machine is unverified. Keep a stock recovery image available in a card reader. After installation on one V1, USB ADB returned a root shell with HiBy running and the exFAT card mounted. Cold boot persistence and menu visibility still need testing.

```sh
V1_DEVELOPMENT=1 ./build.sh /path/to/stock/v1.upt
```

The normal profile remains unchanged. This option requires the HiBy launcher. S89v1dev asks the vendor S440adb service to start before HiBy. It leaves an existing configfs USB owner alone and honors /usr/data/disableadb. The two storage scripts exit while the adb_demo gadget exists. HiBy has direct USB operations too. Check cable reconnect, playback, USB DAC, charging and the popup on hardware. Storage access can require a card reader. Booting this profile skips the About gesture and its database export. The About toggle maintains separate session state and may be out of sync.

The V1.2 settings dispatcher reads developer mode from slot 123. A hash-checked change to its return value keeps the developer menu enabled without writing user settings. The menu resources list gain adjustment, volume lock and Play for screenshots. Their values remain user choices. Factory, aging, reset and RF tests remain untouched. Disabled configuration flags for most played, dark theme, lyric color, card artwork caching and card database storage do not establish hardware support.

Run `python3 dev/check.py /path/to/extracted/stock/root` for offline checks. After a cold boot without About taps, use `dev/diagnose SERIAL` with the player's USB serial. It checks the USB descriptors before collecting eight read-only reports in a private work directory. Check for HiBy and adbd in ps and the card in the mount report. Repeat after reconnect. The tool does not install firmware. Use the vendor SD updater for installation and return to stock to remove the development profile.

### USB screen test and staging

The first developer image started ADB but HiBy still displayed its USB screen. The next test image selects a second HiBy executable only when the vendor adb_demo gadget directory exists at player launch. In this copy the GUI callbacks for events 0x1003 and 0x1004 return zero without opening or closing the USB view. The service event dispatcher and charging code remain unchanged. The selection lasts for the player session. Avoid using the About switch during that session. The normal executable retains both callbacks. Verify charging, the actual display, controls and reconnect on hardware before relying on this profile.

For host-assisted staging, place the built v1.upt and matching vendor-format v1_md5.txt under work/v1-stage. Use the approved host ADB client and pass the serial, expected SHA-256 of the new image and SHA-256 of the existing card update to `python3 dev/stage.py SERIAL NEW_SHA256 PREVIOUS_SHA256`. This requires an existing matching update pair, a writable first exFAT card and host permission for exactly those files. Keep the player connected until both final readbacks succeed. Each rename is separate. If interrupted, verify both files before opening the updater. The transfer never invokes the updater or reboots the player.

### Rehearse the on-screen SD updater

V1.2 with the background USB profile successfully reached the confirmation dialog, cancelled and returned home twice over USB. The original boot menu and Settings screens were also inspected on hardware. No flash was performed during these tests.

Build the temporary helper with `bash dev/build-display work/build.XXXXXXXX` using the completed local build directory. The host must approve its exact digest. On the V1 home screen run `python3 dev/navigate.py SERIAL`. Keep your hands off the controls during navigation. Captures are saved privately under work/navigation.*. The helper is removed at exit. ADB stays active.

This route is specific to the tested English layout, device, menu positions and settings. It checks the visible page below the status bar before each gesture. A different layout or list position can stop it. Review the saved screen if it stops. Never guess a tap near Restore factory settings. The screen fingerprint detects layout changes and does not authenticate firmware.

The default helper has no OK action. For a supervised installation, verify the approved new image and checksum on the SD card, preserve the current diagnostics and recovery image, check battery and stable power, then use a separately authorized confirmation action only at the verified SD prompt. Let HiBy perform its own shutdown and recovery sequence. Do not retry a confirmation after a dropped connection. After USB returns, check the device identity, new build, player, SD mount and controls. ADB reconnecting alone cannot establish update success.

### Verify a development update over USB

Each development build generates a random 128-bit identifier in `output/build-id` and embeds it in the read-only filesystem at `/etc/v1-build-id`. Keep the local ID with its verified package. The ID distinguishes boots of different builds. Use the package SHA-256 for file integrity.

Use `--stop-at-prompt` with the navigation command to inspect the SD update dialog. The optional `bash dev/build-display work/build.XXXXXXXX confirm` builds a separate helper containing only the reviewed OK gesture. Keep it outside the firmware. Restrict its use to one approved update on the intended player, checking the helper, package and checksum hashes on the player immediately before use.

Before confirming, start `python3 dev/watch-update.py SERIAL work/build.XXXXXXXX/output/build-id`. It watches for USB disconnect and reconnect, checks device identity via diagnostics, compares the live ID, and checks HiBy, the key service, ADB and a writable exFAT first card. It sends no update commands. A timeout requires inspection. Never repeat OK automatically.

On one V1.2 development player the complete SD update ran over USB. The new ID matched, the home screen appeared without the USB dialog, and a second navigation test cancelled and returned home. This test used the HiBy launcher. It did not exercise Abyss or audio playback.

### Trial profile and startup checks

The explicit combination V1_DEVELOPMENT=1 and V1_ABYSS_TRIAL=1 was used for a single-launch diagnostic. Do not use it as a daily profile. The launcher claims a build-specific directory under /usr/data before opening the panel. Later boots of the same build skip the trial. A new build ID starts a new trial. Do not remove the marker to repeat a failed experiment.

The update watcher requires the reviewed display helper and read-only kernel logs. It checks for audio allocation failures and waits for a recognized English HiBy home screen. A different language or layout needs independent review. It does not confirm audible playback.
