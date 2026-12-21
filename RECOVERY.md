# Recovering a Variations V1

## Check the connection

On Linux, run `lsusb` and watch `journalctl -kf` while connecting the player directly with a known data cable. If nothing changes, charge it, try another port and cable, and check again. Stop if the hardware identity is uncertain.

On the unit recovered here, plugging the player in normally produced **Ingenic USB BOOT DEVICE** even though the screen and LEDs were dark. It was already in USB boot mode. We did not confirm a key combination to force this mode.

## microSD recovery

If the player still starts, use the local firmware update option with the original [Variations V1 firmware](https://www.tempotec.net/pages/firmware-download). Extract the archive and place `v1.upt` directly in the card root. Back up any existing update first. Safely unmount the card.

For a boot loop, the [community SD recovery procedure](https://github.com/mykbas/tempotec-v1-mod#boot-loop-recovery) is to power off, insert the prepared card, then hold **Power + Volume Up** until recovery starts. Do not interrupt an update. This did not wake our black-screen unit.

## USB recovery

> **Factory reset.** Cloner erases internal flash, including settings. Remove the microSD while powered off before connecting. Disconnect other Ingenic devices. Use a reliable USB port and stable power.

The V1.2 update contains the main kernel and root filesystem. A full restore also needs U-Boot, the recovery kernel, recovery filesystem and OTA metadata. Renaming a normal update or selecting a generic X1600 profile will not supply these.

### 1. Confirm the target

Run `lsusb -d a108:eaef`. Continue only with one matching player, the correct Variations V1 hardware, and read/write access to its USB device. USB identifiers are shared across products. If access fails, use your distribution's device permissions or ask the administrator. Do not make every USB device writable.

### 2. Get the tested pair

These are third-party tools from a pinned [community repository](https://github.com/hiby-modding/hiby_os_crack/tree/a02e3b2c2c507e3a85ea13e8d06fed81d249a70f). Review them before use. The checksums identify the files used here and do not establish manufacturer approval.

Run in an empty directory on x86-64 Linux.

```bash
base=https://raw.githubusercontent.com/hiby-modding/hiby_os_crack/a02e3b2c2c507e3a85ea13e8d06fed81d249a70f
curl -fL "$base/tools/cloner-2.5.80.2-ubuntu_alpha.tar.bz2" -o tool.tar.bz2
curl -fL "$base/firmwares/tempotec_v1/recovery_cloner/TempoTec_V1_1.0_cloner_2.5.80.2.zip" -o recovery.zip
sha256sum -c - <<'SUMS'
818dd7bcacba2e8238ad467fb7ee64a0c741ca630d7fc323aa5703b3811457ac  tool.tar.bz2
d655879ef92e0bf4566ce63d0a00c2d91bb5812a7f5c9406a20d69b20bccaeb1  recovery.zip
SUMS
```

Stop unless both say **OK**. Keep the recovery ZIP intact.

### 3. Start Cloner as a normal user

**Avoid the bundled top-level launcher.** The copy inspected here attempts to change sudo credential caching, restart ADB and stop other processes. The following starts the GUI binary directly, as used in our recovery.

```bash
tar -xjf tool.tar.bz2
cd cloner-2.5.80.2-ubuntu_alpha
LD_LIBRARY_PATH="$PWD/lib/64bit" ./bin/64bit/cloner_64
```

1. Select English in the lower-right language menu if needed. Click **Load Image** and choose the downloaded `recovery.zip`.
2. Verify **X1600E**, **SFC NAND**, and the six payloads below. The initial default before loading the ZIP may show another chip. Stop if the loaded profile differs.
3. Check that the only connected target is the intended player. Click **Start** once. Leave the USB cable connected through the write and automatic reset.
4. Wait for every column to turn green at 100%, one success and zero failures. Stop the burner and close Cloner so it cannot start another cycle.

| Payload | Offset in the supplied profile |
| --- | --- |
| uboot | `0x0` |
| kernel | `0x80000` |
| rootfs | `0x580000` |
| kernel2 | `0x3280000` |
| rootfs2 | `0x3780000` |
| ota | `0x4f80000` |

These values are for identifying the supplied profile. Use the complete ZIP without manually entering offsets. Some original build paths mention R1. The V1 package used here contains `module_driver/x1600_tempotec_v1_sound_card.ko`.

### 4. Prove that it booted

On our device, the USB boot device disconnected and the same port reappeared about ten seconds later as `22e1:0101`, **TempoTec V1 U-DISK**. The red LED and USB screen appeared. After safely ejecting storage and unplugging, the standalone interface opened. This was the V1.0 recovery image.

If Cloner reports an error, retain the stage name and log, check the exact files and cable, and avoid changing flash geometry by trial and error. A previous three-payload flash reported success while the player remained bricked. Always verify standalone startup.
