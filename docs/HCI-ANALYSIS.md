# Bluetooth analysis of the stuck watch

Summary of the Android HCI snoop logs and of read-only GATT probing. Raw captures are not published: they contain traffic and identifiers from unrelated nearby devices, as well as pairing material.

## Why Android pairing fails

| Packet | Direction | SMP PDU |
|---|---|---|
| Pairing Request | phone → watch | `01 04 00 2d 10 0f 0f` |
| Pairing Response | watch → phone | `02 04 00 01 10 03 03` |
| Pairing Confirm | phone → watch | (omitted) |
| Pairing Confirm | watch → phone | (omitted) |
| Pairing Random | phone → watch | (omitted) |
| **Pairing Failed** | watch → phone | `05 04` |

- SMP reason `0x04` = **Confirm Value Failed**.
- Both sides declare IO capability `0x04` (KeyboardDisplay), no OOB data, 16-byte keys.
- AuthReq: phone `0x2D` (bonding, MITM, Secure Connections, CT2), watch `0x01` (bonding only). This leads to LE Legacy Pairing; with MITM requested, Passkey Entry is expected, but the watch never shows a passkey. Android reports *"incorrect PIN or passkey"*.
- After the SMP failure, GATT discovery still succeeds. **Pairing is not required** for the recovery protocol.

## Chip

HCI Read Remote Version Information: version `0x0A` (Bluetooth 5.1), company `0x005D` (**Realtek**), subversion `0x8762` → **RTL8762** family.

## Advertising

```
ADV:      02 01 06 03 02 50 fd 0f 16 50 fd 41 00 00 08 75 30 6c 63 74 77 6d 78
SCAN_RSP: 0e ff d0 07 06 00 01 00 f0 63 74 a8 ef 00 dc 04 09 47 54 35
```

Flags `0x06`; 16-bit UUID `0xFD50` (Tuya) with service data (`0x41`, ASCII `u0lctwmx`); manufacturer data, company `0x07D0`, containing the device address; name `GT5`. This is why only Tuya Smart "sees" the watch, without being able to add it.

## GATT map (read-only probe, no pairing)

| Service | Characteristic | Props | Value read |
|---|---|---|---|
| 1800 | 2A00 | R | `GT5` |
| 000001ff-3c17-… | FF02 | W | command channel |
| | FF03 | N | replies |
| | FF04 | R/W | `GT5Pro` |
| 1802 | 2A06 | WNR | Immediate Alert |
| 0000d0ff-3c17-… | FFD1 | WNR | (OTA, do not write) |
| | FFD2 | R | device address |
| | FFD3 | R | `00 00 0f 28` |
| | FFD4 | R | `14 30 00 00` |
| | FFD5 | R | empty |
| | FFD8 | WNR | (do not write) |
| | FFF1 | R | `09 01 00 07 00 08 00 00 f0 0f 00 00` |
| | FFF2 | W | (do not write) |
| | FFE0 | R | `01 00 00 01 00 20 00 10 00 00 0f 28 14 30 00 00` |
| | FFF3 | R | `12 00` |
| 180F | 2A19 | R/N | battery |
| 00006287-3c17-… | 6387 / 6487 | WNR / W,N | Realtek DFU, do not write |
| FD50 | 0001 / 0002 / 0003 | W / N / R | Tuya |

There is no Current Time Service (`0x1805`): the time can only be set through the proprietary protocol ([PROTOCOL.md](PROTOCOL.md)).

## Apps checked

| App | Package | Contains the watch's UUIDs? |
|---|---|---|
| H Band (Veepoo) | `com.veepoo.hband` 11.0.50 | **No** (different protocol, Jieli libraries) |
| FitUp | `com.tkl.fitup` 7.8.5 | **Yes**: `com.wosmart.ukprotocollibary` |

## Documentation found

- FCC ID `2ANIE-GT5` (WO-SMART Technologies (Shenzhen) Co., Ltd.), quick guide `GT5入门手册(英)认证_20210309A`: power on/off by long press or charger, time synced from the app only, **no reset procedure**.
- FITVII user guide (2022) names "wofit" and "G Band": **no reset procedure**, and no mention of FitUp.
