"""
Morse Dynamics Pulse Box -- clench to press SPACE.

Works with Chrome's Dino game (chrome://dino), Flappy Bird clones, or anything
that jumps on the spacebar.  Clench = press, relax = release, so a longer
clench gives a higher jump in the Dino game.

Setup (once):   pip install pyserial pynput
Run:            python emg_to_space.py          (finds the Arduino by itself)
          or:   python emg_to_space.py COM5     (if it can't find it)

Close the Arduino IDE's Serial Monitor / Plotter first -- only one program
can use the port at a time.  Then click on the game so it has focus.
"""
import sys
import time

import serial
import serial.tools.list_ports
from pynput.keyboard import Controller, Key

BAUD = 115200
KEY = Key.space
MAX_HOLD_S = 30.0         # hold the key for as long as you clench (safety cut-off only)
REARM_S = 0.25            # a clench that starts within this long of relaxing must
                          # still be going when the time is up, or it's ignored.
                          # Blips as the muscle lets go are ignored; real quick
                          # re-clenches still jump (just up to 0.25 s later).
                          # Still double-jumps? raise to 0.35.  Want faster? 0.15.


def find_port():
    if len(sys.argv) > 1:
        return sys.argv[1]
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        info = f"{p.description} {p.manufacturer or ''} {p.hwid}".lower()
        if any(k in info for k in ("arduino", "ch340", "ch341", "usb-serial", "usb serial", "elegoo", "2341:", "1a86:")):
            return p.device
    names = ", ".join(f"{p.device} ({p.description})" for p in ports) or "none"
    sys.exit(f"Couldn't find the Arduino. Ports I can see: {names}\n"
             f"Run it with the port name, e.g.:  python emg_to_space.py COM5")


def main():
    port = find_port()
    kb = Controller()
    held_since = None
    released_at = 0.0
    pending = False                          # clench seen during the lock-out, waiting
    jumps = 0
    print(f"Connecting to {port} ...")
    with serial.Serial(port, BAUD, timeout=0.02) as ser:
        time.sleep(2.0)                     # the Uno restarts when the port opens
        ser.reset_input_buffer()
        print("Stay relaxed for a second while it learns your resting level...")
        print("Then click on the game window and clench to jump.  Ctrl+C to quit.\n")
        try:
            while True:
                line = ser.readline().decode(errors="ignore").strip()
                press = False
                now = time.time()
                if line == "TRIGGER" and held_since is None:
                    if now - released_at > REARM_S:
                        press = True
                    else:
                        pending = True               # decide when the lock-out ends
                elif line == "RELEASE":
                    pending = False                  # too short: it was a blip, drop it
                    if held_since is not None:
                        kb.release(KEY)
                        held_since = None
                        released_at = now
                if pending and now - released_at > REARM_S:
                    pending = False                  # still clenching: it's real
                    press = True
                if press:
                    press = False
                    kb.press(KEY)
                    held_since = now
                    jumps += 1
                    print(f"jump {jumps}", flush=True)
                if line == "LEADS_OFF":
                    print("electrode off -- check the pads and push the plug all the way in", flush=True)
                elif line == "READY":
                    print("sensor ready", flush=True)
                if held_since is not None and time.time() - held_since > MAX_HOLD_S:
                    kb.release(KEY)
                    held_since = None
                    released_at = time.time()
        except KeyboardInterrupt:
            pass
        finally:
            if held_since is not None:
                kb.release(KEY)
    print("\nbye")


if __name__ == "__main__":
    main()
