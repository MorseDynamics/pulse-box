"""
Morse Dynamics Pulse Box -> SO-ARM100 gripper bridge.

Clench your muscle -> the Arduino (emg_button.ino) sends TRIGGER/RELEASE ->
this script opens/closes the SO-ARM100's gripper through LeRobot.
Only the gripper is commanded; the other five joints just hold where they are.

Modes
  toggle (default): each clench flips the gripper open <-> closed.
  hold:             gripper stays closed while you clench, opens when you relax.

Setup (once)
  1. pip install pyserial        (LeRobot is already installed for your arm)
  2. Find the arm's port:        lerobot-find-port
     Find the Arduino's port:    Arduino IDE -> Tools -> Port
  3. Calibrate the arm if you haven't since it was unplugged -- use the SAME id here:
       lerobot-calibrate --robot.type=so100_follower --robot.port=COM7 --robot.id=my_follower

Run
  python emg_arm_bridge.py --emg-port COM5 --arm-port COM7 --arm-id my_follower
  python emg_arm_bridge.py --emg-port COM5 --arm-port COM7 --arm-id my_follower --mode hold
  python emg_arm_bridge.py --emg-port COM5 --dry-run        (no arm: just prints what it would do)
  python emg_arm_bridge.py --list-ports

First time: run with --test to check which number is "open" and which is "closed"
(it opens, waits, closes).  If they're backwards, swap --open and --closed.

Close the Arduino Serial Monitor first -- only one program can use a port at a time.
"""
import argparse
import sys
import time

import serial
import serial.tools.list_ports

MIN_GAP_S = 0.4          # ignore a second trigger closer than this (toggle mode)


def load_lerobot():
    """Import the SO-100 follower class, whichever LeRobot version is installed."""
    try:
        from lerobot.robots.so_follower import SO100Follower, SO100FollowerConfig      # 2026 layout
    except ImportError:
        try:
            from lerobot.robots.so100_follower import SO100Follower, SO100FollowerConfig  # 2025 layout
        except ImportError:
            sys.exit("Couldn't import LeRobot's SO-100 follower. Run this from the same Python/conda "
                     "environment you use for lerobot-calibrate.")
    return SO100Follower, SO100FollowerConfig


class Gripper:
    """Opens/closes the SO-ARM100 gripper.  With dry_run it only prints."""

    def __init__(self, port, robot_id, open_pos, closed_pos, dry_run=False):
        self.open_pos, self.closed_pos = open_pos, closed_pos
        self.dry_run = dry_run
        self.robot = None
        self.is_closed = False
        if dry_run:
            print("[dry run] no arm connected -- printing gripper commands only")
            return
        SO100Follower, SO100FollowerConfig = load_lerobot()
        try:   # keep the motors holding after we quit, so the arm doesn't flop down
            cfg = SO100FollowerConfig(port=port, id=robot_id, disable_torque_on_disconnect=False)
        except TypeError:
            cfg = SO100FollowerConfig(port=port, id=robot_id)
        self.robot = SO100Follower(cfg)
        print(f"Connecting to the arm on {port} (id '{robot_id}') ...")
        self.robot.connect()
        now = self.robot.get_observation().get("gripper.pos")
        if now is not None:
            print(f"Arm connected. Gripper is currently at {now:.1f} (0-100 scale).")

    def _send(self, pos, label):
        if self.dry_run:
            print(f"[dry run] gripper -> {label} ({pos})")
        else:
            self.robot.send_action({"gripper.pos": float(pos)})
            print(f"gripper -> {label}")

    def open(self):
        self._send(self.open_pos, "OPEN")
        self.is_closed = False

    def close(self):
        self._send(self.closed_pos, "CLOSED")
        self.is_closed = True

    def toggle(self):
        self.open() if self.is_closed else self.close()

    def shutdown(self):
        if self.robot is not None:
            try:
                self.robot.disconnect()
            except Exception as e:           # never let cleanup crash the exit
                print(f"(disconnect warning: {e})")


def list_ports():
    for p in serial.tools.list_ports.comports():
        print(f"  {p.device:10s} {p.description}")


def run(args):
    grip = Gripper(args.arm_port, args.arm_id, args.open, args.closed, dry_run=args.dry_run)
    try:
        grip.open()
        if args.test:
            time.sleep(2.0)
            grip.close()
            time.sleep(2.0)
            grip.open()
            print("Test done. If OPEN and CLOSED were backwards, swap --open and --closed.")
            return

        with serial.Serial(args.emg_port, 115200, timeout=0.05) as emg:
            time.sleep(2.0)                     # the Uno restarts when the port opens
            emg.reset_input_buffer()
            print(f"\nListening to the Pulse Box on {args.emg_port} -- mode: {args.mode}")
            print("Stay relaxed for a second, then clench.  Ctrl+C to stop.\n")
            last = 0.0
            while True:
                line = emg.readline().decode(errors="ignore").strip()
                if not line:
                    continue
                now = time.time()
                if line == "TRIGGER":
                    if args.mode == "hold":
                        grip.close()
                    elif now - last > MIN_GAP_S:
                        grip.toggle()
                        last = now
                elif line == "RELEASE" and args.mode == "hold":
                    grip.open()
                elif line == "LEADS_OFF":
                    print("electrode off -- check the pads and push the plug all the way in")
                    if args.mode == "hold" and grip.is_closed:
                        grip.open()
                elif line == "READY":
                    print("sensor ready")
    except KeyboardInterrupt:
        print("\nstopping -- opening the gripper")
        try:
            grip.open()
            time.sleep(0.5)
        except Exception:
            pass
    finally:
        grip.shutdown()


def main():
    ap = argparse.ArgumentParser(description="Clench to open/close the SO-ARM100 gripper.")
    ap.add_argument("--emg-port", help="Arduino port, e.g. COM5")
    ap.add_argument("--arm-port", help="SO-ARM100 servo board port, e.g. COM7")
    ap.add_argument("--arm-id", default="my_follower", help="the id you calibrated the arm with")
    ap.add_argument("--mode", choices=["toggle", "hold"], default="toggle")
    ap.add_argument("--open", type=float, default=70.0, help="gripper value for OPEN (0-100)")
    ap.add_argument("--closed", type=float, default=10.0, help="gripper value for CLOSED (0-100)")
    ap.add_argument("--test", action="store_true", help="open, close, open -- then exit")
    ap.add_argument("--dry-run", action="store_true", help="no arm: print gripper commands only")
    ap.add_argument("--list-ports", action="store_true", help="show serial ports and exit")
    args = ap.parse_args()

    if args.list_ports:
        list_ports()
        return
    if not args.dry_run and not args.arm_port:
        ap.error("--arm-port is required (or use --dry-run)")
    if not args.test and not args.emg_port:
        ap.error("--emg-port is required")
    run(args)


if __name__ == "__main__":
    main()
