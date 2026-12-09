# SWG-339 — reprogramming through the 4-pin charger (no case opening)

The SF32LB52 chip has **no boot button**: the flashing tool enters download mode by sending a
command over the serial (UART) port. On these watches the factory programs the chip through the
**charger contacts**. So your 4 pins are almost certainly: **V+ , GND , UART-TX , UART-RX** — the
built-in programming port. If so, a full backup + reflash needs only a cable and a cheap adapter.

## ⚠️ Safety first (read once, avoid a dead watch)
- UART logic on this chip is **3.3 V**. Use a USB-UART adapter set to **3.3 V**, never 5 V on the data pins.
- **Do not** connect the adapter's 5 V/VCC to the watch data pins. Leave the watch on its own battery,
  or power it only through the charger's real V+ pin.
- Connect **GND first, always**. Mixing up TX/RX can't damage anything — just swap them if it's silent.
- Nothing here is destructive until you *write*. Reading flash is safe. Make a backup before any write.

## Step 0 — the 2-minute free test (try this before buying anything)
Plug the watch onto its charging cable, then plug that into a **PC USB port** (not a wall plug).
Watch for a new serial/USB device:
- **Windows:** Device Manager → Ports (COM & LPT). A new `COMx` appearing = jackpot.
- **Linux:** run `python3 find_watch_port.py` (below) and plug in — it tells you the new port.
- **Mac:** `ls /dev/tty.*` before/after, or use the helper.

If a port appears, the charger exposes the programming interface directly — skip to Step 3 with that port.

## Step 1 — identify the pins (if Step 0 shows nothing, the data lines are raw UART)
Tools: a cheap multimeter, and a USB-UART (TTL) adapter (CP2102 / CH340 / FT232, ~€3).
With the watch running, measure each charger pin to a known ground (watch case screw):
- **GND** ≈ 0 V, and beeps continuity to the case.
- **V+** ≈ 4.2–5 V (the charge input).
- The remaining two are **TX** and **RX** (~3.3 V idle). **TX** usually flickers for a moment right
  after the watch powers on (it prints boot text); **RX** sits quiet. If unsure, you'll just try both ways.

Tip: a magnetic pogo charging cradle with flying leads, or fine spring clips / a 4-pad pogo clip,
lets you tap the pins without soldering.

## Step 2 — wire the adapter
```
USB-UART  GND  ->  watch GND        (connect this first)
USB-UART  RX   ->  watch TX
USB-UART  TX   ->  watch RX
(leave USB-UART VCC/5V disconnected; watch stays on its own battery)
```
If no data in Step 3, swap TX<->RX and retry. That's harmless.

## Step 3 — talk to it with sftool (it triggers download mode itself)
```
pip install sftool          # or: cargo install --git https://github.com/OpenSiFli/sftool
# find your port: /dev/ttyUSB0 (Linux), /dev/tty.usbserial-xxxx (Mac), COM5 (Windows)
python3 sftool_unlock_test.py --port /dev/ttyUSB0
```
`sftool_unlock_test.py` then, in order (safe → gated):
1. reads a little flash → prints **UNLOCKED** (reflashable) or **LOCKED** (secure boot fused).
2. if unlocked, dumps the **whole flash to a backup file** — your undo button.
3. only with `--allow-write` + a typed confirmation, writes the backup back to prove write works.

If reads work, you can then build custom firmware/apps with the OpenSiFli SDK and flash to:
`ftab.bin@0x12000000  bootloader@0x12010000  app@0x12020000`.

## If it won't connect
- Try lower/other baud: `--baud 3000000`, `1000000`, `115200`. Add `--compat` inside sftool if flaky.
- Re-seat the pogo contacts; they're fiddly. Confirm GND is solid.
- Swap TX/RX.
- If a PC USB plug (Step 0) enumerated instead, the interface may be USB rather than UART — use that
  COM port directly with sftool; no adapter needed.
- Still nothing on all four pins as UART/USB → the programming port may be internal test pads instead,
  which would mean opening the case after all. But try the above thoroughly first.
```
```
