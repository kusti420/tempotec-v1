# Abyss SD Radio engine

This is an experimental Rust decoder and station controller for the MIPS Linux userspace on the TempoTec Variations V1. It runs on V1 hardware and under QEMU with the V1.2 system libraries. Only the optional Abyss Home development image includes it. The timed display diagnostic uses the touchscreen and media keys. Audio output and Bluetooth integration are pending.

## Build and test

Use the work directory from a [V1 firmware build](../BUILD.md). It contains the extracted V1 libraries and MIPS startup objects. The cross build uses Rust 1.91.1 with the rust-src component, Cargo's experimental build-std flag, and LLVM lld. The script sets RUSTC_BOOTSTRAP for that Cargo invocation. The tests need qemu-mipsel, Python 3 and FFmpeg with MP3 and Vorbis encoders.

Run from the repository root.

```sh
export W=/absolute/path/to/work/build.XXXXXXXX
bash radio/cross.sh --locked
python3 radio/test.py
```

The test generates short audio fixtures and keeps all decoded output in memory. It checks WAV and FLAC sample equality, MP3 and Vorbis decoding, station changes in both directions, returning to the next packet of an interrupted song, automatic advancement at EOF, and rejection of empty lists or entries outside the station directory.

## Library contract

The selected directory contains UTF-8 extended M3U playlists named Hardstyle, Hardcore, Deutscher Krach and Mix, each with a .m3u extension. Only populated stations are used. Entries are relative paths in the station's own folder, for example `Hardstyle/song.flac`. Use a trusted local directory. Sort and rotate tracks on the host. The engine follows each playlist in order and loops.

## Offline commands

Run `qemu-mipsel -L "$W/base" "$W/rust/mipsel-unknown-linux-gnu/release/abyss-radio"` followed by a command.

* `probe FILE...` decodes the first playable packet of each file. Recoverable decoder errors skip a damaged packet. The probe reports the initial skip count. It does not verify the entire track.
* `pcm FILE` decodes to signed 16-bit little-endian interleaved PCM on stdout at the source rate. Redirect stdout to a file.
* `stations DIRECTORY next end prev` prints the selected station and checks its current file after each event.
* `serve DIRECTORY` responds to single-byte requests on stdin. A period requests the next packet. Greater-than and less-than tune forward and backward and return a packet. The letter q exits. Pausing requests pauses decoding. Each response is five little-endian u32 values (zero-based station and song, sample rate, channel count, payload byte length), then the interleaved PCM bytes. EOF advances within a station. A file that cannot decode any audio returns an error.

Keep hardware integration separate until audio routing, rate changes, volume limits and ownership of the audio device have been verified on the V1. Emulation does not establish real-time performance or hardware compatibility.

## Native display and volume tests

The experimental `screen DIRECTORY [EVENT...]` command emits a 240 × 320 PPM snapshot. The `session DIRECTORY` command runs the screen and decoder together, initially paused at zero volume. Send one command per line on stdin.

* `frame` returns 240 × 320 RGB888 pixels without a header.
* `audio` pulls one packet using the same framing as `serve`. A paused player returns five zero fields without advancing. Digital gain is (level / 200) squared, with unity at 200. This changes neither the DAC gain nor the stock firmware's limits.
* `play` toggles playback. `next`, `prev`, `hold+` and `hold-` select stations. `+` and `-` adjust volume. `list` opens or closes the station list. A pair of pixel coordinates such as `120,300` delivers a touch. `quit` exits.

The UI currently draws to memory. This test interface has no automatic startup, hardware input listener, panel output or speaker output. The bitmap font currently replaces non-ASCII characters with question marks.

## V1 hardware observations

Read-only checks on one modified V1.2 player with test mode enabled showed the following. Discover these at runtime before taking control of any device.

* The 512 GB exFAT card mounted at `/usr/data/mnt/sd_0`. The player could list four station directories and four M3U playlists under `Music/GABB.EE`.
* The 16-bit framebuffer reported a 240 × 640 virtual surface with a 480-byte stride. Check the visible offset and channel layout before drawing.
* The touchscreen appeared as `hyn_ts` and the modified key mapper exposed `V1 media controls`. Match input names because event numbers may change.
* Two playback nodes were present at `/dev/snd/pcmC0D0p` and `/dev/snd/pcmC0D1p`. The kernel did not expose `/proc/asound/pcm`. The output routing remains unverified.
* The kernel reported about 56 MiB of RAM, with about 19 MiB available in one idle sample. Measure peak usage alongside HiBy before enabling playback.

### Muted hardware test

A temporary build ran from RAM alongside HiBy. The station test checked 25 selections across four playlists, including forward and reverse wraparound and simulated ends of tracks. The first decoded packet of each of the 16 files was 44.1 kHz stereo with zero skipped packets. A second session produced 312,420 bytes for five muted audio packet requests and one in-memory frame. The test binary was removed and HiBy retained its process ID.

These checks used scripted input. They did not exercise the physical buttons, display panel, audio outputs, Bluetooth, sustained playback or touch latency.

### Temporary display diagnostic

The MIPS build includes a read-only `hardware` query and a timed `panel DIRECTORY` diagnostic. The latter takes exclusive control of the touchscreen and mapped media buttons for up to 30 seconds. It shows a UI simulation, including the play state. It has **no sound output**. Keep the player idle. It is experimental and does not coordinate ownership with HiBy. A display change aborts the test, and normal exit restores the original framebuffer page. A forced exit can leave the test page visible. No boot scripts are changed.

The first two-second display-only run read back the RGB565 frame and restored the previous page. The player advertised touch axes of 720 × 1280 despite the 240 × 320 screen. Verify actual events before relying on coordinates. Test the framebuffer and input adapter on the host with:

```sh
clang -Wall -Werror radio/test_panel.c -o "$W/test_panel"
"$W/test_panel"
```

**Audio incident.** An earlier combined test attempted silent output to the CS43198 PCM before opening the display. USB disconnected before the first result and returned in storage mode, consistent with a reboot. The cause remains unknown. The direct audio test has been removed. Do not assume that a free PCM subdevice means the audio path is safe to open while HiBy runs.

**Interactive test failed.** The 30-second test captured Play, station selection, a slider value of 92 and Next, but USB status repeatedly obscured the UI, the display slept and page restoration failed. Previous and a continuous drag were not verified. HiBy stayed running. The diagnostic now refuses to run when it detects HiBy. This check alone does not provide exclusive ownership. A future launcher must serialize the programs and handle screen power. Do not terminate HiBy to run this test. Its stock wrapper requests a reboot on exit.

The simulated panel test covers rejected page switches and avoids copying over a changed frame. The fallback still reports a failed handoff. Run the separate ownership check with `rustc --edition 2021 --test radio/src/owner.rs -o "$W/test_owner" && "$W/test_owner"`.
