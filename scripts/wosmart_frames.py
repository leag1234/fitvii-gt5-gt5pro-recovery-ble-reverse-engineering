#!/usr/bin/env python3
"""Build WO-SMART protocol frames (FITVII GT5 / GT5 Pro and other WO-SMART watches).

Offline only: this script prints hex frames, it never talks to a device.
Protocol reconstructed by static analysis of the WO-SMART SDK
(`com.wosmart.ukprotocollibary`) for interoperability. See docs/PROTOCOL.md.

Usage:
  wosmart_frames.py bond  [USER_ID]
  wosmart_frames.py login [USER_ID]
  wosmart_frames.py time  [YYYY-MM-DDTHH:MM:SS]   (default: local time now)
"""
import datetime
import sys

DEFAULT_USER_ID = "GT5RECOVERY"


def crc16(data: bytes) -> int:
    """CRC-16/ARC: reflected poly 0xA001, init 0 (matches the SDK lookup table)."""
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def app_packet(cmd: int, key: int, payload: bytes = b"") -> bytes:
    """Application layer: cmd | version<<4 (0) | key | len (9 bits, BE) | data."""
    return bytes([cmd, 0x00, key, (len(payload) >> 8) & 0x01, len(payload) & 0xFF]) + payload


def transport(app: bytes, seq: int = 0) -> bytes:
    """Transport layer: AB | flags | len BE16 | CRC16 BE16 | seq BE16 | payload."""
    c = crc16(app)
    return bytes([0xAB, 0x00, len(app) >> 8, len(app) & 0xFF,
                  c >> 8, c & 0xFF, seq >> 8, seq & 0xFF]) + app


def user_id_bytes(user_id: str) -> bytes:
    return user_id.encode("ascii")[:32].ljust(32, b"\0")


def time_payload(t: datetime.datetime) -> bytes:
    """4 packed bytes: year-2000 (6 bits), month (4), day (5), hour (5), min (6), sec (6)."""
    y, mo, d, h, mi, s = t.year - 2000, t.month, t.day, t.hour, t.minute, t.second
    return bytes([((y << 2) | (mo >> 2)) & 0xFF,
                  ((mo << 6) | (d << 1) | (h >> 4)) & 0xFF,
                  ((h << 4) | (mi >> 2)) & 0xFF,
                  ((mi << 6) | s) & 0xFF])


def bond_frame(user_id: str = DEFAULT_USER_ID, seq: int = 0) -> bytes:
    return transport(app_packet(0x03, 0x01, user_id_bytes(user_id)), seq)


def login_frame(user_id: str = DEFAULT_USER_ID, seq: int = 0) -> bytes:
    return transport(app_packet(0x03, 0x03, user_id_bytes(user_id)), seq)


def time_frame(t: datetime.datetime, seq: int = 1) -> bytes:
    return transport(app_packet(0x02, 0x01, time_payload(t)), seq)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("bond", "login", "time"):
        sys.exit(__doc__)
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if sys.argv[1] == "bond":
        print(bond_frame(arg or DEFAULT_USER_ID).hex())
    elif sys.argv[1] == "login":
        print(login_frame(arg or DEFAULT_USER_ID).hex())
    else:
        t = datetime.datetime.fromisoformat(arg) if arg else datetime.datetime.now()
        print(time_frame(t).hex())
