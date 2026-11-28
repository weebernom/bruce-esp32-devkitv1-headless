# bruce-esp32-devkitv1-headless

Running [Bruce](https://github.com/pr3y/Bruce) on a plain ESP32 DevKit V1 — no
screen, no buttons, no add-on boards. Just the bare DevKit and a USB cable.

Bruce normally expects a little TFT and some buttons, so a stock DevKit can't
drive its menus. This repo adds a headless board target and a set of serial
commands that get at Bruce's "no extra hardware" features (Wi-Fi + BLE) without a
screen, plus a small Python panel that gives you a tabbed UI in the browser over
USB. Because the panel talks over the serial port and not Wi-Fi, it doesn't drop
when you fire a Wi-Fi attack — which the on-device WebUI does.

## What works on a bare DevKit

- **Recon** — `wifi scan` (SSID, RSSI, channel, BSSID, security), `ble scan`, `arp`, `i2c scan`
- **Attacks** — `wifi deauth`, `wifi beacon`, `ble spam`, `wifi portal` (captive portal / Evil Portal)
- **Odds and ends** — `gpio`, `storage`, `tone`, `clock`, `power`, `settings`

Everything here uses only the chip's built-in 2.4 GHz radio and GPIO. Anything
that needs extra hardware (IR LED, CC1101 sub-GHz, PN532 NFC, GPS) is out of
scope — wire the module in and use upstream Bruce for that.

## Getting started

1. Flash the board — `docs/FLASHING.md`
2. Run the panel (`panel/`) or just open a serial monitor at 115200 and type `help`
3. Command list — `docs/COMMANDS.md`
4. Build it yourself — `firmware/` and `docs/BUILD.md`

The firmware changes ship as a patch on top of upstream Bruce (see `firmware/`),
since Bruce is AGPL and I'm not redistributing its source here.

## A word on using this

The attack commands actually transmit. `wifi deauth`, `wifi beacon`, `ble spam`,
and especially `wifi portal` (which puts up a fake login page and records what
people type) affect real nearby networks and devices. Only point them at things
you own or have written permission to test. More in `docs/AUTHORIZED_USE.md`.

## Credits

Built on [Bruce](https://github.com/pr3y/Bruce). Bruce is GPL/AGPL-3.0, so this
is too — see `LICENSE` and `NOTICE`.
