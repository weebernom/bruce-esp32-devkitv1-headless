# Building from source

Upstream Bruce's prebuilt 1.17 release for classic ESP32 is a hair too big for
its partition and boot-loops on a 4 MB DevKit, so you build from source.

## Setup

```bash
git clone https://github.com/pr3y/Bruce && cd Bruce
git submodule update --init --recursive --depth 1   # Bruce pulls libs as submodules
# apply this project's changes (see firmware/README.md)
python -m pip install platformio
```

Keep paths short on Windows (some submodule example paths are long) and enable
git long paths: `git config core.longpaths true`.

## Build

```bash
# skip the external web-asset minifier (works fully offline)
export BRUCE_OFFLINE_WEB_ASSETS=1
python -m platformio run -e esp32-devkit-headless
```

The result is `Bruce-esp32-devkitv1-headless.bin` in the project root. Flash it
per `docs/FLASHING.md`.

## The two gotchas that will bite you

### 1. LTO runs out of memory at link time

On a machine with limited RAM or a small pagefile, the whole-program LTO
optimizer blows past the commit limit and the link dies with
`lto1.exe: out of memory` (and briefly balloons the Windows pagefile). The fix
is in `flto_prep.py`, which appends these link flags so LTO uses far less memory
(at the cost of a slow, ~20-minute, single-threaded link):

```
-flto=1 -flto-partition=max
--param ggc-min-expand=5 --param ggc-min-heapsize=16384
-Wl,--no-keep-memory -Wl,--reduce-memory-overheads
```

### 2. The app is ~99% of the partition

With the full feature set the app nearly fills its slot. The partition table
(`partition/custom_4Mb_fullv2.csv`) enlarges the app partition to `0x3E0000`
(shrinking the filesystem to `0x10000`). If you change the partition layout:

- Regenerate just the table and flash it at `0x8000` — no full rebuild needed:
  `python gen_esp32part.py custom_4Mb_fullv2.csv partitions.bin`
- **Erase the moved filesystem region** afterward, or LittleFS mount reads the
  old garbage superblock and panics (`IntegerDivideByZero`):
  `python -m esptool --chip esp32 --port COM4 erase-region 0x3F0000 0x10000`

## WebUI

`webui/webui-headless.patch` bumps the WebUI's base font, adds a tabbed settings
dialog, and makes the page auto-reconnect when a Wi-Fi function frees the radio
and the AP comes back — so the inevitable disconnect becomes a self-healing blip
instead of a dead page. (On a single-radio ESP32 the AP genuinely drops during
radio-seizing attacks; no firmware can prevent that — use the USB panel for
uninterrupted control.)
