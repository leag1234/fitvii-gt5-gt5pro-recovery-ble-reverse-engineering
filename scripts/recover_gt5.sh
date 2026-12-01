#!/bin/bash
# Set the clock of a FITVII GT5 / GT5 Pro (WO-SMART protocol) from Linux, without Bluetooth pairing.
#
# Requirements: BlueZ with gatttool, python3, the watch in range and NOT connected to a phone
# (turn the phone's Bluetooth off while running this).
#
# Usage: recover_gt5.sh <WATCH_MAC> [--bond] [USER_ID]
#   --bond   send the application-level bond request first (needed once on a stuck watch)
#   USER_ID  any ASCII string up to 32 chars (default GT5RECOVERY)
#
# Sequence: enable FF03 notifications -> [bond] -> login -> time (only if login status == 00).
# Handles 0x0010 (FF02 write) and 0x0013 (FF03 CCCD) are those of the GT5 that was tested:
# check yours with `gatttool -b <MAC> -t public --characteristics` before use.
# Use at your own risk. No reset or firmware command is ever sent by this script.
set -u
MAC=${1:?usage: recover_gt5.sh <WATCH_MAC> [--bond] [USER_ID]}; shift
DO_BOND=0; [ "${1:-}" = "--bond" ] && { DO_BOND=1; shift; }
USER_ID=${1:-GT5RECOVERY}
WRITE_HANDLE=0x0010
CCCD_HANDLE=0x0013
HERE=$(cd "$(dirname "$0")" && pwd)
FR="python3 $HERE/wosmart_frames.py"
TMP=$(mktemp)
trap 'rm -f "$TMP"' EXIT

coproc G { stdbuf -oL gatttool -b "$MAC" -t public -I 2>&1; }
log()  { echo "$(date +%T) $*"; }
send() { log ">> $*"; echo "$*" >&"${G[1]}"; }
wait_for() {   # read gatttool output for N seconds
  local end=$((SECONDS + $1))
  while [ $SECONDS -lt $end ]; do
    if IFS= read -r -t 1 l <&"${G[0]}"; then
      l=$(echo "$l" | sed 's/\x1b\[[0-9;]*[A-Za-z]//g'); log "$l"; echo "$l" >> "$TMP"
    fi
  done
}
status_of() {  # last status byte for reply key $1 (02 = bond, 04 = login)
  grep -o "03 00 $1 00 01 [0-9a-f][0-9a-f]" "$TMP" | tail -1 | awk '{print $6}'
}

send connect; wait_for 5
send "char-write-req $CCCD_HANDLE 0100"; wait_for 2
if [ $DO_BOND = 1 ]; then
  send "char-write-req $WRITE_HANDLE $($FR bond "$USER_ID")"; wait_for 8
  log "BOND_STATUS=$(status_of 02)"
fi
send "char-write-req $WRITE_HANDLE $($FR login "$USER_ID")"; wait_for 8
ST=$(status_of 04); log "LOGIN_STATUS=${ST:-none}"
if [ "$ST" = "00" ]; then
  send "char-write-req $WRITE_HANDLE $($FR time)"; wait_for 6
  log "Time sent. Check the watch display."
else
  log "Login not accepted: time not sent. Try again with --bond."
fi
send disconnect; wait_for 2; send exit
