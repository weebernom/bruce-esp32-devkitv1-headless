# Firmware (headless additions)

These are the changes that turn upstream Bruce into the headless DevKit build.
They are distributed as **patches on top of an upstream Bruce checkout** (Bruce
is AGPL-3.0; its source is not redistributed here).

## Contents

- `headless-additions.patch` — the serial command additions: `wifi scan`
  (with BSSID), `wifi deauth`, `wifi beacon`, `wifi portal` (Evil Portal),
  `ble scan`, `ble spam`, plus the timed/headless wrappers in the modules and
  the low-memory LTO link fix (`flto_prep.py`).
- `webui/webui-headless.patch` — the captive WebUI improvements (lands day 6).
- `boards/ESP32-Headless/` — the PlatformIO board env (`ESP32-Headless.ini`)
  and its `interface.cpp` (pin map, no-op display/input for a headless board).
- `partition/custom_4Mb_fullv2.csv` — the enlarged 4 MB app partition.

## Apply

```bash
git clone https://github.com/pr3y/Bruce
cd Bruce
cp -r /path/to/firmware/boards/ESP32-Headless boards/
cp /path/to/firmware/partition/custom_4Mb_fullv2.csv .
git apply /path/to/firmware/headless-additions.patch
git apply /path/to/firmware/webui/webui-headless.patch   # day 6
```

Then build the `esp32-devkit-headless` environment — see `docs/BUILD.md` for the
full build, including the fixes needed to make the LTO link succeed on a
low-memory machine.

## Pin map (ESP32-Headless)

Add-on modules, if you wire any in, default to: I2C SDA 21 / SCL 22 · IR TX 4 /
RX 15 · single-pin RF TX 26 / RX 25 · SPI modules (CC1101/PN532/RC522) SCK 18 /
MISO 19 / MOSI 23 / CS 5, CC1101 GDO0 27 · UART 16/17. The bare board needs none
of these for the built-in Wi-Fi/BLE features.
