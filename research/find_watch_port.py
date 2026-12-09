#!/usr/bin/env python3
"""
find_watch_port.py — detect which serial port the watch exposes.

Run it, then plug the watch (on its charging cable) into a USB port, OR connect
your USB-UART adapter to the charger pins. It reports any port that appears.

  python3 find_watch_port.py

Works with pyserial if installed (best, lists Windows COM + descriptions),
otherwise falls back to scanning /dev on Linux/Mac.
"""
import time, sys, glob, os

def snapshot():
    try:
        from serial.tools import list_ports
        return {p.device: (p.description or "") for p in list_ports.comports()}
    except Exception:
        devs = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*") + \
               glob.glob("/dev/tty.usb*") + glob.glob("/dev/cu.usb*")
        return {d: "" for d in devs if os.path.exists(d)}

def main():
    print("Watching for a new serial port. Plug the watch in now…  (Ctrl-C to stop)")
    try:
        import serial.tools.list_ports  # noqa
    except Exception:
        print("(tip: `pip install pyserial` for better detection, esp. on Windows)")
    base = snapshot()
    if base:
        print("Already present:", ", ".join(f"{k} [{v}]" if v else k for k,v in base.items()))
    try:
        while True:
            time.sleep(1)
            now = snapshot()
            new = {k:v for k,v in now.items() if k not in base}
            gone = [k for k in base if k not in now]
            for k,v in new.items():
                print(f"  >>> NEW PORT: {k}   {('['+v+']') if v else ''}")
                print(f"      use it:  python3 sftool_unlock_test.py --port {k}")
            for k in gone:
                print(f"  (removed: {k})")
            base = now
    except KeyboardInterrupt:
        print("\nstopped.")

if __name__ == "__main__":
    main()
