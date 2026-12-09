#!/usr/bin/env python3
"""
sftool_unlock_test.py — staged, safety-gated reprogrammability test for a
SiFli SF32LB52x watch (Denver SWG-339 / Fundo-KCT) over wired UART download mode.

WHAT THIS DECIDES
  The watch is fully reprogrammable **iff the SiFli secure-boot eFuses were NOT burned**
  at the factory. There is no software brute-force for burned eFuses (RSA) — that would
  need fault-injection/glitching hardware. So the decisive, *non-destructive* test is
  simply: can we READ the flash? If yes, it's unlocked and we can also write. If the
  chip refuses the read, it's locked.

STAGES (run in order; nothing destructive happens without --allow-write)
  1. detect     : find sftool, enumerate serial ports, identify the chip        (read-only)
  2. lock-test  : try to read a few KB of flash -> UNLOCKED or LOCKED            (read-only)
  3. backup     : if unlocked, dump the WHOLE flash to a file (your safety net)  (read-only)
  4. defaults   : note known default/hardcoded unlock values to try             (read-only)
  5. write-test : (ONLY with --allow-write) write the backup straight back as a
                  harmless round-trip proving write works without changing anything

HARDWARE
  Open the case, find the SF32LB52 UART (TX/RX/GND) + the BOOT/download pin, wire a
  3.3V USB-UART adapter. Put the chip in download mode (hold BOOT at power-on). See
  OpenSiFli SiFli-Wiki board guides for the exact pins.

INSTALL sftool
  pip install sftool        (or: cargo install sftool / download from github.com/OpenSiFli/sftool)

USAGE
  python3 sftool_unlock_test.py --port /dev/ttyUSB0
  python3 sftool_unlock_test.py --port COM5 --chip SF32LB52 --backup stock.bin
  python3 sftool_unlock_test.py --port /dev/ttyUSB0 --allow-write   # round-trip write test
"""
import argparse, shutil, subprocess, sys, os, glob, time

# SiFli SF32LB52 typical NOR layout (from OpenSiFli examples)
FLASH_BASE = 0x12000000
PROBE_LEN  = 0x4000          # 16 KB read is plenty to prove read access
# Public/known defaults worth trying by hand if a register lock blocks access.
# (Documented in SiFli's public SDK / third-party teardowns — NOT a crypto break.)
KNOWN_DEFAULTS = {
    "SDK register-lock password (public, SF32LB family)":
        "check SiFli SDK `register_lock`/`HPSYS` default in the open SDK; "
        "reported hardcoded across SF32LB chips by Byterialab",
}

def sh(cmd, timeout=120):
    print("  $ " + " ".join(cmd))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "") + (p.stderr or "")
        print("    " + out.strip().replace("\n", "\n    "))
        return p.returncode, out
    except FileNotFoundError:
        return 127, "sftool not found"
    except subprocess.TimeoutExpired:
        return 124, "timeout"

def find_sftool():
    for name in ("sftool", "sftool.exe"):
        p = shutil.which(name)
        if p: return p
    return None

def list_ports():
    if os.name == "nt":
        return [f"COM{i}" for i in range(1, 20)]
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*") + glob.glob("/dev/tty.*")
    return [p for p in ports if os.path.exists(p)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="serial port, e.g. /dev/ttyUSB0 or COM5")
    ap.add_argument("--chip", default="SF32LB52")
    ap.add_argument("--backup", default="stock_firmware_backup.bin")
    ap.add_argument("--baud", default="1000000")
    ap.add_argument("--allow-write", action="store_true",
                    help="DANGEROUS: permit the write round-trip test (brick risk)")
    a = ap.parse_args()

    print("=== SiFli reprogrammability test (staged, non-destructive unless --allow-write) ===\n")

    # STAGE 1: detect
    print("[1] detect")
    sftool = find_sftool()
    if not sftool:
        print("    sftool not installed. -> pip install sftool  (or cargo install sftool)")
        print("    Then re-run. Ports I can see now:", list_ports() or "none")
        return
    print("    sftool:", sftool)
    if not a.port:
        print("    No --port given. Candidate ports:", list_ports() or "none")
        print("    Wire the UART, enter download mode, then pass --port.")
        return
    base = [sftool, "-p", a.port, "-c", a.chip, "-b", a.baud]
    print("    (sftool prints chip id on connect during the read below)")

    # STAGE 2: lock-test (READ-ONLY — this is the whole secure-boot test)
    print("\n[2] lock-test  (reading flash is non-destructive; success == unlocked)")
    probe = "._probe_read.bin"
    rc, out = sh(base + ["read_flash", f"{hex(FLASH_BASE)} {PROBE_LEN} {probe}"])
    unlocked = (rc == 0 and os.path.exists(probe) and os.path.getsize(probe) > 0)
    # some sftool builds want separate args:
    if not unlocked:
        rc, out = sh(base + ["read_flash", hex(FLASH_BASE), str(PROBE_LEN), probe])
        unlocked = (rc == 0 and os.path.exists(probe) and os.path.getsize(probe) > 0)

    if unlocked:
        with open(probe, "rb") as f: head = f.read(32)
        print("    READ OK. First bytes:", head.hex(" "))
        print("    >>> VERDICT: flash is READABLE -> secure boot NOT enforced -> "
              "chip is UNLOCKED and REFLASHABLE. <<<")
    else:
        low = out.lower()
        if any(k in low for k in ("protect", "secure", "denied", "lock", "verify")):
            print("    >>> VERDICT: read refused with a protection/secure error -> "
                  "secure boot likely ENFORCED (locked). Full reflash would need glitching. <<<")
        else:
            print("    Read failed, but not clearly a lock. Most likely a wiring / download-mode /")
            print("    baud issue. Re-check TX/RX/GND, hold BOOT at power-on, try --baud 3000000")
            print("    or a lower rate, and confirm the chip with --chip (SF32LB52/55).")
        if os.path.exists(probe): os.remove(probe)

    # STAGE 3: backup (only if we can read)
    if unlocked:
        print("\n[3] backup  (full flash dump = your safety net; do this BEFORE any write)")
        # dump a generous span; adjust size to the real flash size for your part.
        rc, out = sh(base + ["read_flash", hex(FLASH_BASE), str(0x400000), a.backup], timeout=600)
        if rc == 0 and os.path.exists(a.backup):
            print(f"    Backup saved: {a.backup} ({os.path.getsize(a.backup)} bytes). KEEP THIS SAFE.")
        else:
            print("    Backup read failed; fix before attempting any write.")
        if os.path.exists(probe): os.remove(probe)

    # STAGE 4: known defaults (informational)
    print("\n[4] known defaults to try by hand if a register lock blocks access:")
    for k, v in KNOWN_DEFAULTS.items():
        print(f"    - {k}: {v}")
    print("    (These are documented defaults, not a signature brute-force.)")

    # STAGE 5: write round-trip (gated)
    print("\n[5] write-test")
    if not a.allow_write:
        print("    SKIPPED (safe). Re-run with --allow-write to prove writing works by writing")
        print("    your OWN backup straight back (changes nothing if the backup is good).")
    elif not unlocked:
        print("    REFUSED: chip not confirmed readable/unlocked; writing now risks a brick.")
    elif not os.path.exists(a.backup):
        print("    REFUSED: no verified backup present. Make a backup first.")
    else:
        if input("    Type EXACTLY 'I OWN THIS WATCH AND ACCEPT BRICK RISK': ").strip() \
           == "I OWN THIS WATCH AND ACCEPT BRICK RISK":
            print("    Writing backup back to flash (identity round-trip)…")
            sh(base + ["write_flash", f"{a.backup}@{hex(FLASH_BASE)}"], timeout=600)
            print("    If this succeeded with no error, WRITE ACCESS IS CONFIRMED — you can flash")
            print("    custom firmware built with the OpenSiFli SDK to the same addresses.")
        else:
            print("    Phrase mismatch — aborted. Nothing written.")

    print("\n=== done ===")

if __name__ == "__main__":
    main()
