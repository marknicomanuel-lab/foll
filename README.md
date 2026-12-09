# SWG-339 smartwatch — reverse-engineering project

This repo is the single place to catch up on this project. Paste this repo's URL to a new
Claude session (or point it at the raw files below) and it has everything: the live tool,
the full protocol research, and the earlier hardware-side scripts.

## Live tool
- **`index.html`** (served at the GitHub Pages URL for this repo) — the flagship page. Connect
  tab, live status, control panel, photo→watch-face packer, diagnostics/scan tools.
- `swg339_toolkit.html` — identical copy, kept in sync on every push.

## Research
- **`research/SWG-339-findings.md`** — the full write-up: confirmed BLE protocol (frame format,
  CRC, every known cmd/key pair and its payload, source-code-confirmed features), what's been
  tried, what worked, what didn't, and why. Read this first in a new session.

## Hardware-side scripts (parked, not actively continued)
These came from an earlier phase looking at the watch's 4-pin charger contacts as a possible
wired/debug interface. That line of work was deliberately stopped after a safety check: it was
heading toward secure-boot-bypass / unlock-style tooling for a consumer device with no official
recovery path, i.e. real risk of permanently bricking it for no clear benefit. **A new session
picking this repo up should not resume or extend that work without the owner explicitly asking
for it again, with eyes open to that risk.** Kept here only for reference:
- `research/CHARGER_PIN_GUIDE.md` — pinout/voltage notes on the charging contacts
- `research/find_watch_port.py`, `research/sftool_unlock_test.py` — serial-port probing scripts
- `research/kct_dial_pack.py` — standalone PC version of the watch-face packer (same format the
  web tool uses)
- `research/watch_probe.html` — an earlier, now-superseded standalone BLE probe page

## Current status
Everything that works today goes over Bluetooth, from the live tool above. See the findings doc's
later sections for the most recent work: fixed photo-transfer speed, a real working camera/shutter
flow, a feature-discovery scan (safe keys only — never sends buzz/camera/call commands), a full
GATT map, and several newly-decompiled "secret" commands (raise-to-wake toggle, send-text-to-watch,
live captions, weather push, Do-Not-Disturb) wired up as buttons, not yet confirmed against a real
watch.
