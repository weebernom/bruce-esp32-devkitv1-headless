# Flashing

For a stock ESP32 DevKit V1 (ESP32-WROOM-32, 4 MB flash).

## 1. Driver + port

Plug the board in and find its COM port (Windows Device Manager → Ports, or
`ls /dev/tty*` on Linux/macOS). If no port appears, install the USB-UART driver
for the chip next to the USB socket:

- **CP2102** → Silicon Labs CP210x driver
- **CH340 / CH9102** → WCH CH34x / CH9102 driver

## 2. esptool

```bash
python -m pip install esptool
python -m esptool --chip esp32 --port COM4 flash-id   # confirm it talks
```

If it hangs at "Connecting…", hold the **BOOT** button until it starts.

## 3. Flash the merged image

The build produces a single merged binary (`Bruce-esp32-devkitv1-headless.bin`,
built from source per `docs/BUILD.md`, or taken from this repo's Releases):

```bash
python -m esptool --chip esp32 --port COM4 --baud 460800 erase-flash
python -m esptool --chip esp32 --port COM4 --baud 460800 write-flash 0x0 Bruce-esp32-devkitv1-headless.bin
```

`erase-flash` first is recommended — it clears any stale filesystem that can
otherwise crash LittleFS mount on first boot (see the partition notes in
`docs/BUILD.md`).

## 4. Talk to it

Open a serial monitor at **115200 baud** and type `help`:

```bash
python -m serial.tools.miniterm COM4 115200
```

Or use the browser panel in `panel/` (recommended). The default WebUI access
point is **BruceNet** / `brucenet`, reachable at `http://172.0.0.1` with login
`admin` / `bruce` — change those immediately.
