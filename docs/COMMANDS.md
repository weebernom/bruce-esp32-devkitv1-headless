# Serial command reference

All commands work over the USB serial console (115200 baud) and through the
browser panel. Type `help` on the device for the live list.

> ⚠ The transmitting commands affect real nearby networks/devices. Only use them
> where you are authorized. See `docs/AUTHORIZED_USE.md`.

## Wi-Fi

| Command | What it does |
|---------|--------------|
| `wifi scan` | List nearby networks: index, RSSI, channel, BSSID, security, SSID |
| `wifi on` / `wifi off` | Connect to a known network / start AP, or disconnect |
| `wifi add SSID Password` | Save a network to join later (password required) |
| `wifi deauth <BSSID> <channel> [seconds]` | Deauth one network (default 20 s). Get BSSID + channel from `wifi scan`. |
| `wifi beacon [seconds]` | Beacon spam — broadcast fake SSIDs across channels (default 20 s) |
| `wifi portal <ssid> [channel] [seconds]` | **Evil Portal** — fake AP + captive login page; captures input, reports it over serial and to a `*_creds.csv` (default 60 s) |
| `arp` | Scan hosts on the connected network |
| `sniffer` | Raw packet sniffer |

## BLE

| Command | What it does |
|---------|--------------|
| `ble scan [seconds]` | List nearby BLE devices: RSSI, MAC, name (default 5 s) |
| `ble spam [seconds]` | Pairing-popup spam, cycling Apple / Android / Samsung / Windows (default 20 s) |

## I/O & system

| Command | What it does |
|---------|--------------|
| `gpio mode <pin> <0\|1>` / `gpio set <pin> <0\|1>` / `gpio read <pin>` | GPIO control |
| `i2c scan` | Scan the I2C bus |
| `storage <list\|read\|write\|mkdir\|remove\|rename\|md5\|crc32> <path>` | File management (`ls` = `storage list`) |
| `tone <freq> <ms>` | Buzzer tone |
| `clock` | Clock |
| `power <off\|reboot\|sleep>` | Power management |
| `settings` / `settings <name>` / `settings <name> <value>` | View/change settings |
| `info` · `free` · `uptime` · `reboot` · `webui` | Status, heap, uptime, reboot, start the WebUI |

## Examples

```
wifi scan
wifi deauth 30:16:9D:B3:C0:B4 10 30
wifi beacon 15
wifi portal "Free Airport WiFi" 6 120
ble scan 8
ble spam 20
```
