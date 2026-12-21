# TempoTec Variations V1 recovery and firmware mods
[Current hardware findings and Abyss handoff](HANDOFF.md)

A Linux recovery guide and a small firmware project for the **TempoTec Variations V1 with Ingenic X1600**. The recovery procedure brought one black-screen player back to the standalone player interface. The build scripts add long-press track skipping and the Ichthys OS spinning fish to stock V1.2.

**Check the model first.** These files target the newer Variations V1. Do not use them on the V1-A, the earlier V1 transport, or a HiBy player. A matching processor alone does not establish board compatibility.

| What you see | Where to start |
| --- | --- |
| A logo, boot loop, or working update menu | [Try stock recovery from microSD](RECOVERY.md#microsd-recovery) |
| Black screen and Ingenic USB BOOT DEVICE, USB ID `a108:eaef` | [Recover over USB](RECOVERY.md#usb-recovery) |
| Working player and a stock V1.2 update | [Build a custom update](BUILD.md) |
| Nothing appears in USB logs | [Check the connection first](RECOVERY.md#check-the-connection) |

## Abyss Home development build

[Optional native launcher](BUILD.md#abyss-home-development-image) starts before HiBy, with a muted SD Radio preview. HiBy handles playback and settings after handoff. A hardware test froze after the fish reappeared. Avoid flashing this variant until the handoff is diagnosed.

## Abyss interface preview

![Now playing](preview/player.png) ![Library](preview/library.png)

![Pairing](preview/bluetooth.png) ![SD Radio](preview/radio.png)

Open [preview/index.html](preview/index.html) with the adjacent [radio.js](preview/radio.js) in a browser. **This is a prototype.** The installed player still has its stock 100-step audio engine. The prototype simulates 200 steps plus mute, music library, Bluetooth pairing, USB modes, output selection, display and sleep settings. Connection and routing choices do not control the computer or V1. Device options follow [TempoTec's V1 specifications](https://www.tempotec.net/products/tempotec-v1-hifi-music-player).

### SD Radio

Select **Library → SD Radio → Choose music folder**. Choosing a station after importing files plays real audio through the browser. Files stay local. The four demo stations work without files. Start with low volume.

* Use subfolders named Hardstyle, Hardcore, Deutscher Krach and Mix. Unmatched folders feed Mix. Only populated stations appear. Use a pre-sorted library. The browser does no genre detection.
* Previous and next tune stations, as do the media keys and 600 ms holds on − and +. Short taps change volume. A track ending automatically continues on the same station. **Stations → Music player** restores the separate album cursor.
* The preview prefers 12 hours between plays of the same file and 60 minutes between artists, relaxing these limits for small libraries. Names follow the `Artist - Title` convention. Switching stations preserves positions until the page closes. There is no live stream, beat matching or crossfade.
* For the pairing simulation open **ABYSS → Wireless → Devices**. Abyss cans connect, Studio buds demonstrate a failed attempt. Bluetooth DAC has a separate simulated incoming phone request.

Run `python preview/test_preview.py` with Python Playwright and Chromium at `/usr/bin/chromium`. Tests use generated silent WAV files and muted browser output.

See the [native Rust radio experiment](radio/README.md) for the MIPS decoder, station controller and offline tests.

## Ichthys OS startup

![Spinning fish on the V1 canvas](preview.gif)

The 29 frames come from the Ichthys OS recovery artwork, shared with the owner's permission. The GIF loops for preview. The current build targets one turn at 24 fps and holds the last pose as the player opens. The previous two-stage animation changed speed on hardware. The owner reported a much smoother animation on the V1. MIPS emulation measured 29 simulated flips in 1.208 seconds. Actual screen timing was not measured.

## USB test mode

[Developer build](BUILD.md#developer-build) requests USB debugging on boot and keeps Developer Options visible. After installation on one V1, USB ADB returned a root shell with HiBy running and the exFAT card mounted. Cold boot persistence and menu visibility still need testing.

V1.2 includes a [test mode switch on the About screen](BUILD.md#usb-and-bluetooth-investigation). It can start ADB and may copy the media database to the card. Use only a trusted computer.

## Controls

| Gesture | Intended action | Evidence |
| --- | --- | --- |
| Tap volume + or − | One volume step on release | Host and MIPS tests |
| Hold volume + for 600 ms | Next track once | Worked on the first device build |
| Hold volume − for 600 ms | Previous track once | Worked on the first device build |
| Dedicated top | Next | Confirmed on the previous build, unchanged |
| Dedicated bottom | Previous | New routing tested on host and emulated MIPS only |

On the previous build both dedicated buttons advanced the track. The new build routes the lower button through the virtual input device used by the volume shortcuts. The physical mapping still needs confirmation. Bluetooth volume and USB behavior remain stock.

**USB recovery erases internal data.** Back up the card, keep the stock update, and download the recovery kit before experimenting. There are no firmware images, third-party executables or automatic flashing commands in this repository.

## Sources

- [TempoTec firmware downloads](https://www.tempotec.net/pages/firmware-download) for stock Variations V1 updates
- [HiBy modding community recovery guide](https://github.com/hiby-modding/hiby_os_crack/blob/a02e3b2c2c507e3a85ea13e8d06fed81d249a70f/guides/UNBRICKING.md) and the model-specific recovery kit
- [mykbas V1 mod](https://github.com/mykbas/tempotec-v1-mod#boot-loop-recovery) for the forced SD update combination

Independent community project. No affiliation with TempoTec or HiBy.
