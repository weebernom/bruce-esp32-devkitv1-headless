# Bruce local serial panel

`bruce_panel.py` serves a tabbed control panel in your browser and relays every
action to the board over **USB serial**. Because it never touches the Wi-Fi
radio, it stays connected even while the board runs a Wi-Fi attack — unlike the
on-device WebUI, which drops when the radio is seized.

## Requirements

- Python 3, with `pyserial`: `python -m pip install pyserial`
- The board flashed with the headless firmware and plugged in over USB
- Only one program can own the serial port at a time — close other serial monitors first

## Run

```bash
python bruce_panel.py            # auto-detect the port, open the browser
python bruce_panel.py COM7       # pick a serial port
python bruce_panel.py COM7 9000  # pick a serial port and a web port
```

It prints a `http://127.0.0.1:<port>/` URL and opens it. Windows reserves many
ports (8080 is often taken); if the page won't load, pass a port like `7421`.

## Tabs

Device · Wi-Fi (scan, connection, beacon, deauth, Evil Portal) · BLE (scan, spam)
· IR · Sub-GHz/RF · GPIO · Storage · Audio · Settings — plus a live serial
console you can type any command into.

> The transmitting actions (deauth, beacon, BLE spam, Evil Portal) affect real
> nearby devices. Only use them where you are authorized to.
