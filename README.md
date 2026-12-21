# TempoTec Variations V1 recovery and firmware mods

A Linux recovery guide and a small firmware project for the **TempoTec Variations V1 with Ingenic X1600**. The recovery procedure brought one black-screen player back to the standalone player interface. The build scripts add long-press track skipping and the Ichthys OS spinning fish to stock V1.2.

**Check the model first.** These files target the newer Variations V1. Do not use them on the V1-A, the earlier V1 transport, or a HiBy player. A matching processor alone does not establish board compatibility.

| What you see | Where to start |
| --- | --- |
| A logo, boot loop, or working update menu | [Try stock recovery from microSD](RECOVERY.md#microsd-recovery) |
| Black screen and Ingenic USB BOOT DEVICE, USB ID `a108:eaef` | [Recover over USB](RECOVERY.md#usb-recovery) |
| Working player and a stock V1.2 update | [Build a custom update](BUILD.md) |
| Nothing appears in USB logs | [Check the connection first](RECOVERY.md#check-the-connection) |

## Ichthys OS startup

![Spinning fish on the V1 canvas](preview.gif)

The 29 frames come from the Ichthys OS recovery artwork, shared with the owner's permission. This preview uses the same JPEGs as the update. Actual speed and the number of frames visible depend on boot time. On the V1 the first animation played briefly before the player drew its own TempoTec logo. This revision also replaces the player's six startup frames with the fish. The transition still needs hardware confirmation.

## Controls

| Gesture | Intended action | Evidence |
| --- | --- | --- |
| Tap volume + or − | One volume step on release | Host and MIPS tests |
| Hold volume + for 600 ms | Next track once | Worked on the first device build |
| Hold volume − for 600 ms | Previous track once | Worked on the first device build |
| Dedicated top / bottom buttons | Next / previous | Physical orientation unconfirmed on this revision |

The first build swapped the stock driver assignments. On the test unit the upper button still went back and the lower button went forward. This source restores the stock driver files and adjusts input detection to match. The new mapping needs a physical test. Bluetooth volume and USB behavior remain stock.

**USB recovery erases internal data.** Back up the card, keep the stock update, and download the recovery kit before experimenting. There are no firmware images, third-party executables or automatic flashing commands in this repository.

## Sources

- [TempoTec firmware downloads](https://www.tempotec.net/pages/firmware-download) for stock Variations V1 updates
- [HiBy modding community recovery guide](https://github.com/hiby-modding/hiby_os_crack/blob/a02e3b2c2c507e3a85ea13e8d06fed81d249a70f/guides/UNBRICKING.md) and the model-specific recovery kit
- [mykbas V1 mod](https://github.com/mykbas/tempotec-v1-mod#boot-loop-recovery) for the forced SD update combination

Independent community project. No affiliation with TempoTec or HiBy.
