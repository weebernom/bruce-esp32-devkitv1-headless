# Authorized use

This project exposes **offensive security capabilities**. Several commands
transmit and directly affect other people's networks and devices:

- `wifi deauth` — forcibly disconnects clients from a network
- `wifi beacon` — floods the air with fake access points
- `ble spam` — pushes pairing popups to every nearby phone and BLE device
- `wifi portal` (Evil Portal) — impersonates a network, serves a fake login
  page, and captures credentials typed by anyone who connects

## The rule

**Only run these against networks and devices you own, or that you have explicit,
documented permission to test.**

Running them against networks or devices you do not own or control is almost
certainly illegal where you live (unauthorized access, interference with
communications, wiretapping/credential theft) and can carry serious criminal and
civil penalties. Capturing someone's credentials with Evil Portal is not a prank.

## Intended uses

- Testing your own Wi-Fi, access points, and devices
- Authorized penetration testing and red-team engagements with a signed scope
- Security research and education in an isolated lab you control
- CTF events and training ranges

## Not acceptable

- Any use against third parties without authorization
- Collecting, keeping, or using other people's captured credentials
- Disrupting networks or devices you don't own

You are solely responsible for how you use this software. The authors provide it
for authorized testing and education only and disclaim responsibility for misuse.
This mirrors the stance of upstream Bruce, on which this project is built.
