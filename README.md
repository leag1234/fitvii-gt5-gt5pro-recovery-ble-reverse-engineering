# FITVII GT5 / GT5 Pro smartwatch recovery: BLE reverse engineering and technical documentation

A FITVII GT5 smartwatch (2022, made by **WO-SMART**, Realtek **RTL8762**, internal name `GT5Pro`) froze: clock stuck at **00:00**, no reset menu, Android pairing failing with *"incorrect PIN or passkey"*, and H Band, G Band and WoFit no longer detecting it. Tuya Smart saw it but could not add it.

This repository documents how it was brought back to life **without a factory reset and without touching the firmware**: Bluetooth HCI analysis, GATT probing from Linux, static analysis of the vendor SDK, and reconstruction of the proprietary **WO-SMART BLE protocol**.

![nRF Connect: the GT5 connects over GATT without bonding](images/nrf-gatt-services.jpg)

## TL;DR: if your GT5 / GT5 Pro is stuck

1. **Try the FitUp app first** (`com.tkl.fitup`). It embeds the WO-SMART SDK that speaks this watch's protocol. H Band, G Band and WoFit do not.
2. If the watch still refuses to bind, use a Linux machine with BlueZ and turn your phone's Bluetooth off, then run:
   ```bash
   ./scripts/recover_gt5.sh <WATCH_MAC> --bond
   ```
   This enables notifications, sends an application-level **bond** and **login** with a neutral user ID, then sets the **time**. On the tested watch, the bond alone restarted the frozen clock, and FitUp could then pair normally.

## What's inside

| Path | Content |
|---|---|
| [docs/PROTOCOL.md](docs/PROTOCOL.md) | WO-SMART frame format, CRC-16/ARC, commands (bond, login, time, …), validated vs. code-only |
| [docs/HCI-ANALYSIS.md](docs/HCI-ANALYSIS.md) | Why Android pairing fails (SMP `0x04` Confirm Value Failed), chip ID, advertising, full GATT map, apps and documents checked |
| [scripts/wosmart_frames.py](scripts/wosmart_frames.py) | Offline frame builder (no device access) |
| [scripts/recover_gt5.sh](scripts/recover_gt5.sh) | Recovery sequence over `gatttool` |

## Method

- **Read before writing.** The HCI logs and read-only GATT probing came first. No command was sent until its origin, exact encoding, expected effect and risk were understood.
- **No random commands.** Commands were reconstructed from the vendor SDK. Nothing was brute-forced or fuzzed.
- **Nothing irreversible.** The DFU/OTA characteristics and the factory reset command found in the SDK were never used.
- The investigation was carried out with [Claude Code](https://claude.com/claude-code) (Anthropic) as an agent, with each write to the watch explicitly approved by the owner.

## Disclaimer

Provided as is, for interoperability and repair of devices you own. Tested on a single FITVII GT5 unit. GATT handles may differ on other units or firmware: check them before writing. Writing to the wrong characteristic (especially the DFU ones) can brick a watch. This project is not affiliated with FITVII, WO-SMART, FitUp, Veepoo or Tuya. Raw Bluetooth captures and decompiled vendor code are intentionally **not** published.

## License

Scripts: MIT. Documentation: CC BY 4.0.
