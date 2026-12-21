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
- The ADC keyboard supplies play/pause, volume and one track button. The other track button is on GPIO PC28 alongside the power key on PC31. The handler looks for the ADC capabilities, creates a virtual input device, then takes exclusive access to that ADC keyboard. It leaves the power-key device alone. If setup fails before the grab, direct input remains available.
- [image.sh](image.sh) installs the handler and the S91 startup script before the S92 music player. The existing driver scripts remain byte-identical to V1.2. If you change a physical key code, check both the driver and the capability matcher. A mismatch can leave the volume handler inactive.
- [verify.py](verify.py) compares paths, hashes, modes and ownership in both SquashFS images. The permitted changes to existing files are the S11 display script, the player's startup PNG and its frame list. The additions are the key handler, S91 startup script, S90 handoff 29 JPEG frames in a new directory and five additional player PNGs. For a different mod, specify its exact expected changes and test the modified assets. Preserve unrelated files, symlinks, permissions and ownership.
- [package.py](package.py) rebuilds the ISO update. Each image is split into 512 KiB chunks. The first filename uses the whole image's MD5. Each later filename uses the previous chunk's MD5. The manifest contains each chunk's own MD5. The script preserves the stock kernel and OTA version, then reads the finished ISO back and checks the contents.

The test harness exercises 5,998 hold durations plus overlaps and key forwarding, both natively and under MIPS emulation. This checks event logic. Hardware scanning, wake behavior, audio and actual USB operation still require a physical player.

## Startup display

The [splash script](splash) starts in the background at S11. It waits for the framebuffer and displays [240 × 320 JPEGs](fish/) in filename order using the stock JPEG utility. The first frame keeps the original 100 ms backlight delay. Each subsequent frame takes 40 ms plus decoding and display time. If the first display command fails, it tries the stock logo. The three original logos stay intact.

The [S90 script](handoff) marks the screen as claimed in volatile storage before the S92 player launches. It waits up to 30 short polls for an active draw. A stuck display command could outlast that wait. Run `bash test-splash.sh` to check the sequence, fallback, missing framebuffer and stop behavior with a mock display. Check on hardware for flicker, timing and a clean transition to the player.

The player then uses `usr/resource/litegui/boot_animation/en/config.ini`. Stock lists the same TempoTec image six times. The [replacement sequence](player-fish/) keeps the six slots and uses six different 240 × 320 RGBA frames from the fish rotation. The player starts its own sequence at frame zero, so the rotation may jump at the transition. The verifier rejects the previous build because it retained the stock PNG, then checks every replacement against the source files.

## USB and Bluetooth investigation

The English V1.2 resources label the `adb` entry as **Dock**. The stock `adbon` script stops mass storage before starting ADB. The startup script can decline to start, including when `/usr/data/disableadb` exists. Menu visibility, authorization and playback while connected are unverified. These builds leave USB mode selection unchanged. Never give the PC and the player simultaneous write access to the same filesystem.

Bluetooth resources distinguish volume adjustment, absolute volume and volume sync. These strings alone do not identify which behavior fails in receiver mode. This build leaves Bluetooth volume handling unchanged.

## Install and test

1. Back up the card and the previous update. Charge the V1 well before starting. The tested V1 firmware includes exFAT support. A 512 GB exFAT card was readable through the player's USB mass storage mode.
2. Copy the completed file to the card root as `v1.upt`. Safely unmount, reconnect, and compare the card file's SHA-256 with the build output. Eject before disconnecting.
3. On the V1, choose the local SD firmware update under Settings. Leave power and the card undisturbed until the update and reboot finish.
4. Start with low volume. Test single taps, long holds, both dedicated buttons, play/pause and power. Repeat with the screen off and with a Bluetooth source. Record the firmware version and exact gestures when reporting results.

If the player fails to start, follow the [recovery guide](RECOVERY.md). A successful build or an intact checksum cannot guarantee a successful boot.
