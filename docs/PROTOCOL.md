# WO-SMART BLE protocol (FITVII GT5 / GT5 Pro)

Reconstructed by static analysis, for interoperability, of the WO-SMART SDK `com.wosmart.ukprotocollibary` embedded in the Android app **FitUp** (`com.tkl.fitup`, version 7.8.5, versionCode 590). Commands marked **validated** were sent to a real FITVII GT5 (2022, internal name `GT5Pro`, Realtek RTL8762) and their effect was checked on the watch. Everything else is read from code only.

## GATT channel

| Role | UUID | Handle (tested unit) |
|---|---|---|
| Service | `000001ff-3c17-d293-8e48-14fe2e4da212` | — |
| Write (commands) | `0000ff02-0000-1000-8000-00805f9b34fb` | `0x0010` (write with response) |
| Notify (replies) | `0000ff03-0000-1000-8000-00805f9b34fb` | `0x0012`, CCCD `0x0013` |
| Read/Write (name) | `0000ff04-0000-1000-8000-00805f9b34fb` | `0x0015` → `GT5Pro` |

No Bluetooth pairing/bonding is needed: on the tested unit, SMP pairing fails (see [HCI-ANALYSIS.md](HCI-ANALYSIS.md)), but the GATT connection and the writes below work without it.

## Transport layer (8-byte header)

```
offset 0   0xAB                magic
offset 1   flags | version     0x00 for data; ACKs from the watch seen as 0x10 / 0x50
offset 2   length (BE16)       payload length (max 0x1F8)
offset 4   CRC16 (BE16)        CRC-16/ARC of the payload (poly 0xA001 reflected, init 0)
offset 6   sequence (BE16)
offset 8   payload
```

The watch acknowledges each data frame with an 8-byte header-only packet (`ab 10 …` / `ab 50 …`). Its own data packets are re-sent (about every 3 s, 3 times) when the host does not acknowledge them. The tested scripts do not send ACKs, and this was harmless.

## Application layer

```
command | version<<4 (0x00) | key | length (1 bit high + 8 bits low) | data
```

### Commands

| Cmd | Key | SDK name | Data | Status |
|---|---|---|---|---|
| `0x03` | `0x01` | `BondCmdRequestBond` | user ID, 32 bytes ASCII, zero-padded | **validated** |
| `0x03` | `0x02` | bond reply (watch → host) | 1 byte, `00` = success | **validated** |
| `0x03` | `0x03` | `BondCmdRequestLogin` | same user ID, 32 bytes | **validated** |
| `0x03` | `0x04` | login reply (watch → host) | 1 byte, `00` = success, `02` = other state | **validated** (`00`) |
| `0x03` | `0x05` | `BondCmdRequestRemoveBond` | 1 byte | not tested |
| `0x03` | `0x06` | `KEY_SUP_BOND_KEY` (watch → host) | 1 byte, seen as `01` after bond/login | meaning unconfirmed |
| `0x02` | `0x01` | `SettingCmdTimeSetting` | 4 packed bytes (below) | **validated** (see note) |
| `0x04` | `0x06` | `KEY_NOTIFY_CHARGING_STATUS` (watch → host) | 1 byte | observed |
| `0x06` | `0xFC` | `FACCmdRequestReset` (factory test command group) | none | **not tested**; used by FitUp's "reset device" |

### Time payload (4 bytes)

```
byte0 = (year - 2000) << 2 | month >> 2
byte1 = month << 6 | day << 1 | hour >> 4
byte2 = hour << 4 | minute >> 2
byte3 = minute << 6 | second
```

The SDK's `ApplicationLayerTimePacket` constructor subtracts 2000 from the year. Note: the frame actually sent during the recovery used the raw year (2026 → 6 bits = 42), and the watch displayed the right time and day of month with weekday "Sunday", i.e. year **2042** (30 Nov 2042 is a Sunday). This confirms the field is read as `2000 + value`. The corrected `year - 2000` frame is derived from that observation and from the SDK, but it was not sent afterwards (FitUp set the date once paired).

## Recovery sequence that worked

1. Connect over GATT (no pairing), write `0100` to the FF03 CCCD.
2. **Time alone is ignored**: transport ACK only, display unchanged.
3. `BondCmdRequestBond` with an arbitrary user ID → reply `00`. The clock, previously frozen at 00:00, started running.
4. `BondCmdRequestLogin` with the same ID → reply `00`.
5. `SettingCmdTimeSetting` → correct time on the display.
6. The official app (FitUp) then paired normally and took over syncing. Login with the recovery ID was still accepted afterwards.

Example frames (user ID `GT5RECOVERY`):

```
bond   ab0000257afa000003000100204754355245434f56455259000000000000000000000000000000000000000000
login  ab000025baa1000003000300204754355245434f56455259000000000000000000000000000000000000000000
time   ab000009c4da000102000100046afcaa6e   (2026-11-30 10:41:46, year-2000 encoding)
```

See [`scripts/wosmart_frames.py`](../scripts/wosmart_frames.py) and [`scripts/recover_gt5.sh`](../scripts/recover_gt5.sh).

## Other services (do not write)

`0000d0ff-…` (Realtek info), `00006287-…` / `6387` / `6487` / `6587` (Realtek DFU / OTA), `0xFD50` (Tuya). Writing to the DFU or OTA characteristics can brick the watch. They are listed only so you can avoid them.
