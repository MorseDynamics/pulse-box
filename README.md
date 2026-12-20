# Pulse Box

**A muscle-controlled button. Clench your forearm, and the computer presses a key.**

by **Morse Dynamics**

![Pulse Box](docs/images/pulse_box_render.png)

Pulse Box reads the electrical activity of a muscle (EMG) through three sticky
electrodes on your forearm and turns a clench into a key press. Out of the box it
plays Chrome's Dino game and Flappy Bird with no hands. The same signal can
drive anything that listens for a key press or a serial message, like a robot
gripper or an accessibility switch.

It's an Arduino Uno, a SparkFun AD8232 sensor board, a small custom PCB that
connects them with no loose wires, and a 3D-printed case. Parts cost is roughly
the price of a video game, and it builds in an afternoon.

**Try Pulse Arcade in your browser:** [morsedynamics.github.io/pulse-box](https://morsedynamics.github.io/pulse-box/)
(press `Space` to play without a Pulse Box).

---

## How it works

<p align="center"><img src="docs/images/whats_inside.jpg" alt="What's inside Pulse Box" width="420"></p>

```
forearm muscle ──► electrodes ──► AD8232 ──► Arduino Uno ──► USB ──► PC script ──► SPACE key
                   (3 pads)      (amplifies) (filters,       (serial)  (emg_to_space.py)
                                              decides
                                              "clench?")
```

1. **AD8232** amplifies the tiny voltage your muscle makes when it contracts.
2. The **Uno** samples it 1000 times a second. The firmware:
   * removes the 50 Hz (or 60 Hz) mains-power hum with a notch filter,
   * removes slow drift with a running baseline,
   * turns what's left into an "activity" envelope,
   * sends `TRIGGER` when the envelope crosses a threshold and `RELEASE` when you relax.
     There's hysteresis, so it doesn't chatter.
3. **`emg_to_space.py`** on the PC turns `TRIGGER`/`RELEASE` into pressing and
   releasing the space bar. A short lock-out after each release stops the
   "extra little jump" as a muscle relaxes.

---

## Repository layout

| Folder | What's inside |
|---|---|
| [`firmware/pulse_box/`](firmware/pulse_box/) | The Arduino sketch (the main code on the Uno) |
| [`firmware/pulse_box_debug/`](firmware/pulse_box_debug/) | A raw-reading sketch for checking the hardware |
| [`firmware/archive/`](firmware/archive/) | Some earlier firmware versions (v1, v5, v7, v8), kept to show how it developed |
| [`software/`](software/) | PC script, one-click Windows launcher, requirements |
| [`software/experimental/`](software/experimental/) | Robot-arm (LeRobot SO-ARM100) gripper bridge, **untested on hardware** |
| [`hardware/pcb/`](hardware/pcb/) | PULSE HAT v1 Gerbers (ready to order), solder map, 1:1 paper test template |
| [`hardware/enclosure/`](hardware/enclosure/) | STLs, a Bambu A1 mini print project (.3mf), dimensioned drawings |
| [`hardware/source/`](hardware/source/) | Python scripts that generate the PCB and the case |
| [`docs/`](docs/) | Step-by-step assembly guide (PDF) and images |

---

## Bill of materials

| # | Part | Qty | Notes |
|---|---|---|---|
| 1 | Arduino Uno R3 (tested with Elegoo Uno R3) | 1 | Plus its USB-B cable |
| 2 | SparkFun Single Lead Heart Rate Monitor, AD8232 (SEN-12650) | 1 | With male header pins soldered **pointing up** |
| 3 | SparkFun sensor cable, 3.5 mm to 3 electrode snaps | 1 | Black = RA, blue = LA, red = RL |
| 4 | Biomedical sensor pads (snap electrodes) | 3 per session | Fresh pads make a big difference to noise |
| 5 | PULSE HAT v1 PCB | 1 | Order from the Gerbers: 2 layers, 1.6 mm, any colour |
| 6 | Male pin header, 2.54 mm | 32 pins | Snap into 8 + 6 + 10 + 8 |
| 7 | Female header 1×6, 2.54 mm, 8.5 mm tall | 1 | Standard "Arduino-style" socket |
| 8 | M3 × 6 pan or button head screw | 8 | 4 for the Uno, 4 for the AD8232 |
| 9 | M3 × 16 pan or button head screw | 4 | Closes the case from underneath |
| 10 | Printed tray, cover, 4 feet | 1 set | PLA is fine; see below |
| 11 | Double-sided tape | a little | Holds the feet on |
| 12 | Hook-up wire, ~5 cm | 1 | **v1 only**: ground fix, see [Known issues](#known-issues) |

**Tools:** soldering iron and solder, small screwdriver, multimeter (strongly recommended).

---

## Build

The full illustrated guide is [`docs/Pulse_Box_Assembly_Guide.pdf`](docs/Pulse_Box_Assembly_Guide.pdf).
The short version:

### 1. Order and print

* **PCB:** upload [`hardware/pcb/PulseHAT_v1_gerbers.zip`](hardware/pcb/PulseHAT_v1_gerbers.zip) to any PCB fab (JLCPCB was used) with default 2-layer settings.
* **Before ordering**, print [`PULSE_HAT_1to1_template_A4.pdf`](hardware/pcb/PULSE_HAT_1to1_template_A4.pdf) at 100 % and poke it onto your Uno's headers to check the fit.
* **Case:** open [`hardware/enclosure/Pulse_Box_v5_A1mini.3mf`](hardware/enclosure/Pulse_Box_v5_A1mini.3mf) in Bambu Studio, or slice the STLs from [`Pulse_Box_v5_STLs.zip`](hardware/enclosure/Pulse_Box_v5_STLs.zip). No supports are needed. The tray prints floor-down and the cover prints top-down.

### 2. Solder the HAT

![Solder map](docs/images/solder_map.png)

* All soldering is done from the **top** (text side).
* Push the male headers into the Uno's sockets, lay the HAT on top and solder. The Uno acts as the jig, so the pins come out straight.
* Fit the 1×6 female socket from the **bottom** at the tab and solder it on top.
* **v1 boards: add the ground wire** described in [Known issues](#known-issues).

### 3. Check with a multimeter

With the USB plugged in and the AD8232 in its socket, measure between the tab's **GND** and **3V3** pins. You should see about **3.3 V**.

### 4. Into the case

![Case assembly](docs/images/case_assembly.png)

1. Put the AD8232 in first, with its jack in the half-hole. Fit 4 × M3×6 but leave them loose.
2. Put the Uno in, with the USB in its notch. Fit 4 × M3×6, snug.
3. Press the HAT straight down onto both boards, then tighten the AD8232 screws.
4. Lower the cover on, flip the box, and fit 4 × M3×16 from underneath.
5. Stick the feet into the four round recesses with double-sided tape.

Every screw goes into plastic, so tighten them **snug, never cranked**.

---

## Software setup

### Firmware

1. Open [`firmware/pulse_box/pulse_box.ino`](firmware/pulse_box/pulse_box.ino) in the Arduino IDE.
2. Set `MAINS_HZ` to `50` (Europe, UK, Australia, NZ, most of Asia and Africa) or `60` (North America).
3. Choose **Tools → Board → Arduino Uno** and upload.

The box talks over USB serial at 115200 baud. It sends `TRIGGER`/`RELEASE` for clenches, plus
`W,<peak>,<envelope>` 100 times a second for the live window. It accepts `THR <n>` to set the
sensitivity, which is saved in EEPROM. The full protocol is at the top of the sketch.

To see your signal without the arcade, set `PLOT = true`, upload, and open **Tools → Serial Plotter** at 115200. Relax, then clench: the `signal` line should stay under `threshold` when you're relaxed and jump well above it when you clench. Set `PLOT = false` again when you're done.

### PC (Windows, macOS, Linux)

```
cd software
pip install -r requirements.txt
python emg_to_space.py            # finds the Arduino automatically
python emg_to_space.py COM7       # or name the port
```

**Windows one-click:** keep `Play Dino.bat` in the same folder as `emg_to_space.py` and
double-click it. It installs the two helpers on first run, opens `chrome://dino` and
starts the sensor. You can put a shortcut to it on your desktop.

### Pulse Arcade: six games in the browser, nothing to install

![Pulse Arcade](docs/images/pulse_arcade.png)

[`docs/index.html`](docs/index.html) is **Pulse Arcade**, a single HTML file that talks to the
Pulse Box straight from **Chrome or Edge** over Web Serial. It works on Windows, macOS
and Chromebooks, including locked-down school laptops, because nothing gets installed.
Open the file (or the GitHub Pages link), click **Connect Pulse Box**, and pick the Arduino.

| Game | Control | What it tests |
|---|---|---|
| **Pulse Run** | clench = jump, hold = higher jump | timing, tap vs hold (drones: don't jump!) |
| **Sky Gate** | clench = flap | rhythm, quick repeated clenches |
| **Cave Glide** | hold to climb, relax to sink | sustained, proportional control |
| **Quick Draw** | clench on green | reaction time in ms, with fake-outs |
| **Power Meter** | squeeze as hard as you can | peak muscle activity: ring the bell |
| **Morse Code** | short clench = dot, long = dash | spelling words in Morse |

Other features:

* **Live muscle signal window.** It shows the real EMG wave, the activity envelope and the trigger line, which is great for showing people what's happening.
* **Calibrate.** It measures your resting and clenching levels and saves the right sensitivity on the box.
* **One-switch menu.** The games light up in turn and a clench picks one, so you never need a mouse. (That's a standard accessibility technique called switch scanning.)
* **Best scores** are saved in the browser. There's also sound, full screen, and keyboard and touch fallbacks (`Space`) for demos without the box.

The live window, calibration and Power Meter need **firmware v9** (the current
`firmware/pulse_box`). With older firmware the games still work (held clenches less reliably), and the window
shows the clench on/off trace instead. The source is in
[`software/arcade/`](software/arcade/) (`python build.py` rebuilds `docs/index.html`).

### Electrode placement

![Electrode placement](docs/images/electrode_placement.png)

* **Black and blue:** on the belly of the forearm flexor muscle, about a third of the way from elbow to wrist, 2–3 cm apart along the arm.
* **Red (reference):** on the bony point of the elbow.
* Wipe the skin with alcohol first and let it dry.

---

## Tuning

| Symptom | Fix |
|---|---|
| Jumps on its own | Raise `THRESHOLD` in the sketch (30 → 40). Use fresh pads. Keep the cable away from chargers and the PC. |
| Needs a very hard clench | Lower `THRESHOLD` (30 → 20). |
| An extra small jump as you relax | Raise `REARM_S` in `emg_to_space.py` (0.25 → 0.35). |
| Quick second clench feels late | Lower `REARM_S` (0.25 → 0.15). |
| Signal line sits high even when relaxed | Wrong `MAINS_HZ` for your country, or a pad isn't sticking. |
| `LEADS_OFF` messages | A pad is off or the 3.5 mm plug isn't pushed fully in. |
| "Access is denied" / port busy | Close the Arduino Serial Monitor/Plotter. Only one program can use the port at a time. |

---

## Known issues

**PULSE HAT v1 grounds the AD8232 through a single header pin.**
The top-row GND pin (between D13 and AREF) is the AD8232's only ground. On the
first build, that one pin made intermittent contact: the AD8232's LED flickered
and the 3.3 V at the tab read low.

**Fix for v1 boards:** solder a short insulated wire on the top of the HAT from
**power-row joint 6** (the first GND, counting from the USB end) to the **GND
pin on the tab**. Strip only 2 mm and keep the bare end inside the solder joint,
because the 3V3 pin is right next to it. Beep-test afterwards: tab GND to tab 3V3
must **not** beep.

![The GND wire fix](docs/images/gnd_wire_fix.png)

Also make sure the HAT is pressed **fully** down onto the Uno. A HAT sitting
slightly high gives the same symptoms. The case holds it down once closed.

**Planned for HAT v2:**

* all GND pins joined with a ground pour,
* a wider 3V3 track,
* a power LED,
* labelled test points.

The outline and pin positions stay the same, so the v5 case fits both.

---

## Safety

* **This is not a medical device.** Don't use it to diagnose, monitor or treat anything.
* Electrodes connect your body to the circuit, and the circuit connects to your computer. Use a **laptop running on battery** or a **USB isolator** between the PC and the Pulse Box, especially for regular use on a mains-powered desktop.
* Don't use it on broken skin. Don't use it if you have an implanted medical device such as a pacemaker, unless your doctor says it's fine.
* Remove the electrodes before plugging or unplugging anything.

---

## Roadmap

- [x] Pulse Box v1: Dino and Flappy Bird with a muscle clench
- [x] Pulse Arcade: six browser games, live EMG window, calibration, Morse mode
- [ ] PULSE HAT v2 (ground pour, power LED, test points)
- [ ] Robot-gripper control (SO-ARM100 / LeRobot), tested on hardware
- [ ] Output for accessibility switch interfaces (3.5 mm switch jack)
- [ ] Wireless wearable version (ESP32, Bluetooth keyboard, battery)

---

## How it was made

Pulse Box took five case versions and nine firmware versions to get here (some
of the earlier firmware is in [`firmware/archive/`](firmware/archive/)).

I used AI as a collaborator throughout: for writing and debugging code, for the
Python scripts that generate the PCB and the case, and for the product renders.
The hands-on work was mine: soldering, printing, assembly, testing, tuning,
tracking down the ground fault with a multimeter, and every design decision.

---

## Licence

* **Firmware and software** (`firmware/`, `software/`): [MIT](LICENSE)
* **Hardware** (`hardware/`: PCB, enclosure, drawings and their generator scripts): [CERN-OHL-P-2.0](LICENSE-HARDWARE.md)

You're free to build, modify, share and sell Pulse Boxes. Just keep the credit to
Morse Dynamics and the licence notices.

---

*Pulse Box is designed by **Morse Dynamics**.*
*The AD8232 board is a SparkFun Electronics product. Arduino is a trademark of Arduino SA. Neither is affiliated with this project.*
