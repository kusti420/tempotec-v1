# TempoTec Variations V1 recovery and firmware mods

A Linux recovery guide and a small firmware project for the **TempoTec Variations V1 with Ingenic X1600**. The recovery procedure brought one black-screen player back to the standalone player interface. The build scripts add long-press track skipping and the Ichthys OS spinning fish to stock V1.2.

**Check the model first.** These files target the newer Variations V1. Do not use them on the V1-A, the earlier V1 transport, or a HiBy player. A matching processor alone does not establish board compatibility.

| What you see | Where to start |
| --- | --- |
| A logo, boot loop, or working update menu | [Try stock recovery from microSD](RECOVERY.md#microsd-recovery) |
| Black screen and Ingenic USB BOOT DEVICE, USB ID `a108:eaef` | [Recover over USB](RECOVERY.md#usb-recovery) |
| Working player and a stock V1.2 update | [Build a custom update](BUILD.md) |
| Nothing appears in USB logs | [Check the connection first](RECOVERY.md#check-the-connection) |

## Abyss interface preview

![Now playing](preview/player.png) ![Library](preview/library.png)

Open [preview/index.html](preview/index.html) locally in a browser. Playback is simulated. The prototype uses a full-width volume slider with 200 levels plus mute, single-step controls, track navigation, seeking and a library. It is separate from the firmware. The V1 still uses its stock 100-step audio engine.

The V1.2 volume popup has a 183-pixel track. Its drag handler updates the saved volume setting and calls the audio path for each changed value. The native design should draw the newest touch position immediately, keep a single pending audio target and apply the final position on release. Measure both visual lag and audible response on hardware before claiming a speed improvement.

## Ichthys OS startup

![Spinning fish on the V1 canvas](preview.gif)

The 29 frames come from the Ichthys OS recovery artwork, shared with the owner's permission. The GIF loops for preview. The current build targets one turn at 24 fps and holds the last pose as the player opens. The previous two-stage animation changed speed on hardware. The owner reported a much smoother animation on the V1. MIPS emulation measured 29 simulated flips in 1.208 seconds. Actual screen timing was not measured.

## USB test mode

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
